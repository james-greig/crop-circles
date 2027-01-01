"""The camera of one photo, fitted to its wheel tracks: lens, perspective and scale, with what each rests on.

Phase 2 of the vectoriser rebuild (docs/vectoriser-review-2026-12.md). The current correction
(homography.py) is a homography only, fitted to one line per tramline and the outer ring assumed round;
the scale (trace.wheel_gauge) is a median of track widths found by a coarse search. The benchmark found the
scale biased by uncorrected lens distortion and jumping by up to 22% when a click changed which tracks were
found (docs/benchmark.md). This module fits the camera to the tracks' own points instead.

Model. Photo px -> centred and divided by the half diagonal -> lens undone by one radial term (the division
model: x / (1 + k r^2), k < 0 for barrel distortion) -> the homography H = A . P (P a perspective
[[1,0,0],[0,1,0],[l1,l2,1]], A an area-preserving stretch exp([[a,b],[b,-a]]), as in homography.py) ->
ground, up to a similarity, in "units". Five numbers: k, a, b, l1, l2.

What it is fitted to, each a term in one least-squares fit, all residuals in photo pixels:
  straight   each wheel track is straight on the ground (only the lens can bend it: plumb lines);
  parallel   all tracks of the field run in one direction;
  gauge      every tramline's two tracks are the same distance apart (one machine made them all);
  even       (assumption) the tramlines are evenly spaced (the sprayer's boom), a gap spanning one or more;
  ring       (assumption) the outer ring is a circle.
The first three hold for any field with tramlines and assume nothing about the design. Each fit lists the
assumptions it used (the ledger) and the camera numbers the data could not fix (from the fit's covariance
against a wide prior). With tramlines in one direction the stretch along them is never fixed by the tracks,
so without the ring assumption the ring's roundness cannot be measured from one photo; with it, roundness is
imposed, not measured. Both fits are made and compared: if assuming the ring round makes the tracks fit
worse, the ring and the tracks disagree, and that is reported.

Scale: the gauge is measured on each tramline, in ground units, with its own standard error. A tramline whose
gauge disagrees with the others (a wrong pair of tracks, say) is reported and left out, and the camera refitted
without it. Metres = units x GAUGE_M / gauge, the 1.9 m gauge an assumption with its own uncertainty.

Uncertainty: the marks and track points are redrawn within their measured noise and everything refitted
(SAMPLES times); each derived number gets a spread. That says nothing of tracks that are precisely placed and wrong.
Three tramlines or more check each other. Two do not: the perspective takes up whatever the two gauges say, so any
two fit perfectly. Their gauges are therefore each allowed GAUGE_OFF of error. And a squeezed ring and a changing
scale must come from one tilt: how far the size moves when the camera is held to that (impossible) is counted too.

Needs the tracing environment (numpy, scipy).
"""

import math

import numpy as np
from scipy.optimize import least_squares

VERSION = 2              # raised whenever the same points could give a different camera (evidence.py keeps it)
GAUGE_M = 1.9            # wheel-track centres, m (assumed)
GAUGE_SD_M = 0.05        # ... machines 1.8 to 2.0 m
RING_PX = 1.5            # click error of a ring mark, px (sd per axis)
LOSS = 2.0               # track points beyond this many noise sd count less and less (Cauchy weights, refitted)
ROUNDS = 4
PRIOR = {"k": 0.3, "a": 1.0, "b": 1.0, "l1": 1.0, "l2": 1.0}   # wide priors: only what the data cannot fix
RING_PULL_RMS = 0.1      # the ring assumption flagged when it worsens the tracks' fit by more than this (noise sd)
NOT_MEASURED = 0.5       # a number whose fitted sd is above this share of its prior sd is "not measured"
GAUGE_OUT = 0.05         # a tramline's gauge more than this share from the rest (and 4 se) is left out
GAUGE_OFF = 0.02         # a tramline's gauge as measured is off by this share (sd): its error on synthetic photos cut close, 0.5
                         # to 2.6% by the kind of photo and how much of it is seen (docs/notes/sure-sizes-2026-12.md)
