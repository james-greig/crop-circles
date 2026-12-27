"""The measured edges: where flattened crop meets standing crop in a photo, before any shape is thought of.

Step 2 of docs/phase-3-plan.md (2.1). The map (cropmap.py) finds each edge, because it knows what is flattened, what is
unknown and what is only light. The photo then places it: where brightness is halfway between the crop just inside and
the crop just outside, at that spot. Both positions are kept, in photo pixels, each with its error, and every stretch
that was not seen says why.

  1. Find. The map's 50% line, followed between pixels (its log odds are close to linear in brightness). It is broken
     wherever the map is unknown (wheel tracks, low contrast, outside the photo) or stops: nothing is joined across.
  2. Carry it to the photo as taken, back through the correction and its lens, a point every STEP_PX along it.
  3. Read the photo's brightness across the edge at each point: the mean over a strip as wide as half the way to the
     next point each side, so no two points share a reading.
  4. Levels: each crop's brightness from CLEAR_PX to DEEP_PX its own side of the edge, averaged with its neighbours'
     along the same edge (LEVEL_PX). They follow the crop round a swirl, which one brightness per crop cannot. In crop
     too narrow to reach its own level through the photo's blur, the level is read at its middle and the blur taken off.
  5. Place. Of the places near the map's edge where brightness passes the halfway value, the one a single step from one
     level to the other fits best. No further than REACH_PX, nor past the middle of the crop on either side.

What is not done: no point is moved towards its neighbours, a circle, a line or a centre; nothing is filled in, joined
or dropped for its shape. Neighbours are used only for how bright each crop is, and for the direction to look across.
The one thing left out is a closed speck under MIN_SPECK_PX round, a few pixels of grain (and a cut-off piece under one
step long); measure() says how many and how long.

An open edge's two ends are always marked unseen, with what hides the edge there: the edge does not stop, the map does.

Errors (one standard deviation, along the direction across the edge):
  photo   the crop's grain near by over how steeply brightness changes at the edge, with the levels' own error;
  map     from what can make the map wrong there: how sharply its odds change, the crop's shading and grain, how narrow it
          is, and whether it has wide crop of its own near by to read a level from (map_causes).
The photo's was scaled on synthetic photos, seeds 1-2, the map's on seeds 1-4 (docs/notes/measured-edges-2026-12.md).

Needs the tracing environment (numpy, OpenCV, SciPy, scikit-image: README.md). The file they are kept in is
evidence.py's (docs/data-model.md, "Measured edges"); for_record adds them to an evidence record.
"""

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from geometry import cropmap  # noqa: E402

NAME, VERSION = "src/geometry/boundaries.py", 1
STEP_PX = 3.0           # a point this often along an edge, in photo px
MIN_SPECK_PX = 12.0     # a closed edge shorter than this is a speck of grain: left out, and counted
MIN_PIECE_PX = 3.0      # ... and so is a cut-off piece shorter than this. Longer ones are real: between a tramline's two
                        # tracks an edge shows for only 8-12 px
