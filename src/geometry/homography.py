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
  + RIDGE * (l1^2 + l2^2).
Each circle with 5 or more points gives 2 constraints; a set of k parallel
lines gives k - 1. Two constraints fix the stretch; four or more also fix the
perspective. With fewer, the ridge keeps the perspective part at the least
that fits, and the result says so ("projective": none, partial or full).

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


def constraints(circles, tramlines):
    return 2 * sum(len(c) >= MIN_POINTS for c in circles) + sum(max(0, len(g) - 1) for g in tramlines)


def objective(params, circles, tramlines, width, height):
    h = build(params, width, height)
    total, items = 0.0, 0
    for pts in circles:
        mapped = []
        for p in pts:
            w = h[2][0] * p[0] + h[2][1] * p[1] + h[2][2]
            if w < 0.1:                     # a marked point beyond the horizon: not a valid view
                return BAD
            mapped.append(apply(h, p))
        e = roundness(mapped)
        if e is None:
            return BAD
        total += e * e
        items += 1
    for group in tramlines:
        if len(group) < 2:
            continue
        mapped = []
        for p, q in group:
            if min(h[2][0] * x + h[2][1] * y + h[2][2] for x, y in (p, q)) < 0.1:
                return BAD
            mapped.append((apply(h, p), apply(h, q)))
        total += spread(mapped)
        items += 1
    return total / max(items, 1) + RIDGE * (params[2] ** 2 + params[3] ** 2)


def solve(circles, tramlines, width, height):
    """Correct a photo of width x height pixels from marked circles and tramlines.

    circles    [[(x, y), ...], ...]  points on each circle's edge, in photo pixels
    tramlines  [[((x1, y1), (x2, y2)), ...], ...]  sets of lines that are parallel on the ground

    Returns a dict: H (photo pixels -> corrected units, up to a similarity),
    params, projective (none | partial | full), and roundness and tramline
    spread before and after.
    """
    circles = [[tuple(p) for p in c] for c in circles if len(c) >= MIN_POINTS]
    tramlines = [[(tuple(p), tuple(q)) for p, q in g] for g in tramlines if len(g) >= 2]
    if not circles:
        raise ValueError(f"mark at least one circle with {MIN_POINTS} or more points")
    n = constraints(circles, tramlines)
    projective = "full" if n >= 4 else "partial" if n == 3 else "none"
    if projective == "none":
        f = lambda x: objective([x[0], x[1], 0.0, 0.0], circles, tramlines, width, height)  # noqa: E731
        best, value = nelder_mead(f, [0.0, 0.0])
        best, value = nelder_mead(f, best, step=0.01)
        params = [best[0], best[1], 0.0, 0.0]
    else:
        f = lambda x: objective(x, circles, tramlines, width, height)  # noqa: E731
        best, value = nelder_mead(f, [0.0, 0.0, 0.0, 0.0])
        params, value = nelder_mead(f, best, step=0.01)
    h = build(params, width, height)
    norm = normaliser(width, height)

    def report(m):
        return {
            "roundness_pct": [round(100 * roundness([apply(m, p) for p in c]), 3) for c in circles],
            "tramline_spread_deg": [round(spread_deg([(apply(m, p), apply(m, q)) for p, q in g]), 3)
                                    for g in tramlines],
        }
    return {"H": h, "params": [round(x, 8) for x in params], "objective": value, "projective": projective,
            "constraints": n, "before": report(norm), "after": report(h)}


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


def uncertainty(circles, tramlines, width, height, result, runs=12, seed=0):
    """Likely error of the correction, as the largest relative error in a distance across the marked area (%).

    The marks are jittered by the marking noise the fit left over and the
    correction solved again; the answer is the median, over runs, of how far
    distances move. It measures the effect of imprecise clicks, not of
    sloping ground.
    """
    import random
    rnd = random.Random(seed)
    sigma = marking_noise_px(circles, result)
    points = [tuple(p) for c in circles for p in c] + [tuple(p) for g in tramlines for line in g for p in line]
    if sigma <= 0 or len(points) < 3:
        return {"noise_px": round(sigma, 3), "distance_error_pct": 0.0}

    def jit(p):
        return (p[0] + rnd.gauss(0, sigma), p[1] + rnd.gauss(0, sigma))
    moves = []
    for _ in range(runs):
        c = [[jit(p) for p in pts] for pts in circles]
        t = [[(jit(p), jit(q)) for p, q in g] for g in tramlines]
        try:
            moves.append(distortion(result["H"], solve(c, t, width, height)["H"], points))
        except (ValueError, ZeroDivisionError):
            continue
    moves.sort()
    return {"noise_px": round(sigma, 3),
            "distance_error_pct": round(100 * moves[len(moves) // 2], 2) if moves else None}
