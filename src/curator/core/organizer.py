"""Builds organisation plans: where each track should live, which tracks are
in the wrong folder, and what to do with duplicates.

A plan is only a proposal. Nothing on disk changes until actions.apply_plan
runs it, and that always asks the user first.
"""

from __future__ import annotations

import os
import re
import string
import uuid
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable

from curator.core.db import Database
from curator.core.duplicates import Group, norm
from curator.core.settings import Settings

PRESETS = {
    "artist": "{albumartist}/{album} ({year})/{disc_prefix}{track:02} - {title}",
    "artist_year": "{albumartist}/{year} - {album}/{disc_prefix}{track:02} - {title}",
    "genre_subgenre": "{genre}/{subgenre}/{albumartist}/{album} ({year})/{disc_prefix}{track:02} - {title}",
    "initial": "{initial}/{albumartist}/{album} ({year})/{disc_prefix}{track:02} - {title}",
    "albumartist": "{albumartist}/{album} ({year})/{disc_prefix}{track:02} - {title}",
    "genre": "{genre}/{albumartist}/{album} ({year})/{disc_prefix}{track:02} - {title}",
    "album": "{album} ({year})/{disc_prefix}{track:02} - {artist} - {title}",
    "year": "{year}/{albumartist} - {album}/{disc_prefix}{track:02} - {title}",
}

COMPANION_EXTS = {".jpg", ".jpeg", ".png", ".cue", ".log", ".lrc", ".txt", ".nfo", ".m3u", ".m3u8"}
OPERATION_KINDS = ("move", "copy", "quarantine", "trash", "delete", "retag")
_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


@dataclass
class Operation:
    kind: str                 # move | copy | quarantine | trash | delete | retag
    src: str
    dst: str | None = None
    reason: str = ""          # organize | misplaced | duplicate | user
    track_id: int | None = None
    tags: dict[str, Any] = field(default_factory=dict)   # for retag
    selected: bool = True

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Plan:
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    title: str = ""
    operations: list[Operation] = field(default_factory=list)

    def selected(self) -> list[Operation]:
        return [o for o in self.operations if o.selected]

    def to_dict(self) -> dict:
        return {"id": self.id, "title": self.title, "operations": [o.to_dict() for o in self.operations]}

    @classmethod
    def from_dict(cls, d: dict) -> "Plan":
        """Also used for plan files from outside: every field is checked, and
        an invalid plan is refused as a whole rather than run in part."""
        if not isinstance(d, dict) or not isinstance(d.get("operations", []), list):
            raise ValueError("invalid plan")
        ops = []
        for o in d.get("operations", []):
            if not isinstance(o, dict):
                raise ValueError("invalid plan operation")
            kind, src, dst = o.get("kind"), o.get("src"), o.get("dst")
            if kind not in OPERATION_KINDS:
                raise ValueError(f"unknown operation in plan: {str(kind)[:40]}")
            if not isinstance(src, str) or not src or "\x00" in src:
                raise ValueError("invalid source path in plan")
            if kind in ("move", "copy", "quarantine") and (not isinstance(dst, str) or not dst or "\x00" in dst):
                raise ValueError("invalid destination path in plan")
            tags = o.get("tags") or {}
            if not isinstance(tags, dict):
                raise ValueError("invalid tags in plan")
            tid = o.get("track_id")
            ops.append(Operation(kind, src, dst if isinstance(dst, str) else None, str(o.get("reason") or "")[:40],
                                 tid if isinstance(tid, int) and not isinstance(tid, bool) else None,
                                 {str(k): v for k, v in tags.items()}, bool(o.get("selected", True))))
        pid = d.get("id")
        return cls(pid if isinstance(pid, str) and re.fullmatch(r"\w{1,40}", pid) else uuid.uuid4().hex[:12],
                   str(d.get("title") or "")[:200], ops)


