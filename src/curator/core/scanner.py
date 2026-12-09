"""Walks folders or single files and analyses every audio file found.

Speed:
* one decoding pass per file (audio hash, fingerprint, waveform and spectral
  segment all come out of the same ffmpeg run);
* the full-file hash is computed later and only for files that share a size
  with another file (see ensure_file_hashes);
* unchanged files (same size and mtime) are skipped;
* database writes are batched; work runs on a thread pool.

Progress callback: progress(done, total, path). total < 0 means the file
discovery phase (done = files found so far).
"""

from __future__ import annotations

import fnmatch
import hashlib
import os
import threading
import time
from collections import defaultdict
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable

from curator.core import audio, quality
from curator.core.db import Database
from curator.core.paths import find_tool
from curator.core.probe import probe
from curator.core.settings import Settings

Progress = Callable[[int, int, str], None]
DISCOVERY = -1


@dataclass
class ScanResult:
    found: int = 0
    analysed: int = 0
    skipped: int = 0
    removed: int = 0
    errors: list[tuple[str, str]] = field(default_factory=list)
    cancelled: bool = False
    seconds: float = 0.0


def file_hash(path: str) -> str:
    h = hashlib.blake2b(digest_size=20)
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def high_performance(settings: Settings) -> bool:
    return settings.get("analysis.performance", "balanced") == "high"


