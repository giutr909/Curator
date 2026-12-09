"""Notices files added to, changed in or removed from the library folders.

Polling, not OS notifications: it works the same on local, external and
network drives and costs little. Each round only ``stat``s the known folders;
a folder whose modification time changed (a file or sub-folder was added,
removed or renamed in it) is listed again. A new file is reported only when
its size and time have stopped changing between two looks, so files still
being copied are not analysed half-written.
"""

from __future__ import annotations

import fnmatch
import os
import threading
import time
from typing import Callable

from curator.core.settings import Settings

Report = Callable[[list[str], list[str]], None]     # (new or changed files, removed files)


class LibraryWatcher:
    def __init__(self, settings: Settings, known: Callable[[], dict[str, tuple[int, float]]],
                 report: Report):
        """``known()`` returns {path: (size, mtime)} from the catalogue."""
        self.settings = settings
        self.known = known
        self.report = report
        self._dirs: dict[str, float] = {}
        self._roots: tuple[str, ...] = ()
        self._waiting: dict[str, tuple[int, float]] = {}     # candidates seen once
        self._known: dict[str, tuple[int, float]] | None = None
        self._stop = threading.Event()
        self._wake = threading.Event()
        self._thread: threading.Thread | None = None
        self.paused = threading.Event()                      # set while Curator itself writes files

    # -- control ---------------------------------------------------------------
    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="library-watcher", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()

    def poke(self) -> None:
        """Look now (e.g. after the folder list changed)."""
        self._wake.set()

    # -- helpers ---------------------------------------------------------------
    def _filters(self):
        exts = {e.lower() for e in self.settings.get("library.extensions", [])}
        pats = [p.replace("\\", "/") for p in self.settings.get("library.exclude_patterns", [])]

        def wanted(p: str) -> bool:
            if os.path.splitext(p)[1].lower() not in exts:
                return False
            q = p.replace("\\", "/")
            return not any(fnmatch.fnmatch(q, pat) for pat in pats)

        def excluded_dir(p: str) -> bool:
            q = p.replace("\\", "/")
            return any(fnmatch.fnmatch(q, pat) or fnmatch.fnmatch(q + "/", pat) for pat in pats)
        return wanted, excluded_dir

    def _list(self, d: str, excluded_dir) -> tuple[list[str], list[str]]:
        files, subdirs = [], []
        try:
            with os.scandir(d) as it:
                for e in it:
                    try:
                        if e.is_dir(follow_symlinks=False):
                            if not excluded_dir(e.path):
                                subdirs.append(e.path)
                        elif e.is_file():
                            files.append(e.path)
                    except OSError:
                        continue
        except OSError:
            pass
        return files, subdirs

    def _mtime(self, d: str) -> float | None:
        try:
            return os.stat(d).st_mtime
        except OSError:
            return None

    def _walk(self, root: str, excluded_dir, files_out: list[str] | None) -> None:
        stack = [root]
        while stack and not self._stop.is_set():
            d = stack.pop()
            m = self._mtime(d)
            if m is None:
                continue
            self._dirs[d] = m
            files, subdirs = self._list(d, excluded_dir)
            if files_out is not None:
                files_out.extend(files)
            stack.extend(subdirs)

    # -- one round -------------------------------------------------------------
    def _known_cache(self) -> dict[str, tuple[int, float]]:
        if self._known is None:
            self._known = self.known()
        return self._known

    def check(self) -> tuple[list[str], list[str]]:
        """One look; returns (new or changed files ready to analyse, removed files)."""
        self._known = None
        roots = tuple(os.path.normpath(r) for r in self.settings.get("library.folders", []) if r)
        wanted, excluded_dir = self._filters()
        candidates: list[str] = []
        removed: list[str] = []
        if roots != self._roots:                       # first round or folder list changed
            new_roots = [r for r in roots if r not in self._roots]
            self._dirs = {d: m for d, m in self._dirs.items()
                          if any(d == r or d.startswith(r + os.sep) for r in roots)}
            self._roots = roots
            for r in new_roots:
                self._walk(r, excluded_dir, None)      # baseline only: the user scans new folders
        else:
            changed_dirs: list[tuple[str, set[str]]] = []
            for d, old in list(self._dirs.items()):
                if self._stop.is_set():
                    break
                m = self._mtime(d)
                if m is None:                          # folder gone
                    self._dirs.pop(d, None)
                    continue
                if m == old:
                    continue
                self._dirs[d] = m
                files, subdirs = self._list(d, excluded_dir)
                candidates.extend(files)
                for sd in subdirs:
                    if sd not in self._dirs:           # a new folder: everything in it is new
                        self._walk(sd, excluded_dir, candidates)
                changed_dirs.append((d, set(files)))
            if changed_dirs:
                by_dir: dict[str, list[str]] = {}
                for p in self._known_cache():
                    by_dir.setdefault(os.path.dirname(p), []).append(p)
                for d, present in changed_dirs:
                    removed.extend(p for p in by_dir.get(d, []) if p not in present and not os.path.exists(p))
            # folders that disappeared: their tracks are gone too
            gone = [d for d in list(self._dirs) if self._mtime(d) is None]
            if gone:
                known = self._known_cache()
                for d in gone:
                    self._dirs.pop(d, None)
                    pre = d + os.sep
                    removed.extend(p for p in known if p.startswith(pre) and not os.path.exists(p))
        known = self._known_cache() if candidates or self._waiting else {}
        ready: list[str] = []
        still: dict[str, tuple[int, float]] = {}
        for p in set(candidates) | set(self._waiting):
            if not wanted(p):
                continue
            try:
                st = os.stat(p)
            except OSError:
                continue
            sig = (st.st_size, st.st_mtime)
            old = known.get(p)
            if old and old[0] == sig[0] and abs((old[1] or 0) - sig[1]) < 1e-3:
                continue                                # already in the catalogue, unchanged
            if self._waiting.get(p) == sig and st.st_size > 0:
                ready.append(p)                         # stable since the last look
            else:
                still[p] = sig
        self._waiting = still
        return sorted(ready), sorted(set(removed))

    def _run(self) -> None:
        while not self._stop.is_set():
            interval = max(5.0, float(self.settings.get("library.watch_interval_s", 30) or 30))
            if self.settings.get("library.watch", True) and not self.paused.is_set():
                try:
                    ready, removed = self.check()
                    if ready or removed:
                        self.report(ready, removed)
                except Exception:                       # never let the watcher die
                    from curator.core import safety
                    safety.log_exception("library watcher")
            # files waiting to settle: look again soon
            self._wake.wait(3.0 if self._waiting else interval)
            self._wake.clear()
