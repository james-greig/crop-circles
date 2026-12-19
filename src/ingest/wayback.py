"""Polite, cached access to the Internet Archive's Wayback Machine.

Every page is fetched at most once: bodies are cached outside the repo (see
CACHE_ROOT) and a manifest records what was fetched, from where and when.
Standard library only.
"""

import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

CACHE_ROOT = Path(os.environ.get(
    "CC_CACHE", Path.home() / "research" / "crop-circles-cache"))

USER_AGENT = "crop-circle-research/0.1 (private research; slow, cached fetches)"
DELAY_S = 3.5            # between network requests
BACKOFF_S = [30, 60, 120, 240, 480]
CDX = "https://web.archive.org/cdx/search/cdx"

_last_request = 0.0


def _wait():
    global _last_request
    gap = time.monotonic() - _last_request
    if gap < DELAY_S:
        time.sleep(DELAY_S - gap)
    _last_request = time.monotonic()


def quote_original(url):
    """Make an archived URL (which may contain spaces) safe to request."""
    return urllib.parse.quote(url, safe=":/?&=%#+,;@!$'()*~")


def http_get(url, timeout=90):
    """GET with rate limit and backoff on 429/5xx/network errors.

    Returns (status, body_bytes). A 404 or other 4xx is returned, not raised.
    """
    for attempt, pause in enumerate([0] + BACKOFF_S):
        if pause:
            time.sleep(pause)
        _wait()
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                continue
            return e.code, e.read() or b""
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
            continue
    return -1, b""


def cdx(url, match_type="prefix", status_200=True, extra=None):
    """Query the CDX index. Returns a list of dicts."""
    params = {
        "url": url,
        "matchType": match_type,
        "output": "json",
        "fl": "timestamp,original,mimetype,statuscode,digest",
    }
    if status_200:
        params["filter"] = "statuscode:200"
    params.update(extra or {})
    status, body = http_get(CDX + "?" + urllib.parse.urlencode(params), timeout=300)
    if status != 200:
        raise RuntimeError(f"CDX query failed ({status}) for {url}")
    rows = json.loads(body.decode("utf-8") or "[]")
    if not rows:
        return []
    header = rows[0]
    return [dict(zip(header, r)) for r in rows[1:]]


class Cache:
    """Raw page cache for one source, outside the repo."""

    def __init__(self, source):
        self.dir = CACHE_ROOT / source
        self.raw = self.dir / "raw"
        self.raw.mkdir(parents=True, exist_ok=True)
        self.manifest_path = self.dir / "manifest.jsonl"
        self.manifest = {}
        if self.manifest_path.exists():
            for line in self.manifest_path.read_text().splitlines():
                rec = json.loads(line)
                self.manifest[rec["key"]] = rec

    @staticmethod
    def key(timestamp, original):
        return hashlib.sha1(f"{timestamp} {original}".encode()).hexdigest()

    def get_live(self, url, refresh=False):
        """Return (manifest record, body bytes) for a page on a live site.

        Fetched once and cached; refresh=True fetches again (e.g. an index
        file that changes), keeping the earlier copy in the cache.
        """
        k = hashlib.sha1(f"live {url}".encode()).hexdigest()
        rec = self.manifest.get(k)
        if rec is not None and not refresh:
            body = (self.dir / rec["path"]).read_bytes() if rec.get("path") else b""
            return rec, body
        status, body = http_get(url)
        fetched_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        rec = {"key": k, "url": url, "status": status, "bytes": len(body),
               "fetched_at": fetched_at, "path": None}
        if status == 200 and body:
            stamp = fetched_at[:10] if refresh else ""
            path = self.raw / f"{k}{'-' + stamp if stamp else ''}.html"
            path.write_bytes(body)
            rec["path"] = str(path.relative_to(self.dir))
        with self.manifest_path.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        self.manifest[k] = rec
        return rec, body

    def get(self, timestamp, original):
        """Return (manifest record, body bytes), fetching only if not cached."""
        k = self.key(timestamp, original)
        rec = self.manifest.get(k)
        if rec is not None:
            body = b""
            if rec.get("path"):
                body = (self.dir / rec["path"]).read_bytes()
            return rec, body
        wb_url = f"https://web.archive.org/web/{timestamp}id_/{quote_original(original)}"
        status, body = http_get(wb_url)
        rec = {
            "key": k,
            "timestamp": timestamp,
            "original": original,
            "wayback_url": f"https://web.archive.org/web/{timestamp}/{original}",
            "status": status,
            "bytes": len(body),
            "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "path": None,
        }
        if status == 200 and body:
            path = self.raw / f"{k}.html"
            path.write_bytes(body)
            rec["path"] = str(path.relative_to(self.dir))
        with self.manifest_path.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        self.manifest[k] = rec
        return rec, body