IMPOSSIBLE_PCT = 5.0     # said when holding the camera to a possible one moves the size by more than this
NO_GAUGE = 1e-6          # a gauge this small, half the photo's diagonal being 1, is none
SAMPLES = 30
BOUNDS = {"k": 0.5, "a": 1.5, "b": 1.5, "l1": 0.9, "l2": 0.9}  # |l| < 1 keeps the horizon outside the photo
NAMES = ("k", "a", "b", "l1", "l2")
CAMERA = NAMES + ("theta", "log_gauge")          # what a camera is, in the order of a fit's first seven numbers
RING = ("ring_x", "ring_y", "log_ring_r")        # ... and the assumed round ring's, a fit's last three
GAUGE_WILD = 0.15        # gauges further apart than this with no majority to settle it: the fit is refused (one
                         # tractor has one gauge; sound fits spread up to 8%, on real and synthetic photos)
LENS_LIMIT = 0.95        # a lens past this share of its bound was stopped by the bound, not measured: refused
RING_OFF_PX = 4.5        # ring marks this far (rms) off any circle the tracks allow: three times a click's error
EVEN_OFF = 0.15          # tramlines count as evenly spaced when each gap is within this share of a spacing from a
                         # whole number of spacings (some may be missing between two that were found)
WIDEST = 0.9             # half the photo's diagonal over the focal length, at most (a 24 mm lens on full frame)
POSSIBLE_SD = 1e-3       # how closely a fit held to a possible camera is held to it
HELD_SD = 1e-5           # a lens held at a known value (hold_k): the prior's sd about it


# ---------------------------------------------------------------- the map

def frame(width, height):
    return np.array([width / 2.0, height / 2.0]), math.hypot(width, height) / 2.0


def homography(p):
    k, a, b, l1, l2 = p
    s = math.hypot(a, b)
    if s < 1e-12:
        A = np.eye(2)
    else:
        M = np.array([[a, b], [b, -a]]) / s
        A = math.cosh(s) * np.eye(2) + math.sinh(s) * M
    H = np.eye(3)
    H[:2, :2] = A
    return H @ np.array([[1, 0, 0], [0, 1, 0], [l1, l2, 1.0]])


def to_ground(p, centre, R, pts):
    """photo px (n, 2) -> ground units (n, 2)."""
    q = (np.asarray(pts, float) - centre) / R
    q = q / (1 + p[0] * (q ** 2).sum(1))[:, None]
    H = homography(p)
    w = q @ H[2, :2] + H[2, 2]
    return (q @ H[:2, :2].T + H[:2, 2]) / w[:, None]


def px_per_unit(p, centre, R, pts, h=0.5):
    """Local photo px per ground unit at each point (square root of the inverse Jacobian's determinant)."""
    pts = np.asarray(pts, float)
    gx = (to_ground(p, centre, R, pts + [h, 0]) - to_ground(p, centre, R, pts - [h, 0])) / (2 * h)
    gy = (to_ground(p, centre, R, pts + [0, h]) - to_ground(p, centre, R, pts - [0, h])) / (2 * h)
    det = np.abs(gx[:, 0] * gy[:, 1] - gx[:, 1] * gy[:, 0])
    return 1 / np.sqrt(det)


# ---------------------------------------------------------------- the fit

def impossible(p):
    """How far a camera's perspective (l1, l2) is from any that its stretch (a, b) allows: two numbers, 0, 0 if it can be.

    Both come from one tilt. A camera tilted by t sees the ground squeezed to cos t along the tilt, and scale changing
    across the photo along that same line, by tan t x (half the photo / focal length). A ring squeezed one way and a
    scale changing another way, or scale changing with no tilt to show for it, is no camera: a line that is not a
    wheel track was taken for one, or a ring that is not round for a round one. (A photo cut off centre bends this a
    little.)"""
    a, b, l1, l2 = p[1:5]
    s = math.hypot(a, b)
    if s < 1e-9:
        return np.array([l1, l2])
    h = math.atan2(b, a) / 2                                     # the direction the ground is stretched back along
    u = np.array([math.cos(h), math.sin(h)])
    most = WIDEST * math.sqrt(math.exp(4 * s) - 1)               # tan t, as cos t = exp(-2 s)
    q = l1 * u[0] + l2 * u[1]
    return np.array([l1, l2]) - min(max(q, -most), most) * u


def _direction(point_sets):
    """The mean direction (rad, mod pi) of several roughly straight point sets: doubled angles averaged, so
    sets listed end to start count the same."""
    z = 0j
    for t in point_sets:
        c = t - t.mean(0)
        _, _, vt = np.linalg.svd(c, full_matrices=False)
        a = math.atan2(vt[0, 1], vt[0, 0])
        z += len(t) * complex(math.cos(2 * a), math.sin(2 * a))
    return math.atan2(z.imag, z.real) / 2


