"""4-digit PIN asked before deleting files (Recycle Bin or permanent).

The PIN only guards against deleting by mistake; it is not a password. It can
therefore be redefined at any time without knowing the old one. Only a salted
hash is stored in the settings (never exported).
"""

from __future__ import annotations

import hashlib
import hmac
import os
import re

KEY = "security.delete_pin"          # "salt$hash"
SCOPE_KEY = "security.pin_scope"     # "trash_and_delete" | "delete" | "off"
ITERATIONS = 120_000


def valid(pin: str) -> bool:
    return bool(re.fullmatch(r"\d{4}", pin or ""))


def _hash(pin: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), salt, ITERATIONS).hex()


def is_set(settings) -> bool:
    return bool(settings.get(KEY))


def set_pin(settings, pin: str) -> None:
    if not valid(pin):
        raise ValueError("the PIN must have exactly 4 digits")
    salt = os.urandom(16)
    settings.set(KEY, f"{salt.hex()}${_hash(pin, salt)}")
    settings.save()


def clear(settings) -> None:
    settings.set(KEY, "")
    settings.save()


def check(settings, pin: str) -> bool:
    stored = settings.get(KEY) or ""
    if "$" not in stored or not valid(pin):
        return False
    salt, digest = stored.split("$", 1)
    try:
        return hmac.compare_digest(_hash(pin, bytes.fromhex(salt)), digest)
    except ValueError:
        return False


def required(settings, summary) -> bool:
    """Does this plan need the PIN? Permanent deletion always does unless the
    user turned the PIN off; the Recycle Bin too with the default scope."""
    scope = settings.get(SCOPE_KEY) or "trash_and_delete"
    if scope == "off":
        return False
    if summary.permanent:
        return True
    return scope == "trash_and_delete" and summary.counts.get("trash", 0) > 0
