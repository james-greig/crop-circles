"""Perspective correction: the homography that turns a photo into a top-down view.

A circle on flat ground shows in a photo as an ellipse, and parallel
tramlines converge. The correction is the plane-to-plane map (homography)
that makes the marked circles round again and each set of tramlines
parallel. It is found up to a similarity (rotation, scale and shift): the
true scale in metres is the next step.

The map is H = A . P . N:
  N  pixel coordinates to normalised ones (centre of the photo at 0, half
     the longer side = 1);
  P  the perspective part, [[1, 0, 0], [0, 1, 0], [l1, l2, 1]];
  A  an area-preserving stretch, exp([[a, b], [b, -a]]) (any affine
     distortion, once rotation and scale are set aside).
The four numbers (a, b, l1, l2) are found by Nelder-Mead, minimising
  mean over circles of (RMS distance from the best-fit circle / radius)^2
  + mean over tramline sets of (1 - resultant length of doubled directions)
  + mean over evenly spaced sets of (relative error of each gap)^2
  + RIDGE * (l1^2 + l2^2), the last only when the marks leave the
    perspective underdetermined.
Optionally each term is weighted by how precisely its marks were placed
(term_weights): snapped tramlines are placed to a fraction of a pixel,
clicked circle points to a pixel or two, so the tramlines then count for
more. The stretch is bounded (MAX_STRETCH), so the search cannot flatten
everything onto a line, where any lines are parallel and any circle round.
Each circle with 5 or more points gives 2 constraints; a set of k parallel
lines gives k - 1, and k - 2 more if they are evenly spaced. Two constraints
fix the stretch; four or more also fix the perspective. With three, the ridge
keeps the perspective part at the least that fits, and the result says so
("projective": none, partial or full).

Why even spacing matters: a design's rings are usually concentric, or nearly,
and concentric circles barely constrain a perspective tilt; nor do parallel
tramlines constrain a tilt across themselves, which keeps them parallel and
only squeezes their spacing from one side to the other. Tramlines are laid at
the sprayer's boom width, so on the ground they are evenly spaced; marking
one line per tramline (the middle of its pair of wheel tracks) and saying the
set is evenly spaced pins that tilt down. A gap may span two or more
spacings where a tramline is missing or unmarked; how many is read from the
first solution, before the spacing is used.

Two caveats, both reported rather than hidden: the ground must be close to a
plane over the marked area, and with two non-concentric circles there can be
a second solution; the search starts from no correction, so it finds the one
nearer to the photo as taken, which is right for near-vertical shots.

Standard library only.
"""

import cmath
import math

MIN_POINTS = 5          # per circle
RIDGE = 1e-4
BAD = 1e6
MAX_STRETCH = 1.5       # log of the largest squeeze the stretch may apply (about 4.5 : 1): beyond any photo, and
                        # it keeps the search from flattening everything onto a line, where any lines are
                        # "parallel" and any circle "round"


# ---------------------------------------------------------------- 3 x 3 matrices

def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def mat_inv(m):
    (a, b, c), (d, e, f), (g, h, i) = m
    co = [[e * i - f * h, -(b * i - c * h), b * f - c * e],
          [-(d * i - f * g), a * i - c * g, -(a * f - c * d)],
          [d * h - e * g, -(a * h - b * g), a * e - b * d]]
    det = a * co[0][0] + b * co[1][0] + c * co[2][0]
    if abs(det) < 1e-300:
        raise ZeroDivisionError("singular matrix")
    return [[co[r][k] / det for k in range(3)] for r in range(3)]


def apply(h, p):
    x, y = p
    w = h[2][0] * x + h[2][1] * y + h[2][2]
    return ((h[0][0] * x + h[0][1] * y + h[0][2]) / w, (h[1][0] * x + h[1][1] * y + h[1][2]) / w)


# ---------------------------------------------------------------- the lens (src/geometry/camera.py fits it)
# lens: {"k", "centre": [x, y], "R"} in photo px, or None for no lens. A photo point p is moved to where a
# lens-free camera would have put it: centre + (p - centre) / (1 + k r^2), r = |p - centre| / R (the
# division model). A correction's H then maps these lens-free points, not the photo's own.

def undistort(lens, p):
    if not lens or not lens.get("k"):
        return (float(p[0]), float(p[1]))
    (cx, cy), R, k = lens["centre"], lens["R"], lens["k"]
    dx, dy = (p[0] - cx) / R, (p[1] - cy) / R
    f = 1 + k * (dx * dx + dy * dy)
    return (cx + R * dx / f, cy + R * dy / f)


