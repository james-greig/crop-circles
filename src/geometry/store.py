"""Load accepted traces into the index's geometry table, each with its drawing.

Called by src/db/build.py. data/geometry/<formation id>.json stays the
committed master copy; the table holds the design JSON and the SVG drawn from
it, so the database carries the geometry alongside the rest of the record.
Drafts (data/geometry/drafts/) and perspective corrections (rectify/) are not
loaded: only traces a person has accepted.
"""

import json
from pathlib import Path

from geometry import shapes

REPO = Path(__file__).resolve().parents[2]
GEOMETRY = REPO / "data" / "geometry"

# How the drawing looks: flattened crop in ink, standing crop as the paper (the site's colours).
SVG_COLOURS = {"field": "#ebe3cc", "flat": "#1d2b4f", "standing": "#ebe3cc"}
SVG_PX = 600

# Too big for a diffable CSV, and data/geometry/<id>.json already holds the design.
NOT_EXPORTED = ("design", "svg")


def row(path, design, formation_id):
    src = design.get("source") or {}
    return {
        "formation_id": formation_id,
        "json_path": path.relative_to(REPO).as_posix() if path.is_relative_to(REPO) else str(path),
        "method": src.get("method", ""),
        "reviewed": "yes" if src.get("reviewed") else "no",
        "shapes": len(design["shapes"]),
        "across_m": round(2 * shapes.extent(design), 2),
        "design": json.dumps(design, separators=(",", ":")),
        "svg": shapes.to_svg(design, px=SVG_PX, colours=SVG_COLOURS),
    }


def load(conn, resolve=lambda i: i, geometry_dir=GEOMETRY):
    """Insert every accepted trace. Returns (loaded, skipped): skipped are files whose
    formation is no longer in the index, or whose formation already has a trace (merged)."""
    known = {r[0] for r in conn.execute("SELECT id FROM formations")}
    loaded, skipped, done = 0, [], set()
    for p in sorted(Path(geometry_dir).glob("CC-*.json")):
        design = shapes.load(p)
        fid = resolve(design.get("formation_id") or p.stem)
        if fid not in known or fid in done:
            skipped.append(p.name)
            continue
        done.add(fid)
        r = row(p, design, fid)
        conn.execute(f"INSERT INTO geometry ({', '.join(r)}) VALUES ({', '.join('?' * len(r))})",
                     list(r.values()))
        loaded += 1
    return loaded, skipped