# -- path rendering --------------------------------------------------------
def sanitize(component: str, cfg: dict) -> str:
    s = component
    for bad, good in (cfg.get("replace_chars") or {}).items():
        s = s.replace(bad, good)
    # always, whatever replace_chars says (it may come from an imported settings
    # file): a ":" or a separator left here could point outside the library
    s = re.sub(r'[\x00-\x1f<>:"/\\|?*]', "", s)
    s = " ".join(s.split()).strip()
    s = re.sub(r"^[\s\-–_.]+", "", s)          # leftovers of an empty leading field
    s = re.sub(r"(\s+-)+\s*$", "", s).rstrip(". ")
    if s.upper().split(".")[0] in _RESERVED:
        s = "_" + s
    limit = int(cfg.get("max_component_length", 120))
    return (s[:limit].rstrip(". ") or cfg.get("unknown_value", "Unknown"))


class _Fmt(string.Formatter):
    def get_field(self, field_name: str, args, kwargs):
        # plain names only: "{title.__class__}" or "{tags[0]}" in a pattern
        # (which may come from an imported settings file) must not reach objects
        if not re.fullmatch(r"\w+", field_name):
            raise ValueError(f"invalid field in pattern: {field_name}")
        return super().get_field(field_name, args, kwargs)

    def format_field(self, value: Any, spec: str) -> str:
        if value is None or value == "" or value == 0:
            return ""            # missing number: the separator around it is trimmed later
        if isinstance(value, str) and spec and spec[0] == "0":
            value = int(value) if value.isdigit() else value
            if isinstance(value, str):
                return value
        return super().format_field(value, spec)


def fields_for(t: dict, unknown: str) -> dict[str, Any]:
    artist = t.get("artist") or t.get("albumartist") or unknown
    albumartist = t.get("albumartist") or t.get("artist") or unknown
    if t.get("compilation") and not t.get("albumartist"):
        albumartist = "Various Artists"
    disc_total = t.get("disc_total") or 0
    disc = t.get("disc_no") or 0
    first_genre = (t.get("genre") or unknown).split(";")[0].split("/")[0].strip() or unknown
    return {
        "title": t.get("title") or Path(t["path"]).stem,
        "artist": artist,
        "albumartist": albumartist,
        "album": t.get("album") or unknown,
        "genre": first_genre,
        "subgenre": t.get("subgenre") or unknown,
        "year": t.get("year") or "",
        "track": t.get("track_no"),
        "disc": disc or None,
        "disc_prefix": f"{disc}-" if disc and disc_total and disc_total > 1 else "",
        "ext": (t.get("ext") or Path(t["path"]).suffix).lstrip("."),
        "codec": t.get("codec") or "",
        "initial": (albumartist[:1].upper() if albumartist[:1].isalpha() else "#"),
    }


def render_path(t: dict, pattern: str, root: str, cfg: dict) -> str:
    unknown = cfg.get("unknown_value", "Unknown")
    f = fields_for(t, unknown)
    rel = _Fmt().format(pattern, **f)
    rel = rel.replace(" ()", "").replace("()", "")   # empty year
    parts = [sanitize(p, cfg) for p in re.split(r"[\\/]+", rel) if p.strip()]
    ext = t.get("ext") or Path(t["path"]).suffix.lower()
    if not re.fullmatch(r"\.[A-Za-z0-9]{1,8}", ext or ""):
        ext = Path(t["path"]).suffix.lower()
    dst = str(Path(root, *parts)) + ext
    base = os.path.abspath(root)
    if os.path.commonpath([base, os.path.abspath(dst)]) != base:
        raise ValueError(f"destination outside the library refused: {dst}")
    return dst


def pattern_for(t: dict, cfg: dict) -> str:
    if is_compilation(t) and cfg.get("compilation_pattern"):
        return cfg["compilation_pattern"]
    group_by = cfg.get("group_by", "artist")
    if group_by == "pattern" or group_by not in PRESETS:
        return cfg.get("pattern") or PRESETS["artist"]
    return PRESETS[group_by]


def is_compilation(t: dict) -> bool:
    if t.get("compilation"):
        return True
    aa = norm(t.get("albumartist"))
    return aa in ("various artists", "various", "va", "varios artistas", "varios", "diversos")


