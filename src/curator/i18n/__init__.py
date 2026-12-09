"""Translations. Strings live in <lang>.json; English is the fallback."""

from __future__ import annotations

import json
import locale
from functools import lru_cache
from pathlib import Path

LANGUAGES = {"pt-BR": "Português (Brasil)", "en": "English", "es": "Español"}
_DIR = Path(__file__).resolve().parent
_current = "en"


@lru_cache(maxsize=None)
def _load(lang: str) -> dict[str, str]:
    p = _DIR / f"{lang}.json"
    if not p.is_file():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def system_language() -> str:
    try:
        loc = (locale.getlocale()[0] or "").lower()
    except ValueError:
        loc = ""
    if not loc:
        import ctypes
        try:
            lcid = ctypes.windll.kernel32.GetUserDefaultUILanguage()  # type: ignore[attr-defined]
            loc = locale.windows_locale.get(lcid, "").lower()
        except Exception:
            loc = ""
    if loc.startswith(("pt", "portuguese")):
        return "pt-BR"
    if loc.startswith(("es", "spanish")):
        return "es"
    return "en"


def set_language(lang: str | None) -> str:
    global _current
    _current = lang if lang in LANGUAGES else system_language()
    return _current


def current() -> str:
    return _current


def tr(key: str, **kw) -> str:
    s = _load(_current).get(key) or _load("en").get(key) or key
    if kw:
        try:
            return s.format(**kw)
        except (KeyError, IndexError, ValueError):
            return s
    return s
