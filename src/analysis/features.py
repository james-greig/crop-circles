"""One row of geometric features per formation, from its vector geometry.

    python3 src/analysis/features.py   # data/geometry/*.json -> data/analysis/geometry_features.csv

Every column is read from the trace as measured (shapes.measured), never from the idealised
trace: idealising puts symmetry, shared centres and radii and exact copies into the shapes, which
are among the things these columns measure (docs/vectoriser-review-2026-12.md, 2.3).

Some columns cannot be measured on the traces we have, and are left blank rather than filled
from the idealised trace (NOT_MEASURED says why). Until the fitted layer of the review's
architecture exists:
  - symmetry by shape matching: a measured trace cuts each copy of a motif into different
    pieces, so no rotation matches (review 2.4); symmetry_found and symmetry_score are the
    vectoriser's own photo-based order and score, and are biased upwards;
  - description length: on a measured trace it counts the pieces the trace was cut into, and on
    an idealised one the copies the vectoriser made (review 2.3, 2.4).
Angles and roundness are not measured by any column (review 2.5); ratios count only if their own
error is within the tolerance (ratios.py).
"""

import csv
import math
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

from analysis import construction, ratios  # noqa: E402
from geometry import raster, shapes  # noqa: E402

REPO = SRC.parent
GEOMETRY = REPO / "data" / "geometry"
OUT = REPO / "data" / "analysis" / "geometry_features.csv"

# (target set, measure) variants reported for every formation
RATIO_TESTS = [("diatonic", "radius"), ("diatonic", "area"), ("small_integer", "radius"),
               ("constants", "radius")]


# columns left blank, and why (see the module docstring)
NOT_MEASURED = {
    "symmetry_group": "shape matching fails on fragmented traces",
    "rot_order": "shape matching fails on fragmented traces",
    "rot_order_approx": "shape matching fails on fragmented traces",
    "approx_fraction": "shape matching fails on fragmented traces",
    "mirror_axes": "shape matching fails on fragmented traces",
    "mirror_axes_approx": "shape matching fails on fragmented traces",
    "params_raw": "counts trace fragments or imposed copies",
    "params_symmetric": "counts trace fragments or imposed copies",
    "orbits": "counts trace fragments or imposed copies",
}


def compute(design, ratio_tol=0.01, trials=2000):
    """One feature row, from the design's measured layer. ValueError if it has none."""
    m = shapes.measured(design)
    s = m["shapes"]
    ideal = design.get("idealised") or {}
    row = {
        "formation_id": design.get("formation_id", ""),
        "geometry_layer": "measured",
        "n_shapes": len(s),
        "n_standing": sum(shapes.fill(x) == "standing" for x in s),
        "extent_m": round(shapes.extent(m, tuple(ideal.get("centre") or (0.0, 0.0))), 2),
        **{k: "" for k in NOT_MEASURED},
        # the vectoriser's photo-based symmetry: the order it found and averaged into the idealised
        # trace (1 when none was), with its score on a chance-to-perfect scale
        "symmetry_found": ideal.get("rotation") or 1,
        "symmetry_score": ideal.get("score", ""),
    }
    row.update(construction.relations(m))
    row.update({k: round(v, 1) for k, v in raster.measure(m).items()})
    radii = construction.distinct_radii(m)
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
        try:
            rows.append(compute(design))
        except ValueError as e:
            print(f"skip {p.name}: {e}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: ("inf" if v == math.inf else v) for k, v in r.items()})
    print(f"features: {len(rows)} formations -> {out.relative_to(REPO)}")


if __name__ == "__main__":
    main()
