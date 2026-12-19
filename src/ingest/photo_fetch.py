"""Download the archive photos listed in data/index/photos.csv into the cache.

    python3 src/ingest/photo_fetch.py fetch              # everything not yet fetched
    python3 src/ingest/photo_fetch.py fetch --limit 30   # try a few first
    python3 src/ingest/photo_fetch.py fetch --retry      # also retry earlier failures
    python3 src/ingest/photo_fetch.py status

Photos go to <cache>/photos/files/<sha1 of URL>.<ext>, outside the repo, and
are never committed or served (they belong to their photographers). The
cache's manifest.jsonl has one line per URL: HTTP status, outcome, whether
it came from the live site or the Wayback Machine, size, image type,
width and height, sha256 and when. local_path(url) finds a fetched photo.

Order: every formation's first photo before any formation's second, and so
on, so coverage grows evenly and a run stopped early is still useful.

Politeness: one worker per site (hosts of one owner share a worker, see
site_key), DELAY_S between its requests, robots.txt obeyed (and its
Crawl-delay where longer), backoff on 429 and 5xx. When the live copy is
gone (4xx, no such host, or not an image) the Wayback Machine's copy is
tried, through its own single worker.

The run stops when free disk space falls below MIN_FREE_GB.

Holdout formations are fetched too: the cache already holds their pages, and
the seal applies to tracing and analysis (docs/analysis.md), not to the cache.
"""

import argparse
import csv
import hashlib
import json
import queue
import shutil
import struct
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wayback import CACHE_ROOT, USER_AGENT, quote_original  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
PHOTOS_CSV = REPO / "data" / "index" / "photos.csv"
DIR = CACHE_ROOT / "photos"
FILES = DIR / "files"
MANIFEST = DIR / "manifest.jsonl"

DELAY_S = 3.5             # between requests to one site
BACKOFF_S = [30, 60, 120, 240]
TIMEOUT_S = 90
MAX_BYTES = 40_000_000    # larger than any photo: something else, not kept
MIN_FREE_GB = 8
WAYBACK = "web.archive.org"

# hosts run by one owner share a worker (and so a rate limit)
SAME_OWNER = {"cropcirclearchives.co.uk": "cropcircleconnector.com"}
SECOND_LEVEL = {"co.uk", "org.uk", "ac.uk", "net.uk", "me.uk", "com.au", "co.nz", "co.za"}

EXT = {"jpeg": ".jpg", "png": ".png", "gif": ".gif", "webp": ".webp", "tiff": ".tif", "bmp": ".bmp"}


# ---------------------------------------------------------------- pure helpers

def site_key(url):
    """The site a URL belongs to, for rate limiting: its registrable domain, owners merged."""
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    labels = host.split(".")
    n = 3 if ".".join(labels[-2:]) in SECOND_LEVEL else 2
    site = ".".join(labels[-n:])
    return SAME_OWNER.get(site, site)


def file_key(url):
    return hashlib.sha1(url.encode()).hexdigest()


