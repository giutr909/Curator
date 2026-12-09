"""SQLite catalogue of the analysed library.

SQLite is the working store (fast queries, transactional, one file). The
portable, human-readable form is the JSON document in exchange.py.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import weakref
import time
from pathlib import Path
from typing import Any, Iterable, Iterator

SCHEMA_VERSION = 2

TRACK_COLUMNS = [
    "path", "folder", "filename", "ext", "size", "mtime", "file_hash", "audio_hash",
    "container", "codec", "lossless", "bitrate", "sample_rate", "bit_depth", "channels",
    "duration", "title", "artist", "albumartist", "album", "genre", "year", "track_no",
    "track_total", "disc_no", "disc_total", "compilation", "isrc", "mb_recording_id",
    "mb_release_id", "has_cover", "cover_hash", "tags", "fingerprint", "fingerprint_kind",
    "waveform", "spectral_cutoff_hz", "suspect_lossy", "quality_score", "scanned_at", "error",
    "subgenre", "spectral_steep_db", "corrupt", "decode_warnings",
]

# columns added after schema 1: (name, SQL type)
_MIGRATIONS = [("subgenre", "TEXT"), ("spectral_steep_db", "REAL"), ("corrupt", "INTEGER"),
               ("decode_warnings", "TEXT")]

_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS tracks (
    id INTEGER PRIMARY KEY,
    path TEXT NOT NULL UNIQUE,
    folder TEXT, filename TEXT, ext TEXT,
    size INTEGER, mtime REAL,
    file_hash TEXT, audio_hash TEXT,
    container TEXT, codec TEXT, lossless INTEGER,
    bitrate INTEGER, sample_rate INTEGER, bit_depth INTEGER, channels INTEGER,
    duration REAL,
    title TEXT, artist TEXT, albumartist TEXT, album TEXT, genre TEXT, year INTEGER,
    track_no INTEGER, track_total INTEGER, disc_no INTEGER, disc_total INTEGER,
    compilation INTEGER, isrc TEXT, mb_recording_id TEXT, mb_release_id TEXT,
    has_cover INTEGER, cover_hash TEXT,
    tags TEXT,
    fingerprint TEXT, fingerprint_kind TEXT,
    waveform TEXT,
    spectral_cutoff_hz REAL, suspect_lossy INTEGER,
    quality_score REAL,
    scanned_at REAL, error TEXT
);
CREATE INDEX IF NOT EXISTS ix_tracks_file_hash ON tracks(file_hash);
CREATE INDEX IF NOT EXISTS ix_tracks_audio_hash ON tracks(audio_hash);
CREATE INDEX IF NOT EXISTS ix_tracks_folder ON tracks(folder);
CREATE INDEX IF NOT EXISTS ix_tracks_artist ON tracks(artist);
CREATE TABLE IF NOT EXISTS online (
    track_id INTEGER NOT NULL REFERENCES tracks(id) ON DELETE CASCADE,
    source TEXT NOT NULL,
    fetched_at REAL,
    data TEXT,
    PRIMARY KEY (track_id, source)
);
CREATE TABLE IF NOT EXISTS http_cache (
    key TEXT PRIMARY KEY, fetched_at REAL, status INTEGER, body TEXT
);
CREATE TABLE IF NOT EXISTS journal (
    id INTEGER PRIMARY KEY,
    batch TEXT NOT NULL,
    at REAL NOT NULL,
    action TEXT NOT NULL,
    src TEXT, dst TEXT,
    status TEXT NOT NULL,
    detail TEXT
);
CREATE INDEX IF NOT EXISTS ix_journal_batch ON journal(batch);
CREATE TABLE IF NOT EXISTS issues (
    id INTEGER PRIMARY KEY,
    path TEXT NOT NULL,
    kind TEXT NOT NULL,            -- corrupt | unreadable | decode_warnings | tags
    message TEXT,
    first_seen REAL NOT NULL,
    last_seen REAL NOT NULL,
    resolved_at REAL,
    UNIQUE (path, kind)
);
"""

JSON_COLUMNS = {"tags", "waveform"}


class _Conn(sqlite3.Connection):
    """A subclass only so that connections can be tracked with weak references:
    a worker thread's connection closes by itself when the thread ends."""


