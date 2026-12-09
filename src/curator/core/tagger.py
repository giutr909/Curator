"""Writes tags. Only called from actions.apply_plan (after user consent)."""

from __future__ import annotations

from typing import Any

import mutagen

# canonical field -> (ID3 frame, MP4 atom, Vorbis key, APEv2 key, ASF key)
FIELDS = {
    "title": ("TIT2", "\xa9nam", "TITLE", "Title", "Title"),
    "artist": ("TPE1", "\xa9ART", "ARTIST", "Artist", "Author"),
    "albumartist": ("TPE2", "aART", "ALBUMARTIST", "Album Artist", "WM/AlbumArtist"),
    "album": ("TALB", "\xa9alb", "ALBUM", "Album", "WM/AlbumTitle"),
    "genre": ("TCON", "\xa9gen", "GENRE", "Genre", "WM/Genre"),
    "year": ("TDRC", "\xa9day", "DATE", "Year", "WM/Year"),
    "track_no": ("TRCK", "trkn", "TRACKNUMBER", "Track", "WM/TrackNumber"),
    "disc_no": ("TPOS", "disk", "DISCNUMBER", "Disc", "WM/PartOfSet"),
    "composer": ("TCOM", "\xa9wrt", "COMPOSER", "Composer", "WM/Composer"),
    "comment": ("COMM", "\xa9cmt", "COMMENT", "Comment", "Description"),
    "isrc": ("TSRC", None, "ISRC", "ISRC", "WM/ISRC"),
    "compilation": ("TCMP", "cpil", "COMPILATION", "Compilation", None),
    "label": ("TPUB", None, "LABEL", "Label", "WM/Publisher"),
    "bpm": ("TBPM", "tmpo", "BPM", "BPM", "WM/BeatsPerMinute"),
    "subgenre": (None, None, "STYLE", "Style", None),
}
STANDARD_FIELDS = list(FIELDS)


def _kind(f: Any) -> str:
    t = type(getattr(f, "tags", None)).__name__
    if t == "ID3" or type(f).__name__ in ("MP3", "WAVE", "AIFF", "DSF", "TrueAudio"):
        return "id3"
    if t == "MP4Tags":
        return "mp4"
    if t == "APEv2":
        return "ape"
    if t == "ASFTags":
        return "asf"
    return "vorbis"


def _text(v: Any) -> str | None:
    if v is None:
        return None
    if isinstance(v, (list, tuple)):
        return "; ".join(str(_text(x)) for x in v if x is not None) or None
    if hasattr(v, "text"):
        return _text(v.text)
    if hasattr(v, "value"):
        return str(v.value)
    return str(v)


def _id3_write(tags, field: str, value: Any) -> Any:
    from mutagen import id3
    frame = FIELDS.get(field, (None,))[0]
    if frame == "COMM":
        old = [fr for k, fr in tags.items() if k.startswith("COMM")]
        tags.delall("COMM")
        if value not in (None, ""):
            tags.add(id3.COMM(encoding=3, lang="eng", desc="", text=str(value)))
        return _text(old[0]) if old else None
    if frame is None:                                   # custom -> TXXX:<field>
        key = f"TXXX:{field}"
        old = _text(tags.get(key))
        tags.delall(key)
        if value not in (None, ""):
            tags.add(id3.TXXX(encoding=3, desc=field, text=str(value)))
        return old
    old = _text(tags.get(frame))
    tags.delall(frame)
    if value not in (None, ""):
        tags.add(getattr(id3, frame)(encoding=3, text=str(value)))
    return old


def _num_pair(value: Any) -> tuple[int, int]:
    import re
    m = re.match(r"\s*(\d+)\s*(?:/\s*(\d+))?", str(value))
    return (int(m.group(1)), int(m.group(2) or 0)) if m else (0, 0)


def _mp4_write(tags, field: str, value: Any) -> Any:
    from mutagen.mp4 import MP4FreeForm
    atom = FIELDS.get(field, (None, None))[1]
    key = atom or f"----:com.apple.iTunes:{field}"
    cur = tags.get(key)
    old = None
    if cur:
        old = f"{cur[0][0]}/{cur[0][1]}" if atom in ("trkn", "disk") else (
            str(cur) if atom == "cpil" else _text([bytes(x).decode("utf-8", "replace")
                                                  if isinstance(x, (bytes, MP4FreeForm)) else x for x in cur]))
    if value in (None, ""):
        tags.pop(key, None)
    elif atom in ("trkn", "disk"):
        tags[key] = [_num_pair(value)]
    elif atom == "cpil":
        tags[key] = str(value).lower() in ("1", "true", "yes")
    elif atom == "tmpo":
        tags[key] = [int(float(value))]
    elif atom:
        tags[key] = [str(value)]
    else:
        tags[key] = [MP4FreeForm(str(value).encode("utf-8"))]
    return old


def _dict_write(tags, key: str, value: Any) -> Any:
    old = _text(tags.get(key)) if key in tags else None
    if value in (None, ""):
        if key in tags:
            del tags[key]
    else:
        tags[key] = str(value)
    return old


def write_tags(path: str, changes: dict[str, Any]) -> dict[str, Any]:
    """Write canonical or custom fields; return previous values (for undo).

    Special key ``cover_file``: path of an image to embed as front cover.
    """
    f = mutagen.File(path)
    if f is None:
        raise ValueError("unsupported file")
    if f.tags is None:
        f.add_tags()
    kind = _kind(f)
    previous: dict[str, Any] = {}
    cover = changes.get("cover_file")
    for field, value in changes.items():
        if field == "cover_file":
            continue
        try:
            if kind == "id3":
                previous[field] = _id3_write(f.tags, field, value)
            elif kind == "mp4":
                previous[field] = _mp4_write(f.tags, field, value)
            else:
                idx = {"vorbis": 2, "ape": 3, "asf": 4}[kind]
                key = FIELDS[field][idx] if field in FIELDS and FIELDS[field][idx] else (
                    field.upper() if kind == "vorbis" else field)
                previous[field] = _dict_write(f.tags, key, value)
        except Exception as exc:
            raise ValueError(f"cannot write {field}: {exc}") from exc
    f.save()
    if cover:
        data = open(cover, "rb").read()
        mime = "image/png" if data[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"
        write_cover(path, data, mime)
    return previous


def write_cover(path: str, data: bytes, mime: str = "image/jpeg") -> None:
    f = mutagen.File(path)
    if f is None:
        raise ValueError("unsupported file")
    name = type(f).__name__
    if name == "FLAC":
        from mutagen.flac import Picture
        pic = Picture()
        pic.type, pic.mime, pic.data = 3, mime, data
        f.clear_pictures()
        f.add_picture(pic)
    elif _kind(f) == "id3":
        from mutagen.id3 import APIC
        if f.tags is None:
            f.add_tags()
        f.tags.delall("APIC")
        f.tags.add(APIC(encoding=3, mime=mime, type=3, desc="Cover", data=data))
    elif name == "MP4":
        from mutagen.mp4 import MP4Cover
        fmt = MP4Cover.FORMAT_PNG if mime == "image/png" else MP4Cover.FORMAT_JPEG
        f.tags["covr"] = [MP4Cover(data, imageformat=fmt)]
    elif name in ("OggVorbis", "OggOpus"):
        import base64
        from mutagen.flac import Picture
        pic = Picture()
        pic.type, pic.mime, pic.data = 3, mime, data
        f["metadata_block_picture"] = [base64.b64encode(pic.write()).decode("ascii")]
    else:
        raise ValueError(f"cover writing not supported for {name}")
    f.save()