# -- plans -----------------------------------------------------------------
def _unique(dst: str, taken: set[str], src: str) -> str:
    if os.path.normcase(dst) == os.path.normcase(src):
        return dst
    base, ext = os.path.splitext(dst)
    cand, n = dst, 2
    while os.path.normcase(cand) in taken or (os.path.exists(cand) and os.path.normcase(cand) != os.path.normcase(src)):
        cand = f"{base} ({n}){ext}"
        n += 1
    taken.add(os.path.normcase(cand))
    return cand


# -- scope -----------------------------------------------------------------
@dataclass
class Scope:
    """What to work on: the whole library, one folder (with or without its
    sub-folders) or specific tracks."""
    kind: str = "library"          # library | folder | tracks
    folder: str = ""
    recursive: bool = True
    ids: list[int] = field(default_factory=list)

    def tracks(self, db: Database) -> list[dict]:
        rows = list(db.tracks(light=True))
        if self.kind == "tracks":
            ids = set(self.ids)
            return [t for t in rows if t["id"] in ids]
        if self.kind == "folder" and self.folder:
            base = os.path.normcase(os.path.normpath(self.folder))
            out = []
            for t in rows:
                f = os.path.normcase(t["folder"])
                if f == base or (self.recursive and f.startswith(base.rstrip("\\/") + os.sep)):
                    out.append(t)
            return out
        return rows


def library_roots(settings: Settings, db: Database | None = None) -> list[str]:
    """The library folders from the settings; when none are configured, the
    folder common to every analysed track (so a single scanned folder still
    has a root)."""
    roots = [os.path.normpath(r) for r in settings.get("library.folders", []) if r]
    if roots or db is None:
        return roots
    folders = [r["folder"] for r in db.query("SELECT DISTINCT folder FROM tracks")]
    by_drive: dict[str, list[str]] = defaultdict(list)
    for f in folders:
        by_drive[os.path.splitdrive(f)[0].lower()].append(f)
    out = []
    for group in by_drive.values():
        try:
            out.append(os.path.commonpath(group))
        except ValueError:
            pass
    return out


def root_of(path: str, roots: list[str]) -> str:
    """Library folder containing ``path`` (deepest match), else its parent folder."""
    p = os.path.normcase(os.path.normpath(path))
    best = ""
    for r in roots:
        rc = os.path.normcase(r).rstrip("\\/") + os.sep
        if p.startswith(rc) and len(r) > len(best):
            best = r
    return best or str(Path(path).parent)


def organize_plan(db: Database, settings: Settings, track_ids: Iterable[int] | None = None,
                  destination: str | None = None, scope: Scope | None = None,
                  in_place: bool = False) -> Plan:
    """Automatic organisation: every track to the path given by the pattern.
    ``in_place`` (or no destination) organises inside each track's own
    library folder."""
    cfg = settings.section("organize")
    root = destination or cfg.get("destination")
    if in_place:
        root = None
    if not root and not in_place:
        raise ValueError("organize.destination is not set")
    roots = library_roots(settings, db)
    mode = cfg.get("mode", "move")
    if scope is None:
        scope = Scope("tracks", ids=list(track_ids)) if track_ids is not None else Scope()
    plan = Plan(title="organize")
    taken: set[str] = set()
    for t in scope.tracks(db):
        base = root or root_of(t["path"], roots)
        dst = render_path(t, pattern_for(t, cfg), base, cfg)
        if os.path.normcase(dst) == os.path.normcase(t["path"]):
            continue
        dst = _unique(dst, taken, t["path"])
        plan.operations.append(Operation(mode, t["path"], dst, "organize", t["id"]))
    return plan


# -- misplaced tracks ------------------------------------------------------
MISPLACED_FIELDS = ("artist", "album", "year", "genre", "subgenre")


def _value(t: dict, f: str) -> str:
    if f == "artist":
        return norm(t.get("albumartist") or t.get("artist"))
    if f == "year":
        return str(t.get("year") or "")
    if f == "genre":
        return norm((t.get("genre") or "").split(";")[0].split("/")[0])
    return norm(t.get(f), strip_versions=False)