def distort(lens, q):
    """undistort's inverse: the photo point a lens-free point q came from (None past the lens's reach)."""
    if not lens or not lens.get("k"):
        return (float(q[0]), float(q[1]))
    (cx, cy), R, k = lens["centre"], lens["R"], lens["k"]
    dx, dy = (q[0] - cx) / R, (q[1] - cy) / R
    ru = math.hypot(dx, dy)
    if ru < 1e-12:
        return (float(q[0]), float(q[1]))
    disc = 1 - 4 * k * ru * ru
    if disc < 0:
        return None
    rd = (1 - math.sqrt(disc)) / (2 * k * ru)
    return (cx + R * dx * rd / ru, cy + R * dy * rd / ru)


def normaliser(width, height):
    s = max(width, height) / 2
    return [[1 / s, 0, -width / 2 / s], [0, 1 / s, -height / 2 / s], [0, 0, 1]]


def stretch(a, b):
    """exp([[a, b], [b, -a]]) as a 3 x 3 matrix: area-preserving, symmetric."""
    k = math.hypot(a, b)
    c, s = math.cosh(k), (math.sinh(k) / k if k > 1e-12 else 1.0)
    return [[c + s * a, s * b, 0], [s * b, c - s * a, 0], [0, 0, 1]]


def build(params, width, height):
    a, b, l1, l2 = params
    persp = [[1, 0, 0], [0, 1, 0], [l1, l2, 1]]
    return mat_mul(stretch(a, b), mat_mul(persp, normaliser(width, height)))


# ---------------------------------------------------------------- fits

def fit_circle(points):
    """(cx, cy, r) by algebraic least squares (Kasa), or None."""
    n = len(points)
    if n < 3:
        return None
    sx = sum(x for x, _ in points)
    sy = sum(y for _, y in points)
    sxx = sum(x * x for x, _ in points)
    syy = sum(y * y for _, y in points)
    sxy = sum(x * y for x, y in points)
    z = [x * x + y * y for x, y in points]
    sz = sum(z)
    szx = sum(zi * x for zi, (x, _) in zip(z, points))
    szy = sum(zi * y for zi, (_, y) in zip(z, points))
    # minimise sum (z + D x + E y + F)^2
    m = [[sxx, sxy, sx], [sxy, syy, sy], [sx, sy, n]]
    rhs = [-szx, -szy, -sz]
    try:
        inv = mat_inv(m)
    except ZeroDivisionError:
        return None
    d, e, f = (sum(inv[i][k] * rhs[k] for k in range(3)) for i in range(3))
    cx, cy = -d / 2, -e / 2
    r2 = cx * cx + cy * cy - f
    if r2 <= 0:
        return None
    return cx, cy, math.sqrt(r2)


def roundness(points):
    """RMS distance from the best-fit circle as a share of its radius (0 = a perfect circle)."""
    fit = fit_circle(points)
    if fit is None:
        return None
    cx, cy, r = fit
    rms = math.sqrt(sum((math.hypot(x - cx, y - cy) - r) ** 2 for x, y in points) / len(points))
    return rms / r


def spread(lines):
    """1 - resultant length of the doubled directions of the lines: 0 when all are parallel."""
    if len(lines) < 2:
        return 0.0
    z = [cmath.exp(2j * math.atan2(q[1] - p[1], q[0] - p[0])) for p, q in lines]
    return 1 - abs(sum(z) / len(z))


def spread_deg(lines):
    """Largest angle in degrees between a line and the set's mean direction."""
    if len(lines) < 2:
        return 0.0
    angles = [math.atan2(q[1] - p[1], q[0] - p[0]) for p, q in lines]
    mean = cmath.phase(sum(cmath.exp(2j * t) for t in angles)) / 2
    return max(abs(math.degrees(math.remainder(2 * (t - mean), 2 * math.pi) / 2)) for t in angles)


# ---------------------------------------------------------------- search

