"""Fetch the real-photo benchmark's photos into an empty cache, for a machine without the private cache.

The repeat benchmark (repeat.py) traces the picked photo of each exploration formation with a saved
correction (data/geometry/rectify/*.json), and the second photo of each pair (rectify/pairs/*.json).
This fetches exactly those photos, nothing else, through the photo fetcher (src/ingest/photo_fetch.py:
robots.txt obeyed, one request every few seconds per site, the Wayback Machine when the live copy is
gone), and checks each against the SHA-256 its record was solved on. A photo whose bytes differ is
reported: repeat.py would still trace it, but its result would not be comparable with earlier runs.

Exploration formations only: a holdout formation's record is refused (trace.check_side), so this
cannot weaken the holdout seal (docs/analysis.md).

    CC_CACHE=/path/to/cache python3 src/benchmark/fetch_photos.py          # fetch and check
    CC_CACHE=/path/to/cache python3 src/benchmark/fetch_photos.py --check  # check only

Standard library only.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC / "ingest"))
from geometry import trace  # noqa: E402
from ingest import photo_fetch  # noqa: E402

RECORDS = SRC.parent / "data" / "geometry" / "rectify"
PAIRS = RECORDS / "pairs"


def wanted():
    """[(formation, which, url, sha256)] for every photo the repeat benchmark reads."""
    out = []
    for p in sorted(RECORDS.glob("*.json")):
        r = json.loads(p.read_text())
        out.append((r["formation_id"], "picked", r["photo_url"], r["photo_sha256"]))
    for p in sorted(PAIRS.glob("*.json")):
        s = json.loads(p.read_text())["second"]
        out.append((s["formation_id"], "second", s["photo_url"], s["photo_sha256"]))
    for fid, *_ in out:
        trace.check_side(fid, False)               # exploration only: SystemExit otherwise
    return out


def check(items):
    """{url: "ok" | "missing" | "different bytes"} against the cache's manifest and files."""
    man = photo_fetch.read_manifest()
    res = {}
    for fid, which, url, sha in items:
        m = man.get(url)
        if not m or m.get("outcome") != "ok" or not m.get("path"):
            res[url] = "missing"
            continue
        body = (photo_fetch.DIR / m["path"]).read_bytes()
        res[url] = "ok" if hashlib.sha256(body).hexdigest() == sha else "different bytes"
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="only check what the cache holds")
    a = ap.parse_args()
    items = wanted()
    print(f"cache: {photo_fetch.CACHE_ROOT}; {len(items)} photos "
          f"({sum(w == 'picked' for _, w, _, _ in items)} picked, {sum(w == 'second' for _, w, _, _ in items)} second)")
    if not a.check:
        todo = [url for url, s in check(items).items() if s != "ok"]
        if todo:
            photo_fetch.Fetcher().run(sorted(set(todo)))
    res = check(items)
    for fid, which, url, _ in items:
        if res[url] != "ok":
            print(f"  {fid} {which}: {res[url]}  {url}")
    good = sum(v == "ok" for v in res.values())
    print(f"{good} of {len(res)} photos match their records")
    return 0 if good == len(res) else 1


if __name__ == "__main__":
    sys.exit(main())
