"""Protection of the online service keys stored in settings.json, and removal
of secrets from text that may be written to logs or shown in messages.

On Windows the keys are encrypted with DPAPI (``CryptProtectData``), tied to
the Windows user account: the settings file copied to another user or computer
does not reveal them (they simply read as empty there). On other systems the
value is kept as is; the file lives in the user's private data folder.
"""

from __future__ import annotations

import base64
import re
import sys

SECRET_KEYS = ("online.acoustid_key", "online.discogs_token")
PREFIX = "dpapi:"
_ENTROPY = b"Curator settings"


if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    class _Blob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    def _blob(data: bytes) -> _Blob:
        buf = ctypes.create_string_buffer(data, len(data))
        return _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))

    def _crypt(func, data: bytes) -> bytes | None:
        out = _Blob()
        src, ent = _blob(data), _blob(_ENTROPY)
        CRYPTPROTECT_UI_FORBIDDEN = 0x1
        if not func(ctypes.byref(src), None, ctypes.byref(ent), None, None,
                    CRYPTPROTECT_UI_FORBIDDEN, ctypes.byref(out)):
            return None
        try:
            return ctypes.string_at(out.pbData, out.cbData)
        finally:
            ctypes.windll.kernel32.LocalFree(out.pbData)

    def _protect(data: bytes) -> bytes | None:
        return _crypt(ctypes.windll.crypt32.CryptProtectData, data)

    def _unprotect(data: bytes) -> bytes | None:
        return _crypt(ctypes.windll.crypt32.CryptUnprotectData, data)
else:
    def _protect(data: bytes) -> bytes | None:
        return None

    def _unprotect(data: bytes) -> bytes | None:
        return None


def protect(value: str) -> str:
    """Value to store on disk."""
    if not value or value.startswith(PREFIX):
        return value
    enc = _protect(value.encode("utf-8"))
    return PREFIX + base64.b64encode(enc).decode("ascii") if enc else value


def unprotect(value: str) -> str:
    """Value read from disk -> plain key ("" if it cannot be decrypted here)."""
    if not isinstance(value, str) or not value.startswith(PREFIX):
        return value or ""
    try:
        dec = _unprotect(base64.b64decode(value[len(PREFIX):]))
    except (ValueError, TypeError):
        return ""
    return dec.decode("utf-8", "replace") if dec else ""


# -- redaction ----------------------------------------------------------------
_PARAM = re.compile(r"(?i)\b(token|client|key|api_key|apikey|fingerprint|authorization)(=|:\s*)"
                    r"(?:Discogs\s+token=)?[^&\s'\"<>]+")
_known: set[str] = set()


def remember(*values: str) -> None:
    """Register secret values so redact() also removes them verbatim."""
    for v in values:
        if v and len(v) >= 6:
            _known.add(v)


def redact(text: str) -> str:
    if not text:
        return text
    for v in _known:
        text = text.replace(v, "***")
    return _PARAM.sub(lambda m: f"{m.group(1)}{m.group(2)}***", text)