def offsets(lines, order=None):
    """Distance of each line from the first, across the set's mean direction, in the given order."""
    z = sum(cmath.exp(2j * math.atan2(q[1] - p[1], q[0] - p[0])) for p, q in lines)
    t = cmath.phase(z) / 2
    nx, ny = -math.sin(t), math.cos(t)
    mids = [((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in lines]
    order = order if order is not None else sorted(range(len(lines)), key=lambda i: nx * mids[i][0] + ny * mids[i][1])
    o = [nx * mids[i][0] + ny * mids[i][1] for i in order]
    return [abs(v - o[0]) for v in o], order


def gaps(lines, order):
    o, _ = offsets(lines, order)
    return [b - a for a, b in zip(o, o[1:])]


def multiples(lines, order):
    """How many spacings each gap spans, from the gaps as they stand (the smallest is one)."""
    g = gaps(lines, order)
    unit = min(x for x in g if x > 0) if any(x > 0 for x in g) else 1.0
    return [max(1, round(x / unit)) for x in g]


def unevenness(lines, order, mult):
    """Mean squared relative error of the gaps against an even spacing (0 when even)."""
    g = gaps(lines, order)
    unit = sum(g) / sum(mult)
    if unit <= 0:
        return BAD
    return sum(((x - m * unit) / (m * unit)) ** 2 for x, m in zip(g, mult)) / len(g)


def spacing_pct(lines, order, mult):
    """Largest departure of a gap from the even spacing, in percent."""
    g = gaps(lines, order)
    unit = sum(g) / sum(mult)
    return 100 * max(abs(x / (m * unit) - 1) for x, m in zip(g, mult))


def nelder_mead(f, x0, step=0.05, tol=1e-12, max_iter=4000):
    n = len(x0)
    simplex = [list(x0)] + [[x0[j] + (step if j == i else 0) for j in range(n)] for i in range(n)]
    values = [f(x) for x in simplex]
    for _ in range(max_iter):
        order = sorted(range(n + 1), key=values.__getitem__)
        simplex, values = [simplex[i] for i in order], [values[i] for i in order]
        if abs(values[-1] - values[0]) <= tol * (abs(values[0]) + 1e-30) + 1e-18:
            break
        centre = [sum(p[j] for p in simplex[:-1]) / n for j in range(n)]
        worst = simplex[-1]
        refl = [centre[j] + (centre[j] - worst[j]) for j in range(n)]
        fr = f(refl)
        if fr < values[0]:
            exp = [centre[j] + 2 * (centre[j] - worst[j]) for j in range(n)]
            fe = f(exp)
            simplex[-1], values[-1] = (exp, fe) if fe < fr else (refl, fr)
        elif fr < values[-2]:
            simplex[-1], values[-1] = refl, fr
        else:
            con = [centre[j] + 0.5 * (worst[j] - centre[j]) for j in range(n)]
            fc = f(con)
            if fc < values[-1]:
                simplex[-1], values[-1] = con, fc
            else:
                best = simplex[0]
                simplex = [best] + [[best[j] + 0.5 * (p[j] - best[j]) for j in range(n)] for p in simplex[1:]]
                values = [values[0]] + [f(p) for p in simplex[1:]]
    i = min(range(n + 1), key=values.__getitem__)
    return simplex[i], values[i]


def constraints(circles, tramlines, even=None):
    even = even or [None] * len(tramlines)
    return (2 * sum(len(c) >= MIN_POINTS for c in circles) + sum(max(0, len(g) - 1) for g in tramlines)
            + sum(max(0, len(g) - 2) for g, e in zip(tramlines, even) if e))


def objective(params, circles, tramlines, width, height, even=None, ridge=RIDGE, weights=None):
    """even: per tramline set, None or (order, multiples) for a set that is evenly spaced.

    weights: None (every term counts alike), or a dict of per-item multipliers, "circles" (one per
    circle), "spread" and "even" (one per tramline set), so that each term counts by how precisely
    its marks were placed (see term_weights)."""
    if math.hypot(params[0], params[1]) > MAX_STRETCH:
        return BAD
    h = build(params, width, height)
    wc = (weights or {}).get("circles") or [1.0] * len(circles)
    ws = (weights or {}).get("spread") or [1.0] * len(tramlines)
    we = (weights or {}).get("even") or [1.0] * len(tramlines)
    total, items = 0.0, 0
    for ci, pts in enumerate(circles):
        mapped = []
        for p in pts:
            w = h[2][0] * p[0] + h[2][1] * p[1] + h[2][2]
            if w < 0.1:                     # a marked point beyond the horizon: not a valid view
                return BAD
            mapped.append(apply(h, p))
        e = roundness(mapped)
        if e is None:
            return BAD
        total += wc[ci] * e * e
        items += 1
    for i, group in enumerate(tramlines):
        if len(group) < 2:
            continue
        mapped = []
        for p, q in group:
            if min(h[2][0] * x + h[2][1] * y + h[2][2] for x, y in (p, q)) < 0.1:
                return BAD
            mapped.append((apply(h, p), apply(h, q)))
        total += ws[i] * spread(mapped)
        items += 1
        if even and even[i] and len(group) >= 3:
            total += we[i] * unevenness(mapped, *even[i])
            items += 1
    return total / max(items, 1) + ridge * (params[2] ** 2 + params[3] ** 2)


def _search(f, n_params, start=None):
    if n_params == 2:
        best, value = nelder_mead(f, start[:2] if start else [0.0, 0.0])
        best, value = nelder_mead(f, best, step=0.01)
        return [best[0], best[1], 0.0, 0.0], value
    best, value = nelder_mead(f, start or [0.0, 0.0, 0.0, 0.0])
    return nelder_mead(f, best, step=0.01)


def term_weights(circles, tramlines, circle_px, tram_px):
    """Per-term weights for objective: each term over what marking noise alone would make it.

    circle_px  typical error of a clicked circle point, in photo pixels
    tram_px    per tramline set, typical error of a line's ends, in photo pixels
    A circle's roundness term is about (noise / radius)^2; a set's spread about 4 (noise / length)^2
    (k - 1) / k for k lines; its unevenness about 2 (noise / gap)^2. The weights are scaled to a mean
    of one, so they change how the terms trade off, not the size of the objective."""
    def area_r(pts):
        n = len(pts)
        a = abs(sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))) / 2
        return math.sqrt(a / math.pi)
    wc = [1 / max(1e-12, (circle_px / max(area_r(c), 1.0)) ** 2) for c in circles]
    ws, we = [], []
    for g, s_px in zip(tramlines, tram_px):
        k = len(g)
        length = sum(math.dist(p, q) for p, q in g) / max(k, 1)
        ws.append(1 / max(1e-12, 4 * (s_px / max(length, 1.0)) ** 2 * (k - 1) / max(k, 1)) if k >= 2 else 0.0)
        o, _ = offsets(g) if k >= 2 else ([0.0], None)
        gap = (max(o) - min(o)) / max(k - 1, 1) if k >= 2 else 1.0
        we.append(1 / max(1e-12, 2 * (s_px / max(gap, 1.0)) ** 2) if k >= 3 else 0.0)
    allw = [x for x in wc + ws + we if x > 0]
    mean = sum(allw) / len(allw) if allw else 1.0
    return {"circles": [x / mean for x in wc], "spread": [x / mean for x in ws], "even": [x / mean for x in we]}


