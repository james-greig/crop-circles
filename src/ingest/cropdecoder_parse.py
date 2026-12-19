"""Parse cached Crop Decoder files into records.

    python3 src/ingest/cropdecoder_parse.py           # parse the cache, write outputs
    python3 src/ingest/cropdecoder_parse.py FILE...   # print what a page parses to

Committed (facts, links and credits only):
  data/sources/crop_decoder/records.csv   one row per formation
  data/sources/crop_decoder/photos.csv    photo URL, photographer, archive page
  data/sources/crop_decoder/reports.csv   each source archive's report link
Local only: <cache>/crop_decoder/records.jsonl adds report excerpts and
Crop Decoder's own write-ups.
"""

import csv
import json
import re
import sys
from html import unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vigay_parse import norm_id  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "data" / "sources" / "crop_decoder"


def text(html):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", html or ""))).strip()


def parse_page(body):
    s = body.decode("utf-8", "replace") if isinstance(body, bytes) else body
    page = {"facts": {}, "photos": [], "reports": [], "writeup": ""}

    m = re.search(r'<dl class="facts">(.*?)</dl>', s, re.S)
    if m:
        for dt, dd in re.findall(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>", m.group(1), re.S):
            page["facts"][text(dt)] = text(dd)

    m = re.search(r'<section class="sect" id="photos">(.*?)</section>', s, re.S)
    if m:
        for fig in re.findall(r"<figure>(.*?)</figure>", m.group(1), re.S):
            url = re.search(r'data-full="([^"]+)"', fig)
            cap = re.search(r"<figcaption>(.*?)</figcaption>", fig, re.S)
            cap_html = cap.group(1) if cap else ""
            link = re.search(r'<a href="([^"]+)"[^>]*>(.*?)</a>', cap_html, re.S)
            by = re.match(r"\s*Photo by (.*?),?\s*(<a |$)", cap_html, re.S)
            page["photos"].append({
                "photo_url": unescape(url.group(1)) if url else "",
                # a credit given as an email address keeps only its name part
                "photographer": re.sub(r"@[\w.-]+\.\w+", "", text(by.group(1)).rstrip(",")) if by else "",
                "archive": text(link.group(2)) if link else "",
                "archive_page": unescape(link.group(1)) if link else "",
            })

    for rep in re.findall(r'<div class="report">(.*?)</div></div>', s + "</div>", re.S):
        h = re.search(r'<h3><a href="([^"]+)"[^>]*>(.*?)</a></h3>', rep, re.S)
        q = re.search(r"<blockquote>(.*?)</blockquote>", rep, re.S)
        by = re.search(r'<div class="by">(.*?)<a ', rep, re.S)
        page["reports"].append({
            "archive": text(h.group(2)) if h else "",
            "report_url": unescape(h.group(1)) if h else "",
            "excerpt": text(q.group(1)) if q else "",
            "photos_by": text(by.group(1)).removeprefix("Photos by ").rstrip(". ") if by else "",
        })

    # Crop Decoder's own write-up, for well-known formations
    m = re.search(r'<div class="prose story">\s*<h2>(.*?)</h2>(.*?)</div>', s, re.S)
    if m:
        page["writeup"] = text(m.group(1)) + ": " + text(m.group(2))
    return page


def ref_codes(value):
    """'LP-CCDB uk2008af' -> [('LP-CCDB', 'uk2008af')]."""
    return re.findall(r"([A-Z][A-Z0-9-]+)\s+([A-Za-z0-9_.-]+)", value or "")


RECORD_FIELDS = ["cd_id", "year", "date", "month", "country", "county", "place", "name",
                 "crop", "lat", "lon", "size_raw", "sources", "ref_codes", "vigay_id",
                 "photo_count", "nearest_site", "nearest_site_km", "page_url", "page_fetched"]


def run():
    import cropdecoder
    cache = cropdecoder.cache
    index = json.loads(cropdecoder.INDEX_SNAPSHOT.read_text())
    pages = {}
    for rec in cache.manifest.values():
        m = re.match(r"https://cropdecoder\.com/formation/([^/]+)/$", rec.get("url", ""))
        if m and rec["status"] == 200 and rec.get("path"):
            pages[m.group(1)] = (rec, parse_page((cache.dir / rec["path"]).read_bytes()))

    records, photos, reports = [], [], []
    local = (cache.dir / "records.jsonl").open("w")
    for item in index:
        slug = item["id"]
        rec_page = pages.get(slug)
        page = rec_page[1] if rec_page else {"facts": {}, "photos": [], "reports": [], "writeup": ""}
        codes = ref_codes(page["facts"].get("Reference codes"))
        vigay = next((norm_id(code) for prefix, code in codes if prefix == "LP-CCDB" and norm_id(code)), "")
        ns = item.get("ns") or [None, None]
        row = {
            "cd_id": slug, "year": item["y"], "date": item["d"] or "", "month": item["m"] or "",
            "country": item["k"] or "", "county": item["c"] or "", "place": item["p"] or "",
            "name": item["n"] or "", "crop": item["cr"] or "",
            "lat": item["la"] if item["la"] is not None else "",
            "lon": item["lo"] if item["lo"] is not None else "",
            "size_raw": item["sz"] or "", "sources": ";".join(item["s"] or []),
            "ref_codes": ";".join(f"{p} {c}" for p, c in codes), "vigay_id": vigay,
            "photo_count": item["i"], "nearest_site": ns[0] or "",
            "nearest_site_km": ns[1] if ns[1] is not None else "",
            "page_url": f"{cropdecoder.BASE}/formation/{slug}/",
            "page_fetched": rec_page[0]["fetched_at"][:10] if rec_page else "",
        }
        records.append(row)
        for p in page["photos"]:
            photos.append({"cd_id": slug, **p})
        for r in page["reports"]:
            reports.append({"cd_id": slug, "archive": r["archive"], "report_url": r["report_url"]})
        local.write(json.dumps({**row, "facts": page["facts"], "reports": page["reports"],
                                "writeup": page["writeup"]}, ensure_ascii=False) + "\n")
    local.close()

    OUT.mkdir(parents=True, exist_ok=True)
    for name, rows, fields in (
            ("records.csv", records, RECORD_FIELDS),
            ("photos.csv", photos, ["cd_id", "photo_url", "photographer", "archive", "archive_page"]),
            ("reports.csv", reports, ["cd_id", "archive", "report_url"])):
        with (OUT / name).open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(sorted(rows, key=lambda r: [str(r[k]) for k in fields[:2]]))
    print(f"crop_decoder: {len(records)} records ({len(pages)} with pages), "
          f"{len(photos)} photos, {len(reports)} reports, "
          f"{sum(1 for r in records if r['vigay_id'])} linked to Vigay IDs")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for p in sys.argv[1:]:
            pg = parse_page(Path(p).read_bytes())
            print("=====", p)
            print(json.dumps({**pg, "photos": pg["photos"][:2], "n_photos": len(pg["photos"])},
                             indent=1, ensure_ascii=False)[:2500])
    else:
        run()
