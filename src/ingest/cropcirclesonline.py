"""Collect cropcirclesonline.com's crop-circle database (worldwide, to 2013).

    python3 src/ingest/cropcirclesonline.py crawl
    python3 src/ingest/cropcirclesonline.py status

robots.txt (checked 2026-12-19) allows everything. The database is one
table page per year (archive/crop-circles-database-YYYY.htm, plus the main
page for the latest year), each row giving date, country, place, GPS and a
link to a detail page. The site owner promotes a lightning theory of origin;
that is recorded as the source's stance, not used as data.
"""

import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wayback  # noqa: E402

SOURCE = "cropcirclesonline"
BASE = "https://www.cropcirclesonline.com/"
cache = wayback.Cache(SOURCE)
YEARS = range(1994, 2014)


def table_urls():
    return [BASE + "crop-circles-database.htm"] + [
        f"{BASE}archive/crop-circles-database-{y}.htm" for y in YEARS]


def rows(body, page_url):
    """Table rows -> list of dicts with raw cells and links (absolute)."""
    s = decode(body)
    out = []
    for r in re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", s):
        cells = re.findall(r"(?is)<t[dh][^>]*>(.*?)</t[dh]>", r)
        if not cells or not re.match(r"\s*(?:<[^>]+>\s*)*\d{4}(-\d{2})?(-\d{2})?", cells[0]):
            continue
        links = [urllib.parse.urljoin(page_url, h) for h in re.findall(r'href="([^"]+)"', r)]
        out.append({"cells": cells, "links": links})
    return out


def decode(body):
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError:
        return body.decode("latin-1", "replace")


def detail_links(row):
    return [u for u in row["links"]
            if u.startswith(BASE) and u.endswith(".htm") and "maps.google" not in u]


def crawl():
    details = []
    for url in table_urls():
        rec, body = cache.get_live(url)
        found = rows(body, url) if rec["status"] == 200 else []
        print(f"{url.rsplit('/', 1)[-1]}: HTTP {rec['status']}, {len(found)} rows", flush=True)
        for row in found:
            details.extend(detail_links(row))
    details = list(dict.fromkeys(details))
    print(f"detail pages to fetch: {len(details)}", flush=True)
    (cache.dir / "details.txt").write_text("\n".join(details))
    ok = 0
    for n, url in enumerate(details, 1):
        rec, _ = cache.get_live(url)
        ok += rec["status"] == 200
        if n % 25 == 0:
            print(f"details {n}/{len(details)} ({ok} ok)", flush=True)
    print(f"details done: {ok}/{len(details)} ok", flush=True)


def status():
    by = {}
    for rec in cache.manifest.values():
        by[rec["status"]] = by.get(rec["status"], 0) + 1
    print(f"cached fetches: {len(cache.manifest)} by status {by}; cache: {cache.dir}")


if __name__ == "__main__":
    {"crawl": crawl, "status": status}[sys.argv[1]]()
