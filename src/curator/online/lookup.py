"""Queries the enabled sources for a track and confronts their answers with
the local tags."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from curator.core.db import Database
from curator.core.duplicates import norm, text_sim
from curator.core.paths import find_tool
from curator.core.settings import Settings
from curator.online import sources
from curator.online.http import Http, OnlineError

FIELDS = ["title", "artist", "albumartist", "album", "year", "genre", "track_no"]


@dataclass
class FieldReport:
    field: str
    local: Any
    candidates: dict[str, list[str]] = field(default_factory=dict)   # value -> sources
    suggestion: Any = None
    agreement: float = 0.0          # share of sources that agree with the suggestion
    status: str = "ok"              # ok | differs | missing | not_found | unknown


@dataclass
class Report:
    track_id: int
    fields: list[FieldReport]
    candidates: list[dict]
    artist_info: dict | None
    errors: list[str]

    def changes(self, min_agreement: float = 0.5) -> dict[str, Any]:
        return {f.field: f.suggestion for f in self.fields
                if f.status in ("differs", "missing") and f.suggestion not in (None, "")
                and f.agreement >= min_agreement}


def _same(field_name: str, a: Any, b: Any) -> bool:
    if a in (None, "") or b in (None, ""):
        return False
    if field_name in ("year", "track_no"):
        return str(a) == str(b)
    return text_sim(norm(str(a), strip_versions=False), norm(str(b), strip_versions=False)) >= 0.92


def confront(t: dict, cands: list[dict]) -> list[FieldReport]:
    reports = []
    good = [c for c in cands if (c.get("score") or 0) >= 0.5] or cands[:1]
    for f in FIELDS:
        votes: dict[str, list[str]] = defaultdict(list)
        display: dict[str, Any] = {}
        weight: dict[str, float] = defaultdict(float)
        for c in good:
            v = c.get(f)
            if v in (None, ""):
                continue
            k = norm(str(v), strip_versions=False) if f not in ("year", "track_no") else str(v)
            votes[k].append(c["source"])
            weight[k] += c.get("score") or 0.5
            display.setdefault(k, v)
        local = t.get(f)
        r = FieldReport(f, local, {str(display[k]): sorted(set(s)) for k, s in votes.items()})
        if not votes:
            # empty here and no source knows it: still reported, so it is not missed
            r.status = "not_found" if local in (None, "") else "unknown"
            reports.append(r)
            continue
        best = max(weight, key=weight.get)
        r.suggestion = display[best]
        n_sources = len({c["source"] for c in good if c.get(f) not in (None, "")})
        r.agreement = len(set(votes[best])) / max(1, n_sources)
        if local in (None, ""):
            r.status = "missing"
        elif _same(f, local, r.suggestion):
            r.status = "ok"
        else:
            r.status = "differs"
        reports.append(r)
    return reports


class Lookup:
    def __init__(self, db: Database, settings: Settings):
        self.db = db
        self.s = settings
        o = settings.section("online")
        self.http = Http(db, float(o.get("cache_days", 30)), float(o.get("timeout_s", 15)))
        self.fpcalc = find_tool("fpcalc", settings.get("tools.fpcalc", ""))

    def wiki_lang(self) -> str:
        lang = self.s.get("online.wikipedia_language", "auto")
        if lang == "auto":
            ui = self.s.get("language") or "en"
            lang = ui.split("-")[0]
        return lang or "en"

    def track(self, t: dict) -> Report:
        if not self.s.get("online.enabled"):
            raise OnlineError("online lookups are disabled in the settings")
        o = self.s.section("online")
        cands: list[dict] = []
        errors: list[str] = []

        def run(name: str, fn, *args):
            try:
                res = fn(*args)
                if res:
                    cands.extend(res if isinstance(res, list) else [res])
            except OnlineError as exc:
                errors.append(f"{name}: {exc}")

        if o.get("acoustid") and o.get("acoustid_key"):
            run("acoustid", sources.acoustid_lookup, self.http, t["path"], o["acoustid_key"], self.fpcalc)
        if o.get("musicbrainz"):
            mbid = t.get("mb_recording_id") or next(
                (c["mb_recording_id"] for c in cands if c.get("mb_recording_id")), None)
            if mbid:
                run("musicbrainz", lambda: [r for r in [sources.musicbrainz_recording(self.http, mbid)] if r])
            else:
                run("musicbrainz", sources.musicbrainz_search, self.http, t)
        if o.get("discogs") and o.get("discogs_token"):
            run("discogs", sources.discogs_search, self.http, t, o["discogs_token"])
        # genres: rarely in search results; ask MusicBrainz for the best match's genre
        if o.get("musicbrainz") and not any(c.get("genre") for c in cands):
            mb = sorted([c for c in cands if c.get("mb_recording_id")],
                        key=lambda c: c.get("score") or 0, reverse=True)
            if mb and (mb[0].get("score") or 0) >= 0.5:
                best_mb = mb[0]
                if not best_mb.get("mb_release_group_id") and best_mb.get("source") != "musicbrainz":
                    try:   # an AcoustID match: fetch the full recording first
                        full = sources.musicbrainz_recording(self.http, best_mb["mb_recording_id"])
                        if full:
                            cands.append(full)
                            best_mb = full
                    except OnlineError as exc:
                        errors.append(f"musicbrainz: {exc}")
                try:
                    g = sources.musicbrainz_genre(self.http, best_mb)
                    if g:
                        best_mb["genre"] = g
                except OnlineError as exc:
                    errors.append(f"musicbrainz genre: {exc}")
        artist_info = None
        if o.get("wikipedia"):
            try:
                artist_info = sources.wikipedia_artist(self.http, t.get("albumartist") or t.get("artist") or "",
                                                       self.wiki_lang())
            except OnlineError as exc:
                errors.append(f"wikipedia: {exc}")

        # keep the best candidate per source to avoid one source out-voting the others
        best: dict[str, dict] = {}
        for c in sorted(cands, key=lambda c: c.get("score") or 0, reverse=True):
            best.setdefault(c["source"], c)
        top = list(best.values())
        report = Report(t["id"], confront(t, top), cands, artist_info, errors)
        for src, c in best.items():
            self.db.set_online(t["id"], src, c)
        if artist_info:
            self.db.set_online(t["id"], "wikipedia", artist_info)
        return report

    def cover(self, cand: dict) -> bytes | None:
        url = cand.get("cover_url")
        if not url or not self.s.get("online.coverartarchive", True) and "coverartarchive" in url:
            return None
        return self.http.get_bytes(url)
