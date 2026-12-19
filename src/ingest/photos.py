"""Photo URLs for every record, from the pages already in the cache.

    python3 src/ingest/photos.py      # writes data/sources/<source>/photos.csv

For each source whose records name a page, reads the cached copy of that
page and keeps:
  img   images shown on the page;
  link  links to image files (usually the full-size photo behind a thumbnail).
Logos, counters, buttons and layout graphics are dropped (DECOR, small
declared sizes, and any image file shown for SHARED_LIMIT or more records).
Where several records share one page (a year list), an image goes to a
record only if its filename names that record (PHOTO_ID); otherwise it is left
unattributed rather than guessed. Relative
URLs are resolved against the page's original address (for Wayback copies,
the archived page's own URL). Only URLs are stored: no images, no free text.
Crop Decoder lists its photos itself (cropdecoder_parse.py writes its
photos.csv), so it is not handled here.

The index build loads every source's photos.csv into the photos table
(load(), called by src/db/build.py after de-duplication).
"""

import csv
import json
import re
import sys
from html import unescape
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wayback import CACHE_ROOT  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
SOURCES_DIR = REPO / "data" / "sources"
FIELDS = ["source_ref", "photo_url", "how", "page_url"]

# source -> (records column with the record's ID, column with its page URL)
PAGE_SOURCES = {
    "cropcirclesonline": ("cco_id", "detail_url"),
    "iccra": ("iccra_id", "report_url"),
    "vigay_iccdb": ("vigay_id", "wayback_url"),
    "connector": ("connector_id", "formation_url"),
}
IMAGE_EXT = re.compile(r"\.(jpe?g|png|webp|tiff?|bmp)$", re.I)
# layout graphics, matched as whole words in the path; tracker and social hosts
DECOR = re.compile(r"(^|[/_.-])(logo|logos|header|banner|button|buttons|icon|icons|arrow|bullet|spacer|line"
                   r"|counter|webs|nav|menu|bg|background|i)([/_.-]|\d*\.\w+$)", re.I)
DECOR_HOSTS = re.compile(r"(toplist|pocitadlo|facebook|twitter|paypal|google|doubleclick|statcounter)", re.I)
TAG = re.compile(r"<(img|a)\b([^>]*)>", re.I)
ATTR = re.compile(r"""\b(src|href|width|height)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""", re.I)
MIN_SIZE = 60     # px: images declared smaller than this are layout, not photos
SHARED_LIMIT = 5  # an image on this many records' pages or more is site furniture


def _attrs(text):
    return {m.group(1).lower(): unescape(m.group(2) or m.group(3) or m.group(4) or "") for m in ATTR.finditer(text)}


def _small(a):
    for k in ("width", "height"):
        v = re.match(r"\d+", a.get(k, ""))
        if v and int(v.group()) < MIN_SIZE:
            return True
    return False


def extract(html, base):
    """[(photo_url, how)] from one page, in page order, without repeats."""
    out, seen = [], set()
    for m in TAG.finditer(html):
        tag, a = m.group(1).lower(), _attrs(m.group(2))
        raw = a.get("src" if tag == "img" else "href", "").strip()
        if not raw or raw.startswith(("data:", "javascript:", "mailto:")):
            continue
        try:
            url = urljoin(base, raw)
            parts = urlsplit(url)
        except ValueError:          # malformed address in the page
            continue
        if parts.scheme not in ("http", "https") or not IMAGE_EXT.search(parts.path):
            continue
        if DECOR.search(parts.path) or DECOR_HOSTS.search(parts.netloc) or (tag == "img" and _small(a)):
            continue
        if url not in seen:
            seen.add(url)
            out.append((url, "img" if tag == "img" else "link"))
    return out


def _pages(source):
    """{decoded page URL: (path to cached copy, base URL for resolving links)}."""
    out = {}
    manifest = CACHE_ROOT / source / "manifest.jsonl"
    if not manifest.exists():
        return out
    for line in manifest.read_text().splitlines():
        rec = json.loads(line)
        if not rec.get("path") or rec.get("status") != 200:
            continue
        base = rec.get("original") or rec.get("url")
        for k in ("url", "wayback_url"):
            if rec.get(k):
                out[unquote(rec[k])] = (CACHE_ROOT / source / rec["path"], base)
    return out


