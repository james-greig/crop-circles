"""Load cropcirclesonline.com records into the index.

Every record becomes a new formation for now; matching against Vigay and
Crop Decoder (same date and place) is left to the de-duplication pass.
"""

import csv
import json
from pathlib import Path

from db.normalise import country_code, crop

SOURCE = "cropcirclesonline"
REPO = Path(__file__).resolve().parents[2]
CSV_PATH = REPO / "data" / "sources" / SOURCE / "records.csv"


def load(conn, registry, log=print):
    if not CSV_PATH.exists():
        log(f"{SOURCE}: {CSV_PATH} missing, skipped")
        return 0
    n = 0
    unknown = {}
    for r in csv.DictReader(CSV_PATH.open(newline="")):
        cc = country_code(r["country"])
        if cc is None:
            unknown[r["country"]] = unknown.get(r["country"], 0) + 1
        date = r["date"]
        prec = {10: "day", 7: "month", 4: "year"}.get(len(date), "unknown")
        has_gps = bool(r["lat"])
        fid = registry.assign(SOURCE, r["cco_id"], date[:4], cc)
        conn.execute(
            """INSERT INTO formations (id, name, date_found, date_found_precision, country, place,
                   lat, lon, location_method, crop, crop_raw)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (fid, r["place"] or None, date or None, prec, cc or "XX", r["place"] or None,
             float(r["lat"]) if has_gps else None, float(r["lon"]) if has_gps else None,
             "source_latlon" if has_gps else ("place_name" if r["place"] else None),
             crop(r["crop"].rstrip("?")), r["crop"] or None))
        conn.execute(
            """INSERT INTO source_records (formation_id, source, source_ref, url, fetched_at, raw)
               VALUES (?,?,?,?,?,?)""",
            (fid, SOURCE, r["cco_id"], r["detail_url"] or r["table_page"], "2026-12-19",
             json.dumps(r, ensure_ascii=False, sort_keys=True)))
        n += 1
    log(f"{SOURCE}: {n} new formations")
    if unknown:
        log(f"{SOURCE}: unmapped countries {unknown}")
    return n