NEAR_PX = 1.0           # a point this near the unknown is not placed
ODDS_MAX = 15.0         # the map's log odds are followed to here: past it, its numbers no longer hold them
CHORD_PX = 4.0          # an edge's direction at a point: from this far before it to this far after
REACH_PX = 4.0          # the photo's edge is looked for this far either side of the map's
SMOOTH_PX = 0.5         # brightness across the edge is smoothed by this (Gaussian sd): evenly, so a step stays put
PHOTO_BLUR_PX = 1.0     # the photo's own blur (Gaussian sd), where too few broad edges are there to measure it from
CLEAR_PX = 2.0          # a crop's own brightness is read from this far on its side of the edge ...
DEEP_PX = 5.0           # ... to this far
LEVEL_PX = 5.0          # ... and averaged along the edge over this (Gaussian sd)
PASSES = 3              # times the edge is placed, the levels being read about the last answer
THIN_LEAST = 0.5        # crop so narrow that its middle shows under this share of its difference is too thin to place
MAX_SD_PX = 1.0         # a point whose error would be over this is not placed: the crops are too alike there
FLOOR_PX = 0.05         # no position is claimed better than this (docs/phase-3-plan.md, 2.3)
PHOTO_SD = 1.15         # what the photo's error is multiplied by: measured on the benchmark
# The map's error, in px, is the root of the squares of FLOOR_PX and of each of these times its cause (map_causes). The five
# were fitted together on synthetic photos, seeds 1-4, and are part of what the edges say of themselves, not of where they lie.
# The fit (benchmark/map_error.py), on maps of version 7, gave 0.123, 0.321, 1.15, 2.09 and 0.643. All were then raised by the
# same 1.25, the least that left 94% of points within two errors on clean, typical and hard photos and on the thin paths of
# each: big errors are commoner than a bell curve's. Version 6's were 0.25, 0.33, 1.53, 2.09 and 0.80.
MAP_STEEP = 0.15        # x 1 / how much the map's log odds change in a px there: how sharp its edge is
MAP_SHADE = 0.40        # x how far the map's edge would shift if it read the crops as bright as they are near by, not here
MAP_GRAIN = 1.44        # x how far one point's grain would shift it
MAP_NARROW = 2.61       # x exp(-the narrower crop's width / NARROW_PX)
MAP_BORROWED = 0.80     # x how far it would shift with a level from elsewhere in the photo, where a crop has no level near by
MAP_NEAR_M = 3.0        # "near by" for the shading: as far as the map leans on where little of a crop is nearer (vectorise.EDGE_LOCAL_M)
NARROW_PX = 1.5
OWN_M, OWN_SHARE = 1.0, 0.012   # a crop has its own level where, over about OWN_M, well over OWN_SHARE of the ground is
                        # crop of its kind clear of any edge, as the map asks before it reads a level (cropmap.edge_odds)
SHIFT_MAX_PX = 2.0      # no one cause is taken to shift an edge further than this, before its multiplier
MAP_PPM = 10.0          # px a metre of a map that does not say
COLOUR_BLUR_PX = 1.5    # the trial of placing by colour (measure's weights_rgb): a JPEG's colour is often kept at half detail,
COLOUR_SD = 1.35        # ... so its blur starts from here and its error is multiplied by this as well
ACROSS = 0.25           # px between readings across the edge

WHY_FAINT = "the two crops are too alike in brightness here"
# looked for within REACH_PX, or half the crop's width where that is less
WHY_NONE = "the photo shows no step near enough to the map's edge"
WHY_THIN = "the crop is too narrow here for the photo's sharpness"
WHY_PAST = "past the area mapped"


# ---------------------------------------------------------------- between the photo and the corrected image

def to_photo(H, lens, q):
    """Corrected image pixels (n, 2) -> photo pixels, both counted from the top-left pixel's centre: cropmap.photo_px's
    rule at any point. nan where there is no photo point behind it."""
    q = np.asarray(q, float) + 0.5
    a = np.linalg.inv(np.asarray(H, float))
    p = np.column_stack([q, np.ones(len(q))]) @ a.T
    ok = p[:, 2] > 0
    p = p[:, :2] / np.where(ok, p[:, 2], 1.0)[:, None]
    if lens and lens.get("k"):                                  # homography.distort, on arrays
        c, R, k = np.asarray(lens["centre"], float), lens["R"], lens["k"]
        d = (p - c) / R
        ru = np.hypot(*d.T)
        disc = 1 - 4 * k * ru * ru
        ok &= disc >= 0
        p = c + R * d * (2 / (1 + np.sqrt(np.maximum(disc, 0))))[:, None]
    return np.where(ok[:, None], p - 0.5, np.nan)


