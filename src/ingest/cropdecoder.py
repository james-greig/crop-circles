"""Collect Crop Decoder (cropdecoder.com), the largest crop-formation aggregator.

    python3 src/ingest/cropdecoder.py crawl    # index file + one page per formation
    python3 src/ingest/cropdecoder.py status

robots.txt (checked 2026-12-19) allows everything except /api/. The map's own
data file, /data/index.json, holds every formation's core fields in one
request. Each formation page adds reference codes (Lucy Pringle's are
Vigay's ICCDB IDs), every photo URL with its photographer, and links to each
source archive's report. Raw files stay in the cache outside the repo.
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wayback  # noqa: E402

SOURCE = "crop_decoder"
BASE = "https://cropdecoder.com"
cache = wayback.Cache(SOURCE)
INDEX_SNAPSHOT = cache.dir / "index.json"


def fetch_index():
    rec, body = cache.get_live(f"{BASE}/data/index.json", refresh=not INDEX_SNAPSHOT.exists())
    if rec["status"] != 200:
        raise RuntimeError(f"index.json: HTTP {rec['status']}")
    INDEX_SNAPSHOT.write_bytes(body)
    return json.loads(body)


def slugs(index):
    found = {item["id"] for item in index}
    rec, body = cache.get_live(f"{BASE}/sitemap.xml")
    if rec["status"] == 200:
        found |= set(re.findall(r"<loc>https://cropdecoder\.com/formation/([^/<]+)/</loc>",
                                body.decode("utf-8", "replace")))
    return sorted(found)


def crawl():
    index = fetch_index()
    todo = slugs(index)
    print(f"index: {len(index)} formations; pages to fetch: {len(todo)}", flush=True)
    ok = 0
    for n, slug in enumerate(todo, 1):
        rec, _ = cache.get_live(f"{BASE}/formation/{slug}/")
        ok += rec["status"] == 200
        if n % 50 == 0:
            print(f"pages {n}/{len(todo)} ({ok} ok)", flush=True)
    print(f"pages done: {ok}/{len(todo)} ok", flush=True)


def status():
    by = {}
    for rec in cache.manifest.values():
        by[rec["status"]] = by.get(rec["status"], 0) + 1
    print(f"cached fetches: {len(cache.manifest)} by status {by}; cache: {cache.dir}")


if __name__ == "__main__":
    {"crawl": crawl, "status": status}[sys.argv[1]]()
