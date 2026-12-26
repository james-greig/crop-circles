"""Score a trace against the truth it was made from (designs.py, render.py).

Everything is compared on the ground, in the truth's metres. The trace is carried there through the
exact chain that made it (ground -> photo -> corrected image -> the vectoriser's rounded frame -> the
trace's metres), so every error is counted where it lands: the correction's, the rounding's and the
vectoriser's. The trace's own scale (from the wheel gauge) is scored apart, as scale_err_pct, because
ratios do not depend on it.

What is scored, for one layer of a trace (measured or idealised):
  area_err_pct      flattened area, trace against design, inside the evaluation disc
  iou               overlap of the two flattened maps
  edge_med_m        median distance from a trace edge to the nearest true edge; edge_p90_m likewise
  missed_m2         design flattened, trace not: whole pieces only (more than TOL_M inside, 1 m2 or more)
  invented_m2       trace flattened where nothing was flattened on the ground (damage counts as flattened)
  damage_traced_m2  trace over visitors' damage: flattened, but not the design
  recall            share of the design's elements (each shape's visible part) the trace has
  precision         found elements over found elements plus invented pieces
  radius_err_*      each true circular edge refitted from the trace's edge on the ground: error in % of
                    its radius (median, largest), over the edges the trace shows at least half of
  roundness_pct     how far the outer edge is out of round in the trace's own metres
  scale_err_pct     the trace's metres against the ground's; anisotropy_pct: its stretch in one direction
  probes            the case's probes (designs.py), each pass or fail, with what was measured
The scores behind the pass marks of phase 3 (margins of error, planted departures, empty fields ...) are in
passmarks.py, the neutrality test in twins.py, and the harder designs' own kinds of probe in faults.py.
"""

import math

import cv2
import numpy as np

from benchmark import render

TOL_M = 0.3              # a band either side of a true edge where disagreement is edge error, not a missed piece
PIECE_M2 = 1.0           # pieces smaller than this are not counted
FOUND = 0.8              # an element is found when the trace covers this share of it (or leaves it standing)
RADIUS_TOL_M = 0.1       # a radius probe passes within this ...
RADIUS_TOL_PCT = 1.5     # ... or this share of the radius, whichever is larger
ROUND_TOL_PCT = 1.0      # a roundness probe passes within this many points


def to_ground(to_trace, P, steps=12):
    """Trace points (n, 2) on the ground: to_trace undone, by Newton's method."""
    P = np.asarray(P, float)
    h = 0.01
    J = np.linalg.inv(jacobian(to_trace))
    x0, y0 = to_trace(np.zeros(1), np.zeros(1))
    G = (P - [float(x0[0]), float(y0[0])]) @ J.T
    for _ in range(steps):
        u, v = to_trace(G[:, 0], G[:, 1])
        du, dv = P[:, 0] - u, P[:, 1] - v
        if not len(P) or np.nanmax(np.hypot(du, dv)) < 1e-7:
            break
        (ux, vx), (uy, vy) = to_trace(G[:, 0] + h, G[:, 1]), to_trace(G[:, 0], G[:, 1] + h)
        a, b, c, d = (ux - u) / h, (uy - u) / h, (vx - v) / h, (vy - v) / h
        det = a * d - b * c
        G = G + np.stack([(d * du - b * dv) / det, (a * dv - c * du) / det], 1)
    return G


def _dense(P, step=1.0):
    """The closed outline P with points at most step apart, so that a straight edge stays true through a lens."""
    Q = np.roll(P, -1, 0)
    n = np.maximum(1, np.ceil(np.hypot(*(Q - P).T) / step)).astype(int)
    k = np.repeat(np.arange(len(P)), n)
    t = (np.arange(len(k)) - np.repeat(np.cumsum(n) - n, n)) / np.repeat(n, n)
    return P[k] + (Q - P)[k] * t[:, None]


