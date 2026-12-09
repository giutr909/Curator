"""HTTP client shared by all sources: per-host rate limit, on-disk cache,
identification of the application (never of the user).

Security: only HTTPS, with certificate verification, and only to the trusted
servers of the supported sources (redirects included); answers are size
limited; keys and tokens are removed from every error message."""

from __future__ import annotations

import hashlib
import json
import threading
import time
from typing import Any
from urllib.parse import urlencode, urlparse

import requests

from curator import USER_AGENT
from curator.core.db import Database
from curator.core.keystore import redact

# minimum seconds between requests to the same host (services' published limits)
RATE = {
    "musicbrainz.org": 1.1,
    "api.acoustid.org": 0.34,
    "api.discogs.com": 1.05,
    "coverartarchive.org": 0.2,
}


# servers Curator may talk to: the sources themselves and the hosts they
# redirect cover images to; any sub-domain of these is accepted
TRUSTED_HOSTS = (
    "musicbrainz.org", "acoustid.org", "discogs.com", "coverartarchive.org",
    "archive.org", "wikipedia.org", "wikimedia.org",
)
MAX_JSON = 8 * 1024 * 1024         # bytes
MAX_IMAGE = 20 * 1024 * 1024


class OnlineError(RuntimeError):
    pass


def trusted(url: str) -> bool:
    u = urlparse(url)
    host = (u.hostname or "").lower().rstrip(".")
    return u.scheme == "https" and any(host == h or host.endswith("." + h) for h in TRUSTED_HOSTS)


def _check_redirect(r: requests.Response, *args, **kwargs) -> None:
    """Response hook: runs before a redirect is followed."""
    if r.is_redirect:
        target = requests.compat.urljoin(r.url, r.headers.get("location", ""))
        if not trusted(target):
            r.close()
            raise OnlineError(f"{urlparse(r.url).hostname}: redirect to an untrusted address refused")


def _read(r: requests.Response, limit: int) -> bytes:
    size = r.headers.get("content-length")
    if size and size.isdigit() and int(size) > limit:
        raise OnlineError(f"{urlparse(r.url).hostname}: answer too large")
    buf = bytearray()
    for chunk in r.iter_content(65536):
        buf += chunk
        if len(buf) > limit:
            raise OnlineError(f"{urlparse(r.url).hostname}: answer too large")
    return bytes(buf)


class Http:
    def __init__(self, db: Database | None, cache_days: float = 30, timeout: float = 15):
        self.db = db
        self.cache_s = cache_days * 86400
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self.session.verify = True                       # certificates always checked
        self.session.max_redirects = 5
        self.session.hooks["response"].append(_check_redirect)
        self._last: dict[str, float] = {}
        self._lock = threading.Lock()

    def _wait(self, host: str) -> None:
        gap = RATE.get(host, 0.2)
        with self._lock:
            now = time.monotonic()
            wait = self._last.get(host, 0) + gap - now
            if wait > 0:
                time.sleep(wait)
            self._last[host] = time.monotonic()

    def _key(self, url: str, params: dict | None, secret_params: tuple[str, ...]) -> str:
        p = {k: v for k, v in (params or {}).items() if k not in secret_params}
        return hashlib.sha1((url + "?" + urlencode(sorted(p.items()))).encode()).hexdigest()

    def get_json(self, url: str, params: dict | None = None, headers: dict | None = None,
                 secret_params: tuple[str, ...] = ("token", "client")) -> Any:
        key = self._key(url, params, secret_params)
        if self.db is not None:
            rows = self.db.query("SELECT fetched_at, status, body FROM http_cache WHERE key=?", (key,))
            if rows and time.time() - rows[0]["fetched_at"] < self.cache_s:
                if rows[0]["status"] == 404:
                    return None
                return json.loads(rows[0]["body"])
        host = urlparse(url).hostname or ""
        if not trusted(url):
            raise OnlineError(f"{host or url[:40]}: untrusted or insecure address refused")
        for attempt in range(3):
            self._wait(host)
            try:
                with self.session.get(url, params=params, headers=headers, timeout=self.timeout,
                                      stream=True) as r:
                    if r.status_code in (429, 503):
                        time.sleep(2 + 2 * attempt)
                        continue
                    if r.status_code == 404:
                        self._store(key, 404, "null")
                        return None
                    if r.status_code >= 400:
                        raise OnlineError(f"{host}: HTTP {r.status_code}")
                    body = _read(r, MAX_JSON)
            except requests.RequestException as exc:
                if attempt == 2:
                    raise OnlineError(redact(f"{host}: {type(exc).__name__}: {exc}")) from None
                time.sleep(1 + attempt)
                continue
            try:
                data = json.loads(body)
            except ValueError:
                raise OnlineError(f"{host}: invalid answer") from None
            self._store(key, 200, json.dumps(data))
            return data
        raise OnlineError(f"{host}: rate limited")

    def get_bytes(self, url: str) -> bytes | None:
        """Cover images only: image content types, limited size."""
        host = urlparse(url).hostname or ""
        if not trusted(url):
            raise OnlineError(f"{host or url[:40]}: untrusted or insecure address refused")
        self._wait(host)
        try:
            with self.session.get(url, timeout=self.timeout * 2, allow_redirects=True, stream=True) as r:
                if r.status_code == 404:
                    return None
                if r.status_code >= 400:
                    raise OnlineError(f"{host}: HTTP {r.status_code}")
                if not r.headers.get("content-type", "").lower().startswith("image/"):
                    raise OnlineError(f"{host}: not an image")
                return _read(r, MAX_IMAGE)
        except requests.RequestException as exc:
            raise OnlineError(redact(f"{host}: {type(exc).__name__}: {exc}")) from None

    def _store(self, key: str, status: int, body: str) -> None:
        if self.db is not None:
            self.db.execute("INSERT OR REPLACE INTO http_cache(key, fetched_at, status, body) VALUES (?,?,?,?)",
                            (key, time.time(), status, body))
