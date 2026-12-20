"""How a design could be set out: survey points, radii, relations, description length.

Every circle, ring and arc contributes its edge circles (a ring has two).
From those we count:
  centres        distinct centre points (each one a peg in the field)
  radii          distinct radius lengths (each one a tape length)
  concentric     pairs of circles sharing a centre
  tangent        pairs touching, outside or inside
  centre_on      one circle's centre on another's edge, the usual way to step
                 a design out with tape and pegs
Chance relations do happen in busy designs; their baseline is a
dataset-level test (docs/analysis.md), not part of these counts.

Description length is how many numbers specify the design once its rotation
symmetry is used: one shape from each orbit, plus the centre and the order.
"""

import math

from geometry.shapes import err, rotation, transform

PARAMS = {"circle": 3, "ring": 4, "arc": 6}


def edge_circles(design):
    """[(cx, cy, r, err)] for every distinct edge circle."""
    out = []
    for s in design["shapes"]:
        if s["type"] == "circle":
            radii = [s["r"]]
        elif s["type"] in ("ring", "arc"):
            radii = [r for r in (s["r_in"], s["r_out"]) if r > 0]
        else:
            continue
        e = err(s, design)
        for r in radii:
            c = (s["cx"], s["cy"], r, e)
            if not any(math.hypot(c[0] - o[0], c[1] - o[1]) <= 2 * e and abs(r - o[2]) <= 2 * e for o in out):
                out.append(c)
    return out


def _clusters(values, tol):
    """Number of groups when sorted values closer than tol are joined."""
    values = sorted(values)
    return sum(1 for a, b in zip([None] + values, values) if a is None or b - a > tol)


def _distinct_points(points, tol):
    reps = []
    for p in points:
        if not any(math.hypot(p[0] - q[0], p[1] - q[1]) <= tol for q in reps):
            reps.append(p)
    return reps


def relations(design, tol=None):
    circles = edge_circles(design)
    if tol is None:
        tol = 2 * max([c[3] for c in circles] or [0.5])
    counts = {"concentric": 0, "tangent": 0, "centre_on": 0}
    for i, (x1, y1, r1, _) in enumerate(circles):
        for x2, y2, r2, _ in circles[i + 1:]:
            d = math.hypot(x2 - x1, y2 - y1)
            if d <= tol:
                counts["concentric"] += 1
                continue
            if abs(d - (r1 + r2)) <= tol or abs(d - abs(r1 - r2)) <= tol:
                counts["tangent"] += 1
            counts["centre_on"] += (abs(d - r1) <= tol) + (abs(d - r2) <= tol)
    centres = _distinct_points([(c[0], c[1]) for c in circles], tol)
    return {
        "n_edge_circles": len(circles),
        "n_centres": len(centres),
        "n_radii": _clusters([c[2] for c in circles], tol),
        **counts,
    }


def distinct_radii(design, tol=None):
    """[(r, err)]: one per group of edge-circle radii closer than tol."""
    circles = sorted(edge_circles(design), key=lambda c: c[2])
    if tol is None:
        tol = 2 * max([c[3] for c in circles] or [0.5])
    groups = []
    for _, _, r, e in circles:
        if groups and r - groups[-1][-1][0] <= tol:
            groups[-1].append((r, e))
        else:
            groups.append([(r, e)])
    return [(sum(r for r, _ in g) / len(g), max(e for _, e in g)) for g in groups]


def params(shape):
    if shape["type"] in PARAMS:
        return PARAMS[shape["type"]]
    curved = sum(m is not None for m in shape.get("mids") or [])
    return 2 * (len(shape["points"]) + curved) + (1 if shape["type"] == "path" else 0)


def description_length(design, sym, index_factory):
    """{params_raw, params_symmetric, orbits}. sym is the result of symmetry.find."""
    shapes = design["shapes"]
    raw = sum(params(s) for s in shapes)
    n = sym["rot_order"]
    if n == math.inf:
        # concentric circles and rings: one centre, then just the radii
        radii = sum(1 if s["type"] == "circle" else 2 for s in shapes)
        return {"params_raw": raw, "params_symmetric": 2 + radii, "orbits": len(shapes)}
    if n <= 1:
        return {"params_raw": raw, "params_symmetric": raw, "orbits": len(shapes)}
    index = index_factory(shapes, sym["tol"])
    seen, orbits, total = set(), 0, 3  # centre (2) and order (1)
    for i, s in enumerate(shapes):
        if i in seen:
            continue
        orbits += 1
        total += params(s)
        seen.add(i)
        for k in range(1, n):
            j = index.find(transform(s, rotation(360 * k / n), sym["centre"]))
            if j is not None:
                seen.add(j)
    return {"params_raw": raw, "params_symmetric": min(total, raw), "orbits": orbits}
