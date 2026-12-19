"""Load Crop Decoder records into the index.

A record whose reference codes include Lucy Pringle's "LP-CCDB" code (which
is Vigay's ICCDB ID) joins the formation already loaded from Vigay; its
values only fill fields Vigay left empty. Every other record becomes a new
formation. Fuzzy matching (same date and place) is left to a later
de-duplication pass, so some formations may appear twice until then.
"""

import csv
import json
import re
from pathlib import Path

from db.normalise import country_code, crop

SOURCE = "crop_decoder"
REPO = Path(__file__).resolve().parents[2]
CSV_PATH = REPO / "data" / "sources" / SOURCE / "records.csv"

FILL = ["name", "date_found", "date_found_precision", "country", "region", "place",
        "lat", "lon", "location_precision_m", "location_method", "crop", "crop_raw",
        "diameter_m"]


def size_m(raw):
    """'120ft' or '36m' -> metres; anything less plain -> None."""
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(ft|feet|m|metres|meters)\s*", raw or "", re.I)
    if not m:
        return None
    v = float(m.group(1))
    return round(v * 0.3048, 1) if m.group(2).lower().startswith("f") else v


def load(conn, registry, log=print):
    if not CSV_PATH.exists():
        log(f"{SOURCE}: {CSV_PATH} missing, skipped")
        return 0
    rows = list(csv.DictReader(CSV_PATH.open(newline="")))
    new = joined = 0
    unknown = {}
    for r in rows:
        cc = country_code(r["country"])
        if r["country"] and cc is None:
            unknown[r["country"]] = unknown.get(r["country"], 0) + 1
        if r["date"]:
            found, prec = r["date"], "day"
        elif r["month"]:
            found, prec = f"{r['year']}-{int(r['month']):02d}", "month"
        else:
            found, prec = str(r["year"]), "year"
        values = {
            "name": r["name"] or None, "date_found": found, "date_found_precision": prec,
            "country": cc or "XX", "region": r["county"] or None, "place": r["place"] or None,
            "lat": float(r["lat"]) if r["lat"] else None,
            "lon": float(r["lon"]) if r["lon"] else None,
            "location_precision_m": None,
            "location_method": "source_latlon" if r["lat"] else ("place_name" if r["place"] else None),
            "crop": crop(r["crop"]), "crop_raw": r["crop"] or None,
            "diameter_m": size_m(r["size_raw"]),
        }

        same = registry.get("vigay_iccdb", r["vigay_id"]) if r["vigay_id"] else None
        if same and conn.execute("SELECT 1 FROM formations WHERE id=?", (same,)).fetchone():
            fid = registry.assign(SOURCE, r["cd_id"], r["year"], cc, same_as=same)
            sets = ", ".join(
                f"{k} = CASE WHEN {k} IS NULL OR {k} IN ('unknown','XX') THEN ? ELSE {k} END"
                for k in FILL)
            conn.execute(f"UPDATE formations SET {sets} WHERE id = ?",
                         [values[k] for k in FILL] + [fid])
            joined += 1
        else:
            fid = registry.assign(SOURCE, r["cd_id"], r["year"], cc)
            cols = ["id"] + FILL
            conn.execute(f"INSERT INTO formations ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                         [fid] + [values[k] for k in FILL])
            new += 1
        conn.execute(
            """INSERT INTO source_records (formation_id, source, source_ref, url, fetched_at, raw)
               VALUES (?,?,?,?,?,?)""",
            (fid, SOURCE, r["cd_id"], r["page_url"], r["page_fetched"] or None,
             json.dumps(r, ensure_ascii=False, sort_keys=True)))
    log(f"{SOURCE}: {new} new formations, {joined} joined to Vigay records")
    if unknown:
        log(f"{SOURCE}: unmapped countries {unknown}")
    return new + joined