def trace_mask(shapes, X, Y, to_trace):
    """1 where the trace is flattened, at the ground raster's points (X, Y), through to_trace (ground m -> trace m).
    Each outline is carried to the ground and filled there exactly (render.fill), as the truth is."""
    ppm = 1 / float(X[0, 1] - X[0, 0])
    x0, y0 = float(X[0, 0]) - 0.5 / ppm, float(Y[0, 0]) + 0.5 / ppm
    m = np.zeros(X.shape, np.uint8)
    for P, v in render.outlines(shapes):
        G = to_ground(to_trace, _dense(P))
        render.fill(m, np.stack([(G[:, 0] - x0) * ppm, (y0 - G[:, 1]) * ppm], 1), v)
    return m


def jacobian(to_trace, x=0.0, y=0.0, h=1.0):
    """d(trace metres)/d(ground metres) at (x, y)."""
    def at(a, b):
        u, v = to_trace(np.array([[a]]), np.array([[b]]))
        return np.array([float(u[0, 0]), float(v[0, 0])])
    return np.column_stack([(at(x + h, y) - at(x - h, y)) / (2 * h), (at(x, y + h) - at(x, y - h)) / (2 * h)])


def _pieces(mask, ppm):
    """(count, m2) of connected pieces of mask of PIECE_M2 or more."""
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    areas = stats[1:, cv2.CC_STAT_AREA] / ppm ** 2
    big = areas[areas >= PIECE_M2]
    return int(len(big)), float(big.sum())


def _erode(mask, px):
    if px < 1:
        return mask
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * px + 1, 2 * px + 1))
    return cv2.erode(mask.astype(np.uint8), k)


def _edges(mask):
    m = mask.astype(np.uint8)
    return (m - _erode(m, 1)).astype(bool) | ((cv2.dilate(m, np.ones((3, 3), np.uint8)) - m).astype(bool))


def edge_points(tm, X, Y, cx, cy, r, ppm, band=1.5, rays=360):
    """Points (ground m) where the trace mask changes, on rays from (cx, cy), nearest radius r within band."""
    pts = []
    rs = np.arange(max(0.0, r - band), r + band, 0.5 / ppm)
    if len(rs) < 2:
        return np.zeros((0, 2))
    x0, y0 = X[0, 0], Y[0, 0]
    for k in range(rays):
        a = 2 * math.pi * k / rays
        xs, ys = cx + rs * math.cos(a), cy + rs * math.sin(a)
        j = np.round((xs - x0) * ppm).astype(int)
        i = np.round((y0 - ys) * ppm).astype(int)
        ok = (i >= 0) & (i < tm.shape[0]) & (j >= 0) & (j < tm.shape[1])
        if not ok.all():
            continue
        prof = tm[i, j].astype(int)
        ch = np.nonzero(np.diff(prof))[0]
        if len(ch) == 0:
            continue
        best = ch[np.argmin(np.abs(rs[ch] + 0.25 / ppm - r))]
        rr = rs[best] + 0.25 / ppm
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return np.array(pts)


def fit_circle(pts):
    """(cx, cy, r) by least squares (Kasa)."""
    x, y = pts[:, 0], pts[:, 1]
    A = np.column_stack([x, y, np.ones_like(x)])
    b = x * x + y * y
    c, *_ = np.linalg.lstsq(A, b, rcond=None)
    cx, cy = c[0] / 2, c[1] / 2
    return float(cx), float(cy), float(math.sqrt(max(c[2] + cx * cx + cy * cy, 0.0)))


def measure_edge(tm, X, Y, cx, cy, r, ppm, rays=360):
    """{coverage, r, dc} of a circular edge as the trace shows it, or {coverage} under half."""
    pts = edge_points(tm, X, Y, cx, cy, r, ppm, rays=rays)
    cov = len(pts) / rays
    if cov < 0.5:
        return {"coverage": round(cov, 2)}
    fx, fy, fr = fit_circle(pts)
    return {"coverage": round(cov, 2), "r": round(fr, 3), "dc": round(math.hypot(fx - cx, fy - cy), 3)}


