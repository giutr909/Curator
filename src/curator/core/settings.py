"""User settings. Every behaviour of Curator is configurable here.

Settings are stored as human-readable JSON (settings.json) and can be
exported/imported. Unknown keys are kept so newer files survive older builds.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from curator.core import keystore, paths

AUDIO_EXTENSIONS = [
    ".mp3", ".flac", ".m4a", ".mp4", ".aac", ".alac", ".ogg", ".oga", ".opus",
    ".wma", ".wav", ".wave", ".aif", ".aiff", ".aifc", ".ape", ".wv", ".mpc",
    ".dsf", ".dff", ".tta", ".spx", ".mka", ".webm", ".ac3", ".dts", ".mp2",
]

DEFAULTS: dict[str, Any] = {
    "language": "",  # "" = follow the system; "pt-BR", "en", "es"
    "library": {
        "folders": [],
        "extensions": AUDIO_EXTENSIONS,
        "exclude_patterns": ["*/.Trash*", "*/$RECYCLE.BIN/*", "*/System Volume Information/*"],
        "follow_symlinks": False,
        "workers": 0,               # 0 = automatic (number of CPU cores, up to 8)
        "watch": True,              # analyse files added to the library folders automatically
        "watch_interval_s": 30,     # how often the folders are looked at
    },
    "analysis": {
        "audio_hash": True,         # hash of decoded audio, ignores tags
        "fingerprint": True,        # acoustic fingerprint (fpcalc or built-in)
        "waveform": True,
        "waveform_points": 1500,
        "spectral_check": True,     # spectrum cut-off of every file; flags fake lossless
        "performance": "balanced",  # balanced | high (all CPU cores, normal priority, bigger batches)
        "fingerprint_seconds": 120,
    },
    "duplicates": {
        "match_file_hash": True,
        "match_audio_hash": True,
        "match_fingerprint": True,
        "match_metadata": True,
        "fingerprint_threshold": 0.85,   # 0..1 similarity
        "duration_tolerance_s": 3.0,
        "metadata_threshold": 0.90,      # fuzzy title/artist similarity
        "keep_preference": ["lossless", "spectral", "bitrate", "sample_rate", "tags", "cover", "path_length"],
        "keep_complete_albums": True,    # keep a copy that belongs to another release/album
        "album_min_tracks": 3,           # an album counts as such with this many tracks in the library
    },
    "organize": {
        "destination": "",
        "pattern": "{albumartist}/{album} ({year})/{disc_prefix}{track:02} - {title}",
        "compilation_pattern": "Compilations/{album} ({year})/{disc_prefix}{track:02} - {artist} - {title}",
        "unknown_value": "Unknown",
        "group_by": "artist",            # artist | albumartist | genre | album | year | pattern
        "mode": "move",                  # move | copy
        "duplicates_folder": "",         # where duplicates go instead of being deleted
        "delete_mode": "recycle",        # recycle | quarantine | permanent
        "replace_chars": {"<": "", ">": "", ":": " -", "\"": "'", "/": "-", "\\": "-",
                          "|": "-", "?": "", "*": ""},
        "max_component_length": 120,
        "move_companions": True,         # cover.jpg, .cue, .lrc next to the track
        "remove_empty_folders": True,
    },
    "online": {
        "enabled": False,                # nothing leaves the computer until enabled
        "musicbrainz": True,
        "acoustid": True,
        "acoustid_key": "",
        "coverartarchive": True,
        "discogs": False,
        "discogs_token": "",
        "wikipedia": True,
        "wikipedia_language": "auto",
        "cache_days": 30,
        "timeout_s": 15,
    },
    "tools": {"ffmpeg": "", "ffprobe": "", "fpcalc": ""},
    "ui": {"theme": "system", "close_to_tray": True, "tray_notice_shown": False,
           "play_follows_selection": True, "library_expanded": False, "organize_expanded": False,
           "library_sort": ["artist", "asc"]},
    # 4-digit PIN asked before deleting (see core/pin.py); only a salted hash is kept
    "security": {"delete_pin": "", "pin_scope": "trash_and_delete"},
}


def _merge(base: dict, extra: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in extra.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


class Settings:
    def __init__(self, data: dict | None = None, path: Path | None = None):
        self.path = path or paths.settings_file()
        self.data = _merge(DEFAULTS, data or {})

    @classmethod
    def load(cls, path: Path | None = None) -> "Settings":
        path = path or paths.settings_file()
        data = {}
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                data = {}
        s = cls(data, path)
        for k in keystore.SECRET_KEYS:          # encrypted on disk, plain in memory
            s.set(k, keystore.unprotect(s.get(k) or ""))
            keystore.remember(s.get(k))
        return s

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = copy.deepcopy(self.data)
        on_disk = Settings.__new__(Settings)
        on_disk.data = data
        for k in keystore.SECRET_KEYS:
            v = self.get(k) or ""
            keystore.remember(v)
            on_disk.set(k, keystore.protect(v))
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)

    def get(self, dotted: str, default: Any = None) -> Any:
        node: Any = self.data
        for part in dotted.split("."):
            if not isinstance(node, dict) or part not in node:
                return default
            node = node[part]
        return node

    def set(self, dotted: str, value: Any) -> None:
        parts = dotted.split(".")
        node = self.data
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = value

    def section(self, name: str) -> dict:
        return self.data.setdefault(name, {})
