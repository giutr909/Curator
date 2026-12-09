"""Export / import of Curator data as structured, human-readable documents.

Formats (all UTF-8):
* Library document (.json) — format "curator-library": every track with its
  metadata, technical data, analysis results and online findings. Schema:
  schemas/curator-library.schema.json. Can be restored or read by other programs.
* Plan document (.json) — format "curator-plan": a reviewed list of operations.
* Settings (.json) — the settings file itself.
* CSV — flat table for spreadsheets (read-only export).
"""

from __future__ import annotations

import csv
import json
import time
from pathlib import Path
from typing import Iterable

from curator import __version__
from curator.core import keystore, paths
from curator.core.db import TRACK_COLUMNS, Database
from curator.core.organizer import Plan
from curator.core.settings import Settings

LIBRARY_FORMAT = "curator-library"
PLAN_FORMAT = "curator-plan"
FORMAT_VERSION = 1

_GROUPS = {
    "file": ["path", "folder", "filename", "ext", "size", "mtime", "file_hash"],
    "audio": ["container", "codec", "lossless", "bitrate", "sample_rate", "bit_depth", "channels",
              "duration", "audio_hash"],
    "metadata": ["title", "artist", "albumartist", "album", "genre", "year", "track_no", "track_total",
                 "disc_no", "disc_total", "compilation", "isrc", "mb_recording_id", "mb_release_id",
                 "has_cover", "cover_hash"],
    "analysis": ["fingerprint", "fingerprint_kind", "spectral_cutoff_hz", "suspect_lossy",
                 "quality_score", "scanned_at", "error"],
}


def _track_doc(t: dict, include_waveform: bool) -> dict:
    doc = {g: {k: t.get(k) for k in cols} for g, cols in _GROUPS.items()}
    doc["tags"] = t.get("tags") or {}
    if include_waveform:
        doc["analysis"]["waveform"] = t.get("waveform")
    return doc


def export_library(db: Database, out: Path, include_waveform: bool = False,
                   track_ids: Iterable[int] | None = None) -> int:
    ids = set(track_ids) if track_ids is not None else None
    tracks = []
    for t in db.tracks():
        if ids is not None and t["id"] not in ids:
            continue
        doc = _track_doc(t, include_waveform)
        online = db.online(t["id"])
        if online:
            doc["online"] = online
        tracks.append(doc)
    data = {
        "format": LIBRARY_FORMAT,
        "version": FORMAT_VERSION,
        "generator": f"Curator {__version__}",
        "exported_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "track_count": len(tracks),
        "tracks": tracks,
    }
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return len(tracks)


def import_library(db: Database, src: Path) -> int:
    data = json.loads(src.read_text(encoding="utf-8"))
    if data.get("format") != LIBRARY_FORMAT:
        raise ValueError("not a Curator library document")
    if int(data.get("version", 0)) > FORMAT_VERSION:
        raise ValueError("document was written by a newer Curator")
    n = 0
    for doc in data.get("tracks", []):
        row: dict = {}
        for g in _GROUPS:
            row.update({k: v for k, v in (doc.get(g) or {}).items() if k in TRACK_COLUMNS})
        if "waveform" in (doc.get("analysis") or {}):
            row["waveform"] = doc["analysis"]["waveform"]
        row["tags"] = doc.get("tags") or {}
        if not paths.is_safe_local_path(row.get("path")):
            continue
        tid = db.upsert_track(row)
        for source, payload in (doc.get("online") or {}).items():
            db.set_online(tid, source, payload)
        n += 1
    return n


def export_csv(db: Database, out: Path) -> int:
    cols = [c for c in TRACK_COLUMNS if c not in ("tags", "waveform", "fingerprint")]
    n = 0
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(cols)
        for t in db.tracks(light=True):
            w.writerow(["" if t.get(c) is None else t.get(c) for c in cols])
            n += 1
    return n


def export_plan(plan: Plan, out: Path) -> None:
    data = {"format": PLAN_FORMAT, "version": FORMAT_VERSION, "generator": f"Curator {__version__}",
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "plan": plan.to_dict()}
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def import_plan(src: Path) -> Plan:
    data = json.loads(src.read_text(encoding="utf-8"))
    if data.get("format") != PLAN_FORMAT:
        raise ValueError("not a Curator plan document")
    return Plan.from_dict(data["plan"])


def export_settings(settings: Settings, out: Path, include_secrets: bool = False) -> None:
    import copy
    data = copy.deepcopy(settings.data)
    if not include_secrets:  # API keys stay on this computer
        for k in ("acoustid_key", "discogs_token"):
            data.get("online", {})[k] = ""
    data.pop("security", None)  # the PIN and its scope never leave this computer
    data.pop("tools", None)     # local executable paths never leave this computer
    out.write_text(json.dumps({"format": "curator-settings", "version": FORMAT_VERSION,
                               "settings": data}, indent=2, ensure_ascii=False), encoding="utf-8")


def import_settings(settings: Settings, src: Path) -> None:
    import copy
    data = json.loads(src.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("not a Curator settings document")
    payload = data.get("settings", data)
    if not isinstance(payload, dict):
        raise ValueError("not a Curator settings document")
    secrets = {k: settings.get(f"online.{k}") for k in ("acoustid_key", "discogs_token")}
    local_security = copy.deepcopy(settings.section("security"))
    local_tools = copy.deepcopy(settings.section("tools"))
    fresh = Settings(payload, settings.path)
    for k in keystore.SECRET_KEYS:       # a key encrypted on another account cannot be read here
        fresh.set(k, keystore.unprotect(fresh.get(k) or ""))
    # an imported file never touches local executables or the PIN / PIN scope
    fresh.data["security"] = local_security
    fresh.data["tools"] = local_tools
    for k, v in secrets.items():  # never overwrite local secrets with blanks
        if v and not fresh.get(f"online.{k}"):
            fresh.set(f"online.{k}", v)
    settings.data = fresh.data