def roundness_pct(tm, X, Y, case, ppm, to_trace):
    """How far the trace's outer edge is out of round, in % of radius, in the trace's own metres."""
    cx, cy, r = render.outer_edge(case)
    pts = edge_points(tm, X, Y, cx, cy, r, ppm, band=2.0)
    if len(pts) < 180:
        return None
    u, v = to_trace(pts[:, 0], pts[:, 1])
    (_, _), (a1, a2), _ = cv2.fitEllipse(np.column_stack([u, v]).astype(np.float32))
    return round((max(a1, a2) / min(a1, a2) - 1) * 100, 2)


def elements(case, gppm, half, build):
    """[(shape index, fill, visible-part mask)] for the design's shapes, each without what lies over it."""
    out, over = [], None
    for i, s in reversed(list(enumerate(case["design"]["shapes"]))):
        own = render.paint_design([dict(s, fill="flat")], gppm, half, build).astype(bool)
        vis = own if over is None else own & ~over
        over = own if over is None else over | own
        if vis.sum() / gppm ** 2 >= PIECE_M2:
            out.append((i, s.get("fill", "flat"), vis))
    return out[::-1]


def found(t, elems, gppm):
    """[(found, core mask)] for each of elements(): whether the trace t (True where flattened) has it."""
    out = []
    for _, fill, vis in elems:
        core = _erode(vis, int(round(TOL_M * gppm))).astype(bool)
        core = core if core.any() else vis
        share = t[core].mean()
        out.append((bool(share >= FOUND if fill == "flat" else share <= 1 - FOUND), core))
    return out


def circular_edges(case):
    out = []
    for i, s in enumerate(case["design"]["shapes"]):
        if s["type"] == "circle":
            out.append((i, s["cx"], s["cy"], s["r"]))
        elif s["type"] == "ring":
            out += [(i, s["cx"], s["cy"], s["r_in"]), (i, s["cx"], s["cy"], s["r_out"])]
    return out


def shapes_extent(case):
    """How far the design reaches from (0, 0) as built, in metres."""
    from geometry import shapes as shp
    k = 1.0 if case["build"] is None else float(np.linalg.norm(np.array(case["build"], float), 2))
    return shp.extent(case["design"]) * k


