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

readings() is apart from these: what the trace says of each true edge, straight path and planted flaw, as
numbers in the trace's own terms, for the scores of phase 3's step 1 (twins.py puts them together). There the
trace is laid over the truth by one turn, size and shift only, so a stretch or a bend the correction left in it
counts as the instrument's own error, as it would for whoever reads the trace.
"""

import math

import cv2
import numpy as np

from benchmark import render

TOL_M = 0.3              # a band either side of a true edge where disagreement is edge error, not a missed piece
PIECE_M2 = 1.0           # pieces smaller than this are not counted
WAVES = (2, 3, 4, 5, 6)  # departures from round are read as this many waves round an edge
RAYS = 180               # an edge is read along this many rays from where its centre was laid out
SEEN = 0.5               # an edge seen over less of itself than this is not read (as measure_edge)
FOUND = 0.8              # an element is found when the trace covers this share of it (or leaves it standing)
RADIUS_TOL_M = 0.1       # a radius probe passes within this ...
RADIUS_TOL_PCT = 1.5     # ... or this share of the radius, whichever is larger
ROUND_TOL_PCT = 1.0      # a roundness probe passes within this many points


def trace_mask(shapes, X, Y, to_trace):
    """1 where the trace is flattened, at ground points (X, Y), through to_trace (ground m -> trace m)."""
    return render.flat_at(shapes, *to_trace(X, Y)).astype(np.uint8)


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
    out = []
    which, flat = render.owners(case["design"]["shapes"], gppm, half, build)
    for i, s in enumerate(case["design"]["shapes"]):
        fill = s.get("fill", "flat")
        vis = (which == i) & (flat == (fill == "flat"))               # without a ring's hole
        if vis.sum() / gppm ** 2 >= PIECE_M2:
            out.append((i, fill, vis))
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
    if not case["design"]["shapes"]:                                  # an empty field: as far as it was marked
        x, y, r = case["marked"]
        return math.hypot(x, y) + r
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
    found = 0
    for i, fill, vis in elems:
        core = _erode(vis, tol).astype(bool) if _erode(vis, tol).any() else vis
        share = t[core].mean()
        found += (share >= FOUND) if fill == "flat" else (share <= 1 - FOUND)
    out["elements"] = len(elems)
    out["recall"] = round(found / max(len(elems), 1), 3)
    out["precision"] = round(found / max(found + n_inv, 1), 3)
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
    out["probes"] = probes
    out["probes_passed"] = sum(p["pass"] for p in probes)
    return plain(out)


# ---------------------------------------------------------------- readings: what the trace says, in numbers

def laid_over(case, to_trace):
    """(ground m -> trace m, trace metres to one true metre): the turn, size and shift, and nothing else, that
    best lays the trace over the design."""
    R = shapes_extent(case)
    g = np.linspace(-R, R, 41)
    X, Y = np.meshgrid(g, g)
    ok = np.hypot(X, Y) <= R
    x, y = to_trace(X[ok], Y[ok])
    z, w = X[ok] + 1j * Y[ok], np.asarray(x) + 1j * np.asarray(y)
    a = np.vdot(z - z.mean(), w - w.mean()) / np.vdot(z - z.mean(), z - z.mean()).real
    b = w.mean() - a * z.mean()

    def go(X, Y):
        w = a * (np.asarray(X, float) + 1j * np.asarray(Y, float)) + b
        return w.real, w.imag
    return go, float(abs(a))


def edge_radii(own, cx, cy, r, band, want=None, rays=RAYS):
    """(angles, radii, shape, side) of the edge nearest radius r about (cx, cy), one a ray: nan, -1 and 0 where
    none lies within band. side: +1 flattened inside the edge, -1 outside. own: points -> (shape on top, flattened). want: per ray, +1 where flattened crop must lie inside
    the edge and -1 where outside (0: neither, no reading); None: either will do. Placed to under a millimetre."""
    a = 2 * np.pi * (np.arange(rays) + 0.5) / rays
    ca, sa = np.cos(a), np.sin(a)
    rs = np.arange(max(0.01, r - band), r + band + 1e-9, 0.02)
    _, flat = own(cx + rs[:, None] * ca, cy + rs[:, None] * sa)
    turn = flat[:-1].astype(int) - flat[1:].astype(int)               # +1: flattened inside, standing outside
    hit = (turn != 0) if want is None else (turn == want) & (want != 0)
    far = np.where(hit, np.abs(rs[:-1] + 0.01 - r)[:, None], np.inf)
    k = far.argmin(0)
    ok = np.isfinite(far.min(0))
    lo, hi = rs[k], rs[k + 1]
    f_lo = flat[k, np.arange(rays)]
    for _ in range(6):
        mid = (lo + hi) / 2
        same = own(cx + mid * ca, cy + mid * sa)[1] == f_lo
        lo, hi = np.where(same, mid, lo), np.where(same, hi, mid)
    # the edge is the upper shape's: of the two shapes on top either side, the later drawn
    top = np.maximum(own(cx + (lo - 1e-4) * ca, cy + (lo - 1e-4) * sa)[0],
                     own(cx + (hi + 1e-4) * ca, cy + (hi + 1e-4) * sa)[0])
    return a, np.where(ok, (lo + hi) / 2, np.nan), np.where(ok, top, -1), turn[k, np.arange(rays)] * ok


def waves(a, rr):
    """{x, y, r, waves}: an edge's centre (from where the rays start), mean radius, and its departures from round
    as WAVES waves, each a complex number: its size in metres, and (its angle / k) the way its first crest lies.
    A wave more than half of which would fit in the widest gap in the edge is left out: nothing there holds it
    down, and it would swing the radius and centre with it."""
    ok = np.isfinite(rr)
    at = np.sort(np.mod(a[ok], 2 * math.pi))
    gap = float(np.diff(np.append(at, at[0] + 2 * math.pi)).max())
    ks = [k for k in WAVES if math.pi / k >= gap]
    x, y = rr[ok] * np.cos(a[ok]), rr[ok] * np.sin(a[ok])
    cx = cy = 0.0
    for _ in range(4):                      # about its own centre, or an edge off centre reads as an oval
        t, d = np.arctan2(y - cy, x - cx), np.hypot(x - cx, y - cy)
        A = np.column_stack([np.ones_like(t)] + [f(k * t) for k in (1, *ks) for f in (np.cos, np.sin)])
        c, *_ = np.linalg.lstsq(A, d, rcond=None)
        cx, cy = cx + c[1], cy + c[2]
    return {"x": float(cx), "y": float(cy), "r": float(c[0]),
            "waves": {k: complex(c[3 + 2 * i], c[4 + 2 * i]) for i, k in enumerate(ks)}}


def _truth(case):
    """points -> (shape on top, flattened) of the design as built."""
    return lambda X, Y: render.owner(case["design"]["shapes"], *render._laid_out(case["build"], X, Y))


def read_edge(case, shapes, over, x, y, r, band=1.0):
    """What the trace says of the true edge near radius r about (x, y): {seen, called: "round" | "not round",
    sd: the margins its shape states, inner: a ring's hole or not, true, read: as waves()}; the last two only
    where it is seen enough. over: laid_over()'s map. None where the design itself shows under half the edge."""
    a, tr, own_edge, side = edge_radii(_truth(case), x, y, r, band)
    if np.isfinite(tr).any():                                         # where another shape's edge is nearer, no reading
        tr = np.where(own_edge == np.bincount(own_edge[own_edge >= 0]).argmax(), tr, np.nan)
    if np.isfinite(tr).mean() < SEEN:
        return None
    own = lambda X, Y: render.owner(shapes, *over(X, Y))  # noqa: E731
    _, rr, top, _ = edge_radii(own, x, y, r, band, want=side)
    rr = np.where(np.isfinite(tr), rr, np.nan)
    seen = float(np.isfinite(rr).sum() / np.isfinite(tr).sum())
    out = {"seen": round(seen, 3)}
    if seen < SEEN:
        return out
    i = np.bincount(top[np.isfinite(rr)]).argmax()                    # the shape most of the edge belongs to
    s = shapes[i]
    says = s.get("round", s["type"] in ("circle", "ring", "arc"))     # what it calls itself, else what it is drawn as
    k = np.isfinite(rr)
    out.update(called="round" if says else "not round", sd=s.get("sd"), shape=s["type"],
               inner=bool(s["type"] in ("ring", "arc") and np.median(side[k]) < 0),
               true=waves(a, np.where(k, tr, np.nan)), read=waves(a, rr))
    return out


def read_path(shapes, over, p, q, width, reach=0.8, step=0.25):
    """What the trace says of a straight path laid out from p to q (m): {seen, turn: degrees its middle line is
    turned from there, off: metres it lies to the left at its middle, sd}; the last three only
    where seen enough. reach: how far to either side of its laid-out edges to look."""
    (x0, y0), (x1, y1) = p, q
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    t = np.arange(step, L - step / 2, step)
    off = np.arange(-(width / 2 + reach), width / 2 + reach + 1e-9, 0.02)
    at = lambda i, d: render.owner(shapes, *over(x0 + t[i] * ux - d * uy, y0 + t[i] * uy + d * ux))  # noqa: E731
    everyone = np.arange(len(t))[:, None]
    which, flat = at(everyone, np.broadcast_to(off, (len(t), len(off))))
    rows, first, last, top = [], [], [], []
    for i, row in enumerate(flat):
        d = np.diff(np.r_[0, row.astype(np.int8), 0])
        runs = [(abs(off[a] + off[b - 1]), a, b) for a, b in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0])
                if 0 < a and b < len(off) and 0.3 * width <= (b - a) * 0.02 <= width + 0.8]   # as wide as a path is
        if runs:
            _, a, b = min(runs)
            rows.append(i), first.append(a), last.append(b), top.append(which[i, (a + b - 1) // 2])
    mid = np.full(len(t), np.nan)
    if rows:
        rows, sides = np.array(rows), []
        for out_, in_ in ((off[np.array(first) - 1], off[first]), (off[last], off[np.array(last) - 1])):
            for _ in range(6):                                        # each side placed to under a millimetre
                m = (out_ + in_) / 2
                f = at(rows, m)[1]
                out_, in_ = np.where(f, out_, m), np.where(f, m, in_)
            sides.append((out_ + in_) / 2)
        mid[rows] = (sides[0] + sides[1]) / 2
    ok = np.isfinite(mid)
    out = {"seen": round(float(ok.mean()), 3)}
    if ok.mean() >= SEEN:
        slope, middle = np.polyfit(t[ok] - L / 2, mid[ok], 1)
        out.update(turn=math.degrees(math.atan(slope)), off=float(middle), sd=shapes[np.bincount(top).argmax()].get("sd"))
    return out


def _sd(e, kind):
    """The margin (1 sd) the trace states for one kind of number of an edge or path, or None: its shape's
    "sd": {"radius", "centre", "ratio", "metres", "angle", "wave"}, a ring's hole under e.g. "radius_in"."""
    sd = e.get("sd") or {}
    return sd.get(kind + "_in", sd.get(kind)) if e.get("inner") else sd.get(kind)


def flaw(case, twin, shapes, over):
    """What the trace says of the one place a pair of twins differs (designs.twins): {flaw, neat, size, unit,
    found, true, read, error, sd}. For the neat twin the true flaw is 0. found: the shape in question is traced
    (or, for a missing spoke, its place left standing). true and read are the flaw's size, along the way it was
    planted, in metres (a turned spoke: how far its middle moved); error is the whole of the difference, any way."""
    kind = twin["flaw"]
    out = {k: twin[k] for k in ("flaw", "neat", "size", "unit")}

    def edge(q):
        return read_edge(case, shapes, over, *q)
    if kind in ("hole off centre", "ring off centre"):
        A, B = edge(twin["edge"]), edge(twin["from"])
        out["found"] = min(A["seen"], B["seen"]) >= FOUND
        if "read" in A and "read" in B:
            u = np.exp(1j * math.radians(twin["towards"]))
            true, read = (complex(A[k]["x"] - B[k]["x"], A[k]["y"] - B[k]["y"]) for k in ("true", "read"))
            sd = [_sd(A, "centre"), _sd(B, "centre")]
            out.update(true=(true / u).real, read=(read / u).real, error=abs(read - true),
                       sd=None if None in sd else math.hypot(*sd))
    elif kind == "one radius off":
        A, others = edge(twin["edge"]), [edge(q) for q in twin["others"]]
        out["found"] = A["seen"] >= FOUND
        rest = [o for o in others if "read" in o]
        if "read" in A and rest:
            true, read = (A[k]["r"] - float(np.median([o[k]["r"] for o in rest])) for k in ("true", "read"))
            out.update(true=true, read=read, error=abs(read - true), sd=_sd(A, "radius"))
    elif kind == "one edge oval":
        A = edge(twin["edge"])
        out["found"] = A["seen"] >= FOUND
        if 2 in A.get("read", {}).get("waves", {}):
            u = np.exp(2j * math.radians(twin["towards"]))
            true, read = A["true"]["waves"][2], A["read"]["waves"][2]
            out.update(true=(true / u).real, read=(read / u).real, error=abs(read - true), sd=_sd(A, "wave"))
    else:
        from benchmark import designs
        ends = lambda k: (designs.polar(5.0, 360 / designs.SPOKES * k), designs.polar(29.0, 360 / designs.SPOKES * k))  # noqa: E731
        A = read_path(shapes, over, *ends(twin["spoke"]), 0.6, 1.6)
        if kind == "one spoke missing":
            read = 1.0 if A["seen"] <= 1 - FOUND else 0.0 if A["seen"] >= FOUND else 1 - A["seen"]
            out.update(true=float(twin["size"]), read=read, error=abs(read - twin["size"]), sd=None)
            out["found"] = out["error"] == 0
        else:
            out["found"] = A["seen"] >= FOUND
            rest = [q for q in (read_path(shapes, over, *ends(k), 0.6, 1.6) for k in range(designs.SPOKES)
                                if k != twin["spoke"]) if "off" in q]
            if "off" in A and rest:
                true = 17.0 * math.tan(math.radians(twin["size"]))    # its middle is 17 m out
                read = A["off"] - float(np.median([q["off"] for q in rest]))
                sd = _sd(A, "angle")
                out.update(true=true, read=read, error=abs(read - true), sd=None if sd is None else 17 * math.radians(sd))
    return out


def readings(sc, shapes, to_trace):
    """What the trace says, set against the truth: {numbers, round, planted, flaws, invented}.
      numbers   [{kind, true, read, sd}] for every circular edge and straight path the trace shows enough of.
                kind: "radius", "centre" (its x and its y) in true metres with the overall size taken out;
                "ratio" to the outer ring's radius; "metres", the radius in the trace's own; "angle" in degrees.
                sd is the margin the trace states, None for none
      round     truly round edges: {r, seen, called, wave: the largest departure read, m, None if
                too little of the edge is traced to read any}
      planted   edges built out of round (designs.planted): {k, h, seen, called, error: how far the wave read is
                from the wave built, m, size and direction}
      flaws     flaw() for a twin
      invented  how many shapes are traced where no crop is flattened (run.stray gives the m2)"""
    case = sc["case"]
    over, k = laid_over(case, to_trace)
    out = {"numbers": [], "round": [], "planted": [], "flaws": [flaw(case, t, shapes, over) for t in case.get("twin", [])]}
    if case["build"] is None and case["design"]["shapes"]:
        ox, oy, R = render.outer_edge(case)
        outer = read_edge(case, shapes, over, ox, oy, R)
        for _, x, y, r in circular_edges(case):
            # how far to look: not as far as the next edge about the same centre
            gaps = [abs(q - r) for _, u, v, q in circular_edges(case) if math.hypot(u - x, v - y) < 0.5 and q != r]
            e = read_edge(case, shapes, over, x, y, r, min([1.0] + [0.9 * g for g in gaps]))
            if e is None:
                continue
            row = {"r": r, "seen": e["seen"]}
            if "read" in e:
                a, b = e["true"], e["read"]
                row.update(called=e["called"], wave=max((abs(w) for w in b["waves"].values()), default=None))
                add = lambda kind, true, read: out["numbers"].append(  # noqa: E731
                    {"kind": kind, "true": true, "read": read, "sd": _sd(e, kind), "r": r})
                add("radius", a["r"], b["r"])
                add("centre", a["x"], b["x"])
                add("centre", a["y"], b["y"])
                add("metres", a["r"], b["r"] * k)
                if outer and "read" in outer and r != R:
                    add("ratio", a["r"] / outer["true"]["r"], b["r"] / outer["read"]["r"])
            out["round"].append(row)
        for s in case["design"]["shapes"]:
            if s["type"] == "path" and len(s["points"]) == 2:
                q = read_path(shapes, over, *s["points"], s["width"])
                if "turn" in q:
                    out["numbers"].append({"kind": "angle", "true": 0.0, "read": q["turn"], "sd": _sd(q, "angle")})
    for p in case.get("planted", []):
        e = read_edge(case, shapes, over, p["x"], p["y"], p["r"])
        row = {"k": p["k"], "h": p["h"], "seen": e["seen"]}
        if "read" in e:
            row["called"] = e["called"]
            if p["k"] in e["read"]["waves"]:
                a, b = (e[q]["waves"][p["k"]] for q in ("true", "read"))
                row.update(error=abs(b - a), read=abs(b))
        out["planted"].append(row)
    X, Y = render.ground_xy(sc["gppm"], sc["half"])
    inside = np.hypot(X, Y) <= shapes_extent(case) + 3.0
    x, y = to_trace(X[inside], Y[inside])
    which, flat = render.owner(shapes, x, y)
    seen = sc["observed_mask"][inside] > 0
    n = 0
    for i in np.unique(which[flat]):                                  # a shape most of which lies on standing crop
        m = flat & (which == i)
        n += bool((m & ~seen).sum() > 0.5 * m.sum())
    out["invented"] = n
    return plain(out)


def margins(errors, sds):
    """How good stated margins (1 sd; None for none) are against the true errors: {n, stated: how many give one,
    within: the share of those whose error is inside 2 sd, padding: the middle margin over the spread the errors
    really have (1 is honest, over 2.5 padded)}; the last two None where no margin is given."""
    got = [(abs(e), s) for e, s in zip(errors, sds) if s is not None]
    out = {"n": len(errors), "stated": len(got), "within": None, "padding": None}
    if got:
        real = 1.4826 * float(np.median([e for e, _ in got]))
        out["within"] = sum(e <= 2 * s for e, s in got) / len(got)
        out["padding"] = float(np.median([s for _, s in got])) / real if real > 0 else float("inf")
    return out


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
