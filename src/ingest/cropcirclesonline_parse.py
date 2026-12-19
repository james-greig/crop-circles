"""Parse cached cropcirclesonline.com pages into records.

    python3 src/ingest/cropcirclesonline_parse.py

Year pages use three layouts: table rows of date | country | place | (GPS |
crop) ... (most years), and in 2011-12 a plain list of
"YYYY.MM.DD Place crop circle, GPS lat lon" lines. Detail pages add GPS
where the table has none. Writes data/sources/cropcirclesonline/records.csv
(facts only); page text stays in the cache.
"""

import csv
import re
import sys
from html import unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cropcirclesonline as cco  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from db.normalise import country_code  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "data" / "sources" / "cropcirclesonline" / "records.csv"
FIELDS = ["cco_id", "date", "country", "country_inferred", "place", "crop", "lat", "lon", "gps_from",
          "detail_url", "table_page"]

LATLON = re.compile(r"(-?\d{1,2}\.\d{3,})\s*[, ]\s*(-?\d{1,3}\.\d{3,})")


def text(html):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", html or ""))).strip()


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60]


def parse_table_page(body, page_url):
    s = cco.decode(body)
    out = []
    for row in cco.rows(body, page_url):
        cells = [text(c) for c in row["cells"]]
        date = cells[0]
        if len(cells) > 2 and LATLON.search(cells[2]) and not country_code(cells[1]):
            cells = [cells[0], "", cells[1]] + cells[2:]   # 2013: date | place | GPS
        if not re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?", date) or len(cells) < 3 or not cells[2]:
            continue                      # template or malformed row
        country = cells[1] if len(cells) > 1 else ""
        place = re.sub(r"^Crop circles? (at|in|near)\s+", "", cells[2] if len(cells) > 2 else "", flags=re.I)
        lat = lon = ""
        crop = ""
        for c in cells[3:]:
            m = LATLON.search(c)
            if m and not lat:
                lat, lon = m.groups()
            elif (c and c.lower() not in ("detail", "") and len(c) < 30 and not crop
                  and re.search(r"[a-z]", c, re.I)):
                crop = c
        if not lat:
            for link in row["links"]:
                m = re.search(r"[?&]ll=(-?[\d.]+),(-?[\d.]+)", link)
                if m:
                    lat, lon = m.groups()
                    break
        details = cco.detail_links(row)
        detail = details[0] if details else ""
        out.append({"date": date, "country": country, "place": place, "crop": crop,
                    "lat": lat, "lon": lon, "gps_from": "table" if lat else "",
                    "detail_url": detail, "table_page": page_url})
    # plain-list layout (2011-12)
    for m in re.finditer(r"(\d{4})\.(\d{2})\.(\d{2})\s+(.+?)\s+crop circles?,?\s*GPS\s+(-?[\d.]+)[ ,]+(-?[\d.]+)",
                         text(s), re.I):
        y, mo, d, place, lat, lon = m.groups()
        out.append({"date": f"{y}-{mo}-{d}", "country": "", "place": place, "crop": "",
                    "lat": lat, "lon": lon, "gps_from": "list", "detail_url": "",
                    "table_page": page_url})
    return out


def detail_gps(body):
    m = re.search(r"GPS\s*</?[^>]*>?\s*(?:<[^>]+>\s*)*(-?\d{1,2}\.\d{3,})\s*,\s*(-?\d{1,3}\.\d{3,})",
                  cco.decode(body))
    if m:
        return m.groups()
    m = re.search(r"[?&]ll=(-?\d{1,2}\.\d{3,}),(-?\d{1,3}\.\d{3,})", cco.decode(body))
    return m.groups() if m else None


def in_great_britain(lat, lon):
    """Conservative box: misses the far west of Scotland, excludes Ireland."""
    lat, lon = float(lat), float(lon)
    return 49.9 <= lat <= 58.7 and -5.8 <= lon <= 1.8


def run():
    by_url = {r["url"]: r for r in cco.cache.manifest.values() if r.get("url")}

    def body(url):
        r = by_url.get(url)
        return (cco.cache.dir / r["path"]).read_bytes() if r and r.get("path") else None

    records = {}
    for url in cco.table_urls():
        b = body(url)
        if b is None:
            continue
        for rec in parse_table_page(b, url):
            if rec["detail_url"]:
                rid = Path(rec["detail_url"]).stem
            else:
                rid = f"{rec['date']}-{slug(rec['place'])}"
            if rec["detail_url"] and not rec["lat"]:
                db = body(rec["detail_url"])
                gps = detail_gps(db) if db else None
                if gps:
                    rec["lat"], rec["lon"] = gps
                    rec["gps_from"] = "detail"
            rec["country_inferred"] = ""
            if not rec["country"] and rec["lat"] and in_great_britain(rec["lat"], rec["lon"]):
                rec["country"], rec["country_inferred"] = "England", "from_gps"
            records.setdefault(rid, {"cco_id": rid, **rec})

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for rid in sorted(records):
            w.writerow(records[rid])
    gps = sum(1 for r in records.values() if r["lat"])
    print(f"cropcirclesonline: {len(records)} records, {gps} with GPS -> {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    run()