def misplaced(db: Database, settings: Settings, dominance: float = 0.6, min_folder: int = 3,
              fields: Iterable[str] = ("artist",), scope: Scope | None = None) -> list[dict]:
    """Tracks that do not belong to the folder they are in.

    For each chosen field (artist, album, year, genre, subgenre) a folder
    'belongs' to a value when at least ``dominance`` of its tracks share it;
    tracks with a different value are reported, with the reasons. Folders of
    compilations are not judged by artist.
    """
    fields = [f for f in fields if f in MISPLACED_FIELDS]
    folders: dict[str, list[dict]] = defaultdict(list)
    for t in (scope or Scope()).tracks(db):
        folders[t["folder"]].append(t)
    found: dict[int, dict] = {}
    for folder, items in folders.items():
        if len(items) < min_folder:
            continue
        compilation_folder = sum(1 for t in items if is_compilation(t)) / len(items) > 0.3
        for f in fields:
            if f == "artist" and compilation_folder:
                continue
            counts = Counter(_value(t, f) for t in items)
            counts.pop("", None)
            if not counts:
                continue
            top, n = counts.most_common(1)[0]
            if n / len(items) < dominance or (f == "artist" and top in ("various artists", "various", "va")):
                continue
            display = next((t.get("albumartist") or t.get("artist") if f == "artist" else t.get(f)
                            for t in items if _value(t, f) == top), top)
            for t in items:
                v = _value(t, f)
                if not v or v == top:
                    continue
                if f == "artist" and (top in norm(t.get("artist")) or is_compilation(t)):
                    continue
                rec = found.setdefault(t["id"], {**t, "reasons": []})
                rec["reasons"].append({"field": f, "folder_value": str(display),
                                       "track_value": str((t.get("albumartist") or t.get("artist")) if f == "artist"
                                                          else t.get(f))})
                if f == "artist":
                    rec["folder_artist"] = str(display)
    return sorted(found.values(), key=lambda t: t["path"])


def misplaced_plan(db: Database, settings: Settings, destination: str | None = None,
                   retag: bool = False, fields: Iterable[str] = ("artist",),
                   scope: Scope | None = None) -> Plan:
    cfg = settings.section("organize")
    root = destination or ""
    roots = library_roots(settings, db)
    plan = Plan(title="misplaced")
    taken: set[str] = set()
    for t in misplaced(db, settings, fields=fields, scope=scope):
        base = root or (root_of(t["path"], roots) if roots else str(Path(t["folder"]).parent))
        dst = _unique(render_path(t, pattern_for(t, cfg), base, cfg), taken, t["path"])
        if os.path.normcase(dst) == os.path.normcase(t["path"]):
            continue
        plan.operations.append(Operation("move", t["path"], dst, "misplaced", t["id"]))
        if retag and not t.get("albumartist") and t.get("artist"):
            plan.operations.append(Operation("retag", dst, None, "misplaced", t["id"],
                                             {"albumartist": t["artist"]}))
    return plan


# -- manual move -----------------------------------------------------------
def manual_plan(src_folder: str, dst_folder: str, settings: Settings, *, keep_structure: bool = True,
                recursive: bool = True, only_audio: bool = False, mode: str = "move",
                db: Database | None = None) -> Plan:
    """Move or copy everything (or only audio) from one folder to another."""
    src = os.path.normpath(src_folder)
    dst_root = os.path.normpath(dst_folder)
    if os.path.normcase(dst_root).startswith(os.path.normcase(src).rstrip("\\/") + os.sep) or \
            os.path.normcase(dst_root) == os.path.normcase(src):
        raise ValueError("destination is inside the source folder")
    exts = {e.lower() for e in settings.get("library.extensions", [])}
    plan = Plan(title="manual")
    taken: set[str] = set()
    walker = os.walk(src) if recursive else [(src, [], [f for f in os.listdir(src)
                                                       if os.path.isfile(os.path.join(src, f))])]
    for folder, _dirs, files in walker:
        for name in sorted(files):
            p = os.path.join(folder, name)
            if only_audio and os.path.splitext(name)[1].lower() not in exts:
                continue
            rel = os.path.relpath(p, src) if keep_structure else name
            dst = _unique(os.path.join(dst_root, rel), taken, p)
            tid = None
            if db is not None:
                t = db.track_by_path(p)
                tid = t["id"] if t else None
            plan.operations.append(Operation(mode, p, dst, "manual", tid))
    return plan


