"""Fill in coordinates from data/geo during the build.

Only formations with no coordinates from any archive are filled, and only
where the record's place and region text still matches what was matched
(a changed record waits for the next run). Archive coordinates always win;
after them, grid references the parsers missed (grid_refs.csv, from
gridfix.py), then place-name matches (geocodes.csv, from geocode.py).
"""

import csv
from pathlib import Path

GEO = Path(__file__).resolve().parents[2] / "data" / "geo"


def _rows(path):
    if not path.exists():
        return []
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def load(conn, geo=GEO):
    """Returns (grid refs applied, place-name matches applied)."""
    n_grid = 0
    for r in _rows(Path(geo) / "grid_refs.csv"):
        method = "os_grid_ref_inferred" if r["how"] == "square_inferred" else "os_grid_ref_page"
        n_grid += conn.execute(
            "UPDATE formations SET lat = ?, lon = ?, location_precision_m = ?, location_method = ? "
            "WHERE id = ? AND lat IS NULL",
            (float(r["lat"]), float(r["lon"]), float(r["precision_m"]), method,
             r["formation_id"])).rowcount
    n_names = 0
    for r in _rows(Path(geo) / "geocodes.csv"):
        if r["status"] != "resolved":
            continue
        n_names += conn.execute(
            "UPDATE formations SET lat = ?, lon = ?, location_precision_m = ?, "
            "location_method = 'gazetteer' WHERE id = ? AND lat IS NULL "
            "AND coalesce(place, '') = ? AND coalesce(region, '') = ?",
            (float(r["lat"]), float(r["lon"]), float(r["precision_m"]), r["formation_id"],
             r["place"], r["region"])).rowcount
    return n_grid, n_names