def to_corrected(H, lens, p):
    """Photo pixels (..., 2) -> corrected image pixels: the other way."""
    p = np.asarray(p, float) + 0.5
    if lens and lens.get("k"):                                  # homography.undistort, on arrays
        c, R = np.asarray(lens["centre"], float), lens["R"]
        d = p - c
        p = c + d / (1 + lens["k"] * (d ** 2).sum(-1, keepdims=True) / R ** 2)
    H = np.asarray(H, float)
    w = H[2, 0] * p[..., 0] + H[2, 1] * p[..., 1] + H[2, 2]
    return np.stack([(H[0, 0] * p[..., 0] + H[0, 1] * p[..., 1] + H[0, 2]) / w,
                     (H[1, 0] * p[..., 0] + H[1, 1] * p[..., 1] + H[1, 2]) / w], -1) - 0.5


def _at(a, p):
    """Values of the image a at points p (..., 2: x, y), between the four pixels round each; nan outside it."""
    x, y = p[..., 0], p[..., 1]
    h, w = a.shape
    ok = (x >= 0) & (y >= 0) & (x <= w - 1) & (y <= h - 1)
    x, y = np.where(ok, x, 0), np.where(ok, y, 0)
    j, i = np.minimum(x.astype(int), w - 2), np.minimum(y.astype(int), h - 2)
    u, v = x - j, y - i
    got = (a[i, j] * (1 - u) + a[i, j + 1] * u) * (1 - v) + (a[i + 1, j] * (1 - u) + a[i + 1, j + 1] * u) * v
    return np.where(ok, got, np.nan)


# ---------------------------------------------------------------- 1 and 2: the map's edges, in the photo

def brightness(bgr):
    """The photo's own brightness: what a JPEG keeps at full detail (its colour is often at half)."""
    return bgr.astype(np.float64) @ (0.114, 0.587, 0.299)


def odds(m):
    """The map's log odds of flattened crop, nan where it is unknown."""
    p = m["p_flat"].astype(np.float64)
    tiny = 1 / (1 + math.exp(ODDS_MAX))
    p = np.clip(p, tiny, 1 - tiny)
    return np.log(p / (1 - p))


def _resample(P, closed):
    """(points STEP_PX apart along the line P, directions there). The points lie on P itself."""
    if closed:
        P = P[:-1] if np.allclose(P[0], P[-1]) else P
        Q = np.vstack([P, P[:1]])
    else:
        Q = P
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(Q, axis=0).T))])
    L = s[-1]
    if closed:
        n = max(4, int(round(L / STEP_PX)))
        t = np.arange(n) * L / n
        pos = lambda v: np.stack([np.interp(v % L, s, Q[:, k]) for k in (0, 1)], 1)  # noqa: E731
    else:
        t = np.linspace(0, L, max(2, int(round(L / STEP_PX)) + 1))
        pos = lambda v: np.stack([np.interp(np.clip(v, 0, L), s, Q[:, k]) for k in (0, 1)], 1)  # noqa: E731
    reach = min(CHORD_PX, L / 6)
    d = pos(t + reach) - pos(t - reach)
    back = np.hypot(*d.T) < 1e-6                                # the line doubles back on itself: any direction will do
    d[back] = (1.0, 0.0)
    return pos(t), d / np.hypot(*d.T)[:, None], L


def find(m, H, lens):
    """The map's edges in the photo: ([{"P", "T", "closed"}], {"left_out", "left_out_px"}). P: points (n, 2) in photo
    px; T: unit directions along the edge."""
    from skimage.measure import find_contours
    lo = odds(m)
    known = np.isfinite(lo)
    out, short = [], []
    for c in find_contours(np.where(known, lo, 0.0), 0.0, mask=known):
        closed = len(c) > 3 and bool(np.allclose(c[0], c[-1]))
        P = to_photo(H, lens, c[:, ::-1])
        if len(P) < 2 or not np.isfinite(P).all():
            continue
        P, T, L = _resample(P, closed)
        if L < (MIN_SPECK_PX if closed else MIN_PIECE_PX):
            short.append(L)
            continue
        out.append({"P": P, "T": T, "closed": closed})
    return out, {"left_out": len(short), "left_out_px": round(float(sum(short)), 1)}