def orient(tracks):
    """Each tramline's two tracks in one order across the field (the photo keeps sides, whatever the lens
    and perspective), so 'track 2 minus track 1' is the gauge with one sign."""
    a = _direction([np.asarray(t, float) for pair in tracks for t in pair])
    n = np.array([-math.sin(a), math.cos(a)])
    out = []
    for t1, t2 in tracks:
        t1, t2 = np.asarray(t1, float), np.asarray(t2, float)
        out.append((t1, t2) if t2.mean(0) @ n > t1.mean(0) @ n else (t2, t1))
    return out


def _unpack(x, ntram, even, ring):
    p = x[:5]
    i = 5
    theta, logg = x[i], x[i + 1]
    i += 2
    if even:
        m0, logS = x[i], x[i + 1]
        i += 2
        mids = None
    else:
        mids = x[i:i + ntram]
        i += ntram
        m0 = logS = None
    rc = x[i:i + 3] if ring else None
    return p, theta, logg, mids, m0, logS, rc


def _names(ntram, even, ring):
    """What each number of a fit is, in _unpack's order (ground units; the logs natural)."""
    where = ["first_mid", "log_spacing"] if even else [f"mid_{j + 1}" for j in range(ntram)]
    return list(CAMERA) + where + (list(RING) if ring else [])


def _ground_and_grads(p, centre, R, pts, h=1.0):
    """Ground points, and their change for a 1 px step in x and in y."""
    G = to_ground(p, centre, R, pts)
    return G, (to_ground(p, centre, R, pts + [h, 0]) - G) / h, (to_ground(p, centre, R, pts + [0, h]) - G) / h


def _residuals(x, data, even, ring, mult, hold_k=None, possible=False):
    """Every residual in photo px (a ground distance divided by how fast it changes per photo px in its own
    direction, so no stretch of the ground can shrink it), then divided by that point's noise."""
    tracks, ring_pts, centre, R, sd, tw = data
    p, theta, logg, mids, m0, logS, rc = _unpack(x, len(tracks), even, ring)
    n = np.array([-math.sin(theta), math.cos(theta)])
    g = math.exp(min(logg, 50.0))
    out = []
    for j, (t1, t2) in enumerate(tracks):
        m = m0 + mult[j] * math.exp(min(logS, 50.0)) if even else mids[j]
        for i, (side, t) in enumerate(((-1, t1), (1, t2))):
            G, Gx, Gy = _ground_and_grads(p, centre, R, t)
            grad = np.hypot(Gx @ n, Gy @ n)
            out.append((G @ n - (m + side * g / 2)) / grad / sd[j][i] * tw[j][i])
    if ring:
        G, Gx, Gy = _ground_and_grads(p, centre, R, ring_pts)
        e = G - rc[:2]
        rad = np.hypot(e[:, 0], e[:, 1])
        e = e / rad[:, None]
        grad = np.hypot((Gx * e).sum(1), (Gy * e).sum(1))
        out.append((rad - np.exp(min(rc[2], 50.0))) / grad / RING_PX)
    if possible:
        out.append(impossible(p) / POSSIBLE_SD)
    out.append(np.array([(p[0] - hold_k) / HELD_SD if nm == "k" and hold_k is not None else p[i] / PRIOR[nm]
                         for i, nm in enumerate(NAMES)]))
    return np.concatenate(out)


def spacings(mids):
    """Which tramline of an evenly spaced set each midline is: whole numbers from the lowest one's 0, or None
    where the gaps are not whole numbers of one spacing. mids must be on the ground, tilt already taken out:
    perspective shrinks far gaps, and a missing tramline would be miscounted."""
    mids = np.asarray(mids, float)
    order = np.argsort(mids)
    gaps = np.diff(mids[order])
    if not len(gaps) or gaps.min() <= 0:
        return None
    for parts in (1, 2):             # the smallest gap found is one spacing, or two where none are neighbours
        n = gaps * parts / gaps.min()
        if np.abs(n - np.round(n)).max() <= EVEN_OFF:
            out = np.zeros(len(mids))
            out[order] = np.concatenate([[0], np.cumsum(np.round(n))])
            return out
    return None


