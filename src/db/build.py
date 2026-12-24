"""Rebuild the index from the source files, then export every table to CSV.

    python3 src/db/build.py

data/index/index.sqlite is rebuilt from scratch each time (not committed).
data/index/<table>.csv are the committed, diffable exports.
data/index/id_map.csv keeps formation IDs stable across rebuilds.
"""

import csv
import sqlite3
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

from db import dedupe  # noqa: E402
from db.ids import IdRegistry  # noqa: E402
from geo import apply as geocodes  # noqa: E402
from analysis import score  # noqa: E402
from geometry import store as geometry_store  # noqa: E402
from ingest import photos  # noqa: E402
from ingest import review  # noqa: E402
from ingest import evidence  # noqa: E402
from ingest import (connector_index, cropcirclesonline_index, cropdecoder_index,  # noqa: E402
                    iccra_index, vigay_index)

REPO = SRC.parent
INDEX = REPO / "data" / "index"
DB_PATH = INDEX / "index.sqlite"
SOURCES_CSV = REPO / "data" / "sources" / "sources.csv"

# One per source. Earlier sources win; later ones fill gaps and join by shared IDs.
INGESTERS = [vigay_index.load, cropdecoder_index.load, connector_index.load,
             cropcirclesonline_index.load, iccra_index.load]
LOAD_ORDER = ["vigay_iccdb", "crop_decoder", "connector", "cropcirclesonline", "iccra"]

TABLES = {  # table -> sort key for export
    "sources": "source",
    "formations": "id",
    "source_records": "source, source_ref",
    "observations": "obs_id",
    "claims": "claim_id",
    "press_reports": "report_id",
    "encoded_content": "content_id",
    "context": "formation_id",
    "geometry": "formation_id",
    "photos": "formation_id, source, source_ref, photo_url",
    "hypothesis_scores": "formation_id, hypothesis",
    "scope": "formation_id",
}


def build(db_path=DB_PATH, export=True):
    INDEX.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    conn.executescript((SRC / "db" / "schema.sql").read_text())

    with SOURCES_CSV.open(newline="") as f:
        for row in csv.DictReader(f):
            cols = ", ".join(row)
            conn.execute(f"INSERT INTO sources ({cols}) VALUES ({', '.join('?' * len(row))})",
                         list(row.values()))

    registry = IdRegistry(INDEX / "id_map.csv")
    dedupe.split(registry, INDEX, LOAD_ORDER)
    for load in INGESTERS:
        load(conn, registry)
    dedupe.run(conn, registry, INDEX)
    n_placeholder, n_wrong = geocodes.drop_errors(conn, resolve=registry.resolve)
    print(f"locations: archive coordinates dropped: {n_placeholder} at a placeholder point, "
          f"{n_wrong} more than {geocodes.WRONG_KM} km from a confirmed place match")
    geocodes.load(conn, resolve=registry.resolve)
    photos.load(conn)
    n_obs, n_claims, skipped = review.load(conn)
    print(f"review: {n_obs} observations, {n_claims} claims loaded"
          + (f" ({skipped} skipped: formation no longer in the index)" if skipped else ""))
    n_dated, dated_skipped = evidence.load_claims(conn)
    print(f"dated claims: {n_dated} loaded"
          + (f" ({dated_skipped} skipped: formation no longer in the index)" if dated_skipped else ""))
    n_press, press_skipped = evidence.load_press(conn)
    print(f"press reports: {n_press} loaded"
          + (f" ({press_skipped} skipped: formation no longer in the index)" if press_skipped else ""))
    n_geo, geo_skipped = geometry_store.load(conn, resolve=registry.resolve)
    print(f"geometry: {n_geo} accepted traces loaded with their SVG"
          + (f" ({len(geo_skipped)} skipped: {', '.join(geo_skipped[:5])})" if geo_skipped else ""))
    n_scores, scores_skipped = score.load(conn)
    print(f"scores: {n_scores} hypothesis scores loaded (src/analysis/score.py)"
          + (f" ({scores_skipped} skipped: formation no longer in the index)" if scores_skipped else ""))
    n_scope, skipped_scope = review.load_scope(conn, resolve=registry.resolve)
    print(f"scope: {n_scope} formation(s) reviewed as out of scope"
          + (f" ({skipped_scope} skipped: merged or no longer in the index)" if skipped_scope else ""))
    conn.commit()
    registry.save()

    if export:
        for table, order in TABLES.items():
            cols = [r[1] for r in conn.execute(f"PRAGMA table_info({table})")
                    if not (table == "geometry" and r[1] in geometry_store.NOT_EXPORTED)]
            cur = conn.execute(f"SELECT {', '.join(cols)} FROM {table} ORDER BY {order}")
            with (INDEX / f"{table}.csv").open("w", newline="") as f:
                w = csv.writer(f)
                w.writerow([d[0] for d in cur.description])
                w.writerows(cur)
    n = conn.execute("SELECT count(*) FROM formations").fetchone()[0]
    conn.close()
    print(f"index: {n} formations -> {DB_PATH.relative_to(REPO)} (+ CSV exports)")


if __name__ == "__main__":
    build()
