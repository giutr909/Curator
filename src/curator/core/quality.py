"""Quality score of a track, used to pick which copy of a duplicate to keep."""

from __future__ import annotations

TAG_FIELDS = ("title", "artist", "album", "albumartist", "genre", "year", "track_no")


def tag_completeness(t: dict) -> float:
    return sum(1 for k in TAG_FIELDS if t.get(k)) / len(TAG_FIELDS)


def score(t: dict) -> float:
    """0..100. Lossless beats lossy; within each, resolution and bitrate count;
    a lossless file made from a lossy source is scored as lossy."""
    lossless = bool(t.get("lossless")) and not t.get("suspect_lossy")
    s = 0.0
    if lossless:
        s += 60
        s += min(10, (t.get("bit_depth") or 16) - 16 + 5) if t.get("bit_depth") else 5
        s += min(5, (t.get("sample_rate") or 44100) / 44100 * 2.5)
    else:
        br = (t.get("bitrate") or 0) / 1000
        codec = (t.get("codec") or "").lower()
        eff = {"opus": 1.6, "aac": 1.3, "vorbis": 1.3, "wma": 1.0, "mp3": 1.0}.get(codec, 1.0)
        s += min(55, br * eff / 320 * 55)
    s += tag_completeness(t) * 15
    if t.get("has_cover"):
        s += 5
    if t.get("error"):
        s -= 30
    return round(max(0.0, min(100.0, s)), 2)


# -- spectral evidence of a lossy source -----------------------------------
STEEP_DB = 25.0   # drop across ~1 kHz above which a cut-off is a brick-wall filter

# Typical encoder low-pass frequencies (LAME and common AAC encoders; other
# encoders vary by a few hundred Hz). Upper bound (Hz) -> bitrate class key.
LOWPASS_TABLE = [
    (11500, "le64"), (15500, "96_112"), (17200, "128"), (18200, "160"),
    (19200, "192"), (20200, "224_256"), (20800, "320"),
]


def looks_lossy(cut: float | None, steep: float | None, sample_rate: int) -> bool:
    """A lossless file is flagged when its content stops below ~20.5 kHz (or
    93 % of Nyquist for low sample rates) *and* the stop is a brick wall."""
    if not cut:
        return False
    limit = min(20500.0, sample_rate / 2 * 0.93)
    return cut < limit and (steep or 0) >= STEEP_DB


def lowpass_class(cut: float | None) -> str | None:
    if not cut:
        return None
    for upper, key in LOWPASS_TABLE:
        if cut < upper:
            return key
    return None
