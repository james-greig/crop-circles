"""Load the recovered Vigay ICCDB records (facts-only CSV) into the index."""

import csv
import json
from pathlib import Path

from db.normalise import country_code, crop, partial_date
from geo import osgrid

SOURCE = "vigay_iccdb"
REPO = Path(__file__).resolve().parents[2]
CSV_PATH = REPO / "data" / "sources" / SOURCE / "records.csv"

# Vigay's ID prefixes, used only when the record names no country we know.
ID_PREFIX = {"uk": "GB", "us": "US", "au": "AU", "as": "AT", "ca": "CA", "ge": "DE", "de": "DE",
             "fr": "FR", "nl": "NL", "it": "IT", "cz": "CZ", "jp": "JP", "nz": "NZ", "ch": "CH",
             "be": "BE", "pl": "PL", "es": "ES", "hu": "HU", "se": "SE", "no": "NO", "dk": "DK",
             "ru": "RU", "br": "BR", "ie": "IE", "il": "IL", "sk": "SK", "si": "SI", "hr": "HR"}


def load(conn, registry, log=print):
    if not CSV_PATH.exists():
        log(f"{SOURCE}: {CSV_PATH} missing, skipped")
        return 0
    rows = list(csv.DictReader(CSV_PATH.open(newline="")))
    unknown_countries = {}
    n = 0
    for r in rows:
        cc = country_code(r["country"]) or ID_PREFIX.get(r["id_country_code"])
        if cc is None:
            unknown_countries[r["country"] or r["id_country_code"]] = \
                unknown_countries.get(r["country"] or r["id_country_code"], 0) + 1
        found, found_p = partial_date(r["date_reported"], r["year"])
        appeared, appeared_p = (partial_date(r["date_created"], r["year"])
                                if r["date_created"] else (None, "unknown"))

        lat = lon = precision = None
        method = "place_name" if r["place"] else None
        if r["os_grid_ref"]:
            ll = osgrid.to_wgs84(r["os_grid_ref"])
            if ll:
                lat, lon, precision = ll
                method = "os_grid_ref"

        fid = registry.assign(SOURCE, r["vigay_id"], r["year"], cc)
        conn.execute(
            """INSERT INTO formations (id, name, date_found, date_found_precision,
                   date_appeared, date_appeared_precision, country, region, place,
                   lat, lon, location_precision_m, location_method, crop, crop_raw)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (fid, r["place"] or None, found, found_p, appeared, appeared_p,
             cc or "XX", r["county"] or None, r["place"] or None,
             lat, lon, precision, method, crop(r["crop"]), r["crop"] or None))
        conn.execute(
            """INSERT INTO source_records (formation_id, source, source_ref, url, fetched_at, raw)
               VALUES (?,?,?,?,?,?)""",
            (fid, SOURCE, r["vigay_id"], r["wayback_url"], "2026-12-19",
             json.dumps(r, ensure_ascii=False, sort_keys=True)))
        n += 1
    log(f"{SOURCE}: {n} formations")
    if unknown_countries:
        log(f"{SOURCE}: unmapped countries {unknown_countries}")
    return n