class Database:
    """SQLite catalogue shared by the GUI and worker threads.

    Every thread gets its own connection: in WAL mode readers never wait for a
    writer, so the interface stays responsive while an analysis or a plan is
    writing. Writes are serialised by ``_wlock`` (one writer at a time is all
    SQLite allows anyway) and each batch is committed as soon as it is done,
    so a crash loses at most the batch in progress.
    """

    def __init__(self, path: Path | str):
        self.path = str(path)
        self._wlock = threading.RLock()
        self._lock = self._wlock           # kept for older callers
        self._local = threading.local()
        self._all: weakref.WeakSet = weakref.WeakSet()
        self._all_lock = threading.Lock()
        self._closed = False
        c = self.conn
        c.execute("PRAGMA journal_mode=WAL")
        with self._wlock:
            c.executescript(_SCHEMA)
            have = {r[1] for r in c.execute("PRAGMA table_info(tracks)")}
            for name, typ in _MIGRATIONS:
                if name not in have:
                    c.execute(f"ALTER TABLE tracks ADD COLUMN {name} {typ}")
            c.execute("INSERT OR IGNORE INTO meta(key, value) VALUES ('schema_version', ?)", (str(SCHEMA_VERSION),))

    def _connect(self) -> sqlite3.Connection:
        c = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None, timeout=30,
                            factory=_Conn)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA busy_timeout=30000")
        c.execute("PRAGMA foreign_keys=ON")
        # NORMAL in WAL mode: a committed batch survives a crash of the program
        c.execute("PRAGMA synchronous=NORMAL")
        c.execute("PRAGMA cache_size=-32768")    # 32 MB page cache per connection
        return c

    @property
    def conn(self) -> sqlite3.Connection:
        c = getattr(self._local, "conn", None)
        if c is None:
            if self._closed:
                raise sqlite3.ProgrammingError("database is closed")
            c = self._local.conn = self._connect()
            with self._all_lock:
                self._all.add(c)
        return c

    def release_thread(self) -> None:
        """Close the calling thread's connection (worker threads, when done)."""
        c = getattr(self._local, "conn", None)
        if c is not None:
            self._local.conn = None
            with self._all_lock:
                self._all.discard(c)
            c.close()

    def close(self) -> None:
        with self._wlock:
            self._closed = True
            try:
                self.conn.execute("PRAGMA wal_checkpoint(PASSIVE)")
            except sqlite3.Error:
                pass
            with self._all_lock:
                for c in list(self._all):
                    try:
                        c.close()
                    except sqlite3.Error:
                        pass
                self._all.clear()
            self._local = threading.local()

    # -- generic ---------------------------------------------------------
    def execute(self, sql: str, params: Iterable[Any] = ()) -> sqlite3.Cursor:
        with self._wlock:
            return self.conn.execute(sql, tuple(params))

    def query(self, sql: str, params: Iterable[Any] = ()) -> list[sqlite3.Row]:
        """Reads never take the write lock."""
        return self.conn.execute(sql, tuple(params)).fetchall()

    def transaction(self):
        db = self

        class _Tx:
            def __enter__(self):
                db._wlock.acquire()
                try:
                    db.conn.execute("BEGIN IMMEDIATE")
                except BaseException:
                    db._wlock.release()
                    raise
                return db

            def __exit__(self, exc_type, *_):
                try:
                    db.conn.execute("ROLLBACK" if exc_type else "COMMIT")
                finally:
                    db._wlock.release()

        return _Tx()

    # -- tracks ----------------------------------------------------------
    @staticmethod
    def _encode(row: dict) -> dict:
        out = {}
        for k in TRACK_COLUMNS:
            if k in row:
                v = row[k]
                if k in JSON_COLUMNS and v is not None and not isinstance(v, str):
                    v = json.dumps(v, ensure_ascii=False)
                elif isinstance(v, bool):
                    v = int(v)
                out[k] = v
        return out

    @staticmethod
    def decode(row: sqlite3.Row | dict | None) -> dict | None:
        if row is None:
            return None
        d = dict(row)
        for k in JSON_COLUMNS:
            if d.get(k):
                try:
                    d[k] = json.loads(d[k])
                except ValueError:
                    pass
        return d

    def upsert_track(self, row: dict) -> int:
        enc = self._encode(row)
        enc.setdefault("scanned_at", time.time())
        cols = ", ".join(enc)
        marks = ", ".join("?" for _ in enc)
        updates = ", ".join(f"{c}=excluded.{c}" for c in enc if c != "path")
        sql = f"INSERT INTO tracks ({cols}) VALUES ({marks}) ON CONFLICT(path) DO UPDATE SET {updates}"
        with self._lock:
            self.conn.execute(sql, tuple(enc.values()))
            return self.conn.execute("SELECT id FROM tracks WHERE path=?", (enc["path"],)).fetchone()[0]

    def update_track(self, track_id: int, **fields: Any) -> None:
        enc = self._encode(fields)
        if not enc:
            return
        sets = ", ".join(f"{c}=?" for c in enc)
        self.execute(f"UPDATE tracks SET {sets} WHERE id=?", [*enc.values(), track_id])

    def track(self, track_id: int) -> dict | None:
        rows = self.query("SELECT * FROM tracks WHERE id=?", (track_id,))
        return self.decode(rows[0]) if rows else None

    def track_by_path(self, path: str) -> dict | None:
        rows = self.query("SELECT * FROM tracks WHERE path=?", (path,))
        return self.decode(rows[0]) if rows else None

    def tracks(self, where: str = "", params: Iterable[Any] = (), light: bool = False) -> Iterator[dict]:
        cols = "*"
        if light:
            cols = ", ".join(["id"] + [c for c in TRACK_COLUMNS if c not in ("waveform", "tags")])
        sql = f"SELECT {cols} FROM tracks" + (f" WHERE {where}" if where else "") + " ORDER BY path"
        for row in self.query(sql, params):
            yield self.decode(row)

    def scan_state(self) -> dict[str, tuple[int, float]]:
        return {r["path"]: (r["size"], r["mtime"]) for r in self.query("SELECT path, size, mtime FROM tracks")}

    def remove_paths(self, paths: Iterable[str]) -> None:
        with self.transaction():
            for p in paths:
                self.conn.execute("DELETE FROM tracks WHERE path=?", (p,))

    def move_path(self, old: str, new: str) -> None:
        p = Path(new)
        self.execute(
            "UPDATE tracks SET path=?, folder=?, filename=?, ext=? WHERE path=?",
            (new, str(p.parent), p.name, p.suffix.lower(), old),
        )

    def count(self) -> int:
        return self.query("SELECT COUNT(*) FROM tracks")[0][0]

    # -- online ----------------------------------------------------------
    def set_online(self, track_id: int, source: str, data: Any) -> None:
        self.execute(
            "INSERT OR REPLACE INTO online(track_id, source, fetched_at, data) VALUES (?,?,?,?)",
            (track_id, source, time.time(), json.dumps(data, ensure_ascii=False)),
        )

    def online(self, track_id: int) -> dict[str, Any]:
        rows = self.query("SELECT source, data FROM online WHERE track_id=?", (track_id,))
        return {r["source"]: json.loads(r["data"]) for r in rows}

    # -- issues (history of corrupt / unreadable files) --------------------
    def record_issue(self, path: str, kind: str, message: str) -> None:
        now = time.time()
        self.execute(
            "INSERT INTO issues(path, kind, message, first_seen, last_seen, resolved_at) VALUES (?,?,?,?,?,NULL) "
            "ON CONFLICT(path, kind) DO UPDATE SET message=excluded.message, last_seen=excluded.last_seen, "
            "resolved_at=NULL",
            (path, kind, message[:2000], now, now),
        )

    def resolve_issues(self, path: str, keep_kinds: Iterable[str] = ()) -> None:
        keep = list(keep_kinds)
        marks = ",".join("?" for _ in keep) or "''"
        self.execute(f"UPDATE issues SET resolved_at=? WHERE path=? AND resolved_at IS NULL AND kind NOT IN ({marks})",
                     (time.time(), path, *keep))

    def issues(self, include_resolved: bool = True) -> list[dict]:
        sql = "SELECT * FROM issues" + ("" if include_resolved else " WHERE resolved_at IS NULL")
        return [dict(r) for r in self.query(sql + " ORDER BY last_seen DESC")]

    def clear_resolved_issues(self) -> None:
        self.execute("DELETE FROM issues WHERE resolved_at IS NOT NULL")

    # -- journal ---------------------------------------------------------
    def log(self, batch: str, action: str, src: str | None, dst: str | None,
            status: str, detail: Any = None) -> None:
        self.execute(
            "INSERT INTO journal(batch, at, action, src, dst, status, detail) VALUES (?,?,?,?,?,?,?)",
            (batch, time.time(), action, src, dst, status,
             json.dumps(detail, ensure_ascii=False) if detail is not None else None),
        )

    def journal(self, batch: str | None = None) -> list[dict]:
        if batch:
            rows = self.query("SELECT * FROM journal WHERE batch=? ORDER BY id", (batch,))
        else:
            rows = self.query("SELECT * FROM journal ORDER BY id DESC LIMIT 5000")
        return [dict(r) for r in rows]

    def batches(self) -> list[dict]:
        rows = self.query(
            "SELECT batch, MIN(at) AS at, COUNT(*) AS n, GROUP_CONCAT(DISTINCT action) AS actions "
            "FROM journal GROUP BY batch ORDER BY at DESC"
        )
        return [dict(r) for r in rows]