# ---------------------------------------------------------------- 3 to 5: placing them in the photo

def _along(a, closed):
    """a (n, ...) averaged along the edge (LEVEL_PX), not normalised: what lies past an open end counts as nothing."""
    from scipy.ndimage import gaussian_filter1d
    return gaussian_filter1d(a, LEVEL_PX / STEP_PX, axis=0, mode="wrap" if closed else "constant", truncate=3.0)


def _first(hit, x):
    """For each row, x at the first True of hit (n, len(x)), else the last x."""
    return np.where(hit.any(1), x[hit.argmax(1)], x[-1])


def _profile(e, Y, lo, H, lens, inward, pad=1.0):
    """Readings across one edge at every point of it, x running from standing to flattened crop:
    {"x", "I" (smoothed brightness, nan where the photo or the map shows no crop), "in", "out" (how far the crop runs on
    each side by the map), "gap" (how near the nearest unknown is), "steep" (the map's odds' change per px),
    "pad" (what this picture's errors are multiplied by, besides PHOTO_SD)}."""
    from scipy.ndimage import gaussian_filter1d
    x = np.arange(-2 * DEEP_PX, 2 * DEEP_PX + ACROSS / 2, ACROSS)
    N = inward * np.stack([e["T"][:, 1], -e["T"][:, 0]], 1)     # to the left of the way along, as seen, times inward
    across = e["P"][:, None] + x[None, :, None] * N[:, None]
    side = (np.arange(4) - 1.5) * STEP_PX / 4
    I = np.mean([_at(Y, across + s * e["T"][:, None]) for s in side], axis=0)
    o = _at(lo, to_corrected(H, lens, across))
    unknown = ~np.isfinite(o)
    # bilinear reading needs all four pixels known, which hides the map's own last pixel: the edge is kept off it anyway
    mid = len(x) // 2
    ahead, behind = x[mid:], -x[:mid + 1][::-1]
    near = int(round(0.5 / ACROSS))
    flat_on = (np.nan_to_num(o[:, mid:], nan=1.0) < 0)
    stand_on = (np.nan_to_num(o[:, :mid + 1][:, ::-1], nan=-1.0) > 0)
    flat_on[:, :near], stand_on[:, :near] = False, False
    gap = np.minimum(_first(unknown[:, mid:], ahead), _first(unknown[:, :mid + 1][:, ::-1], behind))
    k = int(round(0.5 / ACROSS))
    steep = o[:, mid + k] - o[:, mid - k]
    smooth = gaussian_filter1d(np.nan_to_num(I, nan=0.0), SMOOTH_PX / ACROSS, axis=1, mode="nearest")
    bad = gaussian_filter1d((~np.isfinite(I)).astype(float), SMOOTH_PX / ACROSS, axis=1, mode="nearest") > 1e-3
    return {"x": x, "N": N, "I": np.where(bad, np.nan, smooth), "known": ~unknown & ~bad, "in": _first(flat_on, ahead),
            "out": _first(stand_on, behind), "gap": gap, "steep": steep, "pad": pad}


def _phi(z):
    from scipy.special import ndtr
    return ndtr(z)


