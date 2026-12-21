"""Fill in coordinates from data/geo during the build.

Only formations with no coordinates from any archive are filled, and only
where the record's place and region text still matches what was matched
(a changed record waits for the next run). Archive coordinates win, except
where they are known to be wrong (drop_errors below); after them, grid
references the parsers missed (grid_refs.csv, from gridfix.py), then
place-name matches (geocodes.csv, from geocode.py).

Archive coordinates are dropped, before anything is filled, when
1. a placeholder: the same point (to 5 decimal places) is given to
   formations in PLACEHOLDER_REGIONS or more different regions, which no
   real field can be (one archive gives 53.80065, -4.06494, in the Irish
   Sea, to formations in five counties); or
2. a place match that the record's own county confirms (geocodes.csv,
   checked = yes) is more than WRONG_KM from the archive's coordinates, and
   those are still the coordinates in the index. Errors of confirmed
   matches run to 46 km where the gazetteer picked a same-named hill, then
   jump to 98 km and beyond, where every case is an archive error (at sea,
   in another county, or a default point in America).
Both rules read only coordinates and place and region text.

Rows name formations by ID. A formation merged away by de-duplication after
the row was written is followed to the one it joined (resolve, from the
build's ID registry), so its grid reference or correction is not lost.
"""

import csv
from pathlib import Path

GEO = Path(__file__).resolve().parents[2] / "data" / "geo"


def _rows(path):
    if not path.exists():
        return []
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


PLACEHOLDER_REGIONS = 3
WRONG_KM = 50


def _same(fid):
    return fid


def drop_errors(conn, geo=GEO, resolve=_same):
    """Clear archive coordinates known to be wrong; returns (placeholder formations, contradicted formations)."""
    clear = ("UPDATE formations SET lat = NULL, lon = NULL, location_precision_m = NULL, "
             "location_method = CASE WHEN coalesce(place, '') != '' THEN 'place_name' END WHERE id = ?")
    points = {}
    for fid, lat, lon, country, region in conn.execute(
            "SELECT id, lat, lon, coalesce(country, ''), lower(trim(coalesce(region, ''))) FROM formations "
            "WHERE lat IS NOT NULL AND location_method != 'gazetteer'"):
        pts = points.setdefault((round(lat, 5), round(lon, 5)), ([], set()))
        pts[0].append(fid)
        pts[1].add((country, region))
    n_placeholder = 0
    for ids, regions in points.values():
        if len(regions) >= PLACEHOLDER_REGIONS:
            for fid in ids:
                n_placeholder += conn.execute(clear, (fid,)).rowcount
    n_wrong = 0
    same = clear.replace("WHERE id = ?", "WHERE id = ? AND round(lat, 5) = round(?, 5) AND round(lon, 5) = round(?, 5)")
    for r in _rows(Path(geo) / "geocodes.csv"):
        if r["checked"] == "yes" and r["error_m"] and float(r["error_m"]) > WRONG_KM * 1000 and r["source_lat"]:
            n_wrong += conn.execute(same, (resolve(r["formation_id"]), float(r["source_lat"]),
                                           float(r["source_lon"]))).rowcount
    return n_placeholder, n_wrong


def load(conn, geo=GEO, resolve=_same):
    """Returns (grid refs applied, place-name matches applied)."""
    n_grid = 0
    for r in _rows(Path(geo) / "grid_refs.csv"):
        method = "os_grid_ref_inferred" if r["how"] == "square_inferred" else "os_grid_ref_page"
        n_grid += conn.execute(
            "UPDATE formations SET lat = ?, lon = ?, location_precision_m = ?, location_method = ? "
            "WHERE id = ? AND lat IS NULL",
            (float(r["lat"]), float(r["lon"]), float(r["precision_m"]), method,
             resolve(r["formation_id"]))).rowcount
    n_names = 0
    for r in _rows(Path(geo) / "geocodes.csv"):
        if r["status"] != "resolved":
            continue
        n_names += conn.execute(
            "UPDATE formations SET lat = ?, lon = ?, location_precision_m = ?, "
            "location_method = 'gazetteer' WHERE id = ? AND lat IS NULL "
            "AND coalesce(place, '') = ? AND coalesce(region, '') = ?",
            (float(r["lat"]), float(r["lon"]), float(r["precision_m"]), resolve(r["formation_id"]),
             r["place"], r["region"])).rowcount
    return n_grid, n_names
