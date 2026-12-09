"""Finds duplicate tracks, in the whole catalogue or for selected tracks.

Levels, strongest first:
  identical_file   byte-for-byte the same file
  identical_audio  same decoded audio, different tags/container
  same_recording   acoustic fingerprints match (other encoding, bitrate, trim)
  similar_metadata artist/title/duration match without acoustic confirmation
"""

from __future__ import annotations

import difflib
import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Callable, Iterable

import numpy as np

from curator.core import audio
from curator.core.db import Database
from curator.core.settings import Settings

LEVELS = ["identical_file", "identical_audio", "same_recording", "similar_metadata"]
_RANK = {lvl: i for i, lvl in enumerate(LEVELS)}


@dataclass
class Group:
    level: str
    members: list[dict]                 # ordered: suggested keeper first
    scores: dict[tuple[int, int], float] = field(default_factory=dict)
    # track id -> reason to keep a copy that is not the best one
    # ("other_release": belongs to another album in the library,
    #  "official_release": online discography confirms that release)
    keep: dict[int, str] = field(default_factory=dict)

    @property
    def keeper(self) -> dict:
        return self.members[0]

    @property
    def extras(self) -> list[dict]:
        """Copies suggested for removal."""
        return [t for t in self.members[1:] if t.get("id") not in self.keep]

    @property
    def kept(self) -> list[dict]:
        return [self.members[0]] + [t for t in self.members[1:] if t.get("id") in self.keep]


# -- text normalisation ----------------------------------------------------
_NOISE = re.compile(
    r"[\(\[](?:[^)\]]*?(?:remaster|remastered|mono|stereo|version|edit|mix|live|bonus|explicit|"
    r"clean|deluxe|single|album|radio)[^)\]]*)[\)\]]", re.I)
_FEAT = re.compile(r"\s+(?:feat\.?|ft\.?|featuring|part\.?|with)\s+.*$", re.I)


def norm(s: str | None, strip_versions: bool = True) -> str:
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    if strip_versions:
        s = _NOISE.sub(" ", s)
    s = _FEAT.sub("", s)
    s = re.sub(r"^the\s+", "", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())