def fit(tracks, ring_pts, width, height, even=False, ring=False, sd=None, start=None, hold_k=None, possible=False):
    """One fit. tracks: [(points of track 1, points of track 2)] per tramline, photo px; ring_pts: outer
    ring marks, photo px. sd: per tramline, each track's noise (px). hold_k: the lens held at this value,
    not fitted (points carried in from another photo say nothing about this one's lens: pair.py).
    even: the tramlines evenly spaced, some perhaps missing; which are missing is counted after a first fit
    that does not assume it, and where the gaps do not bear it out it is not used ("even" in the result).
    possible: held to what a camera can do (impossible), to compare with only.
    Returns a dict (see describe)."""
    centre, R = frame(width, height)
    tracks = [(np.asarray(a, float), np.asarray(b, float)) for a, b in tracks]
    ring_pts = None if ring_pts is None else np.asarray(ring_pts, float)
    sd = sd or [(1.0, 1.0)] * len(tracks)
    if even and start is None:
        start = fit(tracks, ring_pts, width, height, sd=sd, hold_k=hold_k)
    p0 = np.zeros(5) if start is None else np.asarray(start["p"], float)
    if hold_k is not None:
        p0 = np.concatenate([[hold_k], p0[1:]])
    G = [(to_ground(p0, centre, R, a), to_ground(p0, centre, R, b)) for a, b in tracks]
    theta = _direction([g for pair in G for g in pair])     # the tracks' direction; n is across them
    n = np.array([-math.sin(theta), math.cos(theta)])
    offs = np.array([[a @ n, b @ n] for a, b in ((ga.mean(0), gb.mean(0)) for ga, gb in G)])
    if (offs[:, 1] - offs[:, 0]).mean() < 0:
        theta += math.pi
        n = -n
        offs = -offs
    g0 = float(np.median(np.abs(offs[:, 1] - offs[:, 0])))
    mids0 = offs.mean(1)
    mult = None
    x0 = list(p0) + [theta, math.log(g0)]
    if even:
        mult = spacings(mids0)
        even = mult is not None
    if even:
        S0, m0 = np.polyfit(mult, mids0, 1)
        x0 += [float(m0), math.log(S0)]
    else:
        x0 += list(mids0)
    if ring:
        Gr = to_ground(p0, centre, R, ring_pts)
        c = Gr.mean(0)
        x0 += [c[0], c[1], math.log(np.hypot(*(Gr - c).T).mean())]
    x0 = np.array(x0)
    lo = np.full(len(x0), -np.inf)
    hi = np.full(len(x0), np.inf)
    lo[:5] = [-BOUNDS[nm] for nm in NAMES]
    hi[:5] = [BOUNDS[nm] for nm in NAMES]
    x0[:5] = np.clip(x0[:5], lo[:5] + 1e-6, hi[:5] - 1e-6)
    tw = [[np.ones(len(a)), np.ones(len(b))] for a, b in tracks]
    for _ in range(ROUNDS):        # stray track points weighted down (Cauchy), ring marks and priors left as they are
        data = (tracks, ring_pts, centre, R, sd, tw)
        r = least_squares(_residuals, x0, args=(data, even, ring, mult, hold_k, possible), x_scale="jac", max_nfev=600,
                          bounds=(lo, hi))
        x0 = r.x
        res = _residuals(r.x, (tracks, ring_pts, centre, R, sd, [[np.ones(len(a)), np.ones(len(b))]
                                                                   for a, b in tracks]), even, ring, mult, hold_k, possible)
        k = 0
        for j, (a, b) in enumerate(tracks):
            for i, t in enumerate((a, b)):
                z = res[k:k + len(t)]
                tw[j][i] = 1 / np.sqrt(1 + (z / LOSS) ** 2)
                k += len(t)
    data = (tracks, ring_pts, centre, R, sd, tw)
    res = _residuals(r.x, data, even, ring, mult, hold_k, possible)
    J = r.jac
    raw = _residuals(r.x, (tracks, ring_pts, centre, R, sd, [[np.ones(len(a)), np.ones(len(b))]
                                                             for a, b in tracks]), even, ring, mult, hold_k, possible)
    down = sum(float((w < 0.5).sum()) for pair in tw for w in pair)
    try:
        cov = np.linalg.inv(J.T @ J)
    except np.linalg.LinAlgError:
        cov = np.linalg.pinv(J.T @ J)
    p, theta, logg, mids, m0, logS, rc = _unpack(r.x, len(tracks), even, ring)
    ntr = sum(len(a) + len(b) for a, b in tracks)
    sd_p = np.sqrt(np.maximum(np.diag(cov)[:5], 0))
    return {"p": p.tolist(), "theta": theta, "gauge_units": math.exp(logg), "sd": sd_p.tolist(),
            "cov": cov[:7, :7].tolist(),       # k, a, b, l1, l2, theta, log gauge: data and priors together
            "names": _names(len(tracks), even, ring), "x": r.x.tolist(), "cov_x": cov.tolist(),      # every number fitted
            "not_measured": [nm for i, nm in enumerate(NAMES) if sd_p[i] > NOT_MEASURED * PRIOR[nm]],
            "track_rms": float(np.sqrt(np.mean(res[:ntr] ** 2))),      # noise units, weighted: 1 = as measured
            "track_points_discounted": round(down / max(ntr, 1), 3),    # share weighted below a half (strays)
            "ring_rms_px": (float(np.sqrt(np.mean((res[ntr:ntr + len(ring_pts)] * RING_PX) ** 2)))
                            if ring else None),
            "ring": None if not ring else {"centre": rc[:2].tolist(), "r_units": math.exp(rc[2])},
            "even": bool(even), "lens_held": hold_k is not None, "ring_assumed": ring,
            "mult": None if mult is None else mult.tolist(),
            "centre": centre.tolist(), "R": R, "cost": float(r.cost)}


