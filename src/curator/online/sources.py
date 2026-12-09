"""Metadata sources. Each returns a list of candidates in one common shape:

    {"source": str, "score": 0..1, "title", "artist", "album", "albumartist",
     "year", "genre", "track_no", "isrc", "mb_recording_id", "mb_release_id",
     "cover_url", "url", "extra": {...}}

Audio recognition uses AcoustID (open Chromaprint fingerprints). There is no
public, openly licensed API for commercial "song recognition" apps, so those
are not used.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from typing import Any
from urllib.parse import quote

from curator.core.paths import is_safe_local_path
from curator.online.http import Http, OnlineError

MB = "https://musicbrainz.org/ws/2"
_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_LANG = re.compile(r"[a-z]{2,3}(-[a-z]{2,8})?")


def mbid(value: Any) -> str | None:
    """A MusicBrainz id, or None. Ids may come from file tags or answers, so
    they are checked before going into a URL."""
    v = str(value or "").strip().lower()
    return v if _UUID.fullmatch(v) else None


def wiki_lang(value: Any) -> str:
    v = str(value or "").strip().lower()
    return v if _LANG.fullmatch(v) else "en"


def _lucene(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _mb_recording(rec: dict, score: float) -> dict:
    credit = rec.get("artist-credit") or []
    artist = "".join((c.get("name") or c.get("artist", {}).get("name", "")) + c.get("joinphrase", "")
                     for c in credit)
    releases = rec.get("releases") or []
    rel = releases[0] if releases else {}
    for r in releases:  # prefer an official album release
        rg = r.get("release-group", {})
        if r.get("status") == "Official" and rg.get("primary-type") == "Album" and not rg.get("secondary-types"):
            rel = r
            break
    rg = rel.get("release-group", {})
    rel_credit = rel.get("artist-credit") or []
    albumartist = "".join((c.get("name") or "") + c.get("joinphrase", "") for c in rel_credit) or artist
    date = rel.get("date") or rec.get("first-release-date") or ""
    track_no = None
    for m in rel.get("media", []):
        for tr in m.get("track", []) or m.get("tracks", []):
            if tr.get("number", "").isdigit():
                track_no = int(tr["number"])
    genres = rec.get("genres") or rec.get("tags") or []
    genre = max(genres, key=lambda g: g.get("count", 0)).get("name") if genres else None
    return {
        "source": "musicbrainz", "score": score,
        "title": rec.get("title"), "artist": artist or None, "album": rel.get("title"),
        "albumartist": albumartist or None, "year": int(date[:4]) if date[:4].isdigit() else None,
        "genre": genre.title() if genre else None, "track_no": track_no,
        "isrc": (rec.get("isrcs") or [None])[0],
        "mb_recording_id": rec.get("id"), "mb_release_id": rel.get("id"),
        "mb_release_group_id": rg.get("id"),
        "mb_artist_id": ((credit[0].get("artist") or {}).get("id") if credit else None),
        "compilation": rg.get("secondary-types") and "Compilation" in rg.get("secondary-types"),
        "cover_url": f"https://coverartarchive.org/release/{mbid(rel['id'])}/front-500" if mbid(rel.get("id")) else None,
        "url": f"https://musicbrainz.org/recording/{rec.get('id')}",
        "extra": {"first_release_date": rec.get("first-release-date"), "length_ms": rec.get("length"),
                  "release_count": len(releases),
                  "release_titles": sorted({r.get("title") for r in releases
                                            if r.get("title") and r.get("status", "Official") == "Official"})},
    }


def musicbrainz_search(http: Http, t: dict, limit: int = 5) -> list[dict]:
    if not t.get("title"):
        return []
    q = [f"recording:{_lucene(t['title'])}"]
    if t.get("artist"):
        q.append(f"artist:{_lucene(t['artist'])}")
    if t.get("album"):
        q.append(f"release:{_lucene(t['album'])}")
    if t.get("duration"):
        ms = int(t["duration"] * 1000)
        q.append(f"dur:[{ms - 4000} TO {ms + 4000}]")
    data = http.get_json(f"{MB}/recording", {"query": " AND ".join(q[:2]) + (" " + " ".join(q[2:]) if q[2:] else ""),
                                             "fmt": "json", "limit": limit})
    out = []
    for rec in (data or {}).get("recordings", []):
        out.append(_mb_recording(rec, (rec.get("score") or 0) / 100))
    return out


def musicbrainz_recording(http: Http, recording_id: str) -> dict | None:
    rid = mbid(recording_id)
    if not rid:
        return None
    data = http.get_json(f"{MB}/recording/{rid}",
                         {"inc": "artists+releases+release-groups+isrcs+genres+media", "fmt": "json"})
    return _mb_recording(data, 1.0) if data else None


def _top_genre(data: dict | None) -> str | None:
    gs = (data or {}).get("genres") or []
    if not gs:      # folksonomy tags when no curated genre exists
        gs = (data or {}).get("tags") or []
    gs = [g for g in gs if g.get("name")]
    if not gs:
        return None
    return max(gs, key=lambda g: g.get("count", 0))["name"].title()


def musicbrainz_genre(http: Http, cand: dict) -> str | None:
    """Genre of a MusicBrainz match: recordings rarely carry one, so the
    release group and then the artist are asked too (answers are cached)."""
    for kind, key in (("recording", "mb_recording_id"), ("release-group", "mb_release_group_id"),
                      ("artist", "mb_artist_id")):
        mid = mbid(cand.get(key))
        if not mid:
            continue
        g = _top_genre(http.get_json(f"{MB}/{kind}/{mid}", {"inc": "genres+tags", "fmt": "json"}))
        if g:
            return g
    return None


def acoustid_lookup(http: Http, path: str, key: str, fpcalc: str | None) -> list[dict]:
    if not key or not fpcalc or not is_safe_local_path(path) or not os.path.isfile(path):
        return []
    try:
        r = subprocess.run([fpcalc, "-json", os.path.abspath(path)], capture_output=True, stdin=subprocess.DEVNULL, timeout=120,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        fp = json.loads(r.stdout.decode("utf-8", "replace"))
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        raise OnlineError(f"fpcalc: {exc}") from exc
    data = http.get_json("https://api.acoustid.org/v2/lookup", {
        "client": key, "duration": int(fp.get("duration", 0)), "fingerprint": fp.get("fingerprint", ""),
        "meta": "recordings releasegroups", "format": "json",
    }, secret_params=("client",))   # the fingerprint is part of the cache key (hashed)
    out = []
    for res in (data or {}).get("results", []):
        for rec in res.get("recordings", []) or []:
            artists = rec.get("artists") or []
            rgs = rec.get("releasegroups") or []
            album = next((g for g in rgs if g.get("type") == "Album"), rgs[0] if rgs else {})
            out.append({
                "source": "acoustid", "score": float(res.get("score", 0)),
                "title": rec.get("title"),
                "artist": "".join(a.get("name", "") + a.get("joinphrase", "") for a in artists) or None,
                "album": album.get("title"), "mb_recording_id": rec.get("id"),
                "url": f"https://acoustid.org/track/{res.get('id')}",
                "extra": {"acoustid": res.get("id")},
            })
    return out


def discogs_search(http: Http, t: dict, token: str, limit: int = 5) -> list[dict]:
    if not token or not (t.get("title") or t.get("album")):
        return []
    params: dict[str, Any] = {"type": "release", "per_page": limit}
    if t.get("artist") or t.get("albumartist"):
        params["artist"] = t.get("albumartist") or t.get("artist")
    if t.get("album"):
        params["release_title"] = t["album"]
    elif t.get("title"):
        params["track"] = t["title"]
    # the token goes in the Authorization header, never in the URL
    data = http.get_json("https://api.discogs.com/database/search", params,
                         headers={"Authorization": f"Discogs token={token}"})
    out = []
    for i, r in enumerate((data or {}).get("results", [])):
        artist, _, album = (r.get("title") or "").partition(" - ")
        out.append({
            "source": "discogs", "score": max(0.3, 0.9 - i * 0.1),
            "title": None, "artist": None, "albumartist": artist.strip() or None,
            "album": album.strip() or None,
            "year": int(r["year"]) if str(r.get("year", "")).isdigit() else None,
            "genre": (r.get("genre") or [None])[0],
            "cover_url": r.get("cover_image"),
            "url": "https://www.discogs.com" + r["uri"] if r.get("uri") else None,
            "extra": {"styles": r.get("style"), "label": (r.get("label") or [None])[0],
                      "country": r.get("country"), "format": r.get("format"), "catno": r.get("catno")},
        })
    return out


def wikipedia_artist(http: Http, artist: str, lang: str = "en") -> dict | None:
    if not artist:
        return None
    lang = wiki_lang(lang)
    base = f"https://{lang}.wikipedia.org"
    data = http.get_json(f"{base}/w/api.php", {
        "action": "query", "list": "search", "format": "json", "srlimit": 3,
        "srsearch": f"{artist} music",
    })
    hits = (data or {}).get("query", {}).get("search", [])
    if not hits:
        return None
    title = hits[0]["title"]
    summary = http.get_json(f"{base}/api/rest_v1/page/summary/{quote(title.replace(' ', '_'), safe='')}")
    if not summary:
        return None
    return {
        "source": "wikipedia", "title": summary.get("title"),
        "description": summary.get("description"), "extract": summary.get("extract"),
        "url": summary.get("content_urls", {}).get("desktop", {}).get("page"),
        "image": (summary.get("thumbnail") or {}).get("source"),
        "language": lang,
    }