def _level(pr, closed, side, blur):
    """One crop's own brightness beside each point of an edge: (level, its error, the grain's variance, the share of its
    difference that shows at the edge's own side: 1 but for narrow crop). side: 1 flattened, -1 standing."""
    x, wide = pr["x"] * side, pr["in"] if side > 0 else pr["out"]
    broad = wide >= CLEAR_PX * 2 + 0.5
    lo = np.where(broad, CLEAR_PX, np.maximum(wide / 2 - 0.26, 0))
    hi = np.where(broad, np.minimum(DEEP_PX, wide - CLEAR_PX), wide / 2 + 0.26)
    use = (x[None] >= lo[:, None] - 1e-9) & (x[None] <= hi[:, None] + 1e-9) & pr["known"]
    # each point has one say however many readings it has: neighbouring readings across an edge are not independent
    n = use.sum(1)
    here = np.where(use, pr["I"], 0).sum(1) / np.maximum(n, 1)
    has = (n > 0).astype(float)
    W = _along(has, closed)
    lev = _along(here * has, closed) / np.maximum(W, 1e-9)
    off = np.where(use, (pr["I"] - lev[:, None]) ** 2, 0).sum(1) / np.maximum(n, 1)
    var = _along(off * has, closed) / np.maximum(W, 1e-9)
    count = W * 2 * math.sqrt(math.pi) * LEVEL_PX / STEP_PX     # points a Gaussian average is worth
    share = np.where(broad, 1.0, 2 * _phi(np.maximum(wide, 0.1) / (2 * blur)) - 1)
    share = _along(share * has, closed) / np.maximum(W, 1e-9)
    ok = W > 0.05
    return np.where(ok, lev, np.nan), np.sqrt(var / np.maximum(count, 1)), var, share


def _moved(pr, t):
    """The readings with x counted from t (n,) instead: from where the photo puts the edge, not the map."""
    x, k = pr["x"], np.rint(t / ACROSS).astype(int)
    j = np.arange(len(x))[None] + k[:, None]
    ok = (j >= 0) & (j < len(x))
    take = lambda a, none: np.where(ok, np.take_along_axis(a, np.clip(j, 0, len(x) - 1), 1), none)  # noqa: E731
    return dict(pr, I=take(pr["I"], np.nan), known=take(pr["known"], False), **{"in": np.maximum(pr["in"] - k * ACROSS, 0),
                                                                                "out": np.maximum(pr["out"] + k * ACROSS, 0)})


def _room(pr):
    """How far the photo's edge is looked for on each side of the map's (standing, flattened): REACH_PX, or half the
    crop's width where that is less."""
    return tuple(np.minimum(REACH_PX, np.maximum(pr[side] / 2, 1.0)) for side in ("out", "in"))


def _place(pr, closed, blur):
    """The photo's edge at each point: (how far from the map's along x, its error, why not where that is nan, the two
    crops' difference). The levels are read again about each answer (PASSES), or a map that is a few px out would have
    them read that far from the edge."""
    about = np.zeros(len(pr["I"]))
    for _ in range(PASSES):
        t, sd, why, step = _place_once(pr, _moved(pr, about), closed, blur)
        about = np.where(np.isfinite(t), t, 0.0)
    return t, sd, why, step


def _place_once(pr, near, closed, blur):
    """_place's answer with the levels read as near (_moved) has them."""
    x, I = pr["x"], pr["I"]
    Lf, ef, vf, cf = _level(near, closed, 1, blur)
    Ls, es, vs, cs = _level(near, closed, -1, blur)
    # narrow crop never shows its own level: the blur's share of its difference from the other crop is taken off
    Af, As = Ls + (Lf - Ls) / np.maximum(cf, THIN_LEAST), Lf + (Ls - Lf) / np.maximum(cs, THIN_LEAST)
    step = Af - As
    mid = (Af + As) / 2
    thin = np.minimum(cf, cs) < THIN_LEAST
    d = (I - mid[:, None]) * np.sign(step)[:, None]
    back, b = _room(pr)
    a = -back
    look = (x[None] >= a[:, None] - 1e-9) & (x[None] <= b[:, None] + 1e-9)
    # a step from below mid to above it fits best where the running total of what lies above mid is least
    run = np.where(look, np.cumsum(np.where(look, np.nan_to_num(d), 0), axis=1), np.inf)
    k = run.argmin(1)
    k1 = np.minimum(k + 1, len(x) - 1)
    r = np.arange(len(k))
    d0, d1 = d[r, k], d[r, k1]
    crosses = (d0 <= 0) & (d1 > 0) & (x[k1] <= b + 1e-9)
    t = np.where(crosses, x[k] + ACROSS * -d0 / np.where(crosses, d1 - d0, 1), np.nan)
    slope = np.abs(step) / (math.sqrt(2 * math.pi) * blur)
    sd = np.sqrt((vf + vs) / 2 + (ef ** 2 + es ** 2) / 4) / np.maximum(slope, 1e-9)
    sd = np.sqrt((PHOTO_SD * pr["pad"] * sd) ** 2 + FLOOR_PX ** 2)
    why = np.full(len(k), "", dtype=object)
    why[~crosses] = WHY_NONE
    why[~(sd <= MAX_SD_PX)] = WHY_FAINT
    why[thin] = WHY_THIN
    return np.where(why == "", t, np.nan), sd, why, step