# ---------------------------------------------------------------- per-tramline gauge

def gauges(f, tracks, sd=None):
    """Each tramline's gauge in ground units, with its standard error, under the fitted camera f."""
    centre, R = np.array(f["centre"]), f["R"]
    n = np.array([-math.sin(f["theta"]), math.cos(f["theta"])])
    out = []
    for j, (a, b) in enumerate(tracks):
        ga, gb = to_ground(f["p"], centre, R, a) @ n, to_ground(f["p"], centre, R, b) @ n
        g = abs(float(np.median(gb) - np.median(ga)))
        # points along a track are not independent (texture a few px long): count one in four
        se = math.sqrt(np.var(ga) / max(len(ga) / 4, 1) + np.var(gb) / max(len(gb) / 4, 1))
        out.append({"gauge_units": g, "se_units": se})
    return out


def odd_gauges(gs):
    """Indices of tramlines whose gauge disagrees with the others': the worst one at a time, and only while
    the ones left agree among themselves (within GAUGE_OUT) and at least two are left. When no majority
    agrees, nothing is dropped here; the disagreement shows in the spread instead (see solve's jackknife)."""
    left = list(range(len(gs)))
    out = []
    while len(left) >= 3:
        def off(j):
            m = float(np.median([gs[i]["gauge_units"] for i in left if i != j]))
            return abs(gs[j]["gauge_units"] / m - 1), abs(gs[j]["gauge_units"] - m) / max(gs[j]["se_units"], 1e-12)
        j = max(left, key=lambda i: off(i)[0])
        rel, z = off(j)
        rest = [gs[i]["gauge_units"] for i in left if i != j]
        if rel <= GAUGE_OUT or z <= 4 or max(rest) / min(rest) - 1 > GAUGE_OUT:
            break
        out.append(j)
        left.remove(j)
    return sorted(out)


def doubts(sol):
    """Why a fit cannot be used, in words; empty when nothing says so. A fit can be precise and still wrong,
    and its spread does not show these."""
    out = []
    g = [x["gauge_units"] for x in sol["gauges"]]
    if g and max(g) / min(g) - 1 > GAUGE_WILD:
        m = metres_per_unit(sol["tracks_only"])
        out.append("the tramlines' wheel gauges disagree (" + ", ".join(f"{v * m:.2f}" for v in g) + " m) and no "
                   "majority settles which is right")
    for f in (sol["tracks_only"], sol["ring_assumed"]):
        if f and not f["lens_held"] and abs(f["p"][0]) >= LENS_LIMIT * BOUNDS["k"]:
            out.append(f"the lens ran to its limit (k {f['p'][0]:+.2f}), so it is not measured")
            break
    return out


# ---------------------------------------------------------------- the whole thing

def track_noise(tracks):
    """Each track's noise, px: the robust scatter (1.4826 x median absolute deviation) of its points about a
    gentle curve (a quadratic across the line, which the lens's bow fits within), so that stray points the
    snapping kept (a visitors' path, a shadow's edge) stand out as outliers rather than raising the noise."""
    out = []
    for pair in tracks:
        s = []
        for t in pair:
            t = np.asarray(t, float)
            c = t - t.mean(0)
            _, _, vt = np.linalg.svd(c, full_matrices=False)
            along, across = c @ vt[0], c @ vt[1]
            res = across - np.polyval(np.polyfit(along, across, 2), along)
            s.append(max(0.3, 1.4826 * float(np.median(np.abs(res - np.median(res))))))
        out.append(tuple(s))
    return out