def solve(circles, tramlines, width, height, even=None, spacing=None, weights=None):
    """Correct a photo of width x height pixels from marked circles and tramlines.

    circles    [[(x, y), ...], ...]  points on each circle's edge, in photo pixels
    tramlines  [[((x1, y1), (x2, y2)), ...], ...]  sets of lines that are parallel on the ground
    even       [bool, ...]  per tramline set: True if its lines are consecutive tramlines, evenly
               spaced on the ground (one line per tramline; gaps may skip whole spacings)

    spacing    the "spacing" of an earlier result, to reuse its reading of which line is which
               and how many spacings each gap spans (as the error estimate does)
    weights    None, or per-term weights (see term_weights), given for the circles and sets as passed

    Returns a dict: H (photo pixels -> corrected units, up to a similarity),
    params, projective (none | partial | full), spacing, and roundness,
    tramline spread and (for evenly spaced sets) spacing error before and after.
    """
    even = list(even or [])
    even += [False] * (len(tramlines) - len(even))
    if weights:
        keep_t = [i for i, g in enumerate(tramlines) if len(g) >= 2]
        keep_c = [i for i, c in enumerate(circles) if len(c) >= MIN_POINTS]
        weights = {"circles": [weights["circles"][i] for i in keep_c],
                   "spread": [weights["spread"][i] for i in keep_t], "even": [weights["even"][i] for i in keep_t]}
    kept = [(g, e) for g, e in zip(tramlines, even) if len(g) >= 2]
    tramlines = [[(tuple(p), tuple(q)) for p, q in g] for g, _ in kept]
    flags = [bool(e) and len(g) >= 3 for g, (_, e) in zip(tramlines, kept)]
    circles = [[tuple(p) for p in c] for c in circles if len(c) >= MIN_POINTS]
    if not circles:
        raise ValueError(f"mark at least one circle with {MIN_POINTS} or more points")
    n = constraints(circles, tramlines, flags)
    projective = "full" if n >= 4 else "partial" if n == 3 else "none"
    n_params = 2 if projective == "none" else 4
    # the ridge only where the marks leave the perspective open: once they fix it, any pull towards
    # "less perspective" biases the answer along whatever direction they constrain weakly, and hides
    # that weakness from the error estimate
    ridge = RIDGE if projective == "partial" else 0.0

    def run(ev, start=None, rd=ridge):
        def f(x):
            x = list(x) + [0.0, 0.0] if len(x) == 2 else x
            return objective(x, circles, tramlines, width, height, ev, rd, weights)
        return _search(f, n_params, start)
    ev = None
    if any(flags):
        if spacing:
            ev = [tuple(e) if e else None for e in spacing]
            params, value = run(ev)
        else:
            # lines ordered across each set in the photo; the spacings each gap spans read off a first,
            # steadied solution without the spacing
            params, value = run(None, rd=RIDGE)
            h0 = build(params, width, height)
            ev = []
            for g, flag in zip(tramlines, flags):
                if not flag:
                    ev.append(None)
                    continue
                _, order = offsets(g)
                mapped = [(apply(h0, p), apply(h0, q)) for p, q in g]
                ev.append((order, multiples(mapped, order)))
            params, value = run(ev, params if n_params == 4 else params[:2])
    else:
        params, value = run(None)
    h = build(params, width, height)
    norm = normaliser(width, height)

    def report(m):
        out = {
            "roundness_pct": [round(100 * roundness([apply(m, p) for p in c]), 3) for c in circles],
            "tramline_spread_deg": [round(spread_deg([(apply(m, p), apply(m, q)) for p, q in g]), 3)
                                    for g in tramlines],
        }
        if ev:
            out["tramline_spacing_pct"] = [round(spacing_pct([(apply(m, p), apply(m, q)) for p, q in g], *e), 3)
                                           for g, e in zip(tramlines, ev) if e]
        return out
    return {"H": h, "params": [round(x, 8) for x in params], "objective": value, "projective": projective,
            "constraints": n, "spacing": [list(e) if e else None for e in ev] if ev else None,
            "before": report(norm), "after": report(h)}


