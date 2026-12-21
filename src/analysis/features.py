"""One row of geometric features per formation, from its vector geometry.

    python3 src/analysis/features.py   # data/geometry/*.json -> data/analysis/geometry_features.csv
"""

import csv
import math
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

from analysis import construction, ratios, symmetry  # noqa: E402
from geometry import raster, shapes  # noqa: E402

REPO = SRC.parent
GEOMETRY = REPO / "data" / "geometry"
OUT = REPO / "data" / "analysis" / "geometry_features.csv"

# (target set, measure) variants reported for every formation
RATIO_TESTS = [("diatonic", "radius"), ("diatonic", "area"), ("small_integer", "radius"),
               ("constants", "radius")]


def compute(design, ratio_tol=0.01, trials=2000):
    s = design["shapes"]
    sym = symmetry.find(design)
    # An idealised trace has the symmetry the photo supported put into it (vectorise.py); the symmetry
    # columns are measured on the trace before that, so they are not just what was put in.
    measured = design.get("measured")
    sym_seen = symmetry.find(dict(design, shapes=measured["shapes"])) if measured else sym
    row = {
        "formation_id": design.get("formation_id", ""),
        "n_shapes": len(s),
        "n_standing": sum(shapes.fill(x) == "standing" for x in s),
        "extent_m": round(shapes.extent(design, sym["centre"]), 2),
        "symmetry_group": sym_seen["group"],
        "rot_order": sym_seen["rot_order"],
        "rot_order_approx": sym_seen["rot_order_approx"],
        "approx_fraction": round(sym_seen["approx_fraction"], 3),
        "mirror_axes": sym_seen["mirror_axes"],
        "mirror_axes_approx": sym_seen["mirror_axes_approx"],
        "symmetry_tol_m": round(sym_seen["tol"], 3),
        "symmetry_imposed": (design.get("idealised") or {}).get("rotation", 1),
    }
    row.update(construction.relations(design))
    row.update(construction.description_length(design, sym, symmetry.Index))
    row.update({k: round(v, 1) for k, v in raster.measure(design).items()})
    radii = construction.distinct_radii(design)
    for target_set, measure in RATIO_TESTS:
        r = ratios.test(radii, target_set, measure, tol=ratio_tol, trials=trials)
        key = f"ratio_{target_set}_{measure}"
        row[f"{key}_resolvable"] = r["n_resolvable"] if r else 0
        row[f"{key}_hits"] = r["hits"] if r else 0
        row[f"{key}_expected"] = round(r["expected"], 2) if r else ""
        row[f"{key}_p"] = round(r["p"], 4) if r else ""
    return row


def main(geometry=GEOMETRY, out=OUT):
    files = sorted(geometry.glob("*.json")) if geometry.exists() else []
    if not files:
        sys.exit(f"no geometry files in {geometry}")
    rows = []
    for p in files:
        try:
            design = shapes.load(p)
        except ValueError as e:
            print(f"skip {p.name}: {e}")
            continue
        design.setdefault("formation_id", p.stem)
        rows.append(compute(design))
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: ("inf" if v == math.inf else v) for k, v in r.items()})
    print(f"features: {len(rows)} formations -> {out.relative_to(REPO)}")


if __name__ == "__main__":
    main()
