"""Load ICCRA's USA records into the index (new formations; the de-duplication
pass joins those that other sources also list)."""

import csv
import json
from pathlib import Path

from db.merge import upsert_formation
from db.normalise import crop, partial_date

SOURCE = "iccra"
REPO = Path(__file__).resolve().parents[2]
CSV_PATH = REPO / "data" / "sources" / SOURCE / "records.csv"


def load(conn, registry, log=print):
    if not CSV_PATH.exists():
        log(f"{SOURCE}: {CSV_PATH} missing, skipped")
        return 0
    n = 0
    for r in csv.DictReader(CSV_PATH.open(newline="")):
        found, prec = partial_date(r["date_text"], r["year"])
        region = ", ".join(x for x in (r["county"], r["state"]) if x) or None
        fid = registry.assign(SOURCE, r["iccra_id"], r["year"], "US")
        upsert_formation(conn, fid, {
            "name": r["place"] or None, "date_found": found, "date_found_precision": prec,
            "country": "US", "region": region, "place": r["place"] or None,
            "location_method": "place_name" if r["place"] else None,
            "crop": crop(r["crop"]), "crop_raw": r["crop"] or None})
        conn.execute(
            """INSERT INTO source_records (formation_id, source, source_ref, url, fetched_at, raw)
               VALUES (?,?,?,?,?,?)""",
            (fid, SOURCE, r["iccra_id"], r["report_url"] or r["year_page"], "2026-12-19",
             json.dumps(r, ensure_ascii=False, sort_keys=True)))
        n += 1
    log(f"{SOURCE}: {n} formations")
    return n