def scale_at(f, pt):
    """At photo point pt: metres per photo px across the tracks, and (meaningful only when the stretch is
    measured, i.e. with the ring assumed) metres per photo px overall (square root of the area ratio)."""
    centre, R = np.array(f["centre"]), f["R"]
    G, Gx, Gy = _ground_and_grads(f["p"], centre, R, np.asarray([pt], float))
    n = np.array([-math.sin(f["theta"]), math.cos(f["theta"])])
    m = metres_per_unit(f)
    across = float(np.hypot(Gx @ n, Gy @ n)[0]) * m
    area = float(abs(Gx[0, 0] * Gy[0, 1] - Gx[0, 1] * Gy[0, 0])) * m * m
    return {"across": across, "overall": math.sqrt(area)}


def linear_sd(f, pt):
    """sd of the lens and of the two scales at pt, carried from the fit's whole covariance (data and priors).
    Where the data leave a camera number to its wide prior (one tramline cannot fix the perspective, for
    one), this is what shows it: redrawing the points cannot, as every redraw starts from the same prior."""
    C = np.array(f["cov"])
    x0 = np.array(list(f["p"]) + [f["theta"], math.log(f["gauge_units"])])
    base = scale_at(f, pt)
    J = np.zeros((2, 7))
    for i in range(7):
        h = max(1e-3 * math.sqrt(max(C[i, i], 0.0)), 1e-7)
        x = x0.copy()
        x[i] += h
        g = dict(f, p=x[:5].tolist(), theta=float(x[5]), gauge_units=math.exp(x[6]))
        sc = scale_at(g, pt)
        J[:, i] = [(sc["across"] - base["across"]) / h, (sc["overall"] - base["overall"]) / h]
    v = J @ C @ J.T
    return {"k": math.sqrt(max(C[0, 0], 0.0)), "across": math.sqrt(max(v[0, 0], 0.0)),
            "overall": math.sqrt(max(v[1, 1], 0.0))}


def _numbers(f, pt):
    sc = scale_at(f, pt)
    return {"k": f["p"][0], "across": sc["across"], "overall": sc["overall"]}


def _refit(f, pt):
    """What is kept of a refit (a draw, or one tramline left out): its numbers at pt, and its camera (CAMERA, then
    RING where the ring was assumed round), so that anything measured through the camera can be carried through it."""
    return dict(_numbers(f, pt), camera=f["x"][:len(CAMERA)] + (f["x"][-len(RING):] if f["ring_assumed"] else []))


