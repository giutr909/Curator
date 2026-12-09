"""Executes plans on disk.

Rules:
* Nothing is changed without a ``confirm`` callback that the caller wires to
  a real prompt; there is no bypass. If it returns False, nothing happens.
* The confirmation shows exactly the operations about to run, at that moment.
* Every operation is written to the journal so moves and tag edits can be undone.
"""

from __future__ import annotations

import os
import shutil
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from send2trash import send2trash

from curator.core import tagger
from curator.core.db import Database
from curator.core.organizer import COMPANION_EXTS, Operation, Plan
from curator.core.settings import Settings

DESTRUCTIVE = {"trash", "delete"}


@dataclass
class Summary:
    plan_title: str
    operations: list[Operation]
    counts: dict[str, int] = field(default_factory=dict)
    bytes_affected: int = 0

    @property
    def destructive(self) -> bool:
        return any(o.kind in DESTRUCTIVE for o in self.operations)

    @property
    def permanent(self) -> bool:
        return any(o.kind == "delete" for o in self.operations)


@dataclass
class ApplyResult:
    batch: str
    done: int = 0
    failed: list[tuple[Operation, str]] = field(default_factory=list)
    confirmed: bool = False


Confirm = Callable[[Summary], bool]


def same_word(typed: str, expected: str) -> bool:
    """Case- and accent-insensitive comparison of a typed confirmation word."""
    import unicodedata

    def fold(s: str) -> str:
        s = unicodedata.normalize("NFKD", s.strip().lower())
        return "".join(c for c in s if not unicodedata.combining(c))

    return bool(typed.strip()) and fold(typed) == fold(expected)


def _norm(p: str) -> str:
    return os.path.normcase(os.path.normpath(p))


def _expand_operations(ops: list[Operation], settings: Settings | None) -> list[Operation]:
    """Expand a plan's selected operations to include companion file moves and
    empty folder removals so every disk change appears in the confirmation."""
    if settings is None or not ops:
        return list(ops)
    expanded = list(ops)
    cfg = settings.section("organize")
    audio_exts = {e.lower() for e in settings.get("library.extensions", [])}
    roots = {_norm(str(Path(f))) for f in settings.get("library.folders", []) if f}
    for key in ("destination", "duplicates_folder"):
        v = cfg.get(key)
        if v:
            roots.add(_norm(str(Path(v))))

    leaving_files: dict[str, set[str]] = {}
    planned_dsts: set[str] = {_norm(o.dst) for o in expanded if o.dst}
    companion_folders: dict[str, tuple[Path, Path]] = {}
    candidate_dirs: dict[str, Path] = {}

    for o in expanded:
        if o.kind in ("move", "quarantine"):
            parent = Path(o.src).parent
            pk = _norm(str(parent))
            leaving_files.setdefault(pk, set()).add(_norm(o.src))
            candidate_dirs[pk] = parent
            if o.kind == "move" and o.dst and o.reason in ("organize", "misplaced", "fix"):
                companion_folders[pk] = (parent, Path(o.dst).parent)

    if cfg.get("move_companions", True):
        for fk, (folder, dst_parent) in companion_folders.items():
            if not folder.is_dir():
                continue
            try:
                entries = sorted(folder.iterdir(), key=lambda p: p.name.lower())
            except OSError:
                continue
            leaving = leaving_files.get(fk, set())
            remaining_audio = sum(
                1 for p in entries
                if p.is_file() and p.suffix.lower() in audio_exts and _norm(str(p)) not in leaving
            )
            if remaining_audio > 0:
                continue
            for p in entries:
                if not p.is_file() or p.suffix.lower() not in COMPANION_EXTS:
                    continue
                pk = _norm(str(p))
                if pk in leaving:
                    continue
                cdst = str(dst_parent / p.name)
                cdst_k = _norm(cdst)
                if not os.path.exists(cdst) and cdst_k not in planned_dsts:
                    expanded.append(Operation("move", str(p), cdst, "companion"))
                    leaving.add(pk)
                    planned_dsts.add(cdst_k)

    if cfg.get("remove_empty_folders", True):
        removed_dirs: set[str] = set()
        for start in sorted(candidate_dirs.values(), key=lambda p: len(p.parts), reverse=True):
            d = start
            while d and d.parent != d:
                dk = _norm(str(d))
                if dk in roots or dk in removed_dirs or not d.is_dir():
                    break
                still_has = False
                leaving = leaving_files.get(dk, set())
                try:
                    for entry in d.iterdir():
                        ek = _norm(str(entry))
                        if entry.is_dir() and not entry.is_symlink():
                            if ek not in removed_dirs:
                                still_has = True
                                break
                        else:
                            if ek not in leaving:
                                still_has = True
                                break
                except OSError:
                    still_has = True
                if still_has:
                    break
                removed_dirs.add(dk)
                expanded.append(Operation("rmdir", str(d), None, "empty_folder"))
                d = d.parent

    return expanded