def photo_blur(profiles, start=PHOTO_BLUR_PX):
    """The blur (Gaussian sd, px) of a step in the photo as read here, SMOOTH_PX included: from the rise over the middle
    2 px of every edge with both crops broad beside it, held against its own levels."""
    got = []
    blur = math.hypot(start, SMOOTH_PX)
    for pr, closed in profiles:
        t, sd, why, step = _place(pr, closed, blur)
        ok = (why == "") & (pr["in"] > 2 * DEEP_PX - 1) & (pr["out"] > 2 * DEEP_PX - 1) & (pr["gap"] > DEEP_PX) & (sd < 0.4)
        for i in np.nonzero(ok)[0]:
            v = np.interp([t[i] - 1, t[i] + 1], pr["x"], pr["I"][i])
            got.append((v[1] - v[0]) / step[i])
    if len(got) < 20:
        return blur, len(got)
    from scipy.special import ndtri
    rise = float(np.clip(np.median(got), 0.2, 0.98))
    return 1 / float(ndtri((1 + rise) / 2)), len(got)


def _own(m, ppm):
    """For each crop (flattened, standing), an image: the share of the ground within about OWN_M that is wide crop of its
    kind, clear of any edge by as much as the map asks before it reads a level there (cropmap.edge_odds)."""
    import cv2
    from geometry import vectorise as vz
    known = np.isfinite(m["p_flat"])
    flat = (np.where(known, m["p_flat"], 0) > 0.5).astype(np.uint8)
    clear = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * (vz.EDGE_BAND_PX + 1) + 1,) * 2)
    return [cv2.GaussianBlur(((cv2.erode(on, clear) > 0) & known).astype(np.float32), (0, 0), OWN_M * ppm)
            for on in (flat, 1 - flat)]


def map_causes(m, H, lens, found, profiles, places, blur):
    """What can make the map's position wrong at each point, in px of the photo, before MAP_...: one array (n, 5) an edge,
    in the order steep, shade, grain, narrow, borrowed. Nothing here says which way it is wrong, or by how much it differs
    from the photo's position. places: _place's answers."""
    from scipy.ndimage import gaussian_filter1d
    ppm = (m.get("info") or {}).get("px_per_m") or MAP_PPM
    own = _own(m, ppm)
    read = []
    for (pr, closed), (t, _, _, step) in zip(profiles, places):
        near = _moved(pr, np.nan_to_num(t))
        (Lf, _, vf, _), (Ls, _, vs, _) = (_level(near, closed, side, blur) for side in (1, -1))
        read.append((Lf, Ls, vf, vs, step))
    every = [np.concatenate([q[k] for q in read]) for k in (0, 1)] if read else []
    usual = [float(np.nanmedian(v)) if np.isfinite(v).any() else 0.0 for v in every]
    # how much each crop's level varies from place to place over the whole photo, the odd few held back
    wide = 0.0
    for v, u in zip(every, usual):
        d = np.abs(v[np.isfinite(v)] - u)
        wide += float(np.mean(np.minimum(d, 3 * 1.4826 * np.median(d)) ** 2)) if len(d) else 0.0
    out = []
    for e, (pr, closed), (Lf, Ls, vf, vs, step) in zip(found, profiles, read):
        slope = np.maximum(np.abs(np.nan_to_num(step)) / (math.sqrt(2 * math.pi) * blur), 1e-3)
        Lf, Ls = (np.where(np.isfinite(v), v, np.nanmedian(v) if np.isfinite(v).any() else u) for v, u in zip((Lf, Ls), usual))
        q = to_corrected(H, lens, e["P"])
        px = float(np.median(np.hypot(*np.diff(q, axis=0).T))) or STEP_PX         # map px from one point to the next
        along = lambda v: gaussian_filter1d(v, max(MAP_NEAR_M * ppm / px, 0.5), mode="wrap" if closed else "nearest",  # noqa: E731
                                            truncate=3.0)
        mid = (Lf + Ls) / 2
        shift = lambda v: np.minimum(v / slope, SHIFT_MAX_PX)  # noqa: E731
        o = np.nan_to_num(np.minimum(*(_at(a, q) for a in own)))
        out.append(np.stack([1 / np.maximum(np.abs(np.nan_to_num(pr["steep"])), 0.3),
                             shift(np.sqrt(along((mid - along(mid)) ** 2))),
                             shift(np.sqrt(np.nan_to_num(vf + vs) / 2)),
                             np.exp(-np.minimum(pr["in"], pr["out"]) / NARROW_PX),
                             np.exp(-o / OWN_SHARE) * shift(np.full(len(o), math.sqrt(wide / 4)))], 1))
    return out


