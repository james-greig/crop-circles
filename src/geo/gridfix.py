"""Grid references the source parsers missed.

    python3 -I src/geo/gridfix.py      # after geocode.py; reads the cache and data/geo/geocodes.csv

Two kinds are recovered, both written to data/geo/grid_refs.csv for
build.py to apply (only where no archive gives coordinates):

1. **Missing square letters.** Some of Vigay's records give the digits but
   not the 100 km square ("126622", "196 237"). The square is the one that
   puts the reference nearest the place-name match from geocode.py, if that
   is within MAX_KM. Squares are 100 km apart, so at most one can be that
   close. Precision is the reference's own (100 m for six digits).
2. **On formation pages.** Connector and Crop Decoder formation pages
   sometimes give a grid reference in their text that the listing pages
   used by the parsers do not. Kept only if the page gives exactly one
   distinct reference, and, where the place name was geocoded, the two
   agree within MAX_KM.
"""

import csv
import json
import math
import os
import re
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

from geo import osgrid  # noqa: E402
from geo.geocode import km  # noqa: E402

REPO = SRC.parent
INDEX = REPO / "data" / "index"
GEO = REPO / "data" / "geo"
VIGAY = REPO / "data" / "sources" / "vigay_iccdb" / "records.csv"
CACHE = Path(os.environ.get("CC_CACHE", Path.home() / "research" / "crop-circles-cache"))
PAGE_SOURCES = ["connector", "crop_decoder"]

MAX_KM = 10
DIGITS = re.compile(r"^\s*(\d{2,5})\s*(\d{2,5})?\s*$")
IN_TEXT = re.compile(r"\b([HNST][A-HJ-Z])\s?(\d{3,5})\s?(\d{3,5})\b")
FIELDS = ["formation_id", "source", "source_ref", "raw", "ref", "how", "lat", "lon",
          "precision_m", "gazetteer_km"]

# Every 100 km square letter pair that covers land in Great Britain.
SQUARES = [a + b for a in "HNST" for b in "ABCDEFGHJKLMNOPQRSTUVWXYZ"
           if osgrid.parse(a + b + "00") is not None]


def _gazetteer_points():
    out = {}
    path = GEO / "geocodes.csv"
    if path.exists():
        with path.open(newline="") as f:
            for r in csv.DictReader(f):
                if r["status"] == "resolved":
                    out[r["formation_id"]] = (float(r["lat"]), float(r["lon"]))
    return out


def infer_square(digits, near):
    """'126622' + (lat, lon) -> (ref, lat, lon, precision, km) or None."""
    m = DIGITS.match(digits or "")
    if not m:
        return None
    d = (m.group(1) or "") + (m.group(2) or "")
    if len(d) % 2 or not 4 <= len(d) <= 10:
        return None
    best = None
    for sq in SQUARES:
        ll = osgrid.to_wgs84(f"{sq} {d[:len(d) // 2]} {d[len(d) // 2:]}")
        if not ll:
            continue
        dist = km(near, ll[:2])
        if best is None or dist < best[4]:
            best = (f"{sq} {d[:len(d) // 2]} {d[len(d) // 2:]}", ll[0], ll[1], ll[2], dist)
    return best if best and best[4] <= MAX_KM else None


def _formations():
    with (INDEX / "formations.csv").open(newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


OURS = ("gazetteer", "os_grid_ref_page", "os_grid_ref_inferred")   # set by src/geo/apply.py


def _needs_coords(f):
    return not f["lat"] or f["location_method"] in OURS


def vigay_rows(formations, points, source_ids):
    out = []
    with VIGAY.open(newline="") as f:
        for r in csv.DictReader(f):
            fid = source_ids.get(("vigay_iccdb", r["vigay_id"]))
            if not fid or not r["os_grid_ref"] or osgrid.to_wgs84(r["os_grid_ref"]):
                continue
            if not _needs_coords(formations[fid]) or fid not in points:
                continue
            hit = infer_square(r["os_grid_ref"], points[fid])
            if hit:
                out.append({"formation_id": fid, "source": "vigay_iccdb", "source_ref": r["vigay_id"],
                            "raw": r["os_grid_ref"], "ref": hit[0], "how": "square_inferred",
                            "lat": hit[1], "lon": hit[2], "precision_m": hit[3],
                            "gazetteer_km": round(hit[4], 2)})
    return out


def _page_text(path):
    html = path.read_text(errors="ignore")
    html = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", html)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def page_rows(formations, points, records):
    by_url = {}
    for source in PAGE_SOURCES:
        manifest = CACHE / source / "manifest.jsonl"
        if not manifest.exists():
            continue
        with manifest.open() as f:
            for line in f:
                d = json.loads(line)
                if d.get("path") and d.get("url"):
                    by_url[d["url"]] = CACHE / source / d["path"]
    out = []
    for r in records:
        if r["source"] not in PAGE_SOURCES:
            continue
        fid = r["formation_id"]
        if not _needs_coords(formations[fid]):
            continue
        path = by_url.get(r["url"])
        if not path or not path.exists():
            continue
        refs = {f"{a} {b} {c}" for a, b, c in IN_TEXT.findall(_page_text(path))
                if len(b) == len(c) and osgrid.to_wgs84(f"{a}{b}{c}")}
        if len(refs) != 1:
            continue
        ref = refs.pop()
        lat, lon, prec = osgrid.to_wgs84(ref)
        gkm = round(km(points[fid], (lat, lon)), 2) if fid in points else ""
        if gkm != "" and gkm > MAX_KM:
            continue
        out.append({"formation_id": fid, "source": r["source"], "source_ref": r["source_ref"],
                    "raw": ref, "ref": ref, "how": "formation_page", "lat": lat, "lon": lon,
                    "precision_m": prec, "gazetteer_km": gkm})
    return out


def main():
    csv.field_size_limit(10 ** 9)
    formations = _formations()
    points = _gazetteer_points()
    with (INDEX / "source_records.csv").open(newline="") as f:
        records = list(csv.DictReader(f))
    source_ids = {(r["source"], r["source_ref"]): r["formation_id"] for r in records}
    rows = vigay_rows(formations, points, source_ids) + page_rows(formations, points, records)
    best = {}
    for r in rows:     # one per formation: the finest reference
        if r["formation_id"] not in best or r["precision_m"] < best[r["formation_id"]]["precision_m"]:
            best[r["formation_id"]] = r
    GEO.mkdir(parents=True, exist_ok=True)
    with (GEO / "grid_refs.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(sorted(best.values(), key=lambda r: r["formation_id"]))
    hows = {}
    for r in best.values():
        hows[r["how"]] = hows.get(r["how"], 0) + 1
    print(f"grid refs recovered: {len(best)} {hows} -> {(GEO / 'grid_refs.csv').relative_to(REPO)}")


if __name__ == "__main__":
    main()