def sniff(body):
    """Image type from the first bytes, or None if this is not an image."""
    if body[:3] == b"\xff\xd8\xff":
        return "jpeg"
    if body[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if body[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if body[:4] == b"RIFF" and body[8:12] == b"WEBP":
        return "webp"
    if body[:4] in (b"II*\x00", b"MM\x00*"):
        return "tiff"
    if body[:2] == b"BM" and len(body) > 26:
        return "bmp"
    return None


def dimensions(body, kind):
    """(width, height) in pixels for JPEG, PNG and GIF; (None, None) otherwise."""
    try:
        if kind == "png":
            return struct.unpack(">II", body[16:24])
        if kind == "gif":
            return struct.unpack("<HH", body[6:10])
        if kind == "jpeg":
            i = 2
            while i + 9 < len(body):
                if body[i] != 0xFF:
                    i += 1
                    continue
                marker = body[i + 1]
                if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7 or marker == 0xFF:
                    i += 1 if marker == 0xFF else 2
                    continue
                length = struct.unpack(">H", body[i + 2:i + 4])[0]
                if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                    h, w = struct.unpack(">HH", body[i + 5:i + 9])
                    return w, h
                i += 2 + length
    except struct.error:
        pass
    return None, None


def plan(rows):
    """Unique photo URLs in fetch order: every formation's 1st photo, then every 2nd, ..."""
    rank, order, seen_in = {}, {}, {}
    for r in rows:
        f, url = r["formation_id"], r["photo_url"]
        if not url:
            continue
        order.setdefault(f, len(order))
        k = seen_in.setdefault(f, [])
        if url in k:
            continue
        k.append(url)
        key = (len(k) - 1, order[f])
        if url not in rank or key < rank[url]:
            rank[url] = key
    return sorted(rank, key=rank.get)


def wayback_url(url):
    """The Wayback Machine's raw copy nearest to the present (it redirects to the capture)."""
    return f"https://{WAYBACK}/web/2id_/{quote_original(url)}"


# ---------------------------------------------------------------- the cache

def read_manifest():
    out = {}
    if MANIFEST.exists():
        for line in MANIFEST.read_text().splitlines():
            if line.strip():
                rec = json.loads(line)
                out[rec["url"]] = rec
    return out


def local_path(url, manifest=None):
    """Path of the fetched photo for a URL, or None."""
    rec = (manifest if manifest is not None else read_manifest()).get(url)
    return DIR / rec["path"] if rec and rec.get("path") else None


def free_gb():
    return shutil.disk_usage(DIR).free / 1e9


class Fetcher:
    def __init__(self, delay=DELAY_S, log=print):
        self.delay = delay
        self.log = log
        self.lock = threading.Lock()
        self.manifest = read_manifest()
        self.robots = {}
        self.stop = threading.Event()
        self.counts = {}
        self.started = time.monotonic()
        self.wayback_q = queue.Queue()

    # --- network
    def _get(self, url, pacer):
        """GET with the site's pacing and backoff. Returns (status, body, final URL)."""
        for pause in [0] + BACKOFF_S:
            if self.stop.is_set():
                return -2, b"", url
            if pause:
                time.sleep(pause)
            pacer()
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            try:
                with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
                    body = r.read(MAX_BYTES + 1)
                    return r.status, body, r.geturl()
            except urllib.error.HTTPError as e:
                if e.code == 429 or e.code >= 500:
                    continue
                return e.code, b"", url
            except urllib.error.URLError as e:
                if "Name or service not known" in str(e.reason) or "nodename nor servname" in str(e.reason):
                    return -3, b"", url          # host gone: no point retrying
                continue
            except (TimeoutError, ConnectionError, OSError, ValueError):
                continue
        return -1, b"", url

    def _robots(self, url):
        """(allowed, crawl delay) for this URL under its host's robots.txt."""
        parts = urllib.parse.urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        with self.lock:
            rp = self.robots.get(origin)
        if rp is None:
            rp = urllib.robotparser.RobotFileParser()
            try:
                req = urllib.request.Request(origin + "/robots.txt", headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=30) as r:
                    rp.parse(r.read(500_000).decode("utf-8", "replace").splitlines())
            except urllib.error.HTTPError as e:
                if e.code in (401, 403):
                    rp.disallow_all = True
                else:
                    rp.allow_all = True
            except Exception:
                rp.allow_all = True              # unreachable: the photo fetch will fail on its own
            with self.lock:
                self.robots[origin] = rp
        ok = rp.can_fetch(USER_AGENT, url)
        delay = rp.crawl_delay(USER_AGENT) or 0
        return ok, float(delay)

    # --- recording
    def _record(self, url, status, outcome, via, body=b"", kind=None):
        rec = {"url": url, "status": status, "outcome": outcome, "via": via, "bytes": len(body),
               "type": kind, "width": None, "height": None, "sha256": None,
               "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "path": None}
        if outcome == "ok":
            w, h = dimensions(body, kind)
            rel = f"files/{file_key(url)}{EXT[kind]}"
            (DIR / rel).write_bytes(body)
            rec.update(width=w, height=h, sha256=hashlib.sha256(body).hexdigest(), path=rel)
        with self.lock:
            with MANIFEST.open("a") as f:
                f.write(json.dumps(rec) + "\n")
            self.manifest[url] = rec
            key = f"{outcome}/{via}" if outcome == "ok" else outcome
            self.counts[key] = self.counts.get(key, 0) + 1
            done = sum(self.counts.values())
        if done % 100 == 0:
            self._progress(done)
        if outcome == "ok" and free_gb() < MIN_FREE_GB:
            if not self.stop.is_set():
                self.log(f"stopping: under {MIN_FREE_GB} GB of disk free")
            self.stop.set()

    def _progress(self, done):
        mins = (time.monotonic() - self.started) / 60
        rate = done / mins if mins else 0
        left = self.total - done
        eta = f", about {left / rate / 60:.1f} h left" if rate else ""
        size = sum(r["bytes"] for r in self.manifest.values() if r.get("path")) / 1e9
        self.log(f"{done}/{self.total} this run ({rate:.0f}/min{eta}); {self.counts}; "
                 f"cache {size:.1f} GB, {free_gb():.0f} GB free", flush=True)

    @staticmethod
    def _outcome(status, body):
        if status == 200 and body:
            if len(body) > MAX_BYTES:
                return "too_big", None
            kind = sniff(body)
            return ("ok", kind) if kind else ("not_image", None)
        return ("missing" if 400 <= status < 500 or status == -3 else "error"), None

    # --- workers
    def _pacer(self, min_delay):
        state = {"last": 0.0, "delay": min_delay}

        def pace():
            gap = time.monotonic() - state["last"]
            if gap < state["delay"]:
                time.sleep(state["delay"] - gap)
            state["last"] = time.monotonic()
        return pace, state

    def _site_worker(self, urls):
        pace, state = self._pacer(self.delay)
        for url in urls:
            if self.stop.is_set():
                return
            allowed, crawl_delay = self._robots(url)
            if not allowed:
                self._record(url, None, "robots", "live")
                continue
            state["delay"] = max(self.delay, crawl_delay)
            status, body, _ = self._get(quote_original(url), pace)
            if status == -2:
                return
            outcome, kind = self._outcome(status, body)
            if outcome == "ok":
                self._record(url, status, outcome, "live", body, kind)
            elif outcome in ("missing", "not_image"):
                self.wayback_q.put((url, status, outcome))
            else:
                self._record(url, status, outcome, "live")

    def _wayback_worker(self):
        pace, _ = self._pacer(self.delay)
        while True:
            item = self.wayback_q.get()
            if item is None:
                return
            url, live_status, live_outcome = item
            if self.stop.is_set():
                continue                          # left unrecorded: tried again next run
            status, body, _ = self._get(wayback_url(url), pace)
            if status == -2:
                continue
            outcome, kind = self._outcome(status, body)
            if outcome == "ok":
                self._record(url, status, "ok", "wayback", body, kind)
            else:
                self._record(url, live_status, live_outcome, "live")

    def run(self, urls):
        FILES.mkdir(parents=True, exist_ok=True)
        self.total = len(urls)
        by_site = {}
        for u in urls:
            by_site.setdefault(site_key(u), []).append(u)
        self.log(f"fetching {len(urls)} photos from {len(by_site)} sites "
                 f"(largest: {max((len(v) for v in by_site.values()), default=0)}); "
                 f"{free_gb():.0f} GB free", flush=True)
        wb = threading.Thread(target=self._wayback_worker, daemon=True)
        wb.start()
        workers = [threading.Thread(target=self._site_worker, args=(v,), daemon=True, name=k)
                   for k, v in by_site.items()]
        for t in workers:
            t.start()
        try:
            for t in workers:
                while t.is_alive():
                    t.join(1)
        except KeyboardInterrupt:
            self.log("stopping (Ctrl-C)")
            self.stop.set()
        self.wayback_q.put(None)
        while wb.is_alive():
            wb.join(1)
        self._progress(sum(self.counts.values()))
        return self.counts


# ---------------------------------------------------------------- commands

def todo(retry=False, limit=None):
    with PHOTOS_CSV.open(newline="") as f:
        urls = plan(csv.DictReader(f))
    done = read_manifest()
    keep = []
    for u in urls:
        rec = done.get(u)
        if rec is None or (retry and rec["outcome"] in ("error", "missing", "not_image")):
            keep.append(u)
    return keep[:limit] if limit else keep


def status():
    with PHOTOS_CSV.open(newline="") as f:
        rows = list(csv.DictReader(f))
    urls = plan(rows)
    m = read_manifest()
    by = {}
    for u in urls:
        rec = m.get(u)
        key = "not yet" if rec is None else (f"ok ({rec['via']})" if rec["outcome"] == "ok" else rec["outcome"])
        by[key] = by.get(key, 0) + 1
    ok_urls = {u for u in urls if m.get(u, {}).get("outcome") == "ok"}
    formations = {r["formation_id"] for r in rows}
    covered = {r["formation_id"] for r in rows if r["photo_url"] in ok_urls}
    size = sum(m[u]["bytes"] for u in ok_urls) / 1e9
    contents = {m[u]["sha256"] for u in ok_urls}
    print(f"photos: {len(urls)} unique URLs; " + ", ".join(f"{k} {v}" for k, v in sorted(by.items())))
    print(f"distinct images: {len(contents)} (the rest repeat one, e.g. a stock diagram of a plain circle)")
    print(f"formations with at least one photo: {len(covered)} of {len(formations)}")
    print(f"cache: {size:.2f} GB in {FILES}; {free_gb() if DIR.exists() else 0:.0f} GB free")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["fetch", "status"])
    ap.add_argument("--limit", type=int)
    ap.add_argument("--retry", action="store_true", help="retry URLs that failed before")
    a = ap.parse_args()
    if a.command == "status":
        status()
        return
    DIR.mkdir(parents=True, exist_ok=True)
    urls = todo(a.retry, a.limit)
    if not urls:
        print("nothing to fetch")
        return
    Fetcher().run(urls)


if __name__ == "__main__":
    main()