def marking_noise_px(circles, result):
    """Typical marking error in photo pixels: each circle's leftover RMS times its size in the photo."""
    out = []
    for pts, e in zip([c for c in circles if len(c) >= MIN_POINTS], result["after"]["roundness_pct"]):
        n = len(pts)
        area = abs(sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))) / 2
        out.append((e / 100) * math.sqrt(area / math.pi))
    return math.sqrt(sum(x * x for x in out) / len(out)) if out else 0.0


def distortion(h_a, h_b, points, min_share=0.25):
    """Largest relative change in a distance, corrected by h_a versus h_b.

    Only distances longer than min_share of the points' span count: the
    question is how well the layout as a whole is recovered, and the
    relative error of a short distance is mostly the noise of its two clicks.
    """
    pa = [apply(h_a, p) for p in points]
    pb = [apply(h_b, p) for p in points]
    span = max(math.dist(p, q) for p in pa for q in pa)
    ratios = [math.dist(pb[i], pb[j]) / math.dist(pa[i], pa[j])
              for i in range(len(points)) for j in range(i + 1, len(points))
              if math.dist(pa[i], pa[j]) > min_share * span]
    mean = sum(ratios) / len(ratios)
    return max(abs(r / mean - 1) for r in ratios)


def uncertainty(circles, tramlines, width, height, result, runs=12, seed=0, even=None, tram_px=None,
                weights=None):
    """Likely error of the correction, as the largest relative error in a distance across the marked area (%).

    The marks are jittered by the marking noise the fit left over and the
    correction solved again; the answer is the median, over runs, of how far
    distances move. It measures the effect of imprecise clicks, not of
    sloping ground.
    """
    import random
    rnd = random.Random(seed)
    sigma = marking_noise_px(circles, result)
    tram_px = tram_px or [sigma] * len(tramlines)
    points = [tuple(p) for c in circles for p in c] + [tuple(p) for g in tramlines for line in g for p in line]
    if sigma <= 0 or len(points) < 3:
        return {"noise_px": round(sigma, 3), "distance_error_pct": 0.0}

    def jit(p, s=sigma):
        return (p[0] + rnd.gauss(0, s), p[1] + rnd.gauss(0, s))
    moves = []
    for _ in range(runs):
        c = [[jit(p) for p in pts] for pts in circles]
        t = [[(jit(p, s), jit(q, s)) for p, q in g] for g, s in zip(tramlines, tram_px)]
        try:
            moves.append(distortion(result["H"], solve(c, t, width, height, even, result.get("spacing"),
                                                       weights)["H"], points))
        except (ValueError, ZeroDivisionError):
            continue
    moves.sort()
    return {"noise_px": round(sigma, 3),
            "distance_error_pct": round(100 * moves[len(moves) // 2], 2) if moves else None}