def _why_unknown(m, q):
    """Why the map has nothing just past an edge's end, at corrected px q: the commonest reason near by."""
    h, w = m["unknown"].shape
    j, i = (int(round(float(v))) for v in q)
    box = np.s_[max(0, i - 2):max(0, i + 3), max(0, j - 2):max(0, j + 3)]
    u = m["unknown"][box]
    n = np.bincount(u[u > 0].ravel(), minlength=4) if u.size else np.zeros(4, int)
    if n.any():
        return cropmap.REASONS[int(n.argmax())]
    return cropmap.REASONS[cropmap.OUTSIDE] if not (2 <= i < h - 2 and 2 <= j < w - 2) else WHY_PAST


def _stretches(why):
    out = []
    for i, w in enumerate(why):
        if not w:
            continue
        if out and out[-1]["to"] == i - 1 and out[-1]["why"] == w:
            out[-1]["to"] = i
        else:
            out.append({"from": i, "to": i, "why": str(w)})
    return out


def measure(bgr, m, H, lens=None, weights_rgb=None):
    """The measured edges of one photo. bgr: the photo as taken (OpenCV's reading, full size); m: its map
    (cropmap.crop_map: "p_flat", "unknown"), on the corrected image that H and lens drew. Returns (edges as
    evidence.edges_document takes them, info). weights_rgb: a TRIAL, never used for a record: edges placed by this mix of
    the photo's colours and not by brightness (docs/notes/measured-edges-2026-12.md, "Colour").
    info["look"]: for checks, each edge's points' room to move (_room, the narrower side), photo error, placed or not, and
    map_causes."""
    colour = weights_rgb is not None
    Y = bgr.astype(np.float64) @ np.asarray(weights_rgb, float)[::-1] if colour else brightness(bgr)
    lo = odds(m)
    found, info = find(m, H, lens)
    # which side is flattened: the map's odds just to the left, over every point (the same side all along, as the
    # correction never mirrors part of a photo)
    left = [_at(lo, to_corrected(H, lens, e["P"] + np.stack([e["T"][:, 1], -e["T"][:, 0]], 1))) for e in found]
    inward = 1 if found and np.nanmedian(np.sign(np.concatenate(left))) >= 0 else -1
    profiles = [(_profile(e, Y, lo, H, lens, inward, COLOUR_SD if colour else 1.0), e["closed"]) for e in found]
    blur, used = photo_blur(profiles, COLOUR_BLUR_PX if colour else PHOTO_BLUR_PX)
    places = [_place(pr, closed, blur) for pr, closed in profiles]
    causes = map_causes(m, H, lens, found, profiles, places, blur)
    weights = np.array([MAP_STEEP, MAP_SHADE, MAP_GRAIN, MAP_NARROW, MAP_BORROWED])
    edges, look = [], []
    for k, (e, (pr, closed), (t, sd, why, _), cause) in enumerate(zip(found, profiles, places, causes)):
        hidden = pr["gap"] < NEAR_PX
        for i in np.nonzero(hidden)[0]:
            why[i] = _why_unknown(m, to_corrected(H, lens, e["P"][i] + pr["N"][i] * _toward(pr, i)))
        if not closed:                                          # the map ends here, not the crop's edge
            for i, way in ((0, -1), (len(why) - 1, 1)):
                why[i] = _why_unknown(m, to_corrected(H, lens, e["P"][i] + 2 * way * e["T"][i]))
        P = e["P"] + np.nan_to_num(t)[:, None] * pr["N"]
        steep = np.abs(np.nan_to_num(pr["steep"], nan=0.0))
        msd = np.where(steep > 1e-6, np.sqrt((cause * weights) ** 2 @ np.ones(5) + FLOOR_PX ** 2), np.nan)
        seen = [not w for w in why]
        look.append({"room": np.minimum(*_room(pr)), "sd": sd, "causes": cause})
        edges.append({
            "id": f"e{k + 1}", "closed": closed, "flattened_on": "left" if inward > 0 else "right",
            "map_px": [[round(float(v), 2) for v in p] for p in e["P"]],
            "map_sd_px": [None if not np.isfinite(s) else round(float(s), 3) for s in msd],
            "photo_px": [[round(float(v), 2) for v in p] if s else None for p, s in zip(P, seen)],
            "photo_sd_px": [round(float(v), 3) if s else None for v, s in zip(sd, seen)],
            "unseen": _stretches(why)})
    info.update(edges=len(edges), points=sum(len(e["map_px"]) for e in edges), blur_px=round(blur, 3), blur_from=used, look=look)
    return edges, info


