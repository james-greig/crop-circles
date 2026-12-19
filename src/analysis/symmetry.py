"""Symmetry group of a design: rotation order n and mirror lines.

A rotation or reflection is a symmetry if it maps every shape onto a shape of
the same type and fill whose parameters agree within the tolerance (by
default twice the position error, and at least 1% of the design's size).
Reported twice:
  strict  every shape matches;
  approx  at least `approx` of the shapes match (a design that is symmetric
          apart from one feature, such as a key or a tail).

Candidate centres are the mean of the shapes' centroids (fixed by every
symmetry of the whole design) and the centres of the largest circles, rings
and arcs (for designs whose symmetric core has an extra feature).
"""

import math

from geometry.shapes import centroid, err, extent, fill, reflection, rotation, sample, transform

MAX_ORDER = 72


def default_tol(design, centre=(0.0, 0.0)):
    errs = [err(s, design) for s in design["shapes"]]
    return max(2 * max(errs), 0.01 * extent(design, centre))


class Index:
    """Shapes bucketed by type, fill and centroid, for fast matching."""

    def __init__(self, shapes, tol):
        self.tol = tol
        self.cells = {}
        self.samples = {}
        for i, s in enumerate(shapes):
            x, y = centroid(s)
            key = (s["type"], fill(s), round(x / tol), round(y / tol))
            self.cells.setdefault(key, []).append(i)
            if s["type"] in ("path", "polygon"):
                self.samples[i] = sample(s, tol / 2)
        self.shapes = shapes

    def find(self, s):
        x, y = centroid(s)
        gx, gy = round(x / self.tol), round(y / self.tol)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for i in self.cells.get((s["type"], fill(s), gx + dx, gy + dy), ()):
                    if _same(s, self.shapes[i], self.tol, self.samples.get(i)):
                        return i
        return None


def _close(p, q, tol):
    return math.hypot(p[0] - q[0], p[1] - q[1]) <= tol


def _arc_ends(s):
    r = (s["r_in"] + s["r_out"]) / 2
    a0, a1 = math.radians(s["a0"]), math.radians(s["a1"])
    return [(s["cx"] + r * math.cos(a), s["cy"] + r * math.sin(a)) for a in (a0, a1)]


def _hausdorff_ok(a, b, tol):
    return (all(any(_close(p, q, tol) for q in b) for p in a)
            and all(any(_close(p, q, tol) for p in a) for q in b))


def _same(s, t, tol, t_samples=None):
    kind = s["type"]
    if kind in ("circle", "ring", "arc"):
        if not _close((s["cx"], s["cy"]), (t["cx"], t["cy"]), tol):
            return False
        keys = ("r",) if kind == "circle" else ("r_in", "r_out")
        if any(abs(s[k] - t[k]) > tol for k in keys):
            return False
        if kind == "arc":
            (p0, p1), (q0, q1) = _arc_ends(s), _arc_ends(t)
            return _close(p0, q0, tol) and _close(p1, q1, tol)
        return True
    if kind == "path" and abs(s["width"] - t["width"]) > tol:
        return False
    return _hausdorff_ok(sample(s, tol / 2), t_samples or sample(t, tol / 2), tol)


def matched_fraction(shapes, m, origin, index):
    hits = sum(index.find(transform(s, m, origin)) is not None for s in shapes)
    return hits / len(shapes)


def _candidate_centres(shapes, tol, n_largest=10):
    pts = [centroid(s) for s in shapes]
    out = [(sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))]
    round_ = sorted((s for s in shapes if "cx" in s), key=lambda s: -s.get("r", s.get("r_out", 0)))
    for s in round_:
        c = (s["cx"], s["cy"])
        if all(not _close(c, o, tol) for o in out):
            out.append(c)
        if len(out) > n_largest:
            break
    return out


def _is_continuous(shapes, centre, tol):
    return all(s["type"] in ("circle", "ring") or (s["type"] == "arc" and (s["a1"] - s["a0"]) % 360 == 0
                                                    and s["a1"] != s["a0"])
               for s in shapes) and all(_close((s["cx"], s["cy"]), centre, tol) for s in shapes)


def _mirror_axes(shapes, centre, tol, index, approx):
    """(strict count, approx count) of mirror lines through centre."""
    angles = []
    for s in shapes:
        x, y = centroid(s)
        if math.hypot(x - centre[0], y - centre[1]) > tol:
            angles.append(math.degrees(math.atan2(y - centre[1], x - centre[0])) % 180)
    if not angles:
        angles = [0.0]
    angles.sort()
    cands = angles + [(a + b) / 2 for a, b in zip(angles, angles[1:] + [angles[0] + 180])]
    uniq = []
    for a in sorted(x % 180 for x in cands):
        if not uniq or a - uniq[-1] > 0.5:
            uniq.append(a)
    if len(uniq) > 1 and uniq[0] + 180 - uniq[-1] <= 0.5:
        uniq.pop()
    strict = loose = 0
    for a in uniq:
        f = matched_fraction(shapes, reflection(a), centre, index)
        strict += f == 1.0
        loose += f >= approx
    return strict, loose


def _group_fraction(shapes, n, centre, index, approx):
    """Smallest matched fraction over every rotation k * 360/n, k = 1..n-1.

    Checking only the smallest rotation is not enough: in a dense ring of 24
    elements a 360/25 turn moves each one by less than the tolerance, but the
    other turns of a 25-fold group do not fit. Stops early once below approx.
    """
    worst = 1.0
    for k in range(1, n):
        worst = min(worst, matched_fraction(shapes, rotation(360 * k / n), centre, index))
        if worst < approx:
            break
    return worst


def find(design, tol=None, approx=0.9, max_order=MAX_ORDER):
    """{centre, rot_order, rot_order_approx, approx_fraction, mirror_axes, mirror_axes_approx, group}.

    rot_order is math.inf for designs made only of circles and rings on one
    centre, and 1 when no rotation fits.
    """
    shapes = design["shapes"]
    pts = [centroid(s) for s in shapes]
    tol = tol or default_tol(design, (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)))
    index = Index(shapes, tol)
    best = None
    for c in _candidate_centres(shapes, tol):
        if _is_continuous(shapes, c, tol):
            return {"centre": c, "rot_order": math.inf, "rot_order_approx": math.inf,
                    "approx_fraction": 1.0, "mirror_axes": math.inf, "mirror_axes_approx": math.inf,
                    "group": "O(2)", "tol": tol}
        strict, loose, loose_frac = 1, 1, 1.0
        for n in range(2, max_order + 1):
            f = _group_fraction(shapes, n, c, index, approx)
            if f == 1.0:
                strict = n
            if f >= approx:
                loose, loose_frac = n, f
        key = (strict, loose, loose_frac)
        if best is None or key > best[0]:
            best = (key, c)
    (strict, loose, loose_frac), c = best
    mirrors, mirrors_approx = _mirror_axes(shapes, c, tol, index, approx)
    group = (f"D{strict}" if mirrors >= strict else f"C{strict}") if mirrors else f"C{strict}"
    return {"centre": c, "rot_order": strict, "rot_order_approx": loose, "approx_fraction": loose_frac,
            "mirror_axes": mirrors, "mirror_axes_approx": mirrors_approx, "group": group, "tol": tol}
