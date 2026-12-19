"""Collect ICCRA's USA crop formation reports (iccra.org), 1847 to about 2005.

    python3 src/ingest/iccra.py crawl
    python3 src/ingest/iccra.py status

robots.txt (checked 2026-12-19) allows everything. The by-year index links a
page per year (or, for one-report years, the report itself); year pages list
every formation that year, linking each to a report page under bystate/.
Some listed formations have no report page; the parser keeps them from the
year page's text.
"""

import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wayback  # noqa: E402

SOURCE = "iccra"
BASE = "https://iccra.org/"
INDEX = BASE + "byyear/usaformations-byyear.htm"
cache = wayback.Cache(SOURCE)


def decode(body):
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError:
        return body.decode("latin-1", "replace")


def links(body, page_url):
    out = []
    for h in re.findall(r'href="([^"]+)"', decode(body)):
        u = urllib.parse.urljoin(page_url, h.strip())
        try:
            out.append(urllib.parse.unquote(u, errors="strict"))
        except UnicodeDecodeError:
            out.append(u.replace(" ", "%20"))     # e.g. a Latin-1 %A0: keep it as written
    return out


def get(url):
    """Fetch once and cache. URLs are kept unquoted; the request quotes spaces etc."""
    return cache.get_live(wayback.quote_original(url))


def is_year_page(u):
    return re.search(r"/byyear/ICCRA_\d{4}\.html?$", u) is not None


def is_report(u):
    u = u.split("#")[0]
    one_off = re.search(r"/byyear/ICCRA_\d{4}_[^/]+\.html?$", u)   # e.g. ICCRA_1847_Schoolcraft.html
    return bool(one_off) or ("/bystate/" in u and u.lower().endswith((".htm", ".html")))


def crawl():
    rec, body = get(INDEX)
    if rec["status"] != 200:
        raise RuntimeError(f"index: HTTP {rec['status']}")
    idx_links = links(body, INDEX)
    years = sorted({u for u in idx_links if is_year_page(u)})
    reports = [u for u in idx_links if is_report(u)]
    for n, u in enumerate(years, 1):
        r, b = get(u)
        if r["status"] == 200:
            reports += [x for x in links(b, u) if is_report(x)]
        if n % 10 == 0:
            print(f"year pages {n}/{len(years)}", flush=True)
    reports = list(dict.fromkeys(reports))
    (cache.dir / "reports.txt").write_text("\n".join(reports))
    print(f"year pages: {len(years)}; report pages to fetch: {len(reports)}", flush=True)
    ok = 0
    for n, u in enumerate(reports, 1):
        r, _ = get(u)
        ok += r["status"] == 200
        if n % 25 == 0:
            print(f"reports {n}/{len(reports)} ({ok} ok)", flush=True)
    print(f"reports done: {ok}/{len(reports)} ok", flush=True)


def status():
    by = {}
    for rec in cache.manifest.values():
        by[rec["status"]] = by.get(rec["status"], 0) + 1
    print(f"cached fetches: {len(cache.manifest)} by status {by}; cache: {cache.dir}")


if __name__ == "__main__":
    {"crawl": crawl, "status": status}[sys.argv[1]]()