def score(sc, shapes, to_trace, elems=None):
    """Scores of one trace layer (shapes, in trace metres) against the scene sc."""
    case, gppm, half = sc["case"], sc["gppm"], sc["half"]
    X, Y = render.ground_xy(gppm, half)
    cx, cy, R = render.outer_edge(case)
    inside = np.hypot(X, Y) <= shapes_extent(case) + 3.0
    tm = trace_mask(shapes, X, Y, to_trace) & inside.astype(np.uint8)
    design = sc["design_mask"].astype(bool) & inside
    observed = sc["observed_mask"].astype(bool) & inside
    damage = sc["damage_mask"].astype(bool) & inside
    t = tm.astype(bool)
    px2 = gppm ** 2
    tol = int(round(TOL_M * gppm))
    out = {"shapes": len(shapes)}
    out["area_err_pct"] = round((t.sum() - design.sum()) / max(design.sum(), 1) * 100, 2)
    out["iou"] = round(float((t & design).sum() / max((t | design).sum(), 1)), 4)
    dist = cv2.distanceTransform((~_edges(design)).astype(np.uint8), cv2.DIST_L2, 5) / gppm
    te = _edges(t)
    out["edge_med_m"] = round(float(np.median(dist[te])), 3) if te.any() else None
    out["edge_p90_m"] = round(float(np.percentile(dist[te], 90)), 3) if te.any() else None
    n_miss, a_miss = _pieces(_erode(design & ~t, tol), gppm)
    n_inv, a_inv = _pieces(_erode(t & ~observed, tol), gppm)
    out.update(missed_pieces=n_miss, missed_m2=round(a_miss, 1), invented_pieces=n_inv, invented_m2=round(a_inv, 1),
               damage_traced_m2=round(float((t & damage).sum()) / px2, 1))
    elems = elements(case, gppm, half, case["build"]) if elems is None else elems
    n_found = sum(ok for ok, _ in found(t, elems, gppm))
    out["elements"] = len(elems)
    out["recall"] = round(n_found / max(len(elems), 1), 3)
    out["precision"] = round(n_found / max(n_found + n_inv, 1), 3)
    # radii are compared with the true map's edge measured the same way, so the measuring's own bias cancels
    dm = design.astype(np.uint8)
    errs = []
    if case["build"] is None:
        for i, ex, ey, er in circular_edges(case):
            m, ref = measure_edge(tm, X, Y, ex, ey, er, gppm, rays=180), measure_edge(dm, X, Y, ex, ey, er, gppm, rays=180)
            if "r" in m and "r" in ref:
                errs.append(abs(m["r"] - ref["r"]) / er * 100)
    out["radius_edges_measured"] = len(errs)
    out["radius_err_med_pct"] = round(float(np.median(errs)), 2) if errs else None
    out["radius_err_max_pct"] = round(float(np.max(errs)), 2) if errs else None
    out["roundness_pct"] = roundness_pct(tm, X, Y, case, gppm, to_trace)
    J = jacobian(to_trace, cx, cy)
    s1, s2 = np.linalg.svd(J, compute_uv=False)
    out["scale_err_pct"] = round((math.sqrt(s1 * s2) - 1) * 100, 2)
    out["anisotropy_pct"] = round((s1 / s2 - 1) * 100, 2)
    probes = []
    for p in case["probes"]:
        if p["kind"] == "region":
            px, py = render._built(case, p["x"], p["y"])
            disc = np.hypot(X - px, Y - py) <= max(p["r"] - TOL_M, 0.15)
            share = float(t[disc].mean()) if disc.any() else float("nan")
            ok = share >= FOUND if p["want"] == "flat" else share <= 1 - FOUND
            probes.append({"name": p["name"], "pass": bool(ok), "measured": f"{share:.0%} flattened",
                           "want": p["want"]})
        elif p["kind"] == "radius":
            m = measure_edge(tm, X, Y, p["x"], p["y"], p["r"], gppm)
            ref = measure_edge(dm, X, Y, p["x"], p["y"], p["r"], gppm)
            bias = ref["r"] - p["r"] if "r" in ref else 0.0
            if "r" not in m:
                probes.append({"name": p["name"], "pass": False, "measured": f"edge {m['coverage']:.0%} seen",
                               "want": f"{p['r']:.2f} m"})
            else:
                tol_r = max(RADIUS_TOL_M, RADIUS_TOL_PCT / 100 * p["r"])
                r = m["r"] - bias
                probes.append({"name": p["name"], "pass": abs(r - p["r"]) <= tol_r and m["dc"] <= tol_r * 2,
                               "measured": f"{r:.2f} m, centre off {m['dc']:.2f} m",
                               "want": f"{p['r']:.2f} m"})
        elif p["kind"] == "round":
            rp = out["roundness_pct"]
            probes.append({"name": p["name"], "pass": rp is not None and abs(rp - p["pct"]) <= ROUND_TOL_PCT,
                           "measured": "outer edge not found" if rp is None else f"{rp:.2f}% out of round",
                           "want": f"{p['pct']:.1f}%"})
        else:                                    # the harder designs' own kinds
            from benchmark import faults
            probes.append(faults.probe(p, tm, dm, observed.astype(np.uint8), X, Y, shapes, to_trace))
    out["probes"] = probes
    out["probes_passed"] = sum(p["pass"] for p in probes)
    return plain(out)


def plain(x):
    """numpy numbers to Python ones, for JSON."""
    if isinstance(x, dict):
        return {k: plain(v) for k, v in x.items()}
    if isinstance(x, list):
        return [plain(v) for v in x]
    if isinstance(x, (np.bool_,)):
        return bool(x)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.floating):
        return float(x)
    return x