def solve(tracks, ring_pts, width, height, even=False, samples=SAMPLES, seed=0, hold_k=None):
    """Fit with and without the ring assumed round; check each tramline's gauge; then the spread, two ways:
    redrawing every point within its noise (samples), and leaving out one tramline at a time (which shows
    when the tramlines disagree with each other more than their noise says). Returns the record for the
    evidence layer (see describe). hold_k: the lens held, not fitted (fit); its own uncertainty is then not
    in the spread, and the notes say so."""
    tracks = orient(tracks)
    sd = track_noise(tracks)
    notes = [] if hold_k is None else ["the lens is held at the photo's own measured value: its uncertainty is "
                                       "not in these numbers"]
    keep = list(range(len(tracks)))
    base = fit(tracks, ring_pts, width, height, even=even, sd=sd, hold_k=hold_k)
    asked, even = even, base["even"]
    gs = gauges(base, tracks, sd)
    odd = odd_gauges(gs)
    if odd:
        keep = [j for j in keep if j not in odd]
        notes.append(f"tramline(s) {', '.join(str(j + 1) for j in odd)} left out: gauge "
                     + ", ".join(f"{gs[j]['gauge_units'] / np.median([gs[i]['gauge_units'] for i in keep]):.3f}"
                                 for j in odd) + " of the others'")
        tracks = [tracks[j] for j in keep]
        sd = [sd[j] for j in keep]
        base = fit(tracks, ring_pts, width, height, even=asked, sd=sd, hold_k=hold_k)
        even = base["even"]
        gs = gauges(base, tracks, sd)
    if asked and not even:
        notes.append("even spacing not used: the gaps between the tramlines are not whole numbers of one spacing")
    has_ring = ring_pts is not None and len(ring_pts) >= 5
    ringed = fit(tracks, ring_pts, width, height, even=even, ring=True, sd=sd, start=base,
                 hold_k=hold_k) if has_ring else None
    if ringed and ringed["ring_rms_px"] > RING_OFF_PX:
        notes.append(f"the outer ring's marks are {ringed['ring_rms_px']:.0f} px (rms) off any circle the tracks allow: "
                     "the marks are misplaced, the outline is not round or the ground not flat; the uncertainty does "
                     "not count it")
    pt = np.asarray(ring_pts, float).mean(0) if has_ring else np.array([width / 2, height / 2])
    fits = {"tracks": base, "ring": ringed}
    unseen = {name: {"k": [], "across": [], "overall": []} for name, f0 in fits.items() if f0}   # errors that no redrawing shows
    if len(tracks) == 2:
        for j in (0, 1):
            wide = [_widened(*t, GAUGE_OFF) if i == j else t for i, t in enumerate(tracks)]
            for name in unseen:
                _moved(unseen[name], fits[name], fit(wide, ring_pts, width, height, even=even, ring=name == "ring", sd=sd,
                                                     start=fits[name], hold_k=hold_k), pt)
    shift = None
    if ringed:
        can = fit(tracks, ring_pts, width, height, even=even, ring=True, sd=sd, start=ringed, hold_k=hold_k, possible=True)
        _moved(unseen["ring"], ringed, can, pt)
        shift = 100 * (_numbers(can, pt)["overall"] / _numbers(ringed, pt)["overall"] - 1)
        left = 0.0
        if len(tracks) == 2:                                     # held so, the two gauges can still disagree: either may be right
            g = sorted(x["gauge_units"] for x in gauges(can, tracks, sd))
            left = 100 * (g[1] / g[0] - 1) / 2
            for key in ("across", "overall"):
                unseen["ring"][key].append(left / 100 * _numbers(ringed, pt)[key])
        if max(abs(shift), left) > IMPOSSIBLE_PCT and len(tracks) > 1:
            notes.append(f"no camera could squeeze the ring and draw the tramlines together as these marks say; one that could "
                         f"moves the size by {shift:+.0f}% and leaves their gauges {2 * left:.0f}% apart: a tramline is probably on the wrong tracks or badly measured")
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(samples):
        tr = [(a + rng.normal(0, s[0], a.shape), b + rng.normal(0, s[1], b.shape)) for (a, b), s in zip(tracks, sd)]
        rp = None if ring_pts is None else np.asarray(ring_pts, float) + rng.normal(0, RING_PX, np.shape(ring_pts))
        draws.append({name: _refit(fit(tr, rp, width, height, even=even, ring=name == "ring", sd=sd, start=f0,
                                       hold_k=hold_k), pt)
                      for name, f0 in fits.items() if f0})
    jack = []
    if len(tracks) >= 3:
        for j in range(len(tracks)):
            tr, s_ = [t for i, t in enumerate(tracks) if i != j], [x for i, x in enumerate(sd) if i != j]
            jack.append({name: _refit(fit(tr, ring_pts, width, height, even=even, ring=name == "ring", sd=s_,
                                          start=f0, hold_k=hold_k), pt) for name, f0 in fits.items() if f0})
    else:
        notes.append("fewer than three tramlines: disagreement between tramlines cannot be counted in the "
                     "uncertainty")
    return {"tracks_only": base, "ring_assumed": ringed, "gauges": gs, "kept": keep, "notes": notes,
            "at": pt.tolist(), "numbers": {name: _numbers(f0, pt) for name, f0 in fits.items() if f0},
            "linear_sd": {name: linear_sd(f0, pt) for name, f0 in fits.items() if f0},
            "samples": draws, "jackknife": jack, "seed": seed, "noise_px": sd, "even": even,
            "unseen": unseen, "possible_shift_pct": shift, "assumptions": ledger(even, has_ring)}


def _widened(a, b, share):
    """A tramline's two tracks moved apart in the photo by this share of their distance."""
    d = np.linalg.svd(np.vstack([a - a.mean(0), b - b.mean(0)]), full_matrices=False)[2][0]
    n = np.array([-d[1], d[0]])
    move = share / 2 * (np.median(b @ n) - np.median(a @ n)) * n
    return a - move, b + move


def _moved(into, f, g, pt):
    """How far each number at pt moves from fit f to fit g, added to the lists in `into`."""
    was, now = _numbers(f, pt), _numbers(g, pt)
    for key, v in into.items():
        v.append(now[key] - was[key])