def summarize(plan: Plan, settings: Settings | None = None) -> Summary:
    ops = _expand_operations(plan.selected(), settings)
    counts: dict[str, int] = {}
    size = 0
    for o in ops:
        counts[o.kind] = counts.get(o.kind, 0) + 1
        if o.kind != "rmdir":
            try:
                size += os.path.getsize(o.src)
            except OSError:
                pass
    return Summary(plan.title, ops, counts, size)


def _move(src: str, dst: str) -> None:
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    if os.path.exists(dst) and os.path.normcase(dst) != os.path.normcase(src):
        raise FileExistsError(dst)
    shutil.move(src, dst)


def _companions(src: str, others_in_folder: int) -> list[str]:
    """Files that travel with the track (covers, cue sheets) — only when the
    track is the last audio file left in its folder."""
    if others_in_folder > 0:
        return []
    folder = Path(src).parent
    return [str(p) for p in folder.iterdir() if p.is_file() and p.suffix.lower() in COMPANION_EXTS]


_TAG_COLUMNS = ("title", "artist", "albumartist", "album", "genre", "subgenre", "year", "track_no",
                "track_total", "disc_no", "disc_total", "compilation", "isrc", "has_cover", "cover_hash",
                "tags", "size", "mtime")


def _refresh_tags(db: Database, path: str) -> None:
    """Re-read a file after its tags changed so the catalogue matches it."""
    from curator.core import quality
    from curator.core.probe import probe
    t = db.track_by_path(path)
    if not t:
        return
    row = probe(path)
    fields = {k: row.get(k) for k in _TAG_COLUMNS}
    fields["quality_score"] = quality.score({**t, **fields})
    db.update_track(t["id"], **fields)


def _remove_empty_dirs(start: Path, stop_at: set[str]) -> None:
    d = start
    while d and str(d) not in stop_at and d.parent != d:
        try:
            if any(d.iterdir()):
                return
            d.rmdir()
        except OSError:
            return
        d = d.parent


def apply_plan(db: Database, settings: Settings, plan: Plan, confirm: Confirm,
               progress: Callable[[int, int, str], None] | None = None) -> ApplyResult:
    if confirm is None:
        raise ValueError("a confirmation callback is required")
    batch = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    res = ApplyResult(batch)
    summary = summarize(plan, settings)
    if not summary.operations:
        return res
    if not confirm(summary):
        return res
    res.confirmed = True
    total = len(summary.operations)

    for i, op in enumerate(summary.operations, 1):
        try:
            if op.kind in ("move", "quarantine"):
                _move(op.src, op.dst)
                db.move_path(op.src, op.dst)
                db.log(batch, op.kind, op.src, op.dst, "ok", {"reason": op.reason})
            elif op.kind == "rmdir":
                d = Path(op.src)
                if d.is_dir() and not any(d.iterdir()):
                    d.rmdir()
                    db.log(batch, "rmdir", op.src, None, "ok", {"reason": op.reason})
            elif op.kind == "copy":
                Path(op.dst).parent.mkdir(parents=True, exist_ok=True)
                if os.path.exists(op.dst):
                    raise FileExistsError(op.dst)
                shutil.copy2(op.src, op.dst)
                db.log(batch, "copy", op.src, op.dst, "ok", {"reason": op.reason})
            elif op.kind == "trash":
                send2trash(op.src)
                db.remove_paths([op.src])
                db.log(batch, "trash", op.src, None, "ok", {"reason": op.reason})
            elif op.kind == "delete":
                os.remove(op.src)
                db.remove_paths([op.src])
                db.log(batch, "delete", op.src, None, "ok", {"reason": op.reason})
            elif op.kind == "retag":
                prev = tagger.write_tags(op.src, op.tags)
                db.log(batch, "retag", op.src, None, "ok", {"new": op.tags, "previous": prev})
                _refresh_tags(db, op.src)
            else:
                raise ValueError(f"unknown operation {op.kind}")
            res.done += 1
        except Exception as exc:
            res.failed.append((op, str(exc)))
            db.log(batch, op.kind, op.src, op.dst, "error", {"error": str(exc)})
        if progress:
            progress(i, total, op.src)
    return res


def undo_plan(db: Database, batch: str) -> Plan:
    """Plan that reverses a batch's moves, copies and tag edits. Trash/delete
    cannot be reversed here (recycle-bin files are restored from the system)."""
    import json
    ops = []
    for e in reversed([e for e in db.journal(batch) if e["status"] == "ok"]):
        if e["action"] in ("move", "quarantine"):
            ops.append(Operation("move", e["dst"], e["src"], "undo"))
        elif e["action"] == "copy":
            ops.append(Operation("trash", e["dst"], None, "undo"))
        elif e["action"] == "retag":
            prev = json.loads(e["detail"] or "{}").get("previous", {})
            ops.append(Operation("retag", e["src"], None, "undo", None,
                                 {k: ("" if v is None else v) for k, v in prev.items()}))
    return Plan(title=f"undo {batch}", operations=ops)


def undo_batch(db: Database, settings: Settings, batch: str, confirm: Confirm) -> ApplyResult:
    return apply_plan(db, settings, undo_plan(db, batch), confirm)
