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

from db.corrections import Corrections
from db.merge import upsert_formation
from db.normalise import country_code, crop, iso_date

SOURCE = "crop_decoder"
# Measured, not stated by the archive: for the 58 formations Vigay also lists with a 100 m
# grid reference, Crop Decoder's coordinates are a median 89 m and at the 90th percentile
# 353 m from it (2026-12-19). Many are converted from the same grid references.
GPS_PRECISION_M = 400
REPO = Path(__file__).resolve().parents[2]
CSV_PATH = REPO / "data" / "sources" / SOURCE / "records.csv"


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
    fixes = Corrections(SOURCE)
    for r in rows:
        cc = country_code(r["country"])
        if r["country"] and cc is None:
            unknown[r["country"]] = unknown.get(r["country"], 0) + 1
        found, prec = iso_date(r["date"])
        if prec in ("day", "month"):
            pass
        elif r["month"]:
            found, prec = f"{r['year']}-{int(r['month']):02d}", "month"
        else:
            found, prec = str(r["year"]), "year"
        values = {
            "name": r["name"] or None, "date_found": found, "date_found_precision": prec,
            "country": cc or "XX", "region": r["county"] or None, "place": r["place"] or None,
            "lat": float(r["lat"]) if r["lat"] else None,
            "lon": float(r["lon"]) if r["lon"] else None,
            "location_precision_m": GPS_PRECISION_M if r["lat"] else None,
            "location_method": "source_latlon" if r["lat"] else ("place_name" if r["place"] else None),
            "crop": crop(r["crop"]), "crop_raw": r["crop"] or None,
            "diameter_m": size_m(r["size_raw"]),
        }
        fixes.apply(r["cd_id"], values)

        same = registry.get("vigay_iccdb", r["vigay_id"]) if r["vigay_id"] else None
        if same and conn.execute("SELECT 1 FROM formations WHERE id=?", (registry.resolve(same),)).fetchone():
            fid = registry.assign(SOURCE, r["cd_id"], r["year"], cc, same_as=registry.resolve(same))
        else:
            fid = registry.assign(SOURCE, r["cd_id"], r["year"], cc)
        if upsert_formation(conn, fid, values) == "new":
            new += 1
        else:
            joined += 1
        conn.execute(
            """INSERT INTO source_records (formation_id, source, source_ref, url, fetched_at, raw)
               VALUES (?,?,?,?,?,?)""",
            (fid, SOURCE, r["cd_id"], r["page_url"], r["page_fetched"] or None,
             json.dumps(r, ensure_ascii=False, sort_keys=True)))
    fixes.check_all_used()
    log(f"{SOURCE}: {new} new formations, {joined} joined to existing ones (Vigay IDs)")
    if unknown:
        log(f"{SOURCE}: unmapped countries {unknown}")
    return new + joined