def text_sim(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    return difflib.SequenceMatcher(None, a, b).ratio()


# -- keeper choice ---------------------------------------------------------
def keep_key(t: dict, prefs: list[str]) -> tuple:
    lossless = 1 if (t.get("lossless") and not t.get("suspect_lossy")) else 0
    vals = {
        "lossless": lossless,
        # higher spectral cut-off = more of the original band kept (500 Hz steps)
        "spectral": int((t.get("spectral_cutoff_hz") or 0) // 500),
        "bitrate": t.get("bitrate") or 0,
        "sample_rate": t.get("sample_rate") or 0,
        "bit_depth": t.get("bit_depth") or 0,
        "tags": sum(1 for k in ("title", "artist", "album", "albumartist", "genre", "year", "track_no") if t.get(k)),
        "cover": 1 if t.get("has_cover") else 0,
        "path_length": -len(t.get("path") or ""),
        "quality": t.get("quality_score") or 0,
        "newest": t.get("mtime") or 0,
        "oldest": -(t.get("mtime") or 0),
    }
    return tuple(vals.get(p, 0) for p in prefs) + (vals["quality"],)


# -- union-find ------------------------------------------------------------
class _DSU:
    def __init__(self):
        self.p: dict[int, int] = {}

    def find(self, x: int) -> int:
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[rb] = ra


def _fp_candidates(tracks: list[dict], fps: dict[int, np.ndarray], tol: float,
                   restrict: set[int] | None, per_track: int = 300, min_shared: int = 3) -> set[tuple[int, int]]:
    """Pairs of tracks sharing several exact sub-fingerprint values."""
    vals, owners = [], []
    for t in tracks:
        fp = fps.get(t["id"])
        if fp is None or len(fp) == 0:
            continue
        u = np.unique(fp[:per_track])
        vals.append(u)
        owners.append(np.full(len(u), t["id"], np.int64))
    if not vals:
        return set()
    v = np.concatenate(vals)
    o = np.concatenate(owners)
    order = np.argsort(v, kind="stable")
    v, o = v[order], o[order]
    bounds = np.flatnonzero(np.diff(v)) + 1
    starts = np.concatenate([[0], bounds])
    ends = np.concatenate([bounds, [len(v)]])
    sizes = ends - starts
    counts: dict[tuple[int, int], int] = defaultdict(int)
    dur = {t["id"]: t.get("duration") or 0 for t in tracks}
    for s, e in zip(starts[(sizes >= 2) & (sizes <= 60)], ends[(sizes >= 2) & (sizes <= 60)]):
        ids = o[s:e]
        for i in range(len(ids)):
            a = int(ids[i])
            for j in range(i + 1, len(ids)):
                b = int(ids[j])
                if restrict is not None and a not in restrict and b not in restrict:
                    continue
                key = (a, b) if a < b else (b, a)
                counts[key] += 1
    return {k for k, n in counts.items() if n >= min_shared and abs(dur[k[0]] - dur[k[1]]) <= tol}


def find_duplicates(db: Database, settings: Settings, only_ids: Iterable[int] | None = None,
                    progress: Callable[[str], None] | None = None) -> list[Group]:
    cfg = settings.section("duplicates")
    tol = float(cfg.get("duration_tolerance_s", 3.0))
    fp_thr = float(cfg.get("fingerprint_threshold", 0.85))
    md_thr = float(cfg.get("metadata_threshold", 0.90))
    prefs = list(cfg.get("keep_preference", ["lossless", "bitrate"]))
    restrict = set(only_ids) if only_ids is not None else None

    if cfg.get("match_file_hash", True):
        from curator.core.scanner import ensure_file_hashes
        progress and progress("hashing")
        ensure_file_hashes(db)
    tracks = list(db.tracks(light=True))
    by_id = {t["id"]: t for t in tracks}
    dsu = _DSU()
    edge_level: dict[tuple[int, int], tuple[str, float]] = {}

    def link(a: int, b: int, level: str, score: float = 1.0) -> None:
        if a == b:
            return
        if restrict is not None and a not in restrict and b not in restrict:
            return
        key = (a, b) if a < b else (b, a)
        cur = edge_level.get(key)
        if cur is None or _RANK[level] < _RANK[cur[0]]:
            edge_level[key] = (level, score)
        dsu.union(a, b)

    def link_equal(column: str, level: str) -> None:
        buckets: dict[str, list[int]] = defaultdict(list)
        for t in tracks:
            if t.get(column):
                buckets[t[column]].append(t["id"])
        for ids in buckets.values():
            for other in ids[1:]:
                link(ids[0], other, level)

    if cfg.get("match_file_hash", True):
        progress and progress("identical_file")
        link_equal("file_hash", "identical_file")
    if cfg.get("match_audio_hash", True):
        progress and progress("identical_audio")
        link_equal("audio_hash", "identical_audio")

    if cfg.get("match_fingerprint", True):
        progress and progress("same_recording")
        by_kind: dict[str, list[dict]] = defaultdict(list)
        for t in tracks:
            if t.get("fingerprint"):
                by_kind[t.get("fingerprint_kind") or ""].append(t)
        for group in by_kind.values():
            fps = {t["id"]: audio.decode_fp(t["fingerprint"]) for t in group}
            for a, b in _fp_candidates(group, fps, tol, restrict):
                key = (a, b)
                if key in edge_level and _RANK[edge_level[key][0]] <= _RANK["identical_audio"]:
                    continue
                sim = audio.similarity(fps[a], fps[b])
                if sim >= fp_thr:
                    link(a, b, "same_recording", sim)

    if cfg.get("match_metadata", True):
        progress and progress("similar_metadata")
        buckets: dict[str, list[dict]] = defaultdict(list)
        for t in tracks:
            title = norm(t.get("title"))
            if title:
                buckets[title[:4]].append(t)
        for bucket in buckets.values():
            bucket.sort(key=lambda t: t.get("duration") or 0)
            for i, a in enumerate(bucket):
                ta, aa = norm(a.get("title")), norm(a.get("artist") or a.get("albumartist"))
                for b in bucket[i + 1:]:
                    if (b.get("duration") or 0) - (a.get("duration") or 0) > tol:
                        break
                    tb, ab = norm(b.get("title")), norm(b.get("artist") or b.get("albumartist"))
                    s = min(text_sim(ta, tb), text_sim(aa, ab) if aa and ab else 0.0)
                    if s >= md_thr:
                        link(a["id"], b["id"], "similar_metadata", s)

    comps: dict[int, list[int]] = defaultdict(list)
    for tid in list(dsu.p):
        comps[dsu.find(tid)].append(tid)
    groups: list[Group] = []
    for ids in comps.values():
        if len(ids) < 2:
            continue
        members = sorted((by_id[i] for i in ids), key=lambda t: keep_key(t, prefs), reverse=True)
        idset = set(ids)
        edges = {k: v for k, v in edge_level.items() if k[0] in idset}
        # the group is only as strong as its weakest link
        level = max((v[0] for v in edges.values()), key=lambda lv: _RANK[lv])
        groups.append(Group(level, members, {k: v[1] for k, v in edges.items()}))
    if cfg.get("keep_complete_albums", True):
        _apply_discography(db, groups, tracks, int(cfg.get("album_min_tracks", 3)))
    groups.sort(key=lambda g: (_RANK[g.level], -len(g.members), g.keeper.get("path", "")))
    return groups


def _album_key(t: dict) -> tuple[str, str]:
    return norm(t.get("albumartist") or t.get("artist")), norm(t.get("album"), strip_versions=False)


def _apply_discography(db: Database, groups: list[Group], tracks: list[dict], min_tracks: int) -> None:
    """Keep copies that complete another album.

    The same recording often appears on several official releases (studio
    album, single, compilation, deluxe edition). Removing it from one of them
    leaves that album incomplete. A copy is kept when its album differs from
    every copy already kept and that album has at least ``min_tracks`` tracks
    in the library. When the online discography (MusicBrainz releases of the
    recording) is cached, it confirms the release as official.
    """
    album_size: dict[tuple[str, str], int] = defaultdict(int)
    for t in tracks:
        k = _album_key(t)
        if k[1]:
            album_size[k] += 1
    for g in groups:
        releases: set[str] = set()
        for t in g.members:
            mb = db.online(t["id"]).get("musicbrainz") if t.get("id") else None
            for title in ((mb or {}).get("extra") or {}).get("release_titles") or []:
                releases.add(norm(title, strip_versions=False))
        kept_albums = {_album_key(g.keeper)[1]}
        for t in g.members[1:]:
            k = _album_key(t)
            if not k[1] or k[1] in kept_albums or album_size[k] < min_tracks:
                continue
            g.keep[t["id"]] = "official_release" if k[1] in releases else "other_release"
            kept_albums.add(k[1])


def duplicates_of(db: Database, settings: Settings, track_ids: Iterable[int]) -> list[Group]:
    """Duplicates of specific tracks only (individual analysis)."""
    return find_duplicates(db, settings, only_ids=track_ids)