# -- diagnosis -------------------------------------------------------------
DIAGNOSIS_KINDS = ["path_mismatch", "album_split", "mixed_albums_folder", "mixed_artists_folder",
                   "artist_spelling", "inconsistent_year", "inconsistent_genre", "compilation_unmarked",
                   "missing_tags", "missing_track_numbers", "loose_files"]
FIXABLE = {"path_mismatch", "album_split", "artist_spelling", "inconsistent_year", "inconsistent_genre",
           "compilation_unmarked", "loose_files", "mixed_albums_folder", "mixed_artists_folder"}


@dataclass
class Diagnosis:
    total: int = 0
    clean: int = 0
    issues: dict[str, list[dict]] = field(default_factory=dict)   # kind -> findings
    tracks_with_issues: set[int] = field(default_factory=set)

    @property
    def score(self) -> float:
        return round(100.0 * self.clean / self.total, 1) if self.total else 100.0


def _component_fields(component: str) -> set[str]:
    out = set()
    for name in re.findall(r"{(\w+)", component):
        out.add({"albumartist": "artist", "initial": "artist", "disc_prefix": "disc", "track": "filename"}
                .get(name, name))
    return out


def diagnose(db: Database, settings: Settings, scope: Scope | None = None) -> Diagnosis:
    """How well the scope follows the chosen organisation standard (the
    pattern in the settings: a cataloguing preset or the user's own)."""
    cfg = settings.section("organize")
    roots = library_roots(settings, db)
    tracks = (scope or Scope()).tracks(db)
    d = Diagnosis(total=len(tracks), issues={k: [] for k in DIAGNOSIS_KINDS})

    def flag(kind: str, item: dict, ids: Iterable[int]) -> None:
        d.issues[kind].append(item)
        d.tracks_with_issues.update(ids)

    # 1. each track against the pattern, component by component
    for t in tracks:
        root = root_of(t["path"], roots)
        pattern = pattern_for(t, cfg)
        expected = render_path(t, pattern, root, cfg)
        if os.path.normcase(expected) == os.path.normcase(t["path"]):
            continue
        if os.path.normcase(t["folder"]) == os.path.normcase(root):
            flag("loose_files", {"track": t, "expected": expected}, [t["id"]])
            continue
        exp_parts = Path(os.path.relpath(expected, root)).parts
        act_parts = Path(os.path.relpath(t["path"], root)).parts
        pat_parts = [p for p in re.split(r"[\\/]+", pattern) if p.strip()]
        fields: set[str] = set()
        if len(exp_parts) != len(act_parts):
            fields.add("structure")
        for i, (e, a) in enumerate(zip(exp_parts, act_parts)):
            if norm(e, strip_versions=False) != norm(a, strip_versions=False):
                fields |= _component_fields(pat_parts[i]) if i < len(pat_parts) else {"structure"}
        flag("path_mismatch", {"track": t, "expected": expected, "fields": sorted(fields)}, [t["id"]])

    # 2. albums: split across folders, inconsistent year/genre, unmarked compilations, numbering
    albums: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for t in tracks:
        if t.get("album"):
            albums[(norm(t.get("albumartist") or ("various artists" if is_compilation(t) else t.get("artist"))),
                    norm(t.get("album"), strip_versions=False))].append(t)
    for key, items in albums.items():
        folders = Counter(t["folder"] for t in items)
        if len(folders) > 1:
            target = folders.most_common(1)[0][0]
            flag("album_split", {"album": items[0].get("album"), "folders": dict(folders), "target": target,
                                 "tracks": [t for t in items if t["folder"] != target]},
                 [t["id"] for t in items if t["folder"] != target])
        for f, kind in (("year", "inconsistent_year"), ("genre", "inconsistent_genre")):
            vals = Counter(t.get(f) for t in items if t.get(f))
            if len(vals) > 1:
                majority = vals.most_common(1)[0][0]
                odd = [t for t in items if t.get(f) and t.get(f) != majority]
                flag(kind, {"album": items[0].get("album"), "values": {str(k): v for k, v in vals.items()},
                            "majority": majority, "tracks": odd}, [t["id"] for t in odd])
        artists = {norm(t.get("artist")) for t in items if t.get("artist")}
        if len(items) >= 4 and len(artists) >= 3 and not any(is_compilation(t) for t in items) \
                and not any(t.get("albumartist") for t in items):
            flag("compilation_unmarked", {"album": items[0].get("album"), "artists": len(artists), "tracks": items},
                 [t["id"] for t in items])
        missing = [t for t in items if not t.get("track_no")]
        if missing and len(items) > 1:
            flag("missing_track_numbers", {"album": items[0].get("album"), "tracks": missing},
                 [t["id"] for t in missing])

    # 3. folders mixing albums or artists
    by_folder: dict[str, list[dict]] = defaultdict(list)
    for t in tracks:
        by_folder[t["folder"]].append(t)
    for folder, items in by_folder.items():
        albums_here = {norm(t.get("album"), strip_versions=False) for t in items if t.get("album")}
        artists_here = {norm(t.get("albumartist") or t.get("artist")) for t in items
                        if (t.get("albumartist") or t.get("artist")) and not is_compilation(t)}
        if len(albums_here) > 1 and os.path.normcase(folder) not in {os.path.normcase(r) for r in roots}:
            flag("mixed_albums_folder", {"folder": folder, "albums": len(albums_here), "tracks": items},
                 [t["id"] for t in items])
        if len(artists_here) > 1 and not any(is_compilation(t) for t in items):
            flag("mixed_artists_folder", {"folder": folder, "artists": len(artists_here), "tracks": items},
                 [t["id"] for t in items])

    # 4. same artist written in different ways
    spellings: dict[str, Counter] = defaultdict(Counter)
    for t in tracks:
        for f in ("artist", "albumartist"):
            v = t.get(f)
            if v:
                spellings[norm(v)][v.strip()] += 1
    for key, variants in spellings.items():
        if len(variants) > 1:
            canonical = variants.most_common(1)[0][0]
            odd = [t for t in tracks if (t.get("artist") or "").strip() in variants and
                   (t.get("artist") or "").strip() != canonical or
                   (t.get("albumartist") or "").strip() in variants and
                   (t.get("albumartist") or "").strip() != canonical]
            flag("artist_spelling", {"canonical": canonical, "variants": dict(variants), "tracks": odd},
                 [t["id"] for t in odd])

    # 5. tracks that cannot be organised for lack of tags
    for t in tracks:
        if not (t.get("title") and (t.get("artist") or t.get("albumartist")) and t.get("album")):
            flag("missing_tags", {"track": t}, [t["id"]])

    d.clean = d.total - len(d.tracks_with_issues & {t["id"] for t in tracks})
    return d


