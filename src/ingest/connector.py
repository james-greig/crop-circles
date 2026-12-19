"""Collect the Crop Circle Connector's listing pages, 1978 to now.

    python3 src/ingest/connector.py crawl
    python3 src/ingest/connector.py status

Years 1978-2013 and the international pages 1990-2012 live on the
Connector's archive site (cropcirclearchives.co.uk/archives/); 2014 onwards
on cropcircleconnector.com/<year>/. A year page links month pages (and
rumour and international pages); those list each formation as a link whose
text reads "Place, nr Town, County. Reported 2nd July.".

Only listing pages are fetched: a page directly inside a year or
international folder. A link into a subfolder is a formation page; its URL
and link text are recorded by the parser, not fetched. robots.txt (checked
2026-12-19): the Connector disallows only /forum/; the archive site has none.
"""

import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wayback  # noqa: E402

SOURCE = "connector"
ARCHIVE_INDEX = "https://www.cropcirclearchives.co.uk/archives/ccarchives.htm"
CONNECTOR = "https://www.cropcircleconnector.com/"
NEWEST_YEAR = 2026
cache = wayback.Cache(SOURCE)

HOSTS = {"www.cropcirclearchives.co.uk", "cropcirclearchives.co.uk",
         "www.cropcircleconnector.com", "cropcircleconnector.com"}
# a year or international folder: /archives/2005/, /2018/, /archives/inter2005/, /inter2005/, /archives/Inter95/
SECTION = re.compile(r"^(/archives)?/((?:19|20)\d\d|[Ii]nter\d{2,4})/", re.I)
SKIP = re.compile(r"forum|anasazi|report-?a-?crop|reportacropcircle|search|\.(jpe?g|gif|png|mht|css|js|pdf)$", re.I)


def decode(body):
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError:
        return body.decode("latin-1", "replace")


def canonical(url):
    p = urllib.parse.urlsplit(url)
    host = p.netloc.lower()
    host = "www." + host if not host.startswith("www.") else host
    return urllib.parse.urlunsplit(("https", host, p.path, "", ""))


def anchors(body, page_url):
    """(absolute URL, link text) for every link on the page."""
    out = []
    for href, inner in re.findall(r'(?is)<a\s[^>]*?href\s*=\s*"([^"]+)"[^>]*>(.*?)</a>', decode(body)):
        href = href.strip()
        if href.startswith(("#", "mailto:", "javascript:")):
            continue
        u = canonical(urllib.parse.urljoin(page_url, href))
        out.append((u, inner))
    return out


def section(url):
    p = urllib.parse.urlsplit(url)
    if p.netloc not in HOSTS:
        return None
    m = SECTION.match(p.path)
    return m.group(0) if m else None


def is_listing(url):
    """A page directly inside a year or international folder."""
    sec = section(url)
    if not sec or SKIP.search(url):
        return False
    rest = urllib.parse.urlsplit(url).path[len(sec):]
    return "/" not in rest and rest.lower().endswith((".htm", ".html"))


def is_formation(url):
    """A page one folder below a year or international folder."""
    sec = section(url)
    if not sec or SKIP.search(url):
        return False
    rest = urllib.parse.urlsplit(url).path[len(sec):]
    return rest.count("/") == 1 and rest.lower().endswith((".htm", ".html"))


def get(url):
    return cache.get_live(wayback.quote_original(url))


def seeds():
    rec, body = get(ARCHIVE_INDEX)
    if rec["status"] != 200:
        raise RuntimeError(f"archive index: HTTP {rec['status']}")
    found = [u for u, _ in anchors(body, ARCHIVE_INDEX) if is_listing(u)]
    found += [canonical(f"{CONNECTOR}{y}/{y}.html") for y in range(2014, NEWEST_YEAR + 1)]
    return list(dict.fromkeys(found))


def crawl():
    queue = seeds()
    seen = set(queue)
    ok = n = 0
    while queue:
        url = queue.pop(0)
        rec, body = get(url)
        n += 1
        if rec["status"] == 200 and body:
            ok += 1
            for u, _ in anchors(body, url):
                if is_listing(u) and u not in seen:
                    seen.add(u)
                    queue.append(u)
        if n % 25 == 0:
            print(f"listing pages {n} fetched ({ok} ok), {len(queue)} queued", flush=True)
    (cache.dir / "listing_pages.txt").write_text("\n".join(sorted(seen)))
    print(f"done: {n} listing pages, {ok} ok", flush=True)


def status():
    by = {}
    for rec in cache.manifest.values():
        by[rec["status"]] = by.get(rec["status"], 0) + 1
    print(f"cached fetches: {len(cache.manifest)} by status {by}; cache: {cache.dir}")


if __name__ == "__main__":
    {"crawl": crawl, "status": status}[sys.argv[1]]()