def vigay_photo_id(url):
    """The Vigay record a photo filename names, or None: uk1995eosm.jpg -> uk1995eo, us00ae2.jpg -> us2000ae.

    Record IDs are two letters of country, a four-digit year and a two-letter
    code; filenames use a two- or four-digit year, then optional digits and
    "sm" (thumbnail).
    """
    name = IMAGE_EXT.sub("", urlsplit(url).path.rsplit("/", 1)[-1].lower())
    m = re.fullmatch(r"([a-z]{2})(\d{4}|\d{2})([a-z]{2})\d*(sm)?\d*", name)
    if not m:
        return None
    cc, year, code = m.group(1), m.group(2), m.group(3)
    if len(year) == 2:
        year = ("19" if int(year) >= 50 else "20") + year
    return cc + year + code


# On a page several records share (a year list), an image goes to the record its
# filename names; sources without such a rule leave those images unattributed.
PHOTO_ID = {"vigay_iccdb": vigay_photo_id}


def _furniture_key(url):
    parts = urlsplit(url)
    return parts.netloc.lower(), parts.path.rsplit("/", 1)[-1].lower()


def collect(source):
    """Write data/sources/<source>/photos.csv.

    Returns {records, pages, photos, unattributed}: records with a page, pages
    found in the cache, photos kept, images on shared pages that could not be
    given to one record.
    """
    id_col, page_col = PAGE_SOURCES[source]
    records = SOURCES_DIR / source / "records.csv"
    if not records.exists():
        return None
    pages = _pages(source)
    by_page = {}
    with records.open(newline="") as f:
        for r in csv.DictReader(f):
            if r.get(page_col):
                by_page.setdefault(r[page_col], []).append(r[id_col])
    rows, stats = [], {"records": sum(len(v) for v in by_page.values()), "pages": 0, "unattributed": 0}
    photo_id = PHOTO_ID.get(source)
    all_refs = {ref for refs in by_page.values() for ref in refs}
    for page, refs in by_page.items():
        hit = pages.get(unquote(page))
        if hit is None:
            continue
        stats["pages"] += len(refs)
        path, base = hit
        found = extract(path.read_bytes().decode("utf-8", errors="replace"), base)
        for url, how in found:
            if len(refs) == 1:
                mine = refs
            else:
                ref = photo_id(url) if photo_id else None
                mine = [ref] if ref in all_refs else []
                stats["unattributed"] += not mine
            rows += [{"source_ref": ref, "photo_url": url, "how": how, "page_url": page} for ref in mine]

    seen, unique = set(), []
    for r in rows:              # one row per record and photo (a photo can be on its page and a list)
        if (r["source_ref"], r["photo_url"]) not in seen:
            seen.add((r["source_ref"], r["photo_url"]))
            unique.append(r)
    rows = unique

    # site furniture: the same image file on many records' pages is not a photo of any one formation
    refs_of = {}
    for r in rows:
        refs_of.setdefault(_furniture_key(r["photo_url"]), set()).add(r["source_ref"])
    rows = [r for r in rows if len(refs_of[_furniture_key(r["photo_url"])]) < SHARED_LIMIT]
    stats["photos"] = len(rows)
    with (SOURCES_DIR / source / "photos.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    return stats


def load(conn, log=print):
    """Fill the photos table from every source's photos.csv, joined to formations by source_records."""
    n = 0
    sources = {"crop_decoder": ("cd_id", "photographer", "archive_page")}
    sources.update({s: ("source_ref", None, "page_url") for s in PAGE_SOURCES})
    for source, (ref_col, credit_col, page_col) in sources.items():
        p = SOURCES_DIR / source / "photos.csv"
        if not p.exists():
            continue
        with p.open(newline="") as f:
            for r in csv.DictReader(f):
                row = conn.execute("SELECT formation_id FROM source_records WHERE source = ? AND source_ref = ?",
                                   (source, r[ref_col])).fetchone()
                if row is None or not r["photo_url"]:
                    continue
                conn.execute("INSERT OR IGNORE INTO photos VALUES (?, ?, ?, ?, ?, ?, ?)",
                             (row[0], source, r[ref_col], r["photo_url"], r.get("how") or "listed",
                              (r.get(credit_col) or None) if credit_col else None, r.get(page_col) or None))
                n += 1
    with_photos = conn.execute("SELECT count(DISTINCT formation_id) FROM photos").fetchone()[0]
    log(f"photos: {n} photo links for {with_photos} formations")
    return n


def main():
    for source in PAGE_SOURCES:
        s = collect(source)
        if s is None:
            print(f"{source}: no records.csv, skipped")
            continue
        print(f"{source}: {s['photos']} photos from {s['pages']} of {s['records']} record pages in the cache; "
              f"{s['unattributed']} images on shared pages left unattributed -> data/sources/{source}/photos.csv")


if __name__ == "__main__":
    main()
