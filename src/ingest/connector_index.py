"""Load the Crop Circle Connector's listed formations into the index.

Rumour listings are loaded too (a rumour is still a report), with the listing
kind kept in source_records.raw; the de-duplication pass joins formations
other sources also list.
"""

import csv
import json
from pathlib import Path

from db.merge import upsert_formation
from db.normalise import partial_date

SOURCE = "connector"
REPO = Path(__file__).resolve().parents[2]
CSV_PATH = REPO / "data" / "sources" / SOURCE / "records.csv"


def load(conn, registry, log=print):
    if not CSV_PATH.exists():
        log(f"{SOURCE}: {CSV_PATH} missing, skipped")
        return 0
    n = 0
    for r in csv.DictReader(CSV_PATH.open(newline="")):
        found, prec = partial_date(r["date_text"], r["year"])
        cc = r["country"] or "XX"
        fid = registry.assign(SOURCE, r["connector_id"], r["year"], cc)
        upsert_formation(conn, fid, {
            "name": r["place"] or None, "date_found": found, "date_found_precision": prec,
            "country": cc, "region": r["region"] or None, "place": r["place"] or None,
            "location_method": "place_name" if r["place"] else None})
        conn.execute(
            """INSERT INTO source_records (formation_id, source, source_ref, url, fetched_at, raw)
               VALUES (?,?,?,?,?,?)""",
            (fid, SOURCE, r["connector_id"], r["formation_url"], "2026-12-19",
             json.dumps(r, ensure_ascii=False, sort_keys=True)))
        n += 1
    log(f"{SOURCE}: {n} formations")
    return n
