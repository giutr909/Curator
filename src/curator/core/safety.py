"""Crash safety: resumable analysis sessions, crash-loop protection, catalogue
backups and error logging.

* Analysis results are committed to the catalogue every half second, so a crash
  loses at most the files being analysed at that moment.
* While an analysis runs, ``scan-session.json`` records its targets and the
  files in flight. If Curator stops without finishing, the file is still there
  at the next start and the analysis can be resumed (finished files are
  skipped because they are already in the catalogue).
* A file that was being analysed in two crashed sessions in a row is skipped
  and listed in the Issues tab instead of crashing Curator again.
* The catalogue is backed up once a day (last 3 kept) with SQLite's online
  backup, and can be restored if the catalogue file is ever damaged.
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import threading
import time
import traceback
from pathlib import Path

from curator.core import keystore
from curator.core.paths import data_dir

SESSION_FILE = "scan-session.json"
SUSPECTS_FILE = "scan-suspects.json"
CRASH_LIMIT = 2            # in flight during this many crashes in a row -> skipped


def _write_json(path: Path, data) -> None:
    """Atomic write: a crash never leaves half a file."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def _read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


# -- resumable sessions -------------------------------------------------------
def interrupted_session(base: Path | None = None) -> dict | None:
    """The analysis that was running when Curator last stopped unexpectedly."""
    d = _read_json((base or data_dir()) / SESSION_FILE, None)
    return d if isinstance(d, dict) and d.get("targets") else None


def discard_session(base: Path | None = None) -> None:
    try:
        ((base or data_dir()) / SESSION_FILE).unlink()
    except OSError:
        pass


class ScanSession:
    def __init__(self, targets: list[str], force: bool, base: Path | None = None):
        self.base = base or data_dir()
        self.base.mkdir(parents=True, exist_ok=True)
        self.path = self.base / SESSION_FILE
        self.suspects_path = self.base / SUSPECTS_FILE
        self.suspects: dict[str, int] = _read_json(self.suspects_path, {})
        previous = interrupted_session(self.base)
        if previous:                                   # the last session crashed
            for p in previous.get("in_flight", []):
                self.suspects[p] = self.suspects.get(p, 0) + 1
            _write_json(self.suspects_path, self.suspects)
        self.data = {"targets": list(targets), "force": bool(force), "started": time.time(),
                     "done": 0, "total": 0, "in_flight": []}
        self._last = 0.0
        _write_json(self.path, self.data)

    def skip(self, path: str) -> bool:
        """True for a file that was being read during repeated crashes."""
        return self.suspects.get(path, 0) >= CRASH_LIMIT

    def update(self, in_flight: list[str], done: int, total: int, force: bool = False) -> None:
        now = time.monotonic()
        if not force and now - self._last < 0.5:
            return
        self._last = now
        self.data.update(in_flight=list(in_flight), done=done, total=total)
        try:
            _write_json(self.path, self.data)
        except OSError:
            pass

    def cleared(self, paths: list[str]) -> None:
        """These files were analysed without trouble."""
        changed = False
        for p in paths:
            if self.suspects.pop(p, None) is not None:
                changed = True
        if changed:
            _write_json(self.suspects_path, self.suspects)

    def finish(self) -> None:
        discard_session(self.base)
        if self.suspects:
            _write_json(self.suspects_path, self.suspects)
        else:
            try:
                self.suspects_path.unlink()
            except OSError:
                pass


def forget_suspect(path: str, base: Path | None = None) -> None:
    """The user asked to analyse this file again on purpose."""
    p = (base or data_dir()) / SUSPECTS_FILE
    s = _read_json(p, {})
    if s.pop(path, None) is not None:
        _write_json(p, s)


# -- catalogue backups -----------------------------------------------------------
def backup_dir() -> Path:
    d = data_dir() / "backups"
    d.mkdir(parents=True, exist_ok=True)
    return d


def backups() -> list[Path]:
    return sorted(backup_dir().glob("catalog-*.sqlite"), reverse=True)


def backup_catalog(db_file: Path | str, keep: int = 3, min_age_hours: float = 20.0) -> Path | None:
    """Online backup (safe while Curator is using the catalogue)."""
    db_file = Path(db_file)
    if not db_file.is_file():
        return None
    existing = backups()
    if existing and time.time() - existing[0].stat().st_mtime < min_age_hours * 3600:
        return None
    out = backup_dir() / f"catalog-{time.strftime('%Y%m%d-%H%M%S')}.sqlite"
    tmp = out.with_suffix(".tmp")
    src = sqlite3.connect(str(db_file), timeout=30)
    try:
        dst = sqlite3.connect(str(tmp))
        try:
            src.backup(dst, pages=1024, sleep=0.01)    # small steps: never blocks the program for long
        finally:
            dst.close()
    finally:
        src.close()
    os.replace(tmp, out)
    for old in backups()[keep:]:
        try:
            old.unlink()
        except OSError:
            pass
    return out


def backup_in_background(db_file: Path | str) -> None:
    def run():
        try:
            backup_catalog(db_file)
        except Exception:       # a failed backup must never disturb the program
            log_exception("backup")

    threading.Thread(target=run, daemon=True, name="curator-backup").start()


def catalog_is_healthy(db_file: Path | str) -> bool:
    try:
        c = sqlite3.connect(str(db_file), timeout=30)
        try:
            return c.execute("PRAGMA quick_check(1)").fetchone()[0] == "ok"
        finally:
            c.close()
    except sqlite3.DatabaseError:
        return False


def restore_latest(db_file: Path | str) -> Path | None:
    """Replace a damaged catalogue with the newest backup (the damaged file
    is kept next to it, renamed)."""
    db_file = Path(db_file)
    avail = backups()
    if not avail:
        return None
    if db_file.exists():
        os.replace(db_file, db_file.with_suffix(f".damaged-{time.strftime('%Y%m%d-%H%M%S')}"))
    for side in ("-wal", "-shm"):
        try:
            Path(str(db_file) + side).unlink()
        except OSError:
            pass
    import shutil
    shutil.copy2(avail[0], db_file)
    return avail[0]


# -- error log ------------------------------------------------------------------
def log_dir() -> Path:
    d = data_dir() / "logs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def log_exception(context: str, exc: BaseException | None = None) -> Path:
    path = log_dir() / "curator.log"
    try:
        if path.exists() and path.stat().st_size > 2_000_000:
            os.replace(path, path.with_suffix(".old.log"))
        text = "".join(traceback.format_exception(exc)) if exc else traceback.format_exc()
        text = keystore.redact(text)            # keys and tokens never reach the log
        with path.open("a", encoding="utf-8") as f:
            f.write(f"\n=== {time.strftime('%Y-%m-%d %H:%M:%S')} {context}\n{text}")
    except OSError:
        pass
    return path


_fault_file = None


def enable_crash_log() -> None:
    """Native crashes (outside Python) are written to logs/crash.log."""
    global _fault_file
    import faulthandler
    try:
        _fault_file = (log_dir() / "crash.log").open("a", encoding="utf-8")
        _fault_file.write(f"\n=== session {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        _fault_file.flush()
        faulthandler.enable(_fault_file, all_threads=True)
    except OSError:
        pass


def install_excepthook(show=None) -> None:
    """Unexpected errors are logged and shown, instead of closing Curator."""
    def hook(exc_type, exc, tb):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc, tb)
            return
        path = log_exception("unhandled", exc)
        if show:
            try:
                show(f"{exc_type.__name__}: {exc}", path)
            except Exception:
                pass

    sys.excepthook = hook
    threading.excepthook = lambda args: hook(args.exc_type, args.exc_value, args.exc_traceback)