def spread(sol, name, key):
    """sd of one number: the larger of point noise (samples) and the fit's whole covariance carried through
    (linear_sd, which also counts what only the priors hold), plus tramline disagreement (jackknife), plus what
    neither can show (unseen: the gauges of only two tramlines, and a camera that cannot be)."""
    s = [d[name][key] for d in sol["samples"] if name in d]
    j = [d[name][key] for d in sol["jackknife"] if name in d]
    v = float(np.var(s)) if len(s) > 1 else 0.0
    v = max(v, sol["linear_sd"][name][key] ** 2)
    if len(j) > 1:
        v += (len(j) - 1) / len(j) * float(np.sum((np.array(j) - np.mean(j)) ** 2))
    return math.sqrt(v + sum(u * u for u in sol["unseen"][name][key]))


def ledger(even, ring):
    out = ["ground flat over the photo", "wheel tracks straight and parallel, one gauge (one machine)",
           f"wheel gauge {GAUGE_M} m (sd {GAUGE_SD_M} m)", "lens: one radial term, centred"]
    if even:
        out.append("tramlines evenly spaced")
    if ring:
        out.append("outer ring a circle (fit 'ring_assumed' only): its roundness is then imposed, not measured")
    return out


class NoCamera(ValueError):
    """The points fit no camera: the two tracks of a tramline fell together in the fit, so it has no size."""


def metres_per_unit(f):
    if not f["gauge_units"] > NO_GAUGE:
        raise NoCamera("the tracks fit no camera: with one of the tramlines changed or left out, the fit has no size")
    return GAUGE_M / f["gauge_units"]


def lens_and_homography(f):
    """A fit as the two steps a correction is applied in: the lens (homography.undistort's record), and the
    homography from lens-free photo px to ground metres."""
    c, R = f["centre"], f["R"]
    N = np.array([[1 / R, 0, -c[0] / R], [0, 1 / R, -c[1] / R], [0, 0, 1.0]])
    m = metres_per_unit(f)
    H = np.diag([m, m, 1.0]) @ homography(f["p"]) @ N
    return {"k": float(f["p"][0]), "centre": [float(c[0]), float(c[1])], "R": float(R)}, H / H[2, 2]


def describe(sol):
    """Short numbers for a report: the lens, the scale at the formation (m per photo px) with its spread,
    what the data left unmeasured, and the notes."""
    out = {}
    for name, key in (("tracks_only", "tracks"), ("ring_assumed", "ring")):
        f = sol.get(name)
        if not f:
            continue
        nb = sol["numbers"][key]
        out[name] = {"k": round(nb["k"], 4), "k_sd": round(spread(sol, key, "k"), 4),
                     "m_per_px_across": nb["across"],
                     "across_sd_pct": round(100 * spread(sol, key, "across") / nb["across"], 2),
                     "not_measured": f["not_measured"], "track_rms": round(f["track_rms"], 3),
                     "strays": f["track_points_discounted"],
                     "ring_rms_px": None if f["ring_rms_px"] is None else round(f["ring_rms_px"], 2)}
        if key == "ring":
            out[name]["m_per_px"] = nb["overall"]
            out[name]["scale_sd_pct"] = round(100 * spread(sol, key, "overall") / nb["overall"], 2)
    out["gauges_m"] = [round(g["gauge_units"] * metres_per_unit(sol["tracks_only"]), 3) for g in sol["gauges"]]
    out["notes"] = list(sol["notes"])
    if sol["possible_shift_pct"] is not None:
        out["possible_shift_pct"] = round(sol["possible_shift_pct"], 2)
    if "ring_assumed" in out:
        t, r = out["tracks_only"], out["ring_assumed"]
        shift = abs(r["m_per_px_across"] / t["m_per_px_across"] - 1) * 100
        pull = {"track_rms_change": round(r["track_rms"] - t["track_rms"], 3),
                "across_shift_pct": round(shift, 2), "k_shift_sd": round(abs(r["k"] - t["k"]) / max(t["k_sd"], 1e-4), 2)}
        out["ring_pull"] = pull
        if pull["track_rms_change"] > RING_PULL_RMS or shift > 2 * max(t["across_sd_pct"], 0.1) \
                or pull["k_shift_sd"] > 2:
            out["notes"].append("assuming the ring round moves the camera away from what the tracks say "
                                f"(tracks fit {pull['track_rms_change']:+.2f} noise sd, scale across tracks "
                                f"{shift:.1f}%, lens {pull['k_shift_sd']:.1f} sd): the ring may not be round, or "
                                "its marks are off")
    return out