def _toward(pr, i):
    """How far along x the nearest unknown lies at point i."""
    bad = ~pr["known"][i]
    x = pr["x"][bad]
    return float(x[np.abs(x).argmin()]) if bad.any() else 0.0


def settings():
    """Every setting the edges rest on, for their file."""
    from geometry import evidence
    return evidence.settings_of(sys.modules[__name__])


def method():
    """The edges file's "method"."""
    return {"name": NAME, "version": VERSION, "settings": settings()}


def for_record(fid, photo, why=None, root=None):
    """Measure the edges of a formation from its current evidence record (its correction and map) and the photo's file,
    and add them to it. Returns (the new record's ref, info). While evidence.PAUSED, real records are refused."""
    import cv2
    from geometry import evidence, rectify
    evidence.allow(fid, root)
    was = evidence.current(fid, root)
    record = evidence.read(was, root) if was else None
    if not record or not record["map"]:
        raise ValueError(f"{fid}: needs an evidence record with a map (evidence.py map)")
    w, h, bpp, rows = rectify.read_image(photo, None, "opencv")
    if rectify.pixels_sha256(w, h, bpp, rows) != record["photo"]["read_as"][0]["pixels_sha256"]:
        raise ValueError(f"{fid}: {photo} does not decode to the record's photo")
    kept = rectify.photo_fetch.CACHE_ROOT / "evidence" / fid / f"{record['map']['sha256'][:16]}.npz"
    m = cropmap.load(kept)
    if cropmap.digest(m) != record["map"]["sha256"]:
        raise ValueError(f"{fid}: the map in the cache is not the record's")
    bgr = cv2.imread(str(photo), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
    edges, info = measure(bgr, m, record["correction"]["H"], record["correction"]["lens"])
    return evidence.add_edges(fid, method(), edges, why or "measured edges added", ["evidence", "boundaries", "cropmap"],
                              root), info
