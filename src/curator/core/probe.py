"""Reads tags and technical properties of an audio file.

mutagen handles the tag formats (ID3, Vorbis comments, MP4 atoms, APE, ASF).
ffprobe, when available, covers containers mutagen cannot read.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

import mutagen

from curator.core.paths import is_safe_local_path

LOSSLESS_CODECS = {"flac", "alac", "pcm", "wav", "aiff", "ape", "wavpack", "tta", "dsd",
                   "mlp", "truehd", "optimfrog", "shorten", "tak"}

_TYPE_CODEC = {
    "FLAC": "flac", "WAVE": "pcm", "AIFF": "pcm", "MonkeysAudio": "ape", "WavPack": "wavpack",
    "TrueAudio": "tta", "DSF": "dsd", "DSDIFF": "dsd", "OptimFROG": "optimfrog",
    "MP3": "mp3", "EasyMP3": "mp3", "OggVorbis": "vorbis", "OggOpus": "opus", "OggFLAC": "flac",
    "OggSpeex": "speex", "OggTheora": "theora", "ASF": "wma", "Musepack": "musepack",
    "AAC": "aac", "AC3": "ac3", "SMF": "midi",
}

# canonical tag -> keys seen across formats (lower-cased)
_TAG_KEYS = {
    "title": ["title", "tit2", "©nam", "\xa9nam"],
    "artist": ["artist", "tpe1", "©art", "\xa9art", "author"],
    "albumartist": ["albumartist", "album artist", "album_artist", "tpe2", "aart", "wm/albumartist"],
    "album": ["album", "talb", "©alb", "\xa9alb", "wm/albumtitle"],
    "genre": ["genre", "tcon", "©gen", "\xa9gen", "wm/genre"],
    "date": ["date", "year", "tdrc", "tyer", "©day", "\xa9day", "originaldate", "wm/year"],
    "tracknumber": ["tracknumber", "track", "trck", "trkn", "wm/tracknumber"],
    "tracktotal": ["tracktotal", "totaltracks"],
    "discnumber": ["discnumber", "disc", "tpos", "disk", "wm/partofset"],
    "disctotal": ["disctotal", "totaldiscs"],
    "compilation": ["compilation", "tcmp", "cpil", "itunescompilation"],
    "isrc": ["isrc", "tsrc"],
    "composer": ["composer", "tcom", "©wrt", "\xa9wrt"],
    "label": ["label", "organization", "publisher", "tpub"],
    "comment": ["comment", "comm", "©cmt", "\xa9cmt"],
    "musicbrainz_trackid": ["musicbrainz_trackid", "musicbrainz track id", "ufid:http://musicbrainz.org"],
    "musicbrainz_albumid": ["musicbrainz_albumid", "musicbrainz album id"],
    "bpm": ["bpm", "tbpm", "tmpo"],
    "subgenre": ["subgenre", "style", "styles", "discogs_style", "sub-genre"],
}


def _text(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, (list, tuple)):
        if not v:
            return ""
        first = v[0]
        if isinstance(first, tuple) and len(first) == 2:  # MP4 trkn/disk
            a, b = first
            return f"{a}/{b}" if b else str(a)
        return "; ".join(_text(x) for x in v if _text(x))
    if isinstance(v, bytes):
        return v.decode("utf-8", "replace")
    if hasattr(v, "text"):
        return _text(v.text)
    return str(v).strip()


def _int_pair(s: str) -> tuple[int | None, int | None]:
    m = re.match(r"\s*(\d+)\s*(?:/\s*(\d+))?", s or "")
    if not m:
        return None, None
    return int(m.group(1)), (int(m.group(2)) if m.group(2) else None)


def _year(s: str) -> int | None:
    m = re.search(r"(1[89]\d\d|20\d\d)", s or "")
    return int(m.group(1)) if m else None


def _second_genre(g: str) -> str:
    """'Rock; Progressive Rock' or 'Rock/Prog' -> 'Progressive Rock' / 'Prog'."""
    parts = [x.strip() for x in re.split(r"[;/|]", g or "") if x.strip()]
    return parts[1] if len(parts) > 1 else ""


def _all_tags(f: Any) -> dict[str, str]:
    """Flatten every tag of the file to {lower-case key: text}."""
    out: dict[str, str] = {}
    tags = getattr(f, "tags", None)
    if not tags:
        return out
    try:
        items = list(tags.items())
    except Exception:  # some tag classes are not mappings
        return out
    for key, val in items:
        k = str(key).lower()
        if k.startswith(("apic", "covr", "metadata_block_picture", "wm/picture")):
            continue
        if k.startswith("txxx:"):
            k = k[5:]
        elif k.startswith("----:com.apple.itunes:"):
            k = k[len("----:com.apple.itunes:"):]
        elif ":" in k and k[:4] in ("comm", "uslt", "ufid"):
            k = k.split(":")[0] if k[:4] != "ufid" else k
        text = _text(val)
        if text and len(text) < 4000:
            out[k] = text
    return out


def _cover(f: Any) -> bytes | None:
    pics = getattr(f, "pictures", None)
    if pics:
        return pics[0].data
    tags = getattr(f, "tags", None)
    if not tags:
        return None
    try:
        for key in list(tags.keys()):
            k = str(key)
            if k.startswith("APIC"):
                return tags[key].data
            if k == "covr" and tags[key]:
                return bytes(tags[key][0])
            if k.lower() == "metadata_block_picture":
                import base64
                from mutagen.flac import Picture
                return Picture(base64.b64decode(_text(tags[key]))).data
            if k == "WM/Picture":
                return bytes(tags[key][0].value)  # includes a small ASF header
    except Exception:
        return None
    return None


def extract_cover(path: str) -> bytes | None:
    try:
        f = mutagen.File(path)
    except Exception:
        return None
    return _cover(f) if f else None


def ffprobe(path: str, exe: str) -> dict | None:
    if not is_safe_local_path(path) or not os.path.isfile(path):
        return None
    try:
        r = subprocess.run(
            [exe, "-v", "error", "-protocol_whitelist", "file", "-print_format", "json",
             "-show_format", "-show_streams", "-select_streams", "a:0", os.path.abspath(path)],
            capture_output=True, stdin=subprocess.DEVNULL, timeout=60,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if r.returncode != 0:
            return None
        return json.loads(r.stdout.decode("utf-8", "replace"))
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def probe(path: str, ffprobe_exe: str | None = None) -> dict:
    """Return a track row (without hashes/fingerprint) for ``path``."""
    p = Path(path)
    st = p.stat()
    row: dict[str, Any] = {
        "path": str(p), "folder": str(p.parent), "filename": p.name, "ext": p.suffix.lower(),
        "size": st.st_size, "mtime": st.st_mtime, "error": None,
    }
    flat: dict[str, str] = {}
    cover = None
    f = None
    try:
        f = mutagen.File(path)
    except Exception as exc:  # corrupt or unsupported
        row["error"] = f"tags: {exc}"

    if f is not None:
        info = f.info
        tname = type(f).__name__
        codec = _TYPE_CODEC.get(tname, tname.lower())
        if tname in ("MP4", "EasyMP4"):
            c = (getattr(info, "codec", "") or "").lower()
            codec = "alac" if c.startswith("alac") else ("aac" if c.startswith("mp4a") else c or "aac")
        row.update(
            container=tname, codec=codec,
            duration=float(getattr(info, "length", 0) or 0),
            bitrate=int(getattr(info, "bitrate", 0) or 0),
            sample_rate=int(getattr(info, "sample_rate", 0) or 0),
            bit_depth=int(getattr(info, "bits_per_sample", 0) or 0) or None,
            channels=int(getattr(info, "channels", 0) or 0),
        )
        flat = _all_tags(f)
        cover = _cover(f)
    elif ffprobe_exe:
        data = ffprobe(path, ffprobe_exe)
        if data and data.get("streams"):
            s = data["streams"][0]
            fmt = data.get("format", {})
            codec = (s.get("codec_name") or "").lower()
            if codec.startswith("pcm"):
                codec = "pcm"
            row.update(
                container=fmt.get("format_name"), codec=codec,
                duration=float(fmt.get("duration") or s.get("duration") or 0),
                bitrate=int(s.get("bit_rate") or fmt.get("bit_rate") or 0),
                sample_rate=int(s.get("sample_rate") or 0),
                bit_depth=int(s.get("bits_per_raw_sample") or 0) or None,
                channels=int(s.get("channels") or 0),
                error=None,
            )
            flat = {k.lower(): str(v) for k, v in {**fmt.get("tags", {}), **s.get("tags", {})}.items()}
    if f is None and not row.get("codec") and not row["error"]:
        row["error"] = "unsupported"

    def pick(name: str) -> str:
        for k in _TAG_KEYS[name]:
            if flat.get(k):
                return flat[k]
        return ""

    tn, tt = _int_pair(pick("tracknumber"))
    dn, dt = _int_pair(pick("discnumber"))
    comp = pick("compilation").lower()
    row.update(
        title=pick("title") or None,
        artist=pick("artist") or None,
        albumartist=pick("albumartist") or None,
        album=pick("album") or None,
        genre=pick("genre") or None,
        subgenre=pick("subgenre") or _second_genre(pick("genre")) or None,
        year=_year(pick("date")),
        track_no=tn, track_total=tt or _int_pair(pick("tracktotal"))[0],
        disc_no=dn, disc_total=dt or _int_pair(pick("disctotal"))[0],
        compilation=1 if comp in ("1", "true", "yes") else 0,
        isrc=pick("isrc") or None,
        mb_recording_id=pick("musicbrainz_trackid") or None,
        mb_release_id=pick("musicbrainz_albumid") or None,
        has_cover=1 if cover else 0,
        cover_hash=hashlib.blake2b(cover, digest_size=12).hexdigest() if cover else None,
        tags=flat,
    )
    codec = (row.get("codec") or "").lower()
    row["lossless"] = 1 if codec in LOSSLESS_CODECS else 0
    if not row.get("bitrate") and row.get("duration"):
        row["bitrate"] = int(st.st_size * 8 / row["duration"])
    return row