def fix_plan(db: Database, settings: Settings, diagnosis: Diagnosis, kinds: Iterable[str]) -> Plan:
    """Operations that fix the chosen kinds of findings: tag corrections first,
    then moves computed from the corrected tags."""
    cfg = settings.section("organize")
    roots = library_roots(settings, db)
    kinds = set(kinds) & FIXABLE
    plan = Plan(title="fix")
    retags: dict[int, tuple[dict, dict]] = {}

    def retag(t: dict, **changes) -> None:
        retags.setdefault(t["id"], (t, {}))[1].update(changes)

    for item in diagnosis.issues.get("artist_spelling", []) if "artist_spelling" in kinds else []:
        variants = set(item["variants"])
        for t in item["tracks"]:
            ch = {}
            if (t.get("artist") or "").strip() in variants and t["artist"].strip() != item["canonical"]:
                ch["artist"] = item["canonical"]
            if (t.get("albumartist") or "").strip() in variants and t["albumartist"].strip() != item["canonical"]:
                ch["albumartist"] = item["canonical"]
            if ch:
                retag(t, **ch)
    for kind, f in (("inconsistent_year", "year"), ("inconsistent_genre", "genre")):
        if kind in kinds:
            for item in diagnosis.issues.get(kind, []):
                for t in item["tracks"]:
                    retag(t, **{f: item["majority"]})
    if "compilation_unmarked" in kinds:
        for item in diagnosis.issues.get("compilation_unmarked", []):
            for t in item["tracks"]:
                retag(t, compilation="1", **({} if t.get("albumartist") else {"albumartist": "Various Artists"}))
    for t, ch in retags.values():
        plan.operations.append(Operation("retag", t["path"], None, "fix", t["id"], ch))

    moved: set[int] = set()
    taken: set[str] = set()
    if "album_split" in kinds:
        for item in diagnosis.issues.get("album_split", []):
            for t in item["tracks"]:
                dst = _unique(os.path.join(item["target"], t["filename"]), taken, t["path"])
                plan.operations.append(Operation("move", t["path"], dst, "fix", t["id"]))
                moved.add(t["id"])
    if kinds & {"path_mismatch", "loose_files", "mixed_albums_folder", "mixed_artists_folder"}:
        cands: dict[int, dict] = {}
        for kind in ("path_mismatch", "loose_files"):
            if kind in kinds or kinds & {"mixed_albums_folder", "mixed_artists_folder"}:
                for item in diagnosis.issues.get(kind, []):
                    cands[item["track"]["id"]] = item["track"]
        if not kinds & {"path_mismatch", "loose_files"}:   # only mixed folders: restrict to those tracks
            mixed = {t["id"] for k in ("mixed_albums_folder", "mixed_artists_folder") if k in kinds
                     for item in diagnosis.issues.get(k, []) for t in item["tracks"]}
            cands = {i: t for i, t in cands.items() if i in mixed}
        for tid, t in cands.items():
            if tid in moved:
                continue
            fixed = {**t, **(retags.get(tid, ({}, {}))[1])}
            if "year" in fixed:
                try:
                    fixed["year"] = int(str(fixed["year"])[:4])
                except ValueError:
                    pass
            dst = render_path(fixed, pattern_for(fixed, cfg), root_of(t["path"], roots), cfg)
            if os.path.normcase(dst) == os.path.normcase(t["path"]):
                continue
            dst = _unique(dst, taken, t["path"])
            plan.operations.append(Operation(cfg.get("mode", "move") if cfg.get("mode") == "copy" else "move",
                                             t["path"], dst, "fix", tid))
    # retags must point at the file's current path: they run before the moves
    return plan


def duplicates_plan(groups: list[Group], settings: Settings, action: str | None = None) -> Plan:
    """Keep the best copy of each group; move the rest to the duplicates folder
    (or trash/delete them, if the user configured that)."""
    cfg = settings.section("organize")
    action = action or {"quarantine": "quarantine", "recycle": "trash", "permanent": "delete"}.get(
        cfg.get("delete_mode", "recycle"), "trash")
    qdir = cfg.get("duplicates_folder") or ""
    plan = Plan(title="duplicates")
    taken: set[str] = set()
    for g in groups:
        for t in g.extras:
            dst = None
            if action == "quarantine":
                if not qdir:
                    raise ValueError("organize.duplicates_folder is not set")
                drive, rest = os.path.splitdrive(t["path"])
                dst = _unique(os.path.join(qdir, drive.rstrip(":\\/").replace("\\", "_"), rest.lstrip("\\/")),
                              taken, t["path"])
            plan.operations.append(Operation(action, t["path"], dst, f"duplicate:{g.level}", t["id"]))
    return plan
