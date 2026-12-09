"""Locations of Curator's own files (settings, catalogue, cache, logs)."""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

from platformdirs import user_cache_dir, user_data_dir

from curator import APP_ID

PORTABLE_MARKER = "portable.txt"
_URL_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]+:")


def is_safe_local_path(path: str) -> bool:
    """True when ``path`` is a local filesystem path (not a URL, FFmpeg
    protocol such as ``http:`` / ``concat:`` / ``pipe:``, or option flag)."""
    if not isinstance(path, str) or not path or "\x00" in path:
        return False
    s = path.strip()
    if not s or s.startswith("-"):
        return False
    if _URL_SCHEME_RE.match(s):
        return False
    return True


def _portable_home() -> str | None:
    """Portable copy: a portable.txt next to Curator.exe keeps every file in ./data."""
    import sys
    if getattr(sys, "frozen", False):
        app_dir = Path(sys.executable).resolve().parent
        if (app_dir / PORTABLE_MARKER).is_file():
            return str(app_dir / "data")
    return None


_OVERRIDE = os.environ.get("CURATOR_HOME") or _portable_home()


def data_dir() -> Path:
    p = Path(_OVERRIDE) if _OVERRIDE else Path(user_data_dir(APP_ID, appauthor=False))
    p.mkdir(parents=True, exist_ok=True)
    return p


def cache_dir() -> Path:
    p = Path(_OVERRIDE, "cache") if _OVERRIDE else Path(user_cache_dir(APP_ID, appauthor=False))
    p.mkdir(parents=True, exist_ok=True)
    return p


def settings_file() -> Path:
    return data_dir() / "settings.json"


def default_db_file() -> Path:
    return data_dir() / "library.sqlite"


def find_tool(name: str, configured: str = "") -> str | None:
    """Return an executable path: the configured one, a bundled copy, or PATH."""
    if configured and Path(configured).is_file():
        return configured
    exe = name + (".exe" if os.name == "nt" else "")
    import sys

    # The installed build ships its own copies in _internal/bin. From source,
    # packaging/third_party is only a build staging folder: use PATH instead.
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass and (Path(meipass) / "bin" / exe).is_file():
        return str(Path(meipass) / "bin" / exe)
    return shutil.which(name)