def worker_count(settings: Settings) -> int:
    """Explicit setting wins. Automatic: balanced uses about half the logical
    cores (computer stays usable); high performance uses all of them."""
    n = int(settings.get("library.workers", 0) or 0)
    if n > 0:
        return n
    cores = os.cpu_count() or 4
    return max(2, cores) if high_performance(settings) else max(2, min(8, cores // 2 + 1))


def iter_audio_files(targets: Iterable[str], settings: Settings, progress: Progress | None = None,
                     cancel: threading.Event | None = None) -> list[str]:
    exts = {e.lower() for e in settings.get("library.extensions", [])}
    excludes = [p.replace("\\", "/") for p in settings.get("library.exclude_patterns", [])]
    follow = settings.get("library.follow_symlinks", False)
    out: list[str] = []
    seen: set[str] = set()
    last = 0.0

    def excluded(p: str) -> bool:
        q = p.replace("\\", "/")
        return any(fnmatch.fnmatch(q, pat) or fnmatch.fnmatch(q + "/", pat) for pat in excludes)

    def add(p: str) -> None:
        nonlocal last
        p = os.path.normpath(p)
        if p not in seen and os.path.splitext(p)[1].lower() in exts and not excluded(p):
            seen.add(p)
            out.append(p)
            now = time.monotonic()
            if progress and now - last > 0.2:
                last = now
                progress(len(out), DISCOVERY, p)

    for target in targets:
        t = Path(target)
        if t.is_file():
            add(str(t.resolve()))
            continue
        if not t.is_dir():
            continue
        stack = [str(t)]
        while stack:
            if cancel is not None and cancel.is_set():
                return sorted(out)
            d = stack.pop()
            try:
                with os.scandir(d) as it:
                    for e in it:
                        try:
                            if e.is_dir(follow_symlinks=follow):
                                if not excluded(e.path):
                                    stack.append(e.path)
                            elif e.is_file(follow_symlinks=follow):
                                add(e.path)
                        except OSError:
                            continue
            except OSError:
                continue
    if progress:
        progress(len(out), DISCOVERY, "")
    return sorted(out)


class Analyzer:
    def __init__(self, settings: Settings):
        self.s = settings
        self.ffmpeg = find_tool("ffmpeg", settings.get("tools.ffmpeg", ""))
        self.ffprobe = find_tool("ffprobe", settings.get("tools.ffprobe", ""))
        self.fpcalc = find_tool("fpcalc", settings.get("tools.fpcalc", ""))

    def analyse(self, path: str) -> dict:
        a = self.s.section("analysis")
        row = probe(path, self.ffprobe)
        row["file_hash"] = None          # filled on demand (ensure_file_hashes)
        row["audio_hash"] = None
        row["fingerprint"] = row["fingerprint_kind"] = None
        row["spectral_cutoff_hz"] = row["spectral_steep_db"] = None
        row["suspect_lossy"] = 0
        row["corrupt"] = 0
        row["decode_warnings"] = None
        if row.get("error") == "unsupported":
            row["quality_score"] = quality.score(row)
            return row

        want_hash = bool(a.get("audio_hash", True))
        if want_hash:
            row["audio_hash"] = audio.native_hash(path)
        want_fp = bool(a.get("fingerprint", True))
        secs = int(a.get("fingerprint_seconds", 120))
        if want_fp and self.fpcalc:
            res = audio.fpcalc_fingerprint(path, self.fpcalc, secs)
            if res is not None and len(res[0]):
                row["fingerprint"] = audio.encode_fp(res[0])
                row["fingerprint_kind"] = "chromaprint"
        want_mono = bool(a.get("waveform", True)) or (want_fp and not row["fingerprint"])
        sr = row.get("sample_rate") or 0
        spectral = None
        if a.get("spectral_check", True) and sr >= 32000:
            dur = row.get("duration") or 0
            spectral = (max(0.0, dur / 2 - 15) if dur > 40 else 0.0, 30.0)
        need_hash = want_hash and not row["audio_hash"]
        if need_hash or want_mono or spectral:
            try:
                dec = audio.decode_all(path, self.ffmpeg, want_hash=need_hash, want_mono=want_mono,
                                       spectral=spectral)
            except audio.DecodeError as exc:
                row["error"] = ((row.get("error") or "") + f" decode: {exc}").strip()
                dec = {}
            if need_hash and dec.get("hash"):
                row["audio_hash"] = dec["hash"]
            x = dec.get("mono")
            if x is not None and len(x):
                if want_fp and not row["fingerprint"]:
                    row["fingerprint"] = audio.encode_fp(audio.builtin_fingerprint(x[: secs * audio.FP_RATE]))
                    row["fingerprint_kind"] = "chroma32"
                if a.get("waveform", True):
                    row["waveform"] = audio.waveform(x, int(a.get("waveform_points", 400)))
                if not row.get("duration"):
                    row["duration"] = len(x) / audio.FP_RATE
            problem = audio.container_problem(path)
            warnings = "\n".join(w for w in (problem, dec.get("warnings")) if w)
            if warnings:
                row["corrupt"] = 1
                row["decode_warnings"] = warnings
            seg = dec.get("spectral")
            if seg is not None and len(seg):
                res = audio.spectral_cutoff(seg, sr)
                if res:
                    cut, steep = res
                    row["spectral_cutoff_hz"] = cut
                    row["spectral_steep_db"] = round(steep, 1)
                    row["suspect_lossy"] = 1 if row.get("lossless") and quality.looks_lossy(cut, steep, sr) else 0
        row["quality_score"] = quality.score(row)
        return row


def ensure_file_hashes(db: Database, progress: Progress | None = None,
                       cancel: threading.Event | None = None) -> int:
    """Hash whole files, but only those whose size matches another file's."""
    by_size: dict[int, list[tuple[int, str, str | None]]] = defaultdict(list)
    for r in db.query("SELECT id, path, size, file_hash FROM tracks"):
        by_size[r["size"]].append((r["id"], r["path"], r["file_hash"]))
    todo = [(i, p) for group in by_size.values() if len(group) > 1 for i, p, h in group if not h]
    for n, (tid, path) in enumerate(todo, 1):
        if cancel is not None and cancel.is_set():
            break
        try:
            db.update_track(tid, file_hash=file_hash(path))
        except OSError:
            pass
        if progress:
            progress(n, len(todo), path)
    return len(todo)


def scan(db: Database, settings: Settings, targets: Iterable[str], *, force: bool = False,
         prune_missing: bool = True, progress: Progress | None = None,
         cancel: threading.Event | None = None,
         on_rows: Callable[[list[dict]], None] | None = None,
         pause: threading.Event | None = None, session: bool = False) -> ScanResult:
    """``on_rows(rows)`` receives each batch just written (with ids) so a view
    can update live; files that disappeared come as ``{"path": p, "removed": True}``.

    ``session``: record a resumable session (see core.safety) so an analysis cut
    short by a crash can be continued, and files that crash Curator repeatedly
    are skipped and reported instead."""
    t0 = time.monotonic()
    targets = list(targets)
    res = ScanResult()
    files = iter_audio_files(targets, settings, progress, cancel)
    res.found = len(files)
    if cancel is not None and cancel.is_set():
        res.cancelled = True
        return res
    state = db.scan_state()
    todo = []
    for f in files:
        try:
            st = os.stat(f)
        except OSError:
            continue
        old = state.get(f)
        if not force and old and old[0] == st.st_size and abs((old[1] or 0) - st.st_mtime) < 1e-3:
            res.skipped += 1
        else:
            todo.append(f)

    if prune_missing:
        roots = [os.path.normpath(t).rstrip("\\/") + os.sep for t in targets if Path(t).is_dir()]
        present = set(files)
        gone = [p for p in state if p not in present and any(p.startswith(r) for r in roots)]
        if gone:
            db.remove_paths(gone)
            res.removed = len(gone)
            if on_rows:
                on_rows([{"path": p, "removed": True} for p in gone])

    sess = None
    if session:
        from curator.core.safety import ScanSession
        sess = ScanSession(targets, force)
        crashed = [f for f in todo if sess.skip(f)]
        if crashed:
            todo = [f for f in todo if not sess.skip(f)]
            for f in crashed:
                db.record_issue(f, "crashed", "skipped: Curator stopped while analysing this file in earlier sessions")
                res.errors.append((f, "skipped after repeated crashes"))

    analyzer = Analyzer(settings)
    high = high_performance(settings)
    audio.set_performance(high)
    total = len(todo)
    if progress:
        progress(0, total, "")
    pending_rows: list[dict] = []
    last_flush = time.monotonic()

    def flush() -> None:
        nonlocal last_flush
        if pending_rows:
            written = []
            with db.transaction():
                for row in pending_rows:
                    row["id"] = db.upsert_track(row)
                    written.append({k: v for k, v in row.items() if k not in ("waveform", "tags")})
                    kinds = []
                    if row.get("error"):
                        kinds.append("unreadable")
                        db.record_issue(row["path"], "unreadable", row["error"])
                    if row.get("corrupt"):
                        kinds.append("corrupt")
                        db.record_issue(row["path"], "corrupt", row.get("decode_warnings") or "")
                    db.resolve_issues(row["path"], kinds)
            if sess:
                sess.cleared([r["path"] for r in pending_rows])
            pending_rows.clear()
            if on_rows:
                on_rows(written)
        last_flush = time.monotonic()

    workers = worker_count(settings)
    depth = workers * (4 if high else 2)
    batch = 100 if high else 25
    done = 0
    queue = list(reversed(todo))
    pool = ThreadPoolExecutor(max_workers=workers)
    try:
        running: dict = {}
        while running or queue:
            if cancel is not None and cancel.is_set():
                res.cancelled = True
                break
            paused = pause is not None and pause.is_set()
            while queue and not paused and len(running) < depth:
                p = queue.pop()
                running[pool.submit(analyzer.analyse, p)] = p
            if not running:          # paused with nothing in flight
                time.sleep(0.2)
                continue
            finished, _ = wait(running, timeout=0.3, return_when=FIRST_COMPLETED)
            for fut in finished:
                path = running.pop(fut)
                done += 1
                try:
                    row = fut.result()
                    pending_rows.append(row)
                    res.analysed += 1
                    if row.get("error"):
                        res.errors.append((path, row["error"]))
                except Exception as exc:  # unreadable file: record and continue
                    res.errors.append((path, str(exc)))
                    db.record_issue(path, "unreadable", str(exc))
                if progress:
                    progress(done, total, path)
            if len(pending_rows) >= batch or time.monotonic() - last_flush > 0.5:
                flush()
            if sess:
                sess.update(list(running.values()), done, total)
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
        flush()
    if sess:
        sess.finish()          # reached only when the scan ended normally or was cancelled
    res.seconds = time.monotonic() - t0
    return res
