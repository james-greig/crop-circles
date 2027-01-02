"""Mask-first vectorising: a corrected photo's flattened crop as a map, then as the fewest shapes.

Where trace.py searches the photo for lines, rings and areas, this starts from the whole map of
flattened and standing crop and explains it:

1. Map. The colour mix the tracer learnt from the marked ring (trace.colour_map) is thresholded
   (Otsu) inside the ring, the side the ring falls on being flattened. Colour decides which crop a
   pixel is; brightness then places the edges (place_edges): JPEG keeps colour at half resolution,
   so a colour mix's edges are soft and its 50% line falls outside thin flattened features.
2. Round. The outermost ring's outer edge is fitted with an ellipse; if it is out of round (the
   perspective correction is never perfect), an area-keeping affine map about its centre makes it
   round. Same rule as the correction itself: a marked circle is round. Kept in the draft as
   work.round_affine, so the photo is not redrawn.
3. Wheel tracks. Each tramline's two tracks are found in the field outside the design (a profile
   across the tramline: the two strongest thin lines 1.2-2.6 m apart, on each side of the design),
   since a marked tramline can be a metre off. Along a thin corridor on each track, the crop is
   what lies just beyond it on both sides where they agree; where they differ (an edge crosses, or
   the track runs along a path) it is left alone.
   Thin crop. Cleaning the map takes out what is only a few pixels wide in the photo, noise and
   design alike. Lines the photo's brightness shows there, standing out from the crop on both sides,
   are put back where they are seen (thin_crop): each on its own evidence, none joined to another,
   and only if stronger than the lines the crop's grain makes, not wandering as a trampled path does,
   and not along a wheel track.
4. Circles. Circles many edge points lie on are found from triples of points along one edge
   (RANSAC) and refined; each must run round at least 200 degrees and along 45% of its length.
   Then the fewest are kept: one goes while dropping it costs less than a band 0.3 m wide along it.
   Concentric bands between the kept circles take their majority fill (rings and discs).
5. The rest. Whatever the circles do not explain, flattened or standing, is traced from its
   outline as a polygon: corners from the outline (Douglas-Peucker, 0.25 m), each straight edge
   refitted to its outline points and corners put where neighbouring edges meet, an edge along a
   kept circle made a curved edge on it, holes as shapes of the other fill. Pieces under 0.4 m^2 or
   thinner than 0.3 m (slivers along a circle) are dropped.
6. Widths. A path's, a thin curve's and a thin ring's width is read from the brightness across it, the
   photo's blur taken off (measure_widths). Where the photo cannot tell it, the shape carries
   "width_uncertain": true and its width is not a measurement: the most it can be where the line is as
   thin as the photo's blur, the map's own where the readings along it disagree.

Shapes come out in painting order (the format's rule: a standing shape cuts out what is under it).

Needs numpy and OpenCV: the tracing environment (README.md). trace.py uses this when they are
there; `python src/geometry/vectorise.py <id>` re-vectorises an existing draft.
"""

import json
import math
import sys
from pathlib import Path

import numpy as np
import cv2

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from geometry import construct, shapes as shp, trace  # noqa: E402

MIN_AREA_M2 = 1.0          # smaller pieces are noise
SLIVER_M = 0.3             # thinner pieces are slivers along a circle's edge
CORNER_M = 0.25            # Douglas-Peucker tolerance for an outline's corners
CIRCLE_COST_M = 0.3        # a circle is kept only if it explains more than a band this wide along it
TRACK_HALF_M = 0.35        # half the width of the corridor cleaned along each wheel track


# ---------------------------------------------------------------- the map

def colour_image(bgr, weights_rgb):
    w = weights_rgb or [1 / 3, 1 / 3, 1 / 3]
    c = bgr[..., 2].astype(np.float32) * w[0] + bgr[..., 1] * w[1] + bgr[..., 0] * w[2]
    return cv2.GaussianBlur(c, (0, 0), 1.0)


def threshold(c, inside, where=None):
    """The map: 1 where c reads as flattened crop. The level is learnt in inside; read in where, by default there."""
    v = c[inside]
    lo, hi = np.percentile(v, 1), np.percentile(v, 99)
    u8 = np.clip((c - lo) / max(hi - lo, 1e-6) * 255, 0, 255).astype(np.uint8)
    t, _ = cv2.threshold(u8[inside], 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return ((u8 > t) & (inside if where is None else where)).astype(np.uint8)


FIELD_M = (1.08, 1.35)     # the crop between these many ring radii out is the field: standing crop, whatever the design does
FIELD_ROUND = 2 / 3        # ... used only if the photo shows it along this share of the way round
FIELD_OVER = 0.2           # the map is wrong if it calls this share of the field flattened (light changing across the field) ...
FIELD_LEFT = 1 / 3         # ... and the field's own level leaves no more than this much of that (pale tractor tracks are left)
FIELD_TRACK_M = 1.7        # crop this near the middle of a marked tramline is left out of all this: its wheel tracks may be as pale as flattened crop
FIELD_SD = 2.0             # the field's level is at least this many of the field's own spreads above its middle


SHINE_HIGH = 0.70          # the map's level is wrong if it lies this share of the way or more from the field's crop to the middle of the flattened crop ...
SHINE_LEFT = 0.06          # ... and the field's own level calls no more than this share of the field flattened
SHINE_LOW = 0.4            # ... and is itself no more than this share of the way: in a field of coarser grain there is little to gain
SHINE_DULL = 0.02          # ... and of the crop it calls flattened, clear of the edges, the map calls this share or more standing: no shine, no mend
SHINE_EDGE_PX = 3          # with that lower level, crop this near an edge is flattened only ...
SHINE_HALF = 0.5           # ... where it is this share of the way or more to the flattened crop beside it, ...
SHINE_LOCAL_M = 1.0        # ... as it is within about this far (Gaussian)


def _field_read(c, flat, ring_disc, field, C, R):
    """What the field round the ring says of the level between the crops, for field_level and shine_level: the field's middle and spread, and a
    plane of light over it, are fitted (straying pixels, as tramlines, left out), and the level is put where the two crops, each with its own spread,
    are equally likely. None where the field or either crop can't be read."""
    y, x = np.nonzero(field)
    round_ = len(np.unique((np.degrees(np.arctan2(y - C[1], x - C[0])) // 10).astype(int))) / 36 if len(x) else 0.0
    if len(x) < 500 or round_ < FIELD_ROUND or not flat[ring_disc].any():
        return None
    pick = np.random.default_rng(0).permutation(len(x))[:60000]
    x, y = x[pick], y[pick]
    v, X = c[y, x].astype(float), np.c_[np.ones(len(x)), (x - C[0]) / R, (y - C[1]) / R]
    w = np.ones(len(v))
    for _ in range(20):
        b = np.linalg.lstsq(X * w[:, None], v * w, rcond=None)[0]
        e = v - X @ b
        sd = max(1e-6, 1.4826 * float(np.median(np.abs(e - np.median(e)))))
        w = np.sqrt(np.clip(1 - (e / (3 * sd)) ** 2, 0, None))
    h, wide = c.shape
    even = (c - (b[1] * (np.arange(wide)[None] - C[0]) + b[2] * (np.arange(h)[:, None] - C[1])) / R).astype(np.float32)
    stand, inside = float(b[0]), even[ring_disc]
    was = level = float(inside[threshold(even, ring_disc)[ring_disc] > 0].min())
    for _ in range(50):
        above = inside[inside > level]
        if not len(above):
            return None
        laid = float(np.median(above))
        spread = max(sd, 1.4826 * float(np.median(np.abs(above - laid))))
        nxt = max(stand + (laid - stand) * sd / (sd + spread), stand + FIELD_SD * sd)
        done, level = abs(nxt - level) < 1e-3 * abs(laid - stand), nxt
        if done:
            break
    if laid <= stand:
        return None
    return {"even": even, "level": level, "stand": stand, "over": float(flat[field].mean()), "left": float((even[field] > level).mean()),
            "was": (was - stand) / (laid - stand), "now": (level - stand) / (laid - stand), "across": 2 * math.hypot(b[1], b[2]) / (laid - stand)}


def _field_said(q, why):
    return {"why": why, "field_flattened": [round(q["over"], 3), round(q["left"], 3)], "was": round(q["was"], 2), "now": round(q["now"], 2),
            "light_across": round(q["across"], 2)}


def field_level(c, flat, ring_disc, field, C, R):
    """The level between the crops, read with the field's help where the light changes across the field.

    threshold() parts the pixels inside the ring in two, and takes the lower part for standing crop. Where the light changes
    across the field, much of the field round the ring then reads as flattened in the map (flat), though it is standing crop: only
    there is anything changed. (A level wrong for another reason was mended too at first, and that did harm:
    docs/notes/light-on-laid-crop-2026-12.md.) The field's middle and spread, and a plane of light over it, are fitted (straying
    pixels, as tramlines, left out), and the level is put where the two crops, each with its own spread, are equally likely.
    c: the colour mix, flattened crop higher; ring_disc, field: the pixels inside the ring, and of the field the photo shows, clear of wheel tracks. Returns (c with the light evened out,
    level, info), or None where the map stands."""
    q = _field_read(c, flat, ring_disc, field, C, R)
    if q is None or q["over"] <= FIELD_OVER or q["left"] > FIELD_LEFT * q["over"]:
        return None
    return q["even"], q["level"], _field_said(q, "light changes across the field")


def _clear_of_edges(m):
    return cv2.erode(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * SHINE_EDGE_PX + 1,) * 2))


def shine_level(c, flat, ring_disc, field, C, R):
    """The level between the crops where flattened crop shines unevenly, by the way it was laid (docs/notes/uneven-shine-2027-01.md).

    threshold() then parts the bright flattened crop from the dull, and calls the dull standing. The field round the ring says what standing crop
    looks like: where the map's level lies too near the flattened crop, the field's own is used, far enough over the field's crop to leave the field
    alone. That one is low, and the blurred edges of bright crop lie over it: shine_map() places them. Takes what field_level does. Returns (c with
    the light evened out, (level, the standing crop's middle), info), or None where the map stands."""
    q = _field_read(c, flat, ring_disc, field, C, R)
    if q is None or q["was"] < SHINE_HIGH or q["left"] > SHINE_LEFT or q["now"] > SHINE_LOW:
        return None
    # dull flattened crop must be seen well inside an area: the blurred edges of thin lines lie under the map's level too, with nothing wrong
    core = (_clear_of_edges((q["even"] > q["level"]) & ring_disc) > 0) & ring_disc
    if not core.any() or float((flat[core] == 0).mean()) < SHINE_DULL:
        return None
    return q["even"], (q["level"], q["stand"]), _field_said(q, "flattened crop shines unevenly")


def shine_map(c, level, stand, where, ppm):
    """The map for shine_level: 1 where c is over level, but within SHINE_EDGE_PX of the edge of that only where it is also SHINE_HALF of the way
    from the standing crop (stand) to the flattened crop beside it, whether bright or dull."""
    over = ((c > level) & where).astype(np.uint8)
    core = _clear_of_edges(over)
    up = np.where(over > 0, c - stand, 0).astype(np.float32)
    # the flattened crop's own brightness: the mean of what is over the level, each pixel weighing as much as it is over the standing crop
    g = lambda a: cv2.GaussianBlur(a, (0, 0), SHINE_LOCAL_M * ppm)  # noqa: E731
    beside = g(up * up) / np.maximum(g(up), 1e-6)
    return ((core > 0) | ((over > 0) & (up > SHINE_HALF * beside))).astype(np.uint8)


EDGE_BAND_PX = 2      # pixels this close to the colour map's edges are placed by brightness (JPEG's colour is
                      # half resolution and the map is blurred 1 px: the colour edge's reach either side)
EDGE_LOCAL_M = 3.0    # each crop's brightness is taken from its own pixels within about this far (Gaussian)
EDGE_MIN_SD = 2.0     # ... and an edge pixel is moved only where the two differ by this many noise sd


def place_edges(flat, bright, inside, ppm):
    """Colour decides the crop, brightness places the edge.

    flat: the colour mix's map (1 flattened); bright: the photo's brightness, unblurred, same frame. Only
    pixels within EDGE_BAND_PX of an edge of flat can change: each goes to the crop whose brightness it
    is nearer, each crop's brightness being that of its own pixels (clear of the edge) nearby, so light
    across the field (a shadow, a gradient) is followed. Nowhere else can it change, so a crop the colour
    mix shows and brightness can't (the two equally bright) is kept, and where the crops nearby are not
    told apart by brightness (EDGE_MIN_SD), the colour mix's edge stays. Returns (map, info)."""
    band = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * EDGE_BAND_PX + 1,) * 2)
    near = (cv2.dilate(flat, band) != cv2.erode(flat, band)) & inside
    clear = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * (EDGE_BAND_PX + 1) + 1,) * 2)
    own_f = cv2.erode(flat, clear).astype(bool) & inside
    own_s = cv2.erode((1 - flat).astype(np.uint8), clear).astype(bool) & inside
    if not own_f.any() or not own_s.any():
        return flat, {"edges": "colour map's (no clear pixels of one crop)", "moved_px": 0}
    s = EDGE_LOCAL_M * ppm
    g = lambda a: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)  # noqa: E731
    wf, ws = g(own_f), g(own_s)
    mf = g(bright * own_f) / np.maximum(wf, 1e-6)
    ms = g(bright * own_s) / np.maximum(ws, 1e-6)
    noise = 1.4826 * float(np.median(np.abs(bright[own_s] - ms[own_s])))
    ok = near & (wf > 1e-3) & (ws > 1e-3) & (np.abs(mf - ms) > EDGE_MIN_SD * noise)
    out = flat.copy()
    out[ok] = ((bright[ok] - (mf[ok] + ms[ok]) / 2) * np.sign(mf[ok] - ms[ok]) > 0).astype(np.uint8)
    moved = int((out != flat).sum())
    return out, {"edges": f"placed by brightness within {EDGE_BAND_PX} px of the colour map's edges",
                 "edge_px": int(near.sum()), "placed_px": int(ok.sum()), "moved_px": moved,
                 "net_px": int(out.sum()) - int(flat.sum())}


def round_up(flat, C, R):
    """The area-keeping affine map (2x3, about the ellipse's centre) that makes the outermost ring's outer
    edge round, and how far out of round it was; (None, k) when round within 0.2%."""
    cs, _ = cv2.findContours(flat, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cs:
        return None, 1.0
    p = np.concatenate([c[:, 0, :] for c in cs]).astype(np.float64)
    dist = np.hypot(p[:, 0] - C[0], p[:, 1] - C[1])
    outer = dist > 0.8 * R
    if outer.sum() < 200:
        return None, 1.0
    p = p[np.abs(dist - np.median(dist[outer])) < 0.05 * R]
    if len(p) < 200:
        return None, 1.0
    (ex, ey), (a1, a2), ang = cv2.fitEllipse(p.astype(np.float32))
    for tol in (0.025, 0.012):           # refit on the points near the ellipse (scraps of tracks fall away)
        t = math.radians(ang)
        dx, dy = p[:, 0] - ex, p[:, 1] - ey
        u, v = dx * math.cos(t) + dy * math.sin(t), -dx * math.sin(t) + dy * math.cos(t)
        rho = np.hypot(u / (a1 / 2), v / (a2 / 2))
        near = np.abs(rho - 1) < tol
        if near.sum() < 200:
            break
        p = p[near]
        (ex, ey), (a1, a2), ang = cv2.fitEllipse(p.astype(np.float32))
    k = max(a1, a2) / min(a1, a2)
    if k < 1.002:
        return None, k
    t = math.radians(ang)
    rot = np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]])
    g = (a1 * a2) ** 0.5
    M = rot @ np.diag([g / a1, g / a2]) @ rot.T
    off = np.array([ex, ey]) - M @ np.array([ex, ey])
    return np.hstack([M, off[:, None]]), k


ROUND_ON_M = 0.25         # the outline is counted as on a circle within this far of it
ROUND_WORSE = 0.1         # rounding is undone if a circle then holds this much less of the outline, all the way round being 1
ROUND_TRIES = 2000        # circles tried, each through three points of the outline


def outline_points(flat, C, R):
    """The outermost flattened crop in every 2 degrees about C, none where nothing lies beyond 0.8 R: (n, 2) px."""
    cs, _ = cv2.findContours(flat, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cs:
        return np.zeros((0, 2))
    p = np.concatenate([c[:, 0, :] for c in cs]).astype(np.float64)
    v = p - np.asarray(C, float)
    d, at = np.hypot(*v.T), (np.degrees(np.arctan2(v[:, 1], v[:, 0])) % 360 / 2).astype(int) % 180
    far = [np.nonzero(at == k)[0] for k in range(180)]
    far = [q[np.argmax(d[q])] for q in far if len(q)]
    return p[[i for i in far if d[i] > 0.8 * R]]


def roundness(P, tol, seed=0):
    """The most of an outline (outline_points) that lies on one circle, within tol px: 1 is all the way round."""
    if len(P) < 3:
        return 0.0
    rng = np.random.default_rng(seed)
    q = P[np.array([rng.choice(len(P), 3, replace=False) for _ in range(ROUND_TRIES)])]
    q = q[np.abs((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1])
                 - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])) > 1]        # not three in a line
    if not len(q):
        return 0.0
    s = np.linalg.solve(np.concatenate([2 * q, np.ones((len(q), 3, 1))], 2), (q ** 2).sum(2)[..., None])[..., 0]
    r = np.sqrt(np.maximum(s[:, 2] + s[:, 0] ** 2 + s[:, 1] ** 2, 0))
    off = np.abs(np.hypot(P[None, :, 0] - s[:, :1], P[None, :, 1] - s[:, 1:2]) - r[:, None])
    return float((off < tol).sum(1).max() / 180)


def rounding_helps(flat, A, C, R, ppm):
    """Whether round_up's map A leaves the outline as round as it was: (yes or no, roundness before, after).

    round_up reads the outline of the flattened crop near its usual distance from the centre. Where the ring is broken
    that outline runs in through the break and along the ring's inner edge too, and if the design inside comes close to
    the outer edge the ellipse can be fitted to the tips of its standing pieces, the true edge left out: a design that
    was round is stretched (CC-2020-GB-0023: 3.4%). The outermost edge tells: a circle held most of it before, and holds
    much less after. An outer edge that itself falls short smoothly on one side, as shade of one depth makes it, looks
    just like an oval, and this cannot tell: such a ring is still made round."""
    P = outline_points(flat, C, R)
    before = roundness(P, ROUND_ON_M * ppm)
    after = roundness(P @ A[:, :2].T + A[:, 2], ROUND_ON_M * ppm)
    return after > before - ROUND_WORSE, round(before, 2), round(after, 2)


# ---------------------------------------------------------------- wheel tracks

def thin_lines(c, n, ppm, half_m=0.45):
    """How much each pixel stands out as a thin line running across n: brighter (or darker) than the crop
    half_m to both sides of it. A step edge between flattened and standing crop scores nothing."""
    h, w = c.shape
    d = half_m * ppm
    shift = lambda k: cv2.warpAffine(c, np.float32([[1, 0, k * n[0]], [0, 1, k * n[1]]]), (w, h),  # noqa: E731
                                     borderMode=cv2.BORDER_REPLICATE)
    up, down = shift(d), shift(-d)
    bright = np.minimum(c - up, c - down)
    dark = np.minimum(up - c, down - c)
    return np.maximum(np.maximum(bright, dark), 0)


def find_tracks(c, line, C, R, ppm, search_m=3.5, turn_deg=6.0):
    """The two wheel tracks of a marked tramline (each (a, b) in px), or None.

    A marked tramline can be a metre and several degrees off. Searched: every angle within turn_deg of it
    (0.25 degree steps) and every offset within search_m; for each angle, the thin-line strength summed
    along lines at each offset over the whole photo; the best pair of lines 1.2-2.6 m apart wins, if it
    stands well above the rest of the profile."""
    h, w = c.shape
    a, b = np.asarray(line[0], float), np.asarray(line[1], float)
    u0 = (b - a) / np.linalg.norm(b - a)
    th0 = math.degrees(math.atan2(u0[1], u0[0]))
    n0 = np.array([-u0[1], u0[0]])
    z = (c - np.median(c)) / (np.std(c) + 1e-6)
    T = thin_lines(z.astype(np.float32), n0, ppm)
    ones = np.ones((h, w), np.float32)
    foot = a + u0 * ((np.array([w / 2, h / 2]) - a) @ u0)       # the marked line's point nearest the photo's centre
    best = None
    for dth in np.arange(-turn_deg, turn_deg + 1e-9, 0.25):
        th = math.radians(th0 + dth)
        # rotate about foot so this direction runs along the rows; row foot_y + k is offset k from it
        M = cv2.getRotationMatrix2D((float(foot[0]), float(foot[1])), math.degrees(th), 1.0)
        rot = cv2.warpAffine(T, M, (w, h), flags=cv2.INTER_LINEAR, borderValue=0)
        valid = cv2.warpAffine(ones, M, (w, h), flags=cv2.INTER_NEAREST, borderValue=0)
        y0 = int(round(foot[1]))
        lo, hi = max(0, y0 - int(search_m * ppm)), min(h, y0 + int(search_m * ppm) + 1)
        if hi - lo < 3:                       # the line lies outside the image
            continue
        cnt = valid[lo:hi].sum(1)
        if (cnt > 0.25 * w).sum() < 0.5 * (hi - lo):
            continue
        prof = rot[lo:hi].sum(1) / np.maximum(cnt, 1)
        prof = cv2.GaussianBlur(prof.reshape(-1, 1).astype(np.float32), (1, 0), max(0.5, 0.05 * ppm)).ravel()
        base, spread = np.median(prof), np.median(np.abs(prof - np.median(prof))) + 1e-6
        peaks = [i for i in range(1, len(prof) - 1) if prof[i] >= prof[i - 1] and prof[i] >= prof[i + 1]]
        peaks = sorted(peaks, key=lambda i: -prof[i])[:8]
        for i in peaks:
            for j in peaks:
                if 1.2 * ppm <= j - i <= 2.6 * ppm:
                    score = (min(prof[i], prof[j]) - base) / spread
                    if best is None or score > best[0]:
                        best = (score, th, lo + i - y0, lo + j - y0)
    if best is None or best[0] < 4.0:
        return None
    _, th, k1, k2 = best
    u = np.array([math.cos(th), math.sin(th)])
    n = np.array([-u[1], u[0]])
    L = math.hypot(w, h)
    # rotating by +th about foot maps a point foot + k*n (n = the rotated row's normal) to row foot_y + k
    return [(foot + n * k - u * L, foot + n * k + u * L) for k in (k1, k2)]


TRACK_AGREE_DEG = 0.5    # tramlines found turned this alike from where they were marked agree ...
TRACK_ODD_DEG = 1.0      # ... and one turned this much further than they are is looked for again, this near to them


def all_tracks(c, lines, C, R, ppm):
    """([the wheel tracks found for each marked line, or None], [lines whose place is in doubt], how many were looked for
    again).

    One machine makes a field's tramlines, so what turns one from its mark (a mark put down roughly) turns the rest
    alike or not at all. One found alone in another direction has caught something else: on spokes, clean, seed 3, a
    spoke of the design, 6 degrees off, its own track then being left in the photo to be read as a curve. Where at least
    two lines agree, and more do than agree on any other turn, such a line is looked for again near their turn. If
    nothing is there it is kept as first found, its place in doubt."""
    found = [find_tracks(c, line, C, R, ppm) for line in lines]
    way = lambda q: math.degrees(math.atan2(q[1][1] - q[0][1], q[1][0] - q[0][0]))  # noqa: E731
    turn = [None if tr is None else (way(tr[0]) - way(line) + 90) % 180 - 90 for tr, line in zip(found, lines)]
    seen = [v for v in turn if v is not None]
    like = lambda v: [q for q in seen if abs(q - v) <= TRACK_AGREE_DEG]  # noqa: E731
    most = max(seen, key=lambda v: len(like(v)), default=None)
    if most is None or len(like(most)) < 2:
        return found, [], 0
    common = float(np.median(like(most)))
    if any(len(like(v)) >= len(like(most)) for v in seen if abs(v - common) > TRACK_ODD_DEG):
        return found, [], 0
    doubt, again = [], 0
    for i, (line, v) in enumerate(zip(lines, turn)):
        if v is None or abs(v - common) <= TRACK_ODD_DEG:
            continue
        again += 1
        a, b = np.asarray(line[0], float), np.asarray(line[1], float)
        u = (b - a) / np.linalg.norm(b - a)
        foot = a + u * ((np.asarray(C, float) - a) @ u)             # turned about its point nearest the design's centre
        k = math.radians(common)
        M = np.array([[math.cos(k), -math.sin(k)], [math.sin(k), math.cos(k)]])
        tr = find_tracks(c, (foot + M @ (a - foot), foot + M @ (b - foot)), C, R, ppm, turn_deg=TRACK_ODD_DEG)
        if tr is None:
            doubt.append(i)
        else:
            found[i] = tr
    return found, doubt, again


def usual_tracks(line, ppm):
    """The usual pair of wheel tracks, 0.9 m either side of a marked midline."""
    a, b = np.asarray(line[0], float), np.asarray(line[1], float)
    u = (b - a) / np.linalg.norm(b - a)
    n = np.array([-u[1], u[0]])
    return [(a + n * s * 0.9 * ppm, b + n * s * 0.9 * ppm) for s in (-1, 1)]


def remove_tracks(flat, tracks, ppm, half_m=TRACK_HALF_M, gap_m=0.2):
    """Along each track, the crop is what lies just beyond it where both sides agree."""
    h, w = flat.shape
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    out = flat.copy()
    for a, b in tracks:
        a, b = np.asarray(a, float), np.asarray(b, float)
        u = (b - a) / np.linalg.norm(b - a)
        n = np.array([-u[1], u[0]])
        dist = (xx - a[0]) * n[0] + (yy - a[1]) * n[1]
        ys, xs = np.nonzero(np.abs(dist) < half_m * ppm)
        dd = dist[ys, xs]
        vals = []
        for sgn in (1, -1):
            step = sgn * (half_m + gap_m) * ppm - dd
            sx = np.clip(np.round(xs + n[0] * step).astype(int), 0, w - 1)
            sy = np.clip(np.round(ys + n[1] * step).astype(int), 0, h - 1)
            vals.append(flat[sy, sx])
        agree = vals[0] == vals[1]
        out[ys[agree], xs[agree]] = vals[0][agree]
    return out


def clean(flat, ppm, min_m2=MIN_AREA_M2):
    k = max(3, int(round(0.25 * ppm)) | 1)
    flat = cv2.morphologyEx(flat, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    flat = cv2.morphologyEx(flat, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
    for val in (1, 0):
        n, lab, st, _ = cv2.connectedComponentsWithStats((flat == val).astype(np.uint8), 8)
        small = np.nonzero(st[:, 4] < min_m2 * ppm * ppm)[0]
        small = small[small > 0]
        if len(small):
            flat[np.isin(lab, small)] = 1 - val
    return flat


# ---------------------------------------------------------------- thin crop

THIN_CROP_PX = 5.0      # flattened crop narrower than about this in the photo is looked for as lines (thin_crop): the
                        # map's cleaning opens it by 3 px or more and drops pieces under MIN_AREA_M2, which takes
                        # out what is thin and really there along with the noise
THIN_LINE_M = 2.0       # ... a line being read over this length, at every angle, ...
THIN_STEP = 0.25        # ... where it stands out from the crop on both sides by this share of the difference
                        # between flattened and standing crop in the photo, ...
THIN_Z = 6.0            # ... and by this many times the spread the standing crop's own grain gives, somewhere on
THIN_Z_LOW = 3.0        # it, and by this all along it
THIN_MIN_M = 4.0        # ... in stretches at least this long, ...
THIN_RUN_M = 6.0        # ... every part this long (or the whole of a shorter one) keeping ...
THIN_WANDER_M = 0.06    # ... within this (rms) of a smooth curve: a trampled path wanders, a made line doesn't
THIN_CROSS_PX = 8.0     # (a line another crosses is one line: its two parts end within this of each other, ...
THIN_CROSS_DEG = 15.0   # ... in line within this, the photo showing a line between them)
THIN_STEP_M = 0.2       # ... its place read from the brightness averaged only this far either way along it, ...
THIN_READ = 0.7         # ... and readable along this share of the stretch
THIN_TRACK_DEG = 12.0   # ... and not running along a wheel track (within this angle of it, and in the corridor
                        # remove_tracks cleans, or where the tracks weren't found, ...
THIN_LOOSE_M = 2.6      # ... this far from where they usually are)
THIN_FALSE = 0.05       # lines are taken only from the strength at which lines standing out the other way (which
                        # grain makes as many of, and flattened crop none) come to no more than this share of them,
                        # those along the tramlines and the rest each by their own kind
THIN_STEADY = 2 / 3     # ... and this share of the whole line doing so, not a straight bit here and there, ...
THIN_ARC_M = 0.12       # a thin line is one arc if all of it lies within this (rms) of a circle
THIN_MARGIN = 1.25      # ... and this many times stronger than that
THIN_SIDE_M = 0.5       # a width is read from the brightness averaged this far either way along the line
WIDTH_BLUR = 1.25       # a width is measured where the line, half way up, is this many times wider than the photo
                        # would show a hair; nearer to that than this, it only says how wide it can be at most
WIDTH_SPREAD = 0.35     # ... and where the middle half of the readings along it spans no more than this share of
                        # their median. One line, one width: under 0.1 on the benchmark's photos, 0.1 to 0.35 on
                        # most real ones, over 0.5 where the crop is so coarse that a clump passes for the path
WIDTH_ROOM_PX = 6.0     # the crop beside a line is read this much further apart than the map shows the line wide


def crop_levels(flat, bright, inside, ppm):
    """(standing crop's brightness near each pixel, the step from it to flattened crop's, own standing pixels,
    noise sd) in the photo's brightness, or None where the map has too little clear crop of either kind or
    brightness does not tell them apart (EDGE_MIN_SD). The step is the same share of the standing crop's
    brightness everywhere (the photo's median), so light across the field is followed; negative where
    flattened crop is the darker."""
    clear = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * (EDGE_BAND_PX + 1) + 1,) * 2)
    own_f = cv2.erode(flat, clear).astype(bool) & inside
    own_s = cv2.erode((1 - flat).astype(np.uint8), clear).astype(bool) & inside
    if not own_f.any() or not own_s.any():
        return None
    g = lambda a: cv2.GaussianBlur(a.astype(np.float32), (0, 0), EDGE_LOCAL_M * ppm)  # noqa: E731
    wf, ws = g(own_f), g(own_s)
    mf = g(bright * own_f) / np.maximum(wf, 1e-6)
    ms = np.where(ws > 1e-3, g(bright * own_s) / np.maximum(ws, 1e-6), np.float32(np.median(bright[own_s])))
    both = inside & (wf > 1e-2) & (ws > 1e-2)
    if not both.any():
        return None
    noise = 1.4826 * float(np.median(np.abs(bright[own_s] - ms[own_s])))
    share = float(np.median(mf[both] / np.maximum(ms[both], 1e-6))) - 1
    if abs(share) * float(np.median(ms[own_s])) < EDGE_MIN_SD * noise:
        return None
    return ms.astype(np.float32), (share * np.maximum(ms, 1.0)).astype(np.float32), own_s, noise


def line_strength(rel, ppm, angles=24):
    """How far each pixel's surroundings stand out as a thin line: the mean along THIN_LINE_M through it less
    the higher of the means along lines THIN_CROP_PX / 2 + 2 px to either side, at the best of the angles.
    An edge, or a line along one, scores nothing. Returns (strength, the higher side, the lower side, the
    line's angle)."""
    L, d = THIN_LINE_M * ppm, THIN_CROP_PX / 2 + 2
    k = int(math.ceil(L / 2 + d)) * 2 + 1
    yy, xx = np.mgrid[:k, :k] - k // 2
    best = np.full(rel.shape, -np.inf, np.float32)
    high, low, angle = (np.zeros(rel.shape, np.float32) for _ in range(3))
    for th in np.arange(angles) * math.pi / angles:
        along, across = xx * math.cos(th) + yy * math.sin(th), yy * math.cos(th) - xx * math.sin(th)

        def mean(off):
            K = np.clip(1 - np.abs(across - off), 0, 1) * np.clip(L / 2 + 0.5 - np.abs(along), 0, 1)
            return cv2.filter2D(rel, -1, (K / K.sum()).astype(np.float32), borderType=cv2.BORDER_REPLICATE)
        a, b = mean(d), mean(-d)
        r = mean(0) - np.maximum(a, b)
        up = r > best
        best[up], high[up], low[up], angle[up] = r[up], np.maximum(a, b)[up], np.minimum(a, b)[up], th
    return best, high, low, angle


def _chains(sk):
    """The pixels of a one-pixel-wide map as chains, in order: [(n, 2) x, y], cut where lines meet."""
    sk = sk.astype(np.uint8)
    nb = cv2.filter2D(sk, -1, np.ones((3, 3), np.float32), borderType=cv2.BORDER_CONSTANT) - sk
    todo = {(int(x), int(y)) for y, x in zip(*np.nonzero((sk > 0) & (nb < 3)))}
    steps = [(1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, 1), (-1, -1), (1, -1)]
    out = []

    def walk(q):
        chain = []
        while q is not None:
            chain.append(q)
            todo.discard(q)
            q = next(((q[0] + a, q[1] + b) for a, b in steps if (q[0] + a, q[1] + b) in todo), None)
        return chain
    for q in sorted(todo):
        if q in todo:
            one = walk(q)
            back = walk(next(((q[0] + a, q[1] + b) for a, b in steps if (q[0] + a, q[1] + b) in todo), None))
            out.append(np.array(back[::-1] + one, float))
    return out


def _through(chains, line):
    """Chains that run straight on into each other where a crossing line cut them, as one: ends within
    THIN_CROSS_PX of each other, in line within THIN_CROSS_DEG, with line (the map they came from) shown all the
    way between. Not across a gap."""
    ends = []
    for i, c in enumerate(chains):
        if len(c) >= 8:
            k = min(12, len(c) - 1)
            for e, (a, b) in enumerate(((c[0], c[k]), (c[-1], c[-1 - k]))):
                ends.append((i, e, a, (a - b) / np.hypot(*(a - b))))       # pointing out of the chain
    pairs = []
    for n, (i, ei, a, u) in enumerate(ends):
        for j, ej, b, v in ends[n + 1:]:
            gap = b - a
            far = float(np.hypot(*gap))
            if i == j or far > THIN_CROSS_PX:
                continue
            turn = max(math.acos(np.clip(-(u @ v), -1, 1)),
                       math.asin(min(1.0, abs(u[0] * gap[1] - u[1] * gap[0]) / max(far, 4.0))))
            x, y = np.round(a + np.linspace(0, 1, 9)[:, None] * gap).astype(int).T
            if turn <= math.radians(THIN_CROSS_DEG) and line[y, x].all():
                pairs.append((turn, (i, ei), (j, ej)))
    mate = {}
    for _, a, b in sorted(pairs):
        if a not in mate and b not in mate:
            mate[a], mate[b] = b, a
    out, used = [], set()
    # from a free end first; what is left then closes on itself
    for i, e in sorted(((i, e) for i in range(len(chains)) for e in (0, 1)), key=lambda q: (q in mate, q)):
        if i in used:
            continue
        parts = []
        while i not in used:
            used.add(i)
            c = chains[i] if e == 0 else chains[i][::-1]
            if parts:                                      # the points between, about 1 px apart
                a, n = parts[-1][-1], max(2, int(round(np.hypot(*(c[0] - parts[-1][-1])))))
                parts.append(a + np.arange(1, n)[:, None] / n * (c[0] - a))
            parts.append(c)
            if (i, 1 - e) not in mate:
                break
            i, e = mate[(i, 1 - e)]
        out.append(np.concatenate(parts))
    return out


def _smooth_runs(P, seen, ppm):
    """Which points of a chain lie on a stretch THIN_RUN_M long (or the whole chain, if
    shorter; none under THIN_MIN_M) that keeps within THIN_WANDER_M (rms) of a
    smooth curve (x and y each a quadratic along it), and those points moved onto the curve. seen: the points
    whose place was read from the photo; a stretch needs most of its points read."""
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    run = min(THIN_RUN_M * ppm, s[-1])
    good, Q, w = np.zeros(len(P), bool), np.zeros_like(P), np.zeros(len(P))
    if s[-1] < 0.95 * THIN_MIN_M * ppm:
        return good, P
    for a in np.r_[np.arange(0, s[-1] - run, run / 8), s[-1] - run]:
        k = np.nonzero((s >= a) & (s <= a + run))[0]
        if seen[k].mean() < THIN_READ:
            continue
        t = (s[k] - a) / run - 0.5
        X = np.stack([np.ones_like(t), t, t * t], 1)
        fit = X @ np.linalg.lstsq(X[seen[k]], P[k][seen[k]], rcond=None)[0]
        if math.sqrt(((fit - P[k])[seen[k]] ** 2).sum(1).mean()) <= max(THIN_WANDER_M * ppm, 0.6):
            h = 1.01 - 2 * np.abs(t)                       # the middle of a stretch counts most
            good[k] = True
            Q[k] += fit * h[:, None]
            w[k] += h
    Q[good] /= w[good, None]
    Q[~good] = P[~good]
    return good, Q


def line_profile(bright, P, ppm, wide=THIN_CROP_PX, either=THIN_SIDE_M):
    """Across a thin line, wide px at most, at each of its points P (px, in order): (offset of its middle, width
    half way up, unit normals), px. The brightness across is averaged this far (either, m) either way along it; half way up is
    between the crop beside it (each side's own) and its brightest, or darkest. NaN where it has no half
    height within reach."""
    n = len(P)
    T = np.gradient(P, axis=0)
    k = max(1, int(round(THIN_SIDE_M * ppm / max(float(np.median(np.hypot(*T.T))), 1e-6))))
    m = max(1, int(round(k * either / THIN_SIDE_M)))
    box = lambda a, k: cv2.blur(np.asarray(a, np.float64), (1, 2 * min(k, max(1, n // 2)) + 1),  # noqa: E731
                                borderType=cv2.BORDER_REPLICATE)
    T = box(T, k)
    T /= np.maximum(np.hypot(*T.T), 1e-9)[:, None]
    N = np.stack([-T[:, 1], T[:, 0]], 1)
    reach = wide / 2 + 3
    off = np.arange(-reach, reach + 1e-9, 0.25)
    X = (P[:, :1] + off[None] * N[:, :1]).astype(np.float32)
    Y = (P[:, 1:] + off[None] * N[:, 1:]).astype(np.float32)
    prof = box(cv2.remap(bright.astype(np.float32), X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), m)
    left, right = prof[:, off < -reach + 1.1].mean(1), prof[:, off > reach - 1.1].mean(1)
    prof = prof - (left[:, None] + (right - left)[:, None] * ((off + reach) / (2 * reach))[None])
    core = np.abs(off) <= wide / 2
    turn = np.sign(prof[:, core].mean(1))
    prof = prof * turn[:, None]
    middle, width = np.full(n, np.nan), np.full(n, np.nan)
    for i, v in enumerate(prof):
        m = int(np.argmax(np.where(core, v, -np.inf)))
        half = v[m] / 2
        if half <= 0:
            continue
        a, b = m, m
        while a > 0 and v[a] > half:
            a -= 1
        while b < len(v) - 1 and v[b] > half:
            b += 1
        if v[a] > half or v[b] > half:
            continue
        lo = off[a] + 0.25 * (half - v[a]) / (v[a + 1] - v[a])
        hi = off[b] - 0.25 * (half - v[b]) / (v[b - 1] - v[b])
        middle[i], width[i] = (lo + hi) / 2, hi - lo
    return middle, width, N


def photo_blur(flat, bright, ppm):
    """How wide (px, half way up) the photo shows a hair: from how gradually its brightness changes across
    the edges of flattened crop 6 px wide or more (their median: a ragged edge changes slower, so on ragged
    crop fewer widths can be told). None where there are too few such edges."""
    deep = cv2.distanceTransform(flat, cv2.DIST_L2, 5), cv2.distanceTransform(1 - flat, cv2.DIST_L2, 5)
    cs, _ = cv2.findContours(flat, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    normals = mask_normals(cv2.GaussianBlur(flat.astype(np.float32), (0, 0), 1.5))
    off = np.arange(-3, 3.01, 0.25)
    run = max(8, int(round(2 * THIN_SIDE_M * ppm)))
    h, w = flat.shape
    at = lambda d, q: d[int(np.clip(round(q[1]), 0, h - 1)), int(np.clip(round(q[0]), 0, w - 1))]  # noqa: E731
    out = []
    for c in cs:
        P = c[:, 0, :].astype(np.float64)
        for i in range(0, len(P) - run + 1, run):
            q = P[i:i + run]
            n = normals(q)
            m, u = q[run // 2], n[run // 2]
            if not n.any(1).all() or at(deep[0], m + 2.5 * u) < 2.5 or at(deep[1], m - 3.5 * u) < 2.5:
                continue
            q = q - 0.5 * n                                # onto the edge (edge_out)
            v = cv2.remap(bright.astype(np.float32), (q[:, :1] + off[None] * n[:, :1]).astype(np.float32),
                          (q[:, 1:] + off[None] * n[:, 1:]).astype(np.float32), cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_REPLICATE).mean(0)
            lo, hi = v[:3].mean(), v[-3:].mean()
            if abs(hi - lo) < 1e-3:
                continue
            v = (v - lo) / (hi - lo)
            a, b = (float(np.interp(q_, np.maximum.accumulate(v), off)) for q_ in (0.2, 0.8))
            out.append(b - a)
    # from 20% to 80% of the way up a Gaussian blur's step is 1.68 sd; a hair shows 2.35 sd wide half way up
    return 2.355 / 1.683 * float(np.median(out)) if len(out) >= 8 else None


def unblurred(seen, blur):
    """The width (px) of a line that shows seen px wide, half way up, in a photo that shows a hair blur px
    wide (Gaussian). None where the line shows less than WIDTH_BLUR times the hair: many widths, down to
    nothing, would look the same there."""
    if blur is None or seen < WIDTH_BLUR * blur:
        return None
    sd = blur / 2.355
    lo, hi = 0.0, seen
    up = lambda x, w: math.erf((x + w / 2) / (sd * 2 ** 0.5)) - math.erf((x - w / 2) / (sd * 2 ** 0.5))  # noqa: E731
    for _ in range(30):                                    # half way up a line w wide: narrower than seen, or wider
        w = (lo + hi) / 2
        lo, hi = (w, hi) if up(seen / 2, w) < up(0, w) / 2 else (lo, w)
    return (lo + hi) / 2


def measure_widths(shapes, f, bright, blur, ppm):
    """Thin shapes' widths, read from the photo's brightness across them, in place. A straight or curved path
    gets the width measured (its median along it). Where the photo cannot tell the width, the shape says so,
    "width_uncertain": true, and its width is not a measurement: where the line is as thin as the photo's blur
    (unblurred), it is the most it can be; where the readings along it disagree (WIDTH_SPREAD), as on coarse
    crop, where each finds a clump and not the path, it is the one the map gave. A
    ring or ring piece up to THIN_CROP_PX + 1 px wide gets its width measured too, about the middle it had; a
    wider one keeps the radii of the map's edges. blur None: no width under THIN_CROP_PX + 1 can be told. Returns {measured, uncertain}."""
    n = {"measured": 0, "uncertain": 0}
    for s in shapes:
        if s.get("fill", "flat") != "flat" or s["type"] not in ("path", "arc", "ring"):
            continue
        w0 = (s["width"] if s["type"] == "path" else s["r_out"] - s["r_in"]) * ppm
        if w0 > THIN_M * ppm:
            continue
        if s["type"] == "path":
            (x0, y0), (x1, y1) = s["points"][0], s["points"][-1]
            t = np.linspace(0, 1, max(4, int(math.hypot(x1 - x0, y1 - y0) * ppm)))
            P = np.stack([x0 + t * (x1 - x0), y0 + t * (y1 - y0)], 1)
        else:
            r, a0, sw = (s["r_in"] + s["r_out"]) / 2, s.get("a0", 0.0), shp.sweep(s) if s["type"] == "arc" else 360.0
            t = np.radians(a0 + sw * np.linspace(0, 1, max(4, int(math.radians(sw) * r * ppm))))
            P = np.stack([s["cx"] + r * np.cos(t), s["cy"] + r * np.sin(t)], 1)
        P = np.array([trace.to_px(f, q) for q in P])
        _, width, _ = line_profile(bright, P, ppm, wide=max(w0, 2.0) + WIDTH_ROOM_PX)
        width = width[np.isfinite(width)]
        seen = float(np.median(width)) if len(width) >= 0.3 * len(P) else None
        if seen is not None and np.subtract(*np.percentile(width, (75, 25))) > WIDTH_SPREAD * seen:
            seen = None                                    # no one width: the map's stays
        told = None if seen is None else unblurred(seen, blur)
        if blur is None and seen is not None and seen >= THIN_CROP_PX + 1:
            told = seen
        if told is None:
            s["width_uncertain"] = True
            n["uncertain"] += 1
        # wider rings keep the map's edges, which place_edges measured: here they have crop of their own to go by
        if s["type"] == "path" or s.get("curve") or w0 <= THIN_CROP_PX + 1:
            new = told or seen
            if new is not None:
                n["measured"] += told is not None
                if s["type"] == "path":
                    s["width"] = round(new / ppm, 3)
                else:
                    r = (s["r_in"] + s["r_out"]) / 2
                    s["r_in"], s["r_out"] = round(r - new / ppm / 2, 3), round(r + new / ppm / 2, 3)
    return n


def _thin_lines(rel, strength, angle, where, grain, tracks, loose, ppm):
    """(stretches of thin line [(points px, how strongly it stands out in units of the grain)], metres dropped
    because they wander). where: the pixels a line may be on; grain: clear standing crop, for the grain's own
    spread. Not along a wheel track."""
    from skimage.filters import apply_hysteresis_threshold
    med = float(np.median(strength[grain]))
    sd = 1.4826 * float(np.median(np.abs(strength[grain] - med))) or 1e-6
    line = apply_hysteresis_threshold(np.where(where, strength, -1.0), max(THIN_STEP, med + THIN_Z_LOW * sd),
                                      max(THIN_STEP, med + THIN_Z * sd))
    h, w = strength.shape
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    turn = lambda a, b: np.abs((angle - math.atan2(b[1] - a[1], b[0] - a[0]) + math.pi / 2)  # noqa: E731
                               % math.pi - math.pi / 2)
    for group, reach in ((tracks, TRACK_HALF_M * ppm + 2), (loose, THIN_LOOSE_M * ppm)):
        for a, b in group:
            u = (np.asarray(b, float) - a) / np.linalg.norm(np.asarray(b, float) - a)
            line &= ~((np.abs((yy - a[1]) * u[0] - (xx - a[0]) * u[1]) < reach)
                      & (turn(a, b) < math.radians(THIN_TRACK_DEG)))
    dirs = [math.atan2(b[1] - a[1], b[0] - a[0]) for a, b in tracks]
    wide = cv2.dilate(line.astype(np.uint8), np.ones((3, 3), np.uint8))

    def like_tracks(Q):
        """Straight, parallel to the marked tramlines, with another line a wheel gauge to one side: the
        tracks of a tramline nobody marked."""
        d = Q[-1] - Q[0]
        off = min((abs((math.atan2(d[1], d[0]) - t + math.pi / 2) % math.pi - math.pi / 2) for t in dirs), default=9.0)
        if off > math.radians(THIN_TRACK_DEG / 2):
            return False
        n = np.array([-d[1], d[0]]) / max(np.hypot(*d), 1e-9)
        for o in np.r_[np.arange(1.2, 2.61, 0.1), -np.arange(1.2, 2.61, 0.1)] * ppm:
            q = np.round(Q + o * n).astype(int)
            ok = (q[:, 0] >= 0) & (q[:, 0] < w) & (q[:, 1] >= 0) & (q[:, 1] < h)
            if ok.any() and wide[q[ok, 1], q[ok, 0]].mean() > 0.6:
                return True
        return False
    out, wandering = [], 0.0
    for P in _through(_chains(_skeleton(line)), line):
        if len(P) < 0.6 * THIN_MIN_M * ppm:
            continue
        # where the line runs, read in short steps: the strength is a mean over THIN_LINE_M and irons out a
        # trampled path's wanderings
        middle, _, normals = line_profile(rel, P, ppm, either=THIN_STEP_M)
        good, Q = _smooth_runs(P + np.nan_to_num(middle)[:, None] * normals, np.isfinite(middle), ppm)
        if good.mean() < THIN_STEADY:
            good[:] = False
        wandering += float((~good).sum()) / ppm
        for k in np.split(np.arange(len(P)), np.nonzero(np.diff(good.astype(int)))[0] + 1):
            if good[k[0]] and len(k) >= 5 and not like_tracks(Q[k]):
                x, y = P[k].astype(int).T
                out.append((Q[k], (float(np.median(strength[y, x])) - med) / sd))
    return out, wandering


def _above_chance(bright, dark):
    """How strongly a line must stand out for no more than THIN_FALSE of the length found to be the grain's.
    bright, dark: [(length, strength)] of the lines found standing out the way flattened crop does, and the
    other way: grain makes as many of one as of the other, a design only the first."""
    limit = 0.0
    for z in sorted({z for _, z in bright + dark}, reverse=True):
        if sum(n for n, s in dark if s >= z) > THIN_FALSE * sum(n for n, s in bright if s >= z):
            limit = THIN_MARGIN * z
            break
    return limit


def thin_crop(raw, flat, bright, inside, tracks, loose, ppm):
    """Flattened crop too thin for the map's cleaning, put back where the photo shows it.

    raw: the map before clean; flat: after; bright: the photo's brightness, unblurred; tracks: the wheel
    tracks ((a, b) px), loose those not found in the photo (put where they usually are). Looked for in
    brightness, which JPEG keeps at full resolution (colour is kept at half): lines standing out from the
    crop on both sides (line_strength), in stretches of THIN_MIN_M or more, on lines that do not wander, more strongly than
    the grain's own lines do (_above_chance), each as wide as the brightness across it is half way up
    (line_profile). Every stretch stands on its own evidence: none is joined to another, and nothing about
    circles, straight lines or the design's symmetry is asked. What the map already shows is left as it
    is. Returns (map, what was added, the lines' middles [(points px, width px)], rel, info); rel: the
    photo's brightness, 0 standing crop's and 1 flattened crop's near there (None if not looked for)."""
    none = np.zeros_like(flat)
    lv = crop_levels(flat, bright, inside, ppm)
    if lv is None:
        return flat, none, [], None, {"thin_crop": "not looked for: brightness does not tell the crops apart"}
    standing, step, own_s, _ = lv
    grain = own_s & inside & (cv2.dilate(raw, np.ones((5, 5), np.uint8)) == 0)
    if grain.sum() < 100:
        return flat, none, [], None, {"thin_crop": "not looked for: no clear standing crop"}
    rel = (bright - standing) / step                     # 0 standing, 1 flattened
    ys, xs = np.nonzero(inside)                          # read in the traced disc's box, for speed
    box = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    found = []
    for sign in (1, -1):
        strength, high, low, angle = (np.zeros(flat.shape, np.float32) for _ in range(4))
        strength[box], high[box], low[box], angle[box] = line_strength(sign * rel[box], ppm)
        where = inside & (high < 0.5 if sign > 0 else low > -0.5)       # standing crop on both sides
        found.append(_thin_lines(sign * rel, strength, angle, where, grain, tracks, loose, ppm))
    (lines, wandering), (dark, _) = found
    # lines along the tramlines are judged by dark lines along them, the rest by the rest: the crop is drilled
    # along them, so its streaks run that way, and so do an unmarked tramline's tracks, dark in many fields
    ways = [math.atan2(b[1] - a[1], b[0] - a[0]) for a, b in tracks]

    def along(q):
        d = q[5:] - q[:-5] if len(q) > 5 else q[-1:] - q[:1]
        t = np.arctan2(d[:, 1], d[:, 0])
        return any(np.mean(np.abs((t - v + math.pi / 2) % math.pi - math.pi / 2) < math.radians(THIN_TRACK_DEG)) > 0.5
                   for v in ways)
    lines, dark = ([(q, z, along(q)) for q, z in ls] for ls in (lines, dark))
    limits = {g: _above_chance([(len(q), z) for q, z, k in lines if k == g],
                               [(len(q), z) for q, z, k in dark if k == g]) for g in (False, True)}
    kept = [q for q, z, k in lines if z > limits[k]]
    h, w = flat.shape
    added, length, middles = none.copy(), 0.0, []
    for Q in kept:
        middle, width, N = line_profile(bright, Q, ppm)
        ok = np.isfinite(width)
        c = Q + np.nan_to_num(middle)[:, None] * N
        if ok.any():
            middles.append((c[ok], float(np.median(width[ok]))))
        j = np.clip(np.round(c).astype(int), 0, [w - 1, h - 1])
        ok &= flat[j[:, 1], j[:, 0]] == 0
        if not ok.any():
            continue
        x0, y0 = np.maximum(np.floor(c.min(0)).astype(int) - 6, 0)
        x1, y1 = np.minimum(np.ceil(c.max(0)).astype(int) + 7, [w, h])
        gy, gx = np.mgrid[y0:y1, x0:x1]
        near = cv2.dilate(_dots(c, (y1 - y0, x1 - x0), (x0, y0)), np.ones((9, 9), np.uint8)) > 0
        q = np.stack([gx[near], gy[near]], 1).astype(np.float64)
        i = _nearest(q, c)
        d = q - c[i]
        on = ok[i] & (np.abs((d * N[i]).sum(1)) <= width[i] / 2) & (np.abs(d[:, 0] * N[i][:, 1] - d[:, 1] * N[i][:, 0]) <= 1)
        added[q[on, 1].astype(int), q[on, 0].astype(int)] = 1
        length += float(ok.sum()) / ppm
    added &= inside.astype(np.uint8) & (1 - flat)
    m = lambda ls: round(float(sum(len(q) for q in ls)) / ppm, 1)  # noqa: E731
    return flat | added, added, middles, rel, {"thin_crop": {
        "length_m": round(length, 1), "added_px": int(added.sum()), "lines_m": m(kept),
        "dark_lines_m": m([q for q, z, k in dark if z > limits[k]]),
        "as_weak_as_grain_m": round(m([q for q, _, _ in lines]) - m(kept), 1),
        "wandering_m": round(wandering, 1)}}


def thin_arcs(lines, rel, flat, painted, ppm):
    """The thin lines (thin_crop) that bend, each as an arc on the circle its own points lie on: [(cx, cy, r_in,
    r_out, t0, t1)] (px, as ring_arcs gives them). A line bending less than CURVE_SAG_M is a straight path
    (thin_paths); one that is no single arc (THIN_ARC_M), or that lies on a circle or ring already
    painted, is left to the other steps. Its ends are carried on, CURVE_EXTEND_M at most, to flattened crop
    they run into, where the photo shows the line all the way there."""
    h, w = flat.shape
    out = []
    near = None if rel is None else cv2.blur(rel, (3, 3))
    at = lambda m, x, y: m[int(np.clip(round(y), 0, h - 1)), int(np.clip(round(x), 0, w - 1))]  # noqa: E731
    for P, width in sorted(lines, key=lambda ln: -len(ln[0])):
        cx, cy, r = fit_circle(P)
        d = P - [cx, cy]
        if not CURVE_R_M[0] * ppm <= r <= CURVE_R_M[1] * ppm \
                or math.sqrt(((np.hypot(*d.T) - r) ** 2).mean()) > max(THIN_ARC_M * ppm, 0.6):
            continue
        t = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
        t0, t1 = sorted((float(t[0]), float(t[-1])))
        if r * (1 - math.cos(min(math.pi, (t1 - t0) / 2))) < CURVE_SAG_M * ppm \
                or np.mean([at(painted, *q) for q in P]) > 0.3:
            continue
        shows = 0.5 * float(np.median([at(near, *q) for q in P]))
        ends = [t0, t1]
        for e, sgn in ((0, -1), (1, 1)):
            for k in range(1, int(CURVE_EXTEND_M * ppm) + 1):
                a = ends[e] + sgn * k / r
                x, y = cx + r * math.cos(a), cy + r * math.sin(a)
                if not (0 <= x < w - 1 and 0 <= y < h - 1):
                    break
                n = (THIN_CROP_PX / 2 + 2) * np.array([math.cos(a), math.sin(a)])
                if at(flat, x, y) and (at(flat, x + n[0], y + n[1]) or at(flat, x - n[0], y - n[1])):
                    ends[e] = a                     # flattened crop wider than the line: what it runs into
                    break
                if at(near, x, y) < shows:
                    break
        arc = (cx, cy, r - width / 2, r + width / 2, ends[0], min(ends[1], ends[0] + 2 * math.pi))
        out.append(arc)
        painted = np.maximum(painted, paint_arcs(flat.shape, [arc]))
    return out


def _dots(P, hw, origin):
    m = np.zeros(hw, np.uint8)
    q = np.round(P - np.asarray(origin)).astype(int)
    ok = (q[:, 0] >= 0) & (q[:, 0] < hw[1]) & (q[:, 1] >= 0) & (q[:, 1] < hw[0])
    m[q[ok, 1], q[ok, 0]] = 1
    return m


def _nearest(q, P):
    from scipy.spatial import cKDTree
    return cKDTree(P).query(q)[1]


# ---------------------------------------------------------------- symmetry

SYM_PX = 256            # the map is compared at this size (the disc's diameter)
SYM_MAX_N = 40          # rotation orders tried: 2..SYM_MAX_N
SYM_ACCEPT = 0.4        # a rotation is applied when copies agree this far above chance, from chance (0) to
                        # perfect (1); see symmetry_scores. Designs of thin paths score lowest (CC-2020-GB-0005,
                        # 12-fold, 0.44); designs with no rotation scored 0.06-0.22 on the test formations


def _disc_map(flat, C, R, size=SYM_PX):
    """The map inside the disc of radius R about C, resampled to `size` square, as float.

    C goes to the middle of the square, which is between its two middle pixels (size / 2 - 0.5), the point _turn turns
    about. Half a pixel off (until 2026-12-26), the best centre came out half a pixel of this map from the design's:
    0.14 m on a design 60 m across, and the tidied layer was averaged about it."""
    k, mid = size / (2 * R), size / 2 - 0.5
    M = np.array([[k, 0, mid - k * C[0]], [0, k, mid - k * C[1]]])
    F = cv2.warpAffine(flat.astype(np.float32), M, (size, size), flags=cv2.INTER_AREA)
    yy, xx = np.mgrid[:size, :size]
    disc = np.hypot(xx - size / 2 + 0.5, yy - size / 2 + 0.5) < size / 2 - 1
    return F, disc


def _turn(F, deg, mirror_deg=None):
    """F rotated by deg about its centre; or, with mirror_deg, reflected in the line at that angle."""
    size = F.shape[0]
    c = (size / 2 - 0.5, size / 2 - 0.5)
    if mirror_deg is None:
        M = cv2.getRotationMatrix2D(c, deg, 1.0)
    else:
        a = math.radians(mirror_deg)
        R2 = np.array([[math.cos(2 * a), math.sin(2 * a)], [math.sin(2 * a), -math.cos(2 * a)]])
        M = np.hstack([R2, (np.array(c) - R2 @ np.array(c))[:, None]])
    return cv2.warpAffine(F, M, (size, size), flags=cv2.INTER_LINEAR)


SYM_CENTRE_M = 1.2      # the design's centre is searched for this far from the marked one (0.3 m steps):
                        # a centre a metre off turns every copy off its partner


def _centre_score(flat, P, R, ppm, size, orders):
    """The best of `orders`' scores for turns about P (px), at `size` with SYM_BLUR_M of give: (score, order)."""
    F, disc = _disc_map(flat, P, R, size)
    sig = SYM_BLUR_M * ppm * size / (2 * R)
    if sig > 0.3:
        F = cv2.GaussianBlur(F, (0, 0), sig)
    # chance, from turns that match no order up to 24
    base = float(np.median([_agree(F, _turn(F, p), disc) for p in (17.3, 41.9, 77.7, 131.3, 163.1, 199.9,
                                                                  233.3, 287.9, 311.7, 343.3)]))
    best = (-1.0, 1)
    for n in orders:
        z = (np.mean([_agree(F, _turn(F, 360 * k / n), disc) for k in range(1, n)]) - base) / max(1 - base, 1e-9)
        best = max(best, (float(z), n))
    return best


def symmetry_centre(flat, C, R, ppm):
    """The point within SYM_CENTRE_M of C (px) about which the map best matches itself turned: the best
    rotation order's score, over a 0.3 m grid on a small copy of the map, then a 0.1 m grid round the
    best point on the full SYM_PX copy, for that order alone."""
    step = 0.3 * ppm
    span = int(round(SYM_CENTRE_M / 0.3))
    best, at, order = -1.0, (float(C[0]), float(C[1])), 1
    for i in range(-span, span + 1):
        for j in range(-span, span + 1):
            P = (C[0] + i * step, C[1] + j * step)
            z, n = _centre_score(flat, P, R, ppm, 128, range(2, 25))
            if z > best:
                best, at, order = z, P, n
    if order < 2:
        return at
    c0, best = at, -1.0
    for i in range(-3, 4):
        for j in range(-3, 4):
            P = (c0[0] + i * 0.1 * ppm, c0[1] + j * 0.1 * ppm)
            z, _ = _centre_score(flat, P, R, ppm, SYM_PX, (order,))
            if z > best:
                best, at = z, P
    return at


SYM_CENTRE_STEPS_M = (0.05, 0.02, 0.01)     # once an order is taken, its centre is followed on from the 0.1 m grid in these steps
SYM_CENTRE_NEAR_M = 0.15    # ... no further than this: a grid 0.1 m apart has a point within 0.07 m of any place


def finer_centre(flat, P, R, ppm, order):
    """symmetry_centre's point P, followed on in steps of SYM_CENTRE_STEPS_M to where the turns of `order` match best.

    Everything the tidied layer draws goes round this point, so the 0.07 m the grid can leave shifted the whole
    of it (docs/notes/symmetry-rule-2026-12.md, part 2). Only for an order already taken at P: matches score higher
    about a finer centre, and a design with no symmetry could then pass a mark that was set without it
    (docs/notes/finer-centre-2026-12.md)."""
    if order < 2:
        return P
    memo = {}

    def score(at):                      # at: whole hundredths of a metre from P
        if at not in memo:
            memo[at] = _centre_score(flat, (P[0] + at[0] * 0.01 * ppm, P[1] + at[1] * 0.01 * ppm), R, ppm, SYM_PX, (order,))[0]
        return memo[at]
    at = (0, 0)
    for step in SYM_CENTRE_STEPS_M:
        k = int(round(step * 100))
        while True:
            near = [(at[0] + i * k, at[1] + j * k) for i in (-1, 0, 1) for j in (-1, 0, 1)]
            best = max([at] + [q for q in near if math.hypot(*q) <= SYM_CENTRE_NEAR_M * 100 + 1e-9], key=score)
            if best == at:
                break
            at = best
    return (P[0] + at[0] * 0.01 * ppm, P[1] + at[1] * 0.01 * ppm)


def _agree(F, G, disc):
    """Overlap of the flattened crop in F and G inside the disc (intersection over union)."""
    a, b = F[disc], G[disc]
    return float(np.minimum(a, b).sum() / max(np.maximum(a, b).sum(), 1e-9))


SYM_BLUR_M = 0.4        # copies are compared with this much give (Gaussian), for the centre's and the
                        # correction's errors: a thin path half a metre off its copy still matches


def symmetry_scores(flat, C, R, ppm):
    """How well the map inside the outer ring matches itself turned and mirrored about the centre.

    The overlap of the map with itself turned by every angle (0.5 degree steps) is A(phi); its median is
    chance, the overlap two unrelated turns of this design give. A rotation order n scores the mean of
    A over its n-1 turns, put on a scale from chance (0) to a perfect match (1); a mirror line likewise,
    against the median over all mirror lines. Returns {"rotation": {n: score}, "mirror": (angle, score)}."""
    F, disc = _disc_map(flat, C, R)
    sig = SYM_BLUR_M * ppm * SYM_PX / (2 * R)
    if sig > 0.3:
        F = cv2.GaussianBlur(F, (0, 0), sig)
    phis = np.arange(0, 360, 0.5)
    A = np.array([_agree(F, _turn(F, p), disc) for p in phis])
    base = float(np.median(A))
    rot = {}
    for n in range(2, SYM_MAX_N + 1):
        vals = [A[int(round(360 * k / n / 0.5)) % len(A)] for k in range(1, n)]
        rot[n] = round((float(np.mean(vals)) - base) / max(1 - base, 1e-9), 3)
    alphas = np.arange(0, 180, 0.5)
    B = np.array([_agree(F, _turn(F, 0, a), disc) for a in alphas])
    mbase = float(np.median(B))
    i = int(np.argmax(B))
    return {"rotation": rot, "mirror": (float(alphas[i]), round((float(B[i]) - mbase) / max(1 - mbase, 1e-9), 3)),
            "chance": round(base, 3)}


SYM_OVER_DIVISORS = 0.8    # an order is taken only if it scores at least this share of the best order, its divisors included
SYM_RING_OTHERS = 0.5      # ... and one ring of the design a lower order, if the turns that lacks score under this of it
SYM_MIRROR = 0.6           # a mirror line is taken (with a rotation) when it scores this


def choose_symmetry(scores, accept=SYM_ACCEPT):
    """The rotation order the map supports, and whether a mirror line is supported too.

    Every divisor of a design's order scores about as well as the order itself, and its multiples do
    not. So an order counts if it scores `accept` and nearly as well as the best order of all (a 5-fold
    design whose points alternate big and small scores well at 10, but well short of 5); the highest
    that counts is the design's. Held to its own divisors only (until 2026-12-27), an order that is no
    turn of the design could be taken over a better one: two standing triangles inside six discs were
    read as 3-fold, as 6 fell short of 2 and nothing held 3 to it (docs/notes/symmetry-rule-2026-12.md).
    The best order always counts if it scores `accept`, so this never leaves a design without one that
    had one. A mirror line is only taken with a rotation (a design mirrored once
    and not turned is rare, and a mirror line is easily a wheel track) and on a firmer score, since a
    swirl has none."""
    rot = scores["rotation"]
    best = max(rot.values(), default=0.0)
    ok = [n for n in rot if rot[n] >= accept and rot[n] >= SYM_OVER_DIVISORS * best]
    n = max(ok) if ok else 1
    mirror = n > 1 and scores["mirror"][1] >= SYM_MIRROR
    return {"order": n, "mirror": scores["mirror"][0] if mirror else None,
            "score": rot.get(n), "mirror_score": scores["mirror"][1]}


MIRROR_PPM = 10            # a mirror line is held to the averaged turns at this many px to the metre
MIRROR_SURE = 0.75         # crop is sure where at least this share of the turns agree on it, flattened or standing
MIRROR_WIDE_M = 0.3        # differences narrower than this are edges a little out of place, not crop the mirror denies
MIRROR_PATCH_M2 = 1.0      # a mirror line is refused if one patch of sure crop as large as this lies where its image has sure crop of the other kind


def mirror_denied(flat, P, R, ppm, n, mirror, lo=0.0):
    """The largest patch (m2) the turns agree on and the mirror line at `mirror` degrees contradicts, from lo to R px about P.

    The score of a mirror line is one figure for the whole disc: a design whose rings and discs have a mirror line but
    whose blades all lean one way scores well, and its blades were then averaged with their mirror images, which no
    longer lean (docs/notes/mirror-lines-2026-12.md). Here the map is averaged over the n turns first. Damage is in one
    copy and is outvoted, or leaves the turns unsure; a lean is in every copy and stays. If the mirror line is the
    design's, the average is its own mirror image. The line may be up to a degree out."""
    size = 2 * int(math.ceil(R / ppm * MIRROR_PPM))
    F, disc = _disc_map(flat, P, R, size)
    if lo > 0:
        yy, xx = np.mgrid[:size, :size]
        disc &= np.hypot(xx - size / 2 + 0.5, yy - size / 2 + 0.5) >= lo / R * size / 2
    S = sum((_turn(F, 360 * k / n) for k in range(1, n)), F) / n
    a = float(mirror)
    for step in (0.5, 0.25, 0.1):
        a = max((a, a - step, a + step), key=lambda b: _agree(S, _turn(S, 0, b), disc))
    M = _turn(S, 0, a)
    hi, no = MIRROR_SURE, 1 - MIRROR_SURE
    against = ((((S >= hi) & (M <= no)) | ((S <= no) & (M >= hi))) & disc).astype(np.uint8)
    k = int(round(MIRROR_WIDE_M * MIRROR_PPM))
    against = cv2.morphologyEx(against, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    count, _, stats, _ = cv2.connectedComponentsWithStats(against, connectivity=4)
    return float(stats[1:, cv2.CC_STAT_AREA].max()) / MIRROR_PPM ** 2 if count > 1 else 0.0


def true_mirror(flat, P, R, ppm, sym):
    """sym with its mirror line left out if the turns contradict it (mirror_denied); what was left out is kept in it."""
    if sym["mirror"] is None:
        return sym
    patch = mirror_denied(flat, P, R, ppm, sym["order"], sym["mirror"])
    if patch < MIRROR_PATCH_M2:
        return sym
    return dict(sym, mirror=None, mirror_refused={"deg": sym["mirror"], "patch_m2": round(patch, 2)})


TIDY_THIN_M = 1.5         # flattened crop narrower than this is thin: paths, not areas
TIDY_NEAR_M = 0.25        # thin crop is kept if the averaged map has flattened crop within this far of it
TIDY_KEEPS = 0.5          # a map whose averaging loses more of the thin crop than it keeps is not tidied ...
TIDY_LEAST = 0.05         # ... if thin crop is at least this share of the flattened crop (less is specks and ragged edges)


def thin_kept(seen, averaged, ppm):
    """The share of the thin flattened crop in the map as seen that the averaged map still has, or None if there is
    too little of it to say.

    Averaging outvotes what only a few repeats show. That should be damage, but where shade hides the paths that run
    one way, the paths are seen in fewer than half the turns, and the average drops all of them (CC-2020-GB-0023)."""
    disc = lambda m: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(m * ppm) | 1,) * 2)  # noqa: E731
    thin = (seen > 0) & (cv2.morphologyEx(seen, cv2.MORPH_OPEN, disc(TIDY_THIN_M)) == 0)
    if thin.sum() < max(1, TIDY_LEAST * (seen > 0).sum()):
        return None
    return float((thin & (cv2.dilate(averaged, disc(2 * TIDY_NEAR_M)) > 0)).sum() / thin.sum())


def symmetrise(img, C, sym):
    """img (map or colour map) averaged over the symmetry's turns (and mirror images) about C (px)."""
    n, m = sym["order"], sym["mirror"]
    if n <= 1:
        return img
    h, w = img.shape
    acc = np.zeros((h, w), np.float32)
    k = 0
    for i in range(n):
        for mir in ((None, m) if m is not None else (None,)):
            if mir is None:
                M = cv2.getRotationMatrix2D(tuple(map(float, C)), 360 * i / n, 1.0)
            else:
                a = math.radians(mir + 180 * i / n)
                R2 = np.array([[math.cos(2 * a), math.sin(2 * a)], [math.sin(2 * a), -math.cos(2 * a)]])
                M = np.hstack([R2, (np.array(C) - R2 @ np.array(C))[:, None]])
            acc += cv2.warpAffine(img.astype(np.float32), M, (w, h), flags=cv2.INTER_LINEAR,
                                  borderMode=cv2.BORDER_REPLICATE)
            k += 1
    return acc / k


def repeats(X, P, sym, bands, syms):
    """Where a map averaged over the symmetry (symmetrise_bands) repeats the points X (px, n x 2): one array for each turn, and
    each mirror image, but the points themselves. They go by the ring that the middle one of them lies in."""
    d = float(np.median(np.hypot(*(X - np.asarray(P)).T)))
    Q, sym = next(((q, s) for (_, hi, q), s in zip(bands, syms) if d < hi), (P, sym))
    n, out = sym["order"], []
    for i in range(n):
        for mir in ((None,) if sym["mirror"] is None else (None, sym["mirror"])):
            if i or mir is not None:
                a = 2 * math.pi * i / n if mir is None else 2 * math.radians(mir + 180 * i / n)
                k = 1 if mir is None else -1
                T = np.array([[math.cos(a), -k * math.sin(a)], [math.sin(a), k * math.cos(a)]])
                out.append((X - np.asarray(Q)) @ T.T + np.asarray(Q))
    return out


SYM_BANDS = 3           # the disc is split into this many rings, each allowed its own centre: the inner part
                        # of a design can turn about a point some tenths of a metre from the outer part's
                        # (the makers' centre moved, or the ground is not quite one plane)
SYM_BAND_SEARCH_M = 0.8 # how far from the design's centre a ring's centre is looked for
SYM_BAND_GAIN = 0.3     # a ring keeps the design's centre unless its own makes the averaged map differ from
                        # the map as seen on at least this many percent fewer of the disc's pixels
SYM_BAND_MOVE_M = 0.25  # nor if its own centre is closer than this to the design's (the search's own precision)
SYM_BAND_BLEND_M = 1.5  # rings' averaged maps are blended across this width at their boundaries


def _band_score(flat, Q, lo, hi, ppm, n, size=128):
    F, disc = _disc_map(flat, Q, hi, size)
    sig = SYM_BLUR_M * ppm * size / (2 * hi)
    if sig > 0.3:
        F = cv2.GaussianBlur(F, (0, 0), sig)
    yy, xx = np.mgrid[:size, :size]
    band = disc & (np.hypot(xx - size / 2 + 0.5, yy - size / 2 + 0.5) >= lo / hi * size / 2)
    return float(np.mean([_agree(F, _turn(F, 360 * k / n), band) for k in range(1, n)]))


def band_centres(flat, P, R, ppm, sym):
    """[(lo, hi, centre)] in px: for each of SYM_BANDS rings of the disc (radii lo to hi about P), the
    centre to average its copies about.

    Each ring's own centre is the one its turns match best about, searched within SYM_BAND_SEARCH_M of
    P (0.2 m, then 0.1 m steps). A ring's own centre is used only if the averaged map then matches the
    map as seen better (on SYM_BAND_GAIN percent more of the disc) and lies SYM_BAND_MOVE_M or more from
    P: rings are moved one at a time, the best first, while that holds. A ring whose copies match better about another point can still be
    worse off for it, as shapes crossing into the next ring are averaged about two centres."""
    n = sym["order"]
    edges = np.linspace(0, R, SYM_BANDS + 1)
    own = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        base = _band_score(flat, P, lo, hi, ppm, n)
        best = (base, tuple(P))
        for step, span, around in ((0.2, SYM_BAND_SEARCH_M, P), (0.1, 0.2, None)):
            c0 = best[1] if around is None else around
            for dx in np.arange(-span, span + 1e-9, step):
                for dy in np.arange(-span, span + 1e-9, step):
                    Q = (c0[0] + dx * ppm, c0[1] + dy * ppm)
                    if math.hypot(Q[0] - P[0], Q[1] - P[1]) > SYM_BAND_SEARCH_M * ppm + 1e-6:
                        continue
                    z = _band_score(flat, Q, lo, hi, ppm, n)
                    if z > best[0]:
                        best = (z, Q)
        moved = math.hypot(best[1][0] - P[0], best[1][1] - P[1]) >= SYM_BAND_MOVE_M * ppm
        own.append((float(lo), float(hi), best[1] if moved else tuple(P)))
    h, w = flat.shape
    yy, xx = np.mgrid[:h, :w]
    disc = np.hypot(xx - P[0], yy - P[1]) < R

    def miss(bands):
        m = (symmetrise_bands(flat, P, sym, bands, ppm) >= 0.5).astype(np.uint8)
        return 100 * float(((m != flat) & disc).sum() / max(disc.sum(), 1))
    out = [(lo, hi, tuple(P)) for lo, hi, _ in own]
    now = miss(out)
    while True:
        tries = [(miss(out[:j] + [own[j]] + out[j + 1:]), j) for j in range(len(own)) if out[j][2] != own[j][2]]
        if not tries or min(tries)[0] > now - SYM_BAND_GAIN:
            return out
        now, j = min(tries)
        out[j] = own[j]


def band_symmetries(flat, sym, bands, ppm):
    """The symmetry each ring of the disc (bands, from band_centres) is averaged over: the design's own, or
    a lower order dividing it where that ring repeats less often than the rest.

    One order for the whole disc outvotes what repeats less often: two triangles in the middle of a
    four-fold design (CC-2021-GB-0017) are in half the copies, and vanish. A ring is given the lower order
    only where that order is plainly seen there and the design's is plainly not: it scores SYM_ACCEPT, and
    the design's other turns under SYM_RING_OTHERS of it. (Damage lowers them too, but not to chance: 0.7 in
    a damaged ring of a six-fold pinwheel, against -0.06 for those triangles.) A ring where no order scores (plain crop with
    damage) keeps the design's. The overlap compared is of whichever covers less of the ring, flattened
    or standing crop: lines standing in a flattened disc are a small part of it, but all of its pattern."""
    n, out = sym["order"], []
    divisors = [d for d in range(2, n + 1) if n % d == 0]
    for lo, hi, Q in bands:
        F, disc = _disc_map(flat, Q, hi)
        yy, xx = np.mgrid[:SYM_PX, :SYM_PX]
        band = disc & (np.hypot(xx - SYM_PX / 2 + 0.5, yy - SYM_PX / 2 + 0.5) >= lo / hi * SYM_PX / 2)
        if F[band].mean() > 0.5:
            F = 1 - F
        sig = SYM_BLUR_M * ppm * SYM_PX / (2 * hi)
        if sig > 0.3:
            F = cv2.GaussianBlur(F, (0, 0), sig)
        base = float(np.median([_agree(F, _turn(F, a), band) for a in np.arange(0.5, 360, 2.0)]))
        scale = lambda v: (float(np.mean(v)) - base) / max(1 - base, 1e-9)  # noqa: E731
        rot = {d: scale([_agree(F, _turn(F, 360 * k / d), band) for k in range(1, d)]) for d in divisors}
        d = max(d for d in divisors if rot[d] >= SYM_OVER_DIVISORS * max(rot.values())) if max(rot.values()) > 0 else n
        others = ((n - 1) * rot[n] - (d - 1) * rot[d]) / (n - d) if d < n else rot[n]   # turns d does not have
        if d == n or rot[d] < SYM_ACCEPT or others >= SYM_RING_OTHERS * rot[d]:
            out.append(sym)
            continue
        # of the design's mirror lines, the ones the ring has too: they fall in n / d sets under its turns
        mirror = None
        if sym["mirror"] is not None:
            z, a = max((scale([_agree(F, _turn(F, 0, sym["mirror"] + 180 * (j / n + k / d)), band) for k in range(d)]),
                        sym["mirror"] + 180 * j / n) for j in range(n // d))
            mirror = a % 180 if z >= SYM_OVER_DIVISORS * rot[d] else None
            if mirror is not None and mirror_denied(flat, Q, hi, ppm, d, mirror, lo) >= MIRROR_PATCH_M2:
                mirror = None
        out.append({"order": d, "mirror": mirror, "score": round(rot[d], 3), "design_order_score": round(rot[n], 3)})
    return out


def symmetrise_bands(img, P, sym, bands, ppm, syms=None):
    """symmetrise about each ring's own centre (band_centres), and over its own symmetry where syms gives
    one for each (band_symmetries), blended across the rings' boundaries."""
    syms = syms or [sym] * len(bands)
    keys = [(b[2], s["order"], s["mirror"]) for b, s in zip(bands, syms)]
    if len(set(keys)) == 1:
        return symmetrise(img, bands[0][2], syms[0])
    h, w = img.shape
    yy, xx = np.mgrid[:h, :w]
    r = np.hypot(xx - P[0], yy - P[1])
    t = SYM_BAND_BLEND_M * ppm
    done = {k: symmetrise(img, k[0], {"order": k[1], "mirror": k[2]}) for k in dict.fromkeys(keys)}
    acc = np.zeros((h, w), np.float32)
    tot = np.zeros((h, w), np.float32)
    for i, (lo, hi, _) in enumerate(bands):
        lo_ = -1e9 if i == 0 else lo
        hi_ = 1e9 if i == len(bands) - 1 else hi
        wt = np.clip(np.minimum(r - lo_ + t / 2, hi_ - r + t / 2) / t, 0, 1).astype(np.float32)
        acc += wt * done[keys[i]]
        tot += wt
    return acc / np.maximum(tot, 1e-9)


# ---------------------------------------------------------------- exact symmetry

EXACT_TOL_M = 0.5       # corners whose copies under the symmetry fall within this of one another are one
                        # corner, put at their mean and copied round exactly
STRAIGHT_M = 0.12       # a corner within this of the straight line between its neighbours is dropped


def _group(n, mirror_dir):
    """The symmetry's 2x2 maps in metres: n turns, and with a mirror line (unit vector) n reflections."""
    G = []
    for k in range(n):
        a = 2 * math.pi * k / n
        G.append(np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]))
    if mirror_dir is not None:
        ux, uy = mirror_dir
        Rm = np.array([[ux * ux - uy * uy, 2 * ux * uy], [2 * ux * uy, uy * uy - ux * ux]])
        G += [g @ Rm for g in G[:n]]
    return G


RING_OFF_M = 0.25       # a thin ring whose centre is this far or more from the design's is not averaged with it
WIDE_RING_M = 2.0       # ... if it is under this wide: a wider one still overlaps itself
RING_BROKEN = 0.7       # ... and if the average keeps less than this share of it: one that lives through the
                        # averaging is left in it, with whatever is joined to it (CC-2020-GB-0005's rim discs)
RING_ASIDE_M = 0.5      # ... and the crop this far either side of it is laid aside with it: its ragged edge


def rings_off_centre(flat, averaged, P, R, inside, ppm, seed=0):
    """Thin rings (flattened, under WIDE_RING_M wide, standing crop either side) going right round about a
    centre RING_OFF_M or more from P, which the averaged map breaks up: [(cx, cy, r_in, r_out)] px.

    Turned about P such a ring falls beside itself, and averaging breaks it up or thins it
    (CC-2021-GB-0017's outer ring, 0.6 m off and 1 m wide). It repeats at every turn about its own centre,
    so there is nothing for the averaging to add."""
    kept = choose_circles(flat, find_circles(flat, ppm, R * 1.1, seed), inside, ppm)
    _, bands = paint_circles(flat, kept)
    yy, xx = np.mgrid[:flat.shape[0], :flat.shape[1]]
    out = []
    for a, b in zip(bands, bands[1:]):
        cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if not (a[3] == 1 and b[3] == 0 and a[2] - b[2] < WIDE_RING_M * ppm and math.dist(a[:2], b[:2]) < 0.3 * ppm
                and math.hypot(cx - P[0], cy - P[1]) >= RING_OFF_M * ppm):
            continue
        d = np.hypot(xx - cx, yy - cy)
        seen = (d > b[2]) & (d < a[2]) & (flat > 0)
        if seen.any() and averaged[seen].mean() < RING_BROKEN:
            out.append((cx, cy, b[2], a[2]))
    return out


def lay_aside(c, flat, rings, ppm):
    """The maps with those rings filled with standing crop, and a function that puts them back as they were."""
    if not rings:
        return c, flat, lambda c2, flat2: (c2, flat2)
    yy, xx = np.mgrid[:flat.shape[0], :flat.shape[1]]
    wide, on = np.zeros(flat.shape, bool), np.zeros(flat.shape, bool)
    for cx, cy, ri, ro in rings:
        d = np.hypot(xx - cx, yy - cy)
        wide |= (d > ri - RING_ASIDE_M * ppm) & (d < ro + RING_ASIDE_M * ppm)
        on |= (d > ri) & (d < ro)
    c1, flat1 = c.copy(), flat.copy()
    c1[wide] = float(np.median(c[(flat == 0) & ~wide])) if ((flat == 0) & ~wide).any() else float(c.min())
    flat1[wide] = 0

    def put_back(c2, flat2):
        c2, flat2 = c2.copy(), flat2.copy()
        c2[wide] = np.where(on, c, np.minimum(c, c2))[wide]
        flat2[on] = 1
        return c2, flat2
    return c1, flat1, put_back


def drop_straight(shapes, tol=STRAIGHT_M):
    """Polygon corners lying within tol of the line between their neighbours (both edges straight)."""
    for s in shapes:
        if s["type"] != "polygon":
            continue
        pts, mids = list(s["points"]), list(s.get("mids") or [None] * len(s["points"]))
        changed = True
        while changed and len(pts) > 3:
            changed = False
            for i in range(len(pts)):
                a, b, c = np.array(pts[i - 1]), np.array(pts[i]), np.array(pts[(i + 1) % len(pts)])
                if mids[i - 1] is not None or mids[i] is not None:
                    continue
                u = c - a
                L = float(np.hypot(*u))
                if L < 1e-9:
                    continue
                if abs(float(np.cross(np.append(u, 0), np.append(b - a, 0))[2])) / L < tol:
                    del pts[i]
                    del mids[i]          # edge i-1 (a->b) now runs a->c; edge i (b->c) goes
                    changed = True
                    break
        s["points"] = pts
        if "mids" in s:
            s["mids"] = mids
    return shapes


ORBIT_SIZE = 0.3        # copies' areas (or lengths, or radii) are within this share of each other


def _size(sh):
    from geometry import shapes as shp
    if sh["type"] == "polygon":
        p = np.asarray(shp.outline(sh, 0.25) if sh.get("mids") else sh["points"], float)
        x, y = p[:, 0], p[:, 1]
        return abs(0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))
    if sh["type"] == "path":
        return sum(float(np.hypot(*(np.subtract(b, a)))) for a, b in zip(sh["points"], sh["points"][1:]))
    return float(sh.get("r", sh.get("r_out", 0)))


def _centre_of(sh):
    if sh["type"] in ("polygon", "path"):
        return np.mean(np.asarray(sh["points"], float), 0)
    return np.array([sh["cx"], sh["cy"]], float)


def _winds(sh, O):
    """Whether a polygon's outline goes once round O."""
    a = np.arctan2(*(np.asarray(sh["points"], float) - O).T[::-1])
    d = np.diff(np.r_[a, a[0]])
    d = (d + np.pi) % (2 * np.pi) - np.pi
    return abs(abs(float(d.sum())) - 2 * math.pi) < 0.5


def _mapped(sh, O, g):
    """A copy of shape sh under the map g (2x2, about O)."""
    t = json.loads(json.dumps(sh))
    f = lambda p: [round(float(v), 3) for v in O + g @ (np.asarray(p, float) - O)]  # noqa: E731
    if t["type"] in ("polygon", "path"):
        t["points"] = [f(p) for p in t["points"]]
        if t.get("mids"):
            t["mids"] = [None if m is None else f(m) for m in t["mids"]]
        if t["type"] == "polygon" and np.linalg.det(g) < 0:   # a mirror image runs the other way round
            pts, mids = t["points"], t.get("mids")
            t["points"] = [pts[0]] + pts[1:][::-1]
            if mids:
                t["mids"] = mids[::-1]
    else:
        t["cx"], t["cy"] = f((t["cx"], t["cy"]))
    return t


def _one_round(sh, O, n):
    """A polygon that goes once round O, rebuilt from one n-th of its outline turned round n times: one
    candidate for each n-th (replicate keeps the one that fits best).

    The outline is cut by rays from O at the n angles of a repeat (at the angle cutting it once in every
    repeat with the most cuts on straight edges); each piece, copied round, makes a polygon whose repeats
    have exactly the same corners and edges. A curved edge that a ray cuts becomes straight. [] when no
    angle cuts the outline once in every repeat."""
    pts = [np.asarray(p, float) - O for p in sh["points"]]
    mids = [None if q is None else np.asarray(q, float) - O for q in (sh.get("mids") or [None] * len(pts))]
    m = len(pts)
    sector = 2 * math.pi / n
    ang = np.arctan2([p[1] for p in pts], [p[0] for p in pts])
    turn = float((((np.diff(np.r_[ang, ang[0]]) + np.pi) % (2 * np.pi)) - np.pi).sum())
    if turn < 0:                        # run the outline anticlockwise, the way the repeats are taken
        pts = pts[::-1]
        mids = [mids[(m - 2 - k) % m] for k in range(m)]

    def cuts(theta):
        u = np.array([math.cos(theta), math.sin(theta)])
        out = []
        for i in range(m):
            a, b = pts[i], pts[(i + 1) % m]
            M = np.array([[b[0] - a[0], -u[0]], [b[1] - a[1], -u[1]]])
            if abs(np.linalg.det(M)) < 1e-12:
                continue
            t, dist = np.linalg.solve(M, -a)
            if 0 <= t < 1 and dist > 0:
                out.append((i, float(t)))
        return out
    best = None
    for k in range(120):
        th = sector * k / 120
        cs = [cuts(th + j * sector) for j in range(n)]
        if all(len(c) == 1 for c in cs):
            straight = sum(mids[c[0][0]] is None for c in cs)
            if best is None or straight > best[0]:
                best = (straight, [c[0] for c in cs])
    if best is None:
        return []
    cs = best[1]
    pieces = []
    for j in range(n):
        (i0, t0), (i1, t1) = cs[j], cs[(j + 1) % n]
        start = pts[i0] + t0 * (pts[(i0 + 1) % m] - pts[i0])
        L = (i1 - i0) % m
        if L == 0 and t1 < t0:
            L = m
        middle = [(i0 + 1 + q) % m for q in range(L)]
        a = -sector * j
        g = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        body = [g @ start] + [g @ pts[q] for q in middle]
        emids = [None] + [None if mids[q] is None else g @ mids[q] for q in middle[:-1]] + [None]
        pieces.append((body, emids))
    out = []
    for body, emids in pieces:
        out_pts, out_mids = [], []
        for j in range(n):
            a = sector * j
            g = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
            out_pts += [g @ p for p in body]
            out_mids += [None if q is None else g @ q for q in emids]
        t = dict(sh)
        t["points"] = [[round(float(v), 3) for v in O + p] for p in out_pts]
        if any(q is not None for q in out_mids):
            t["mids"] = [None if q is None else [round(float(v), 3) for v in O + q] for q in out_mids]
        else:
            t.pop("mids", None)
        out.append(t)
    return out


MATCH_M = 0.6           # a shape is a copy of another if a map of the symmetry puts its outline within this
                        # (mean distance to the nearest point of the other's outline, both ways)


def _samples(sh):
    from geometry import shapes as shp
    if sh["type"] == "polygon":
        return np.asarray(shp.outline(sh, 0.3), float)
    if sh["type"] == "path":
        return np.asarray(shp.sample(sh, 0.3), float)
    r = sh.get("r", sh.get("r_out", 0))
    a = np.linspace(0, 2 * math.pi, 48, endpoint=False)
    return np.stack([sh["cx"] + r * np.cos(a), sh["cy"] + r * np.sin(a)], 1)


def _apart(A, B):
    d = np.hypot(A[:, None, 0] - B[None, :, 0], A[:, None, 1] - B[None, :, 1])
    return 0.5 * (float(d.min(1).mean()) + float(d.min(0).mean()))


def copy_price(f, flat, C, R):
    """A function (trial, places, was, corners) giving what one repeat's outline costs, to choose which copy stands for a set of
    polygons (replicate). places: the set's indices in trial; was: the set's shapes before; corners: how many one repeat has.

    The Bayesian information criterion, as in round_outline: twice the evidence (one grain every ROUND_GRAIN_M of one
    copy's outline) times the log of how far the outline lies from the averaged map's edge, and the log of the evidence
    for both numbers of every corner. Near its own corners an outline is not judged: the copies' corners never fall quite
    together, so averaging blunts every corner and pares every point (up to SHORT_M), and a copy with a false knob at its
    point fits that better than one with a clean point does (CC-2021-GB-0004, docs/notes/held-drawings-2026-12.md). Never
    more than a quarter of the shorter side at the corner is let off, or a copy with many corners would escape judgement."""
    ppm = trace.px_per_m(f)
    h, w = flat.shape
    yy, xx = np.mgrid[:h, :w]
    disc = np.hypot(xx - C[0], yy - C[1]) < R
    k = int(round(SHORT_M * ppm)) * 2 + 1
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    seen = {}

    def price(trial, places, was, corners):
        key = tuple(places)
        if key not in seen:
            near = cv2.dilate(paint([dict(s, fill="flat") for s in was], f, flat.shape), ker) > 0
            around = [_perimeter(s) for s in was]
            seen[key] = near & disc, float(np.sum(around)), float(np.median(around))
        near, around, one = seen[key]
        blunt = min(SHORT_M, 0.05 * one)
        off = np.zeros(flat.shape, np.uint8)
        left = around
        for j in places:
            P = np.asarray(trial[j]["points"], float)
            side = np.hypot(*(np.roll(P, -1, axis=0) - P).T)
            reach = np.minimum(blunt, np.minimum(side, np.roll(side, 1)) / 4)
            for p, r in zip(P, reach):
                x, y = trace.to_px(f, p)
                cv2.circle(off, (int(round(x * 16)), int(round(y * 16))), int(round(r * ppm * 16)), 1, -1, cv2.LINE_8, 4)
            Q = np.asarray(shp.outline(trial[j], 0.1), float)
            D = np.hypot(Q[:, None, 0] - P[None, :, 0], Q[:, None, 1] - P[None, :, 1]) < reach
            left -= around / len(places) * float(D.any(1).mean())
        # thin curves are narrower than the map can show: left out, as in disagreement
        drawn = paint([s for s in trial if s["type"] != "arc"], f, flat.shape)
        miss = float(((drawn != flat) & near & (off == 0)).sum()) / ppm ** 2 / max(left, 0.1 * around)
        grains = max(one / ROUND_GRAIN_M, 2.0)
        return 2 * grains * math.log(max(miss, 0.01)) + 2 * corners * math.log(grains)
    return price


def _perimeter(sh):
    P = np.asarray(shp.outline(sh, 0.3), float)
    return float(np.hypot(*(P - np.roll(P, 1, axis=0)).T).sum())


def _plainest(tried):
    """Of [(price, what, corners)] the one with fewest corners, of those the least price can't be told from (within
    ROUND_BETTER of it): a copy with more corners than another has to show that they are there. None of none."""
    least = min((q[0] for q in tried), default=0.0)
    return min((q for q in tried if q[0] <= least + ROUND_BETTER), key=lambda q: (q[2], q[0]), default=None)


def replicate(shapes, centre, n, mirror_dir=None, score=None, only=None, price=None):
    """Make repeated shapes exact copies of one of their copies, where that fits as well.

    Shapes are gathered into sets of copies: same type and fill, similar size, and one of the symmetry's
    maps putting one's outline within MATCH_M of the other's. Each copy in turn is tried standing for
    the set (every other copy replaced by the map of it that best fits that copy's place), and so is
    each n-th of a polygon going round the centre (_one_round); the one that fits the map best
    (score(shapes), lower better) is kept if it fits at least as well as the shapes did. Copies of a path
    first all get the set's middle width, among those the photo could tell: a copy painted in by the
    averaging has no flattened crop of its own to read a width from. price (copy_price): which copy stands
    for a set of polygons, or which n-th of one going round, is settled by it and not by score, if the shapes as they were
    do not cost less by ROUND_BETTER. only: the
    indices of the shapes to consider (default all). Returns how many sets were made exact."""
    O = np.asarray(centre, float)
    G = _group(n, mirror_dir)
    score = score or (lambda sh: 0.0)
    done = [only is not None and k not in only for k in range(len(shapes))]
    made = 0
    for i, s in enumerate(shapes):
        if done[i] or s["type"] == "ring" or (s["type"] == "circle" and np.hypot(*(_centre_of(s) - O)) < EXACT_TOL_M):
            continue
        if s["type"] == "polygon" and _winds(s, O):
            done[i] = True
            now = price(shapes, [i], [s], len(s["points"]) / n) if price else score(shapes)
            tried = []
            for t in _one_round(s, O, n):
                trial = shapes[:i] + [t] + shapes[i + 1:]
                tried.append((price(trial, [i], [s], len(t["points"]) / n) if price else score(trial), t, len(t["points"])))
            best = _plainest(tried) if price else min(tried, key=lambda q: q[0], default=None)
            if best is not None and best[0] <= now + (ROUND_BETTER if price else 0):
                shapes[i] = best[1]
                made += 1
            continue
        z0, S0 = _size(s), _samples(s)
        imgs = [O + (S0 - O) @ g.T for g in G]
        members = [i]
        for j in range(i + 1, len(shapes)):
            t = shapes[j]
            if done[j] or t["type"] != s["type"] or t.get("fill", "flat") != s.get("fill", "flat"):
                continue
            if abs(_size(t) - z0) > ORBIT_SIZE * max(z0, _size(t), 1e-9):
                continue
            T = _samples(t)
            if min(_apart(I, T) for I in imgs) < MATCH_M:
                members.append(j)
        for j in members:
            done[j] = True
        if len(members) < 2:
            continue
        told = [shapes[j]["width"] for j in members if s["type"] == "path" and not shapes[j].get("width_uncertain")]
        for j in members if told else []:
            shapes[j]["width"] = round(float(np.median(told)), 3)
            shapes[j].pop("width_uncertain", None)
        priced = price if s["type"] == "polygon" else None
        was = [shapes[j] for j in members]
        now = priced(shapes, members, was, np.mean([len(t["points"]) for t in was])) if priced else score(shapes)
        tried = []
        samples = {j: _samples(shapes[j]) for j in members}
        for r in members:
            rep = shapes[r]
            R0 = samples[r]
            trial = list(shapes)
            for j in members:
                if j == r:
                    continue
                d = [_apart(O + (R0 - O) @ g.T, samples[j]) for g in G]
                k = int(np.argmin(d))
                if d[k] < MATCH_M:
                    t = _mapped(rep, O, G[k])
                    t["id"] = shapes[j].get("id", t.get("id"))
                    trial[j] = t
            z = priced(trial, members, was, len(rep["points"])) if priced else score(trial)
            tried.append((z, trial, len(rep["points"]) if priced else 0))
        best = _plainest(tried) if priced else min(tried, key=lambda q: q[0])
        if best[0] <= now + (ROUND_BETTER if priced else 0):
            shapes[:] = best[1]
            made += 1
    return made


def _stays_apart(i, ci, j, own, member, P, G, mean):
    """Whether point i, put at cluster ci's mean under map j, stays apart from the points of its own shape already there:
    at least half as far from each as it was."""
    q = G[j].T @ mean
    return all(np.hypot(*(q - G[member[o][1]].T @ mean)) >= 0.5 * np.hypot(*(P[i] - P[o]))
               for o in own if member[o] is not None and member[o][0] == ci)


def _one_radius(shapes, sis, tol=EXACT_TOL_M):
    """The circles, rings and arcs numbered sis, whose centres are copies of one point, in groups that are copies of one
    another. Two about one place (within tol) are not: they are the edges of one ring or lie one inside the other. Given one
    radius, the flattened disc and the standing one on it that draw a thin ring drew nothing (CC-2023-GB-0023). So where a
    centre has several, each goes with those of its kind elsewhere nearest it in size."""
    size = lambda i: shapes[i].get("r", shapes[i].get("r_out"))  # noqa: E731
    at = []
    for i in sis:
        here = next((own for own in at if math.dist(*((shapes[k]["cx"], shapes[k]["cy"]) for k in (i, own[0]))) < tol), None)
        if here is None:
            at.append([i])
        else:
            here.append(i)
    if len(at) == len(sis):
        return [sis]
    groups = []
    for own in sorted(at, key=len, reverse=True):      # the fullest centre says what there is
        free = list(groups)
        pairs = sorted((abs(size(i) - size(g[0])), i, k) for i in own for k, g in enumerate(free)
                       if (shapes[i]["type"], shapes[i].get("fill", "flat")) == (shapes[g[0]]["type"], shapes[g[0]].get("fill", "flat")))
        put, taken = set(), set()
        for _, i, k in pairs:
            if i not in put and k not in taken:
                free[k].append(i)
                put.add(i)
                taken.add(k)
        groups += [[i] for i in own if i not in put]
    return groups


def exact_symmetry(shapes, centre, n, mirror_dir=None, tol=EXACT_TOL_M, only=None):
    """Put every corner, curved edge's middle, path end and off-centre circle centre at its exact place
    under the symmetry: each point's copies under the group's maps are gathered with those of points
    within tol, their mean taken in one repeat, and copied back round. Circles and rings about the
    centre (within tol) get it exactly; circles whose centres are one corner's copies share the mean
    radius, except those that lie one inside the other (_one_radius). Two points of one shape are never put in one place, however near (_stays_apart): a bar narrower
    than tol would lose its ends, and so its area. Shapes are changed in place. Returns {"points", "distinct"}: how many points the design has,
    and how many it takes to draw them all (the rest are copies)."""
    O = np.asarray(centre, float)
    G = _group(n, mirror_dir)
    refs = []           # (shape index, key, index) for every point that moves
    pts = []
    for si, sh in enumerate(shapes):
        if only is not None and si not in only:
            continue
        if sh["type"] in ("polygon", "path"):
            for k, p in enumerate(sh["points"]):
                refs.append((si, "points", k)); pts.append(p)
            for k, m in enumerate(sh.get("mids") or []):
                if m is not None:
                    refs.append((si, "mids", k)); pts.append(m)
        elif sh["type"] in ("circle", "ring", "arc"):
            refs.append((si, "centre", 0)); pts.append((sh["cx"], sh["cy"]))
    if not pts:
        return {"points": 0, "distinct": 0}
    P = np.asarray(pts, float) - O
    clusters = []       # [sum of aligned points, count]
    member = [None] * len(P)    # (cluster, map g with g p ~ cluster point); (None, None) at the centre
    for si in dict.fromkeys(r[0] for r in refs):
        own = [i for i, r in enumerate(refs) if r[0] == si]
        central = [i for i in own if np.hypot(*P[i]) < tol]
        if len(central) == 1:
            member[central[0]] = (None, None)
        left = {i for i in own if member[i] is None}
        imgs = np.stack([P[own] @ g.T for g in G], 1)           # own points x maps x 2

        def far(ci):                                            # of every image from cluster ci's mean; tol or more is no match
            d = np.hypot(*np.moveaxis(imgs - clusters[ci][0] / clusters[ci][1], 2, 0))
            d[[i not in left for i in own]] = np.inf
            return d
        D = [far(ci) for ci in range(len(clusters))]
        while left:                                             # nearest first, so a bar's two corners each find their own copies
            ci = min(range(len(D)), key=lambda c: D[c].min(), default=None)
            if ci is None or D[ci].min() >= tol:
                i, j = min(left), 0
                ci = len(clusters)
                clusters.append([imgs[own.index(i), 0].copy(), 1])
                D.append(None)
            else:
                w, j = (int(v) for v in np.unravel_index(np.argmin(D[ci]), D[ci].shape))
                i = own[w]
                if not _stays_apart(i, ci, j, own, member, P, G, clusters[ci][0] / clusters[ci][1]):
                    D[ci][w, j] = np.inf
                    continue
                clusters[ci][0] = clusters[ci][0] + imgs[w, j]
                clusters[ci][1] += 1
            member[i] = (ci, j)
            left.discard(i)
            for d in D:
                if d is not None:
                    d[own.index(i)] = np.inf
            D[ci] = far(ci)
    radii = {}
    for (si, key, k), (ci, j) in zip(refs, member):
        if key == "centre" and ci is not None:
            radii.setdefault(ci, []).append(si)
    for (si, key, k), (ci, j) in zip(refs, member):
        sh = shapes[si]
        q = O if ci is None else O + G[j].T @ (clusters[ci][0] / clusters[ci][1])
        q = [round(float(q[0]), 3), round(float(q[1]), 3)]
        if key == "centre":
            sh["cx"], sh["cy"] = q
        else:
            sh[key][k] = q
    for ci, sis in radii.items():
        for own in _one_radius(shapes, sis, tol):
            for key in ("r", "r_in", "r_out"):
                vals = [shapes[i][key] for i in own if key in shapes[i]]
                if len(own) > 1 and len(vals) == len(own):
                    for i in own:
                        shapes[i][key] = round(float(np.mean(vals)), 3)
    return {"points": len(pts), "distinct": len(clusters) + any(c is None for c, _ in member)}


# ---------------------------------------------------------------- circles

def mask_normals(mask):
    """A function giving, at points on a mask's edge, the unit normal pointing into the mask (towards
    flattened crop): the gradient of the mask blurred by a pixel."""
    g = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 1.0)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    h, w = mask.shape

    def normals(P):
        P = np.asarray(P, np.float64)
        if not len(P):
            return np.zeros((0, 2))
        xi = np.clip(np.round(P[:, 0]).astype(int), 0, w - 1)
        yi = np.clip(np.round(P[:, 1]).astype(int), 0, h - 1)
        n = np.stack([gx[yi, xi], gy[yi, xi]], 1).astype(np.float64)
        L = np.linalg.norm(n, axis=1)
        n[L > 1e-6] /= L[L > 1e-6, None]
        n[L <= 1e-6] = 0
        return n
    return normals


def edge_out(mask):
    """Pixel centres along a mask's edge (a contour's points, or its edge pixels) lie half a pixel inside
    it: a circle or outline fitted to them is half a pixel too small all round (a disc 25 px across loses
    4% of its area, a ring 6 px wide 17%). Returns a function moving such points half a pixel out of the
    mask, along its normal there, onto the edge between its pixels and the others."""
    normals = mask_normals(mask)

    def move(P):
        P = np.asarray(P, np.float64)
        if not len(P):
            return P
        return P - 0.5 * normals(P)     # the normal points into the mask
    return move


def fit_circle(p):
    x, y = p[:, 0], p[:, 1]
    A = np.c_[2 * x, 2 * y, np.ones(len(x))]
    sol, *_ = np.linalg.lstsq(A, x * x + y * y, rcond=None)
    return sol[0], sol[1], math.sqrt(max(sol[2] + sol[0] ** 2 + sol[1] ** 2, 0))


def on_outline(mask, pts):
    """Which of these pixels (x, y) of a mask (0/1) its outline runs through: those with a neighbour outside
    it above, below or to a side. edge_out moves these onto the edge. The disc searches also take pixels
    whose only neighbour outside is diagonal, which help to show how much of a rim is there but lie further
    in than edge_out allows for: a circle fitted to them too comes out 0.14 px small. So a disc is found
    with them all, and its size measured on these alone."""
    cross = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
    return cv2.erode((mask > 0).astype(np.uint8), cross)[pts[:, 1], pts[:, 0]] == 0


def find_circles(flat, ppm, rmax, seed=0, tries=3000, rounds=16, rings=None):
    """[(cx, cy, r, degrees covered)] of circles many edge points lie on. A thin ring's two edges found
    by two_edges that go too little of the way round to be circles (the ring not round after
    correction, or broken) are added to rings, if given, as (cx, cy, r_in, r_out): candidates for
    ring_arcs, where each edge goes RING_ARC_REACH degrees round at least."""
    rng = np.random.default_rng(seed)
    cs, _ = cv2.findContours(flat, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    out = edge_out(flat)
    contours = [out(c[:, 0, :]) for c in cs if len(c) >= 60]
    if not contours:
        return []
    pts = np.concatenate(contours)
    nrm = mask_normals(flat)(pts)
    alive = np.ones(len(pts), bool)
    # leftover distortion grows with the radius; capped below half a thin ring's width, or one circle,
    # its centre shifted, can run along the inner edge on one side and the outer edge on the other
    tol = lambda r: max(1.2, min(0.012 * r, 0.25 * ppm))  # noqa: E731
    found = []
    for _ in range(rounds):
        best = None
        for _ in range(tries):
            c = contours[rng.integers(len(contours))]
            i, k = rng.integers(len(c)), rng.integers(15, max(16, len(c) // 6))
            cx, cy, r = fit_circle(c[[i, (i + k) % len(c), (i + 2 * k) % len(c)]])
            if not (ppm < r < rmax):
                continue
            score = (alive & (np.abs(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - r) < tol(r))).sum()
            if best is None or score > best[0]:
                best = (score, cx, cy, r)
        if best is None:
            break
        _, cx, cy, r = best
        for _ in range(4):
            inl = alive & (np.abs(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - r) < tol(r))
            cx, cy, r = fit_circle(pts[inl])
        cands = [(cx, cy, r, inl)]
        two = two_edges(pts, nrm, alive, inl, cx, cy, r, ppm, tol)
        if two and rings is not None and not all(_cover(pts, *c[3:], *c[:3]) for c in two) and all(
                _degrees(pts, c[3], c[0], c[1]) >= RING_ARC_REACH for c in two):
            (ax, ay, ar, _), (bx, by, br, _) = two
            rings.append(((ax + bx) / 2, (ay + by) / 2, min(ar, br), max(ar, br)))
        if two and all(_cover(pts, *c[3:], *c[:3]) for c in two):
            # its points are of two edges, the crop flattened inside one and outside the other: a thin
            # ring's two edges, which one circle, its centre a little off, took both of; each on its own
            alive &= ~inl
            cands = two
        for cx, cy, r, inl in cands:
            alive &= ~inl
            cover = _cover(pts, inl, cx, cy, r)
            if cover:
                found.append((cx, cy, r, cover))
    return found + concentric_edges(flat, found, ppm, rmax, pts, tol)


EDGE_HI, EDGE_LO = 0.7, 0.3   # a concentric edge: the crop goes from flattened along this share of a circle ...
EDGE_STEP_M = 1.0             # ... to standing along all but this share, within this far
SAME_EDGE_M = 1.0             # a circle found this close, the crop changing the same way across it, is that edge
BAND_M = 4.0                  # an edge is added only this close to a circle found from edge points: the other
                              # side of its ring or band, not a circle of its own


def concentric_edges(flat, found, ppm, rmax, pts, tol):
    """The other edge of each ring or band a found circle is one edge of: about the circle's centre, the
    first radius on its flattened side, within BAND_M, where the crop changes back from flattened nearly
    all the way round to standing nearly all the way round.

    The edge-point search finds one edge of a thin ring easily and often misses the other, whose edge
    points are broken where paths join it (a ring of blocks, or blobs on it); a ring needs both, or it
    explains nothing and is dropped. Read off the crop along circles about the same centre, the other
    edge stands out whatever joins it. Only that one edge per found circle, so that the points of a
    star, or a checkerboard's corners, lying at one radius do not make circles. choose_circles then
    keeps only those that explain enough."""
    if not found:
        return []
    h, w = flat.shape
    a = np.linspace(0, 2 * np.pi, 720, endpoint=False)
    step = 0.05 * ppm
    span = max(1, int(round(EDGE_STEP_M * ppm / step)))
    rr = np.arange(ppm, rmax, step)
    near_c = 1.5 * ppm
    groups = []                                     # [(cx, cy), [radii found about it]]
    for cx, cy, r, _ in sorted(found, key=lambda c: -c[3]):
        g = next((g for g in groups if math.hypot(cx - g[0][0], cy - g[0][1]) < near_c), None)
        if g is None:
            groups.append(((cx, cy), [r]))
        else:
            g[1].append(r)
    out = []
    for (cx, cy), radii in groups:
        prof = np.empty(len(rr))
        for i, r in enumerate(rr):
            x = np.clip(np.round(cx + r * np.cos(a)).astype(int), 0, w - 1)
            y = np.clip(np.round(cy + r * np.sin(a)).astype(int), 0, h - 1)
            prof[i] = flat[y, x].mean()

        def rising_at(r):
            k = int(np.clip(round((r - rr[0]) / step), span, len(rr) - span - 1))
            return prof[k + span] > prof[k - span]
        edges = []
        i = span
        while i < len(rr) - span:
            lo, hi = prof[i - span], prof[i + span]
            if (lo >= EDGE_HI and hi <= EDGE_LO) or (lo <= EDGE_LO and hi >= EDGE_HI):
                seg = prof[i - span:i + span + 1]
                edges.append((rr[i - span + int(np.argmin(np.abs(seg - 0.5)))], hi > lo))
                i += 2 * span
                continue
            i += 1
        known = [(r, rising_at(r)) for r in radii]
        for r, up in list(known):
            # the flattened side of this edge: outwards if the crop is flattened beyond it
            side = 1 if up else -1
            ahead = sorted((e for e in edges if 0.3 * ppm < side * (e[0] - r) < BAND_M * ppm), key=lambda e: abs(e[0] - r))
            if not ahead:
                continue
            r0, rising = ahead[0]                   # the first edge on that side, the band's other edge
            if rising == up or any(abs(r0 - k) < 0.3 * ppm or (abs(r0 - k) < SAME_EDGE_M * ppm and u == rising)
                                   for k, u in known):
                continue
            known.append((r0, rising))
            ex, ey, er = cx, cy, r0
            for _ in range(3):                      # refit on the edge points along it, if enough
                near = np.abs(np.hypot(pts[:, 0] - ex, pts[:, 1] - ey) - er) < tol(er)
                if near.sum() < 0.3 * 2 * math.pi * er:
                    break
                ex, ey, er = fit_circle(pts[near])
            if math.hypot(ex - cx, ey - cy) > 0.5 * ppm or abs(er - r0) > 0.5 * ppm:
                ex, ey, er = cx, cy, r0
            out.append((ex, ey, float(er), 360))
    return out


def _degrees(pts, inl, cx, cy):
    """Degrees of a circle about (cx, cy) its points cover, in 5-degree bins."""
    return len(np.unique(np.floor(np.degrees(np.arctan2(pts[inl, 1] - cy, pts[inl, 0] - cx)) / 5))) * 5


def _cover(pts, inl, cx, cy, r):
    """Degrees of a circle its points cover (5-degree bins), if they cover at least 200 and lie at least
    0.45 per pixel along it; else 0."""
    cover = _degrees(pts, inl, cx, cy)
    return cover if cover >= 200 and inl.sum() / (2 * math.pi * r) >= 0.45 else 0


EDGE_SIDE = 0.15        # a found circle's points are two edges if each way the crop can change across them has
                        # this share of them, ...


def _edge_side(pts, nrm, cx, cy):
    """For each point, which way the crop changes across it going out from (cx, cy): -1 flattened
    inside, standing outside (a disc's or a ring's outer edge); +1 the other way (a ring's inner edge)."""
    d = pts - [cx, cy]
    return np.sign((nrm * d).sum(1))


def two_edges(pts, nrm, alive, inl, cx, cy, r, ppm, tol):
    """A circle found from edge points can run down the middle of a ring narrower than twice its
    tolerance, its centre shifted a little, along the inner edge on one side and the outer edge on the
    other. Its points are then of two kinds: crop flattened inside them, and crop flattened outside.
    Fitted each on its own (points of that kind only, within the search's tolerance tol(r): the other
    edge's points are of the other kind, so cannot be taken), they are the ring's two edges:
    [(cx, cy, r, points)] for both, or None where the points are one edge (one kind, or both kinds on
    one circle, the crop changing one way along part of it and the other way along the rest)."""
    apart = max(1.2, 0.1 * ppm)
    out = []
    for side in (-1, 1):
        sel = inl & (_edge_side(pts, nrm, cx, cy) == side)
        if sel.sum() < max(20, EDGE_SIDE * inl.sum()):
            return None
        ex, ey, er = fit_circle(pts[sel])
        for _ in range(4):
            sel = (alive & (_edge_side(pts, nrm, ex, ey) == side)
                   & (np.abs(np.hypot(pts[:, 0] - ex, pts[:, 1] - ey) - er) < tol(er)))
            if sel.sum() < 20:
                return None
            ex, ey, er = fit_circle(pts[sel])
        out.append((ex, ey, er, sel))
    (ax, ay, ar, _), (bx, by, br, _) = out
    if abs(ar - br) + math.hypot(ax - bx, ay - by) < apart:
        return None
    return out


def paint_circles(flat, circles):
    """Paint the circles' bands, outermost first, each with its majority fill: (painted map, [(cx, cy, r, fill)])."""
    h, w = flat.shape
    yy, xx = np.mgrid[:h, :w]
    painted = np.zeros_like(flat)
    out, state = [], 0
    circles = sorted(circles, key=lambda c: -c[2])
    for i, (cx, cy, r, _) in enumerate(circles):
        r_next = circles[i + 1][2] if i + 1 < len(circles) else 0
        d = np.hypot(xx - cx, yy - cy)
        band = (d < r) & (d >= r_next)
        m = int(flat[band].mean() > 0.5) if band.any() else state
        if m != state:
            out.append((cx, cy, r, m))
            painted[d < r] = m
            state = m
    return painted, out


def choose_circles(flat, circles, inside, ppm, cost_m=CIRCLE_COST_M):
    keep = list(circles)
    err = lambda cs: int(((paint_circles(flat, cs)[0] != flat) & inside).sum())  # noqa: E731
    while keep:
        e0 = err(keep)
        worst, i = min((err(keep[:i] + keep[i + 1:]) - e0 - cost_m * ppm * 2 * math.pi * c[2], i)
                       for i, c in enumerate(keep))
        if worst >= 0:
            break
        keep.pop(i)
    return keep


CIRCLE_SEEN = 0.33       # on the averaged map a circle is kept only if the crop changes across it along this share of it.
CIRCLE_SEEN_M = 0.4      # ... within this far either side. False on CC-2023-XX-0002: 0.25; least of the others: 0.38


def circle_seen(flat, circle, ppm):
    """The share of the circle along which the crop changes across it (CIRCLE_SEEN_M either side), the same way round:
    flattened inside and standing outside, or the reverse, whichever is more."""
    cx, cy, r = circle[:3]
    a = np.linspace(0, 2 * np.pi, 720, endpoint=False)
    h, w = flat.shape

    def at(rr):
        x = np.clip(np.round(cx + rr * np.cos(a)).astype(int), 0, w - 1)
        y = np.clip(np.round(cy + rr * np.sin(a)).astype(int), 0, h - 1)
        return flat[y, x] > 0
    within, beyond = at(r - CIRCLE_SEEN_M * ppm), at(r + CIRCLE_SEEN_M * ppm)
    return float(max((within & ~beyond).mean(), (~within & beyond).mean()))


def seen_circles(flat, found, inside, ppm):
    """choose_circles for a map averaged over the symmetry, without circles the crop hardly changes across.

    The choice asks only whether painting a circle saves enough of the map. One through the middle of the standing
    pieces inside a ring saves some on either side and is no edge of anything; what is painted back over it then leaves
    hairlines along it (CC-2023-XX-0002). As measured, noise and damage hide true edges too, so this is not asked there."""
    left = list(found)
    while True:
        kept = choose_circles(flat, left, inside, ppm)
        unseen = [q for q in kept if circle_seen(flat, q, ppm) < CIRCLE_SEEN]
        if not unseen:
            return kept
        left = [q for q in left if not any(q is k for k in unseen)]


SIDED_REACH_M = 1.0        # a kept circle's edge is read this far either side of it (a 9-sided ring's corners stand 0.6 m
                           # out of the circle through it at a radius of 10 m), ...
SIDED_STEP_M = 0.5         # ... one place every this far along it, ...
SIDED_FACING = 0.7         # ... where the crop changes across the circle, not along it: a path joining it has edges too
SIDED_SEEN = 0.6           # it is judged only if it shows at this share of those places at least ...
SIDED_WAVES = (2, 3, 4)    # an edge out of round is not a sided one: the circle may be bent by up to this many slow waves,
                           # 2 an oval, each for the price of its two numbers
SIDED_GRAIN_M = 2.0        # the edge wanders independently of itself this far on: the long end of what the map's edges do
                           # (0.4-2 m; ROUND_GRAIN_M is the short end), so that the evidence for sides is counted low ...
SIDED_BETTER = 10.0        # ... and sides still have to win by this much. Doubt leaves the circle, which is what was drawn
SIDED_MAX = 24             # the most sides looked for


def _across(pts, nrm, circle, ppm):
    """The map's edge points (px, nrm their normals) read against a circle: (each one's distance from its centre, how
    squarely the crop changes across it there, -1 to 1, and which way it does so along most of it: 1 flattened outside,
    -1 flattened inside)."""
    v = pts - np.asarray(circle[:2], float)
    d = np.hypot(*v.T)
    out = (nrm * v).sum(1) / np.maximum(d, 1e-9)
    on = (np.abs(d - circle[2]) < LINE_TOL_M * ppm) & (np.abs(out) > SIDED_FACING)
    return d, out, 1 if (out[on] > 0).sum() * 2 >= on.sum() else -1


def seen_edge(pts, nrm, circle, ppm):
    """The map's edge along a circle (px), a place every SIDED_STEP_M: (n, 2) px in order round it, nan where none
    shows. pts, nrm: the map's edge points and their normals. Only points where the crop changes across the circle the
    way it does along most of it, so that a thin ring's other edge is not read for this one."""
    r, v = circle[2], pts - np.asarray(circle[:2], float)
    d, out, way = _across(pts, nrm, circle, ppm)
    near = (np.abs(d - r) < SIDED_REACH_M * ppm) & (way * out > SIDED_FACING)
    n = max(8, int(round(2 * math.pi * r / (SIDED_STEP_M * ppm))))
    at = np.floor((np.arctan2(v[:, 1], v[:, 0]) % (2 * np.pi)) / (2 * np.pi) * n).astype(int) % n
    P = np.full((n, 2), np.nan)
    for k in np.unique(at[near]):
        q = np.nonzero(near & (at == k))[0]
        q = q[np.abs(d[q] - np.median(d[q])) < LINE_TOL_M * ppm]       # not half way between two edges
        if len(q):
            P[k] = pts[q].mean(0)
    return P


def _best_sides(P, most, least):
    """{k: (where each of k straight sides starts, the rms distance of the points from them)} for points in order round a
    closed edge: for each number of sides the split with the least squares (dynamic programming), the sides then
    meeting at corners, so that k of them use 2k numbers. most: the most sides tried; least: the fewest points on one."""
    n = len(P)

    def split(P):
        x, y = (P - P.mean(0)).T
        S = np.vstack([np.zeros(6), np.cumsum(np.c_[np.ones(n), x, y, x * x, y * y, x * y], 0)])
        m, sx, sy, sxx, syy, sxy = np.moveaxis(S[None] - S[:, None], 2, 0)      # sums over points i to j - 1
        m = np.maximum(m, 1)
        a, b, c = sxx - sx * sx / m, syy - sy * sy / m, sxy - sx * sy / m
        E = np.maximum((a + b) / 2 - np.sqrt(((a - b) / 2) ** 2 + c * c), 0)    # squares left by one line through them
        i, j = np.indices(E.shape)
        E[j - i < least] = np.inf
        best, back, out = E[0], [], {}
        for k in range(2, most + 1):
            T = best[:, None] + E
            frm = T.argmin(0)
            best = T[frm, np.arange(n + 1)]
            back.append(frm)
            if k >= 3 and np.isfinite(best[n]):
                cut = [n]
                for f in back[::-1]:
                    cut.append(int(f[cut[-1]]))
                out[k] = [0] + cut[:0:-1]
        return out

    def rms(P, starts):
        segs = [P[a:b] for a, b in zip(starts, starts[1:] + [n])]
        fits = [_line_fit(s) for s in segs]
        corners = []
        for i, (m, u, _) in enumerate(fits):
            p, q = segs[i - 1][-1], segs[i][0]
            near, room = (p + q) / 2, 1.5 * max(np.hypot(*(p - q)), 1.0)
            c = _meet(dict(kind="line", m=fits[i - 1][0], d=fits[i - 1][1]), dict(kind="line", m=m, d=u), near)
            corners.append(c if c is not None and np.hypot(*(c - near)) < room else near)
        sq = 0.0
        for s, a, b in zip(segs, corners, corners[1:] + corners[:1]):
            u = (b - a) / max(np.hypot(*(b - a)), 1e-9)
            sq += float(_line_dist(s, a, u) @ _line_dist(s, a, u))
        return math.sqrt(sq / n)
    most = min(most, n // least)
    out = {}
    turn = 0
    for _ in range(3):             # the edge has no beginning: cut open where the last split has a corner
        found = {k: (c, rms(np.roll(P, -turn, 0), c)) for k, c in split(np.roll(P, -turn, 0)).items()}
        for k, (c, e) in found.items():
            if k not in out or e < out[k][1]:
                out[k] = (sorted((v + turn) % n for v in c), e)
        if not found:
            break
        k = min(out, key=lambda k: n * math.log(max(out[k][1], 1e-6)) + k * math.log(n))
        turn = next((v for v in out[k][0] if v != turn), turn)
    return out


def sided_edge(pts, nrm, circle, ppm):
    """How straight sides compare with a circle for the map's edge along a circle found (px): {"seen": the share of the
    way round the edge shows, "sides": how many explain it best, "better": by how much they beat the circle (below 0,
    the circle wins), "rms_m": (off the circle, off the sides), "sided": whether they are taken}.

    The circle search asks only whether a circle passes near the edge, and choose_circles only whether drawing it
    beats drawing nothing: a ring with 9 or 12 straight sides passes both. Here, as in round_outline, both accounts
    are fitted to the edge and compared by the Bayesian information criterion, a circle costing 3 numbers, each slow
    wave bending it 2 more, and n sides 2n. A ragged edge is round unless the sides say much more than its raggedness
    could: round_outline asks whether a circle may be drawn where none was, and here one is about to be taken away,
    so doubt falls the other way (SIDED_GRAIN_M). No side, angle or number of them is expected, and equal ones are
    not preferred. Many sides on a ragged edge can't be told from a circle, and stay one."""
    P = seen_edge(pts, nrm, circle, ppm)
    ok = np.isfinite(P[:, 0])
    P, out = P[ok], {"seen": round(float(ok.mean()), 2), "sided": False}
    grains = len(P) * SIDED_STEP_M / SIDED_GRAIN_M
    if out["seen"] < SIDED_SEEN or grains < 8:
        return out

    def cost(rms, numbers):
        return 2 * grains * math.log(max(rms, 0.01 * ppm)) + numbers * math.log(grains)
    cx, cy, _ = fit_circle(P)
    a, d = np.arctan2(P[:, 1] - cy, P[:, 0] - cx), np.hypot(P[:, 0] - cx, P[:, 1] - cy)
    rounds = []
    for most in (1,) + SIDED_WAVES:
        M = np.stack([np.ones_like(a)] + [f(k * a) for k in range(1, most + 1) for f in (np.cos, np.sin)], 1)
        rms = float(np.sqrt(np.mean((d - M @ np.linalg.lstsq(M, d, rcond=None)[0]) ** 2)))
        rounds.append((cost(rms, 1 + 2 * most), rms))
    least = max(3, int(round(SIDED_GRAIN_M / SIDED_STEP_M)))    # a shorter side is one bump of a ragged edge
    sides = [(cost(rms, 2 * k), k, rms) for k, (_, rms) in _best_sides(P, SIDED_MAX, least).items()]
    if not sides:
        return out
    (c0, e0), (c1, k, e1) = min(rounds), min(sides)
    return dict(out, sides=k, better=round(c0 - c1, 1), rms_m=(round(e0 / ppm, 3), round(e1 / ppm, 3)),
                sided=c0 - c1 > SIDED_BETTER)


def on_sided(circle, straight, ppm, way=None):
    """Whether a circle (px) runs along one of the edges found to have straight sides (straight: (circle, which way the
    crop changes across it)), so that drawing it would make that edge round again: all of it within SNAP_M of the circle
    turned down there. way: which way the crop changes across this one, if known: a thin ring's other edge is
    another edge, however near."""
    return any(math.dist(circle[:2], q[:2]) + abs(circle[2] - q[2]) < SNAP_M * ppm and way in (None, w)
               for q, w in straight)


def drop_sided(flat, kept, found, ppm):
    """The circles kept (choose_circles) without those whose edge has straight sides (sided_edge): (kept, found, the
    edges turned down (on_sided), notes for the trace's info). found, too, loses every circle along such an edge, so that
    no later step takes one up as a ring's side or an outline's circle; the edge is then traced from its outline."""
    cs, _ = cv2.findContours(flat, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    if not kept or not cs:
        return kept, found, [], {}
    pts = edge_out(flat)(np.concatenate([c[:, 0, :] for c in cs]))
    nrm = mask_normals(flat)(pts)
    way = lambda q: _across(pts, nrm, q, ppm)[2]  # noqa: E731
    straight, told = [], {}
    for q in kept:
        j = sided_edge(pts, nrm, q, ppm)
        note = dict({k: v for k, v in j.items() if k != "sided"}, r=round(float(q[2]) / ppm, 2))
        if j["sided"]:
            straight.append((q, way(q)))
            told.setdefault("circles_sided", []).append(note)
        elif "sides" not in j:
            told.setdefault("circles_not_judged", []).append(note)
    if straight:
        found = [q for q in found if not on_sided(q, straight, ppm, way(q))]
        kept = [q for q in kept if any(q is k for k in found)]
    return kept, found, straight, told


RING_ARC_REACH = 120.0   # a thin ring's two edges, too little of the way round for circles, are a candidate for
                         # arcs if each goes this far round (find_circles)
RING_ARC_DEG = 15.0      # a thin ring the circle choice dropped is traced as arcs at most this long, each with
                         # its own radii: after correction such a ring is seldom quite round, and two circles
                         # leave no room for that on a ring 0.5 m wide (CIRCLE_COST_M)
RING_ARC_GAP_M = 0.3     # ... broken where no flattened crop shows across it for this long at least
RING_ARC_SLACK_M = 0.4   # ... its crop and edges read this far beyond the two circles found for it
RING_ARC_MIN_PTS = 5     # ... each radius the median of its edge points there, if this many; else of where
                         # the crop changes along rays across it
SIDE_REACH_M = 0.4         # a path runs along a circle if the circle is within this of its side ...
SIDE_SHARE = 0.7           # ... along this share of it, the map's edge showing there too; it is no straight path ...
SIDE_BETTER = 1.5          # ... if that edge lies this many times closer (rms) to the circle than to a straight line
RING_SIDE_FLAT = 0.3     # a pair of circles is a thin ring if the crop is flattened across it (RING_ARC_SLACK_M
                         # either side) along half of it at least, and along at most this share of circles
                         # 0.5 m outside and inside it


def thin_ring_pairs(flat, found, kept, ppm, rings=()):
    """Thin rings among the circles find_circles found and choose_circles dropped, and among the
    candidates it gave (rings): [(cx, cy, r_in, r_out)] (px) for each pair of dropped circles about one
    centre (0.5 m), between a pixel and a path's width (THIN_M) apart, and each candidate, with
    flattened crop between its edges and standing crop either side. Not where a kept circle already
    runs within the ring's band, nor twice for one ring."""
    dropped = sorted((c for c in found if not any(c is k for k in kept)), key=lambda c: -c[3])
    a = np.linspace(0, 2 * np.pi, 720, endpoint=False)
    h, w = flat.shape

    def at(cx, cy, rr):
        x = np.clip(np.round(cx + rr * np.cos(a)).astype(int), 0, w - 1)
        y = np.clip(np.round(cy + rr * np.sin(a)).astype(int), 0, h - 1)
        return flat[y, x].mean()
    def across(cx, cy, ri, ro):
        # share of rays across the band ring_arcs reads (RING_ARC_SLACK_M either side) with flattened crop
        rr = np.arange(max(ri - RING_ARC_SLACK_M * ppm, 1.0), ro + RING_ARC_SLACK_M * ppm, 0.5)
        x = np.clip(np.round(cx + rr[None] * np.cos(a)[:, None]).astype(int), 0, w - 1)
        y = np.clip(np.round(cy + rr[None] * np.sin(a)[:, None]).astype(int), 0, h - 1)
        return (flat[y, x] > 0).any(1).mean()

    def ring_ok(cx, cy, ri, ro):
        return (1.0 < ro - ri < THIN_M * ppm
                and not any(math.hypot(k[0] - cx, k[1] - cy) < 0.5 * ppm and ri - ppm < k[2] < ro + ppm for k in kept)
                and not any(math.hypot(o[0] - cx, o[1] - cy) < 0.5 * ppm and o[2] < ro and ri < o[3] for o in out)
                and across(cx, cy, ri, ro) >= 0.5 and at(cx, cy, ro + 0.5 * ppm) <= RING_SIDE_FLAT
                and at(cx, cy, ri - 0.5 * ppm) <= RING_SIDE_FLAT)
    used, out = set(), []
    for i, p in enumerate(dropped):
        for j, q in enumerate(dropped):
            if j <= i or i in used or j in used or math.hypot(p[0] - q[0], p[1] - q[1]) > 0.5 * ppm:
                continue
            ri, ro = sorted((p[2], q[2]))
            cx, cy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            if ring_ok(cx, cy, ri, ro):
                used |= {i, j}
                out.append((cx, cy, ri, ro))
    for ring in rings:
        if ring_ok(*ring):
            out.append(tuple(ring))
    return out


def ring_arcs(flat, ring, ppm):
    """A thin ring (cx, cy, r_in, r_out px, from thin_ring_pairs) as the arcs the map shows of it:
    [(cx, cy, r_in, r_out, t0, t1)] (px, radians, anticlockwise in the px frame from t0 to t1). Rays
    across the ring (about a pixel apart along it) show where it is flattened; it is broken where it is
    not for RING_ARC_GAP_M or more, and each stretch is cut into pieces of RING_ARC_DEG at most. Each
    piece's radii are measured on its own: the median of its inner and outer edge points (edge_out,
    the crop changing the right way across them, mask_normals) about the ring's centre."""
    cx, cy, ri, ro = ring
    h, w = flat.shape
    slack = RING_ARC_SLACK_M * ppm
    lo, hi = max(ri - slack, 1.0), ro + slack
    n = max(360, int(2 * math.pi * (ri + ro) / 2))
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    rr = np.arange(lo, hi, 0.5)
    X = np.clip(np.round(cx + rr[None] * np.cos(t)[:, None]).astype(int), 0, w - 1)
    Y = np.clip(np.round(cy + rr[None] * np.sin(t)[:, None]).astype(int), 0, h - 1)
    on = flat[Y, X] > 0                                 # rays x radii
    present = on.any(1)
    if present.all() or not present.any():
        runs = [(0, n)] if present.all() else []
    else:
        # runs of present rays; a run of absent rays shorter than RING_ARC_GAP_M (a pixel or two at 10 px
        # per metre: the map's own noise across a ring a few pixels wide) does not break the ring
        gap = max(1, int(math.ceil(RING_ARC_GAP_M * ppm / (2 * math.pi * (ri + ro) / 2 / n))))
        k0 = int(np.argmin(present))                    # start the walk on an absent ray
        runs, start, absent = [], None, 0
        for m in range(n + 1):
            k = (k0 + m) % n
            if m < n and present[k]:
                if start is None:
                    start = k0 + m
                absent = 0
            else:
                absent += 1
                if start is not None and (absent >= gap or m == n):
                    runs.append((start, k0 + m - absent + 1))
                    start = None
    cs, _ = cv2.findContours(flat, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    pts = np.concatenate([c[:, 0, :] for c in cs]).astype(np.float64) if cs else np.zeros((0, 2))
    pts = edge_out(flat)(pts)
    side = _edge_side(pts, mask_normals(flat)(pts), cx, cy)
    d = np.hypot(pts[:, 0] - cx, pts[:, 1] - cy)
    ang = np.arctan2(pts[:, 1] - cy, pts[:, 0] - cx) % (2 * np.pi)
    near = (d > lo) & (d < hi)
    out = []
    for a, b in runs:
        pieces = max(1, int(math.ceil((b - a) / n * 360 / RING_ARC_DEG)))
        for e in range(pieces):
            k1, k2 = a + (b - a) * e // pieces, a + (b - a) * (e + 1) // pieces
            if k2 <= k1:
                continue
            t0, t1 = 2 * np.pi * k1 / n, 2 * np.pi * k2 / n
            inside_piece = near & ((ang - t0) % (2 * np.pi) < (t1 - t0))
            radii = []
            for sd, end in ((1, 0), (-1, -1)):          # inner edge: flattened outside; outer: inside
                sel = inside_piece & (side == sd)
                if sel.sum() >= RING_ARC_MIN_PTS:
                    radii.append(float(np.median(d[sel])))
                else:
                    ks = np.arange(k1, k2) % n
                    ends = [rr[np.nonzero(on[k])[0][end]] for k in ks if on[k].any()]
                    radii.append(float(np.median(ends)) + (-0.5 if end == 0 else 0.5) if ends else None)
            if None in radii or radii[1] - radii[0] < 1.0:
                continue
            out.append((cx, cy, radii[0], radii[1], t0, t1))
    return out


def round_sided(paths, flat, circles, ppm):
    """(the paths whose sides are straight, how many were not): a strip of flattened crop between a circle
    and something else, such as CC-2020-GB-0007's between a standing ring and the bases of twelve
    triangles, is found as straight paths end to end, which gives the circle false corners.

    circles: those the search found and choose_circles had no use for, as crop on both sides was painted
    alike. The paths running along one (the circle within SIDE_REACH_M of their side, and the map's edge
    showing there, along SIDE_SHARE of their length) are judged together: they are dropped if that edge lies
    SIDE_BETTER times closer to the circle than to straight lines, one fitted to each path's part of it. The
    crop is then traced from its outline, with any path running along half its length there: it would cut
    across the round edge. Nothing is made round here, and a ring with straight sides keeps
    its paths."""
    if not circles or not paths:
        return paths, 0
    cs, _ = cv2.findContours(flat, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    pts = edge_out(flat)(np.concatenate([c[:, 0, :] for c in cs]).astype(np.float64)) if cs else np.zeros((0, 2))
    turn = lambda v: (v + math.pi) % (2 * math.pi) - math.pi  # noqa: E731
    bent = set()
    for cx, cy, r in (c[:3] for c in circles):
        o = np.array([cx, cy])
        d = np.hypot(*(pts - o).T)
        near = np.abs(d - r) < SIDE_REACH_M * ppm
        E, dE = pts[near], d[near] - r
        ang = np.arctan2(E[:, 1] - cy, E[:, 0] - cx)
        along, part, straight, curved = [], [], 0.0, 0.0
        for i, (p, q, w) in enumerate(paths):
            a, b = np.asarray(p, float), np.asarray(q, float)
            ta, tb = (math.atan2(v[1] - cy, v[0] - cx) for v in (a, b))
            half, mid = abs(turn(tb - ta)) / 2, ta + turn(tb - ta) / 2
            on = np.abs(turn(ang - mid)) < half
            s = np.linspace(0, 1, max(8, int(np.hypot(*(b - a)) / 2)))[:, None]
            off = np.abs(np.hypot(*(a + s * (b - a) - o).T) - r)
            if on.sum() < 8:
                continue
            shows = np.histogram(turn(ang[on] - mid), bins=max(4, int(2 * half * r / 3)), range=(-half, half))[0] > 0
            share = min((off < w / 2 + SIDE_REACH_M * ppm).mean(), shows.mean())
            if share >= 0.5:
                part.append(i)
            if share < SIDE_SHARE:
                continue
            e = E[on] - E[on].mean(0)
            straight += float(((e @ np.linalg.svd(e, full_matrices=False)[2][1]) ** 2).sum())
            curved += float((dE[on] ** 2).sum())
            along.append(i)
        if along and curved * SIDE_BETTER ** 2 < straight:
            bent.update(part)
    return [p for i, p in enumerate(paths) if i not in bent], len(bent)


def paint_arcs(shape, arcs):
    """The arcs (px, from ring_arcs) painted flattened on an empty map of this shape."""
    m = np.zeros(shape, np.uint8)
    for cx, cy, ri, ro, t0, t1 in arcs:
        t = np.linspace(t0, t1, max(8, int(math.degrees(t1 - t0))))
        P = [(cx + r * math.cos(a), cy + r * math.sin(a)) for r, ts in ((ro, t), (ri, t[::-1])) for a in ts]
        cv2.fillPoly(m, [np.round(np.array(P) * 16).astype(np.int32)], 1, cv2.LINE_8, 4)
    return m


# ---------------------------------------------------------------- small discs

DISC_R_M = (1.3, 4.0)   # a small flattened disc, radius between these (a smaller one is where paths up to
                        # THIN_M wide cross: CC-2020-GB-0005's and -0023's joins read 1.0-1.2 m), ...
DISC_R_FREE_M = 0.8     # ... or down to this where its rim shows nearly all round (DISC_ROUND) and stands clear
DISC_ROUND = 0.85       # of everything (DISC_OUT): CC-2022-GB-0012's eight in a standing band, r 1.2-1.4 m; a join
                        # of paths has paths leaving its rim
                        # (and clear of the wheel tracks: CC-2020-GB-0023's walls cut by one left a round 1.0 m)
DISC_RMS_M = 0.15       # ... its free edge (not on a circle already painted) within this of a circle ...
DISC_FREE = 0.35        # ... that edge going at least this share of the way round ...
DISC_FIT = 0.6          # ... a circle fitted to it if it goes this share round, else the largest disc that fits
DISC_CLEAR_M = 0.5      # ... fitted to, and read on, its edge this far from painted crop at least
DISC_OUT = 0.8          # ... and its rim, where it can be read (not painted, inside the traced disc), standing
                        # 0.3 m outside along this share of it at least ...
DISC_OUT_PART = 0.55    # ... or this share where less than DISC_FIT of it shows: a disc on a ring, where the map
                        # rounds the corners each side of the join (CC-2020-GB-0005's twelve read 0.62-0.89;
                        # points between walls read 0.3-0.36)
DISC_ON = 0.25          # ... and only for a disc with this share of its rim on painted crop
DISC_OFF = 1.2          # ... and its far rim this many radii from painted crop (CC-2020-GB-0005's: about 1.4)
DISC_IN = 0.6           # ... and flattened 0.3 m inside along this share (where a disc overlaps a ring, the cap
                        # past the ring's far edge can read standing)


def _seg_dist(p, a, b):
    """Distance from point p to segment a-b (px)."""
    p, a, b = (np.asarray(v, float) for v in (p, a, b))
    ab = b - a
    t = float(np.clip((p - a) @ ab / max(float(ab @ ab), 1e-9), 0, 1))
    return float(np.hypot(*(p - a - t * ab)))


def small_discs(flat, painted, ppm, inside, tracks=()):
    """Small flattened discs [(cx, cy, r) px] the circle search leaves: a disc sitting on a ring (twelve on
    CC-2020-GB-0005's outer ring) merges with it into one outline, whose edge points go to the ring, so
    no circle is found for it and the half the ring doesn't cover is traced as an area.

    Each candidate is a peak of the flattened crop's distance from standing crop (the centre of the
    largest disc that fits there), DISC_R_M; a circle is fitted to the map's edge near it that isn't
    on painted crop, trimmed twice to the points within 0.3 m. It is kept if that edge lies on it
    (DISC_RMS_M) round at least DISC_FREE of it (where less than DISC_FIT shows, the fit is loose,
    and the disc is taken as the largest that fits: the peak, and its distance to that edge), and its rim, wherever it isn't painted, is an edge
    nearly all the way (DISC_OUT, DISC_IN): the corners of triangles and the joins of paths have a largest
    disc too, but their crop doesn't fall away round it. Strongest first; a disc's area takes no other."""
    F = ((flat == 1) & (inside > 0)).astype(np.uint8)
    if F.sum() == 0:
        return []
    h, w = F.shape
    dt = cv2.distanceTransform(F, cv2.DIST_L2, 5)
    k = max(3, int(round(1.0 * ppm)) | 1)
    peak = (dt == cv2.dilate(dt, np.ones((k, k), np.uint8))) & (dt >= 0.8 * DISC_R_FREE_M * ppm) \
        & (dt <= DISC_R_M[1] * ppm)
    ys, xs = np.nonzero(peak)
    order = np.argsort(-dt[ys, xs])
    edge = F & ~cv2.erode(F, np.ones((3, 3), np.uint8)).astype(bool)
    # the edge where a disc joins a ring is widened in the map: fit away from painted crop's edge (inside a
    # circle painted whole, as CC-2022-GB-0012's outline is, what is standing is still to be explained)
    kp = max(3, int(round(DISC_CLEAR_M * ppm)) * 2 + 1)
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kp, kp))
    near_painted = (cv2.dilate(painted.astype(np.uint8), ker) > 0) & (cv2.dilate((painted == 0).astype(np.uint8), ker) > 0)
    from_painted = cv2.distanceTransform((painted == 0).astype(np.uint8), cv2.DIST_L2, 5)
    free = edge & ~near_painted \
        & (cv2.erode((inside > 0).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)    # not where the map ends
    fy, fx = np.nonzero(free)
    fpts = edge_out(F)(np.stack([fx, fy], 1))
    outline = on_outline(F, np.stack([fx, fy], 1))
    taken = np.zeros_like(F)
    out = []
    a = np.linspace(0, 2 * math.pi, 72, endpoint=False)
    for i in order[:3000]:
        x0, y0 = float(xs[i]), float(ys[i])
        if taken[ys[i], xs[i]]:
            continue
        rho = float(dt[ys[i], xs[i]])
        d = np.hypot(fpts[:, 0] - x0, fpts[:, 1] - y0)
        near = (d > 0.5 * rho) & (d < rho + 0.8 * ppm)
        P, rim = fpts[near], outline[near]
        if len(P) < 12:
            continue
        cx, cy, r = fit_circle(P)
        for _ in range(2):
            near = np.abs(np.hypot(P[:, 0] - cx, P[:, 1] - cy) - r) < 0.3 * ppm
            if near.sum() < 12:
                break
            P, rim = P[near], rim[near]
            cx, cy, r = fit_circle(P)
        if not DISC_R_FREE_M * ppm <= r <= DISC_R_M[1] * ppm or math.hypot(cx - x0, cy - y0) > 0.5 * r:
            continue
        small = r < DISC_R_M[0] * ppm
        if small and any(_seg_dist((cx, cy), a, b) < r + TRACK_HALF_M * ppm for a, b in tracks):
            continue                        # where a wheel track cuts walls off, what is left can look round
        res = np.abs(np.hypot(P[:, 0] - cx, P[:, 1] - cy) - r)
        if float(np.sqrt((res ** 2).mean())) > DISC_RMS_M * ppm:
            continue
        ang = np.unique(np.floor((np.arctan2(P[:, 1] - cy, P[:, 0] - cx) + math.pi) / (2 * math.pi) * 72).astype(int))
        if len(ang) < (DISC_ROUND if small else DISC_FREE) * 72:
            continue
        out_min = DISC_OUT
        size = fit_circle(P[rim]) if rim.sum() >= 12 else (cx, cy, r)
        if len(ang) < DISC_FIT * 72:
            # too little of the rim to fit a circle to: the largest disc that fits there, about the peak
            near = np.abs(d - rho) < 0.3 * ppm
            P0, rim = fpts[near], outline[near]
            if len(P0) < 12:
                continue
            cx, cy, r = x0, y0, float(np.median(np.hypot(P0[:, 0] - x0, P0[:, 1] - y0)))
            size = (cx, cy, float(np.median(np.hypot(P0[rim, 0] - x0, P0[rim, 1] - y0))) if rim.sum() >= 12 else r)
            out_min = DISC_OUT_PART
            # ... which is for a disc whose rim is hidden by a circle it sits on, not a corner whose rim is
            # just ragged
            xr = np.clip(np.round(cx + (r + 0.3 * ppm) * np.cos(a)).astype(int), 0, w - 1)
            yr = np.clip(np.round(cy + (r + 0.3 * ppm) * np.sin(a)).astype(int), 0, h - 1)
            if near_painted[yr, xr].mean() < DISC_ON:
                continue
            # ... and that reaches out from it by more than its radius (not a stretch of a ring the map
            # shows wider than it is)
            if from_painted[int(round(cy)), int(round(cx))] + r < DISC_OFF * r:
                continue
        xin = np.clip(np.round(cx + (r - 0.3 * ppm) * np.cos(a)).astype(int), 0, w - 1)
        yin = np.clip(np.round(cy + (r - 0.3 * ppm) * np.sin(a)).astype(int), 0, h - 1)
        xo = np.clip(np.round(cx + (r + 0.3 * ppm) * np.cos(a)).astype(int), 0, w - 1)
        yo = np.clip(np.round(cy + (r + 0.3 * ppm) * np.sin(a)).astype(int), 0, h - 1)
        # read only where the rim is clear of painted crop (DISC_CLEAR_M: the map rounds the corner
        # where a disc meets a ring) and inside the traced disc (a disc sitting on the outermost ring
        # is cut in half where the map ends)
        open_ = ~near_painted[yo, xo] & (inside[yo, xo] > 0) & (inside[yin, xin] > 0)
        if open_.sum() < DISC_FREE * 72:
            continue
        if float((F[yo, xo] == 0)[open_].mean()) < out_min or float((F[yin, xin] == 1)[open_].mean()) < DISC_IN:
            continue
        out.append(size)
        cv2.circle(taken, (int(round(cx)), int(round(cy))), int(round(r + 0.5 * ppm)), 1, -1)
    return out


LARGE_RHO_M = 3.0       # a large flattened disc: the largest disc that fits in the flattened crop (holes under
                        # LARGE_CLOSE_M closed) is at least this wide; a smaller six- or eight-sided area is within
                        # the edge's raggedness of a circle (CC-2020-GB-0023's centre: 2.6 m), so no test below
                        # can tell them apart
LARGE_CLOSE_M = 0.6
LARGE_TOL_M = 0.35      # its edge points within this of a circle (a laid disc's edge is ragged: CC-2021-GB-0007's
                        # read 0.17-0.20 m rms) ...
LARGE_COVER = 0.7       # ... going at least this share of the way round (where discs touch, the rest is the join;
                        # CC-2021-GB-0007's: 0.83-0.94) ...
LARGE_CORNERS_M = 0.25  # ... with no corners: the edge's distance from the circle has no harmonic 3-12 bigger than
                        # this (a regular polygon's corners show at the harmonic of its number of sides; a ragged
                        # circle's raggedness at none: CC-2021-GB-0007's largest 0.10-0.23 m) ...
LARGE_FILL = 0.85       # ... and flattened over this share of the disc 0.5 m in from its rim
LARGE_TRIES = 600
LARGE_RIM_M = 1.0       # what is left, flattened or standing, wholly within this of a large disc's rim is its
                        # raggedness: dropped (leftover_pieces) ...
LARGE_SPECK_M2 = 3.0    # ... as is anything smaller than this in a large disc or touching its rim: a hole in its
                        # lay or a spike of its edge (CC-2021-GB-0007's: 0.5-2.9 m2; a small circle beside one
                        # of r 1.1 m is 3.8 m2)


def large_discs(flat, painted, ppm, inside, seed=0):
    """Large flattened discs [(cx, cy, r) px] the circle search misses: discs laid with a ragged edge (the
    circle search takes edge points within about 0.12 m), or touching one another so that their edges are
    one outline, which a circle fitted to all of it does not follow (CC-2021-GB-0007's eight).

    About each peak of the flattened crop's distance from standing crop (LARGE_RHO_M at least), a circle
    is found among the map's edge points near it that aren't on painted crop, as the one with edge points
    within LARGE_TOL_M of it round most of it (points from a disc it touches lie off it), and refitted to
    those. It is kept if they go LARGE_COVER of the way round, show no corners (LARGE_CORNERS_M), and the
    disc is flattened (LARGE_FILL). Strongest first; a disc's area takes no other."""
    rng = np.random.default_rng(seed)
    F = ((flat == 1) & (inside > 0)).astype(np.uint8)
    h, w = F.shape
    kc = int(round(LARGE_CLOSE_M * ppm)) | 1
    Fc = (cv2.morphologyEx(F, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kc, kc)))
          & (inside > 0)).astype(np.uint8)
    dt = cv2.distanceTransform(Fc, cv2.DIST_L2, 5)
    k = max(3, int(round(1.0 * ppm)) | 1)
    peak = (dt == cv2.dilate(dt, np.ones((k, k), np.uint8))) & (dt >= LARGE_RHO_M * ppm)
    ys, xs = np.nonzero(peak)
    if not len(ys):
        return []
    edge = F & ~cv2.erode(F, np.ones((3, 3), np.uint8)).astype(bool)
    kp = max(3, int(round(DISC_CLEAR_M * ppm)) * 2 + 1)
    near_painted = cv2.dilate(painted.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kp, kp))) > 0
    free = edge & ~near_painted & (cv2.erode((inside > 0).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
    fy, fx = np.nonzero(free)
    fpts = edge_out(F)(np.stack([fx, fy], 1))
    outline = on_outline(F, np.stack([fx, fy], 1))
    tol = LARGE_TOL_M * ppm
    taken = np.zeros_like(F)
    out = []

    def bins(P, cx, cy, n=72):
        return (np.floor((np.arctan2(P[:, 1] - cy, P[:, 0] - cx) + math.pi) / (2 * math.pi) * n).astype(int)) % n
    for i in np.argsort(-dt[ys, xs]):
        x0, y0, rho = float(xs[i]), float(ys[i]), float(dt[ys[i], xs[i]])
        if taken[ys[i], xs[i]] or painted[ys[i], xs[i]]:
            continue
        d = np.hypot(fpts[:, 0] - x0, fpts[:, 1] - y0)
        near = (d > 0.6 * rho) & (d < 2.0 * rho + 1.0 * ppm)
        P, rim = fpts[near], outline[near]
        if len(P) < 30:
            continue
        best = None
        for _ in range(LARGE_TRIES):
            cx, cy, r = fit_circle(P[rng.choice(len(P), 3, replace=False)])
            if not 0.8 * rho <= r <= 2.0 * rho or math.hypot(cx - x0, cy - y0) > 0.6 * rho:
                continue
            inl = np.abs(np.hypot(P[:, 0] - cx, P[:, 1] - cy) - r) < tol
            score = (len(np.unique(bins(P[inl], cx, cy))), int(inl.sum()))
            if best is None or score > best[0]:
                best = (score, cx, cy, r)
        if best is None:
            continue
        _, cx, cy, r = best
        for _ in range(3):
            inl = np.abs(np.hypot(P[:, 0] - cx, P[:, 1] - cy) - r) < tol
            if inl.sum() < 12:
                break
            cx, cy, r = fit_circle(P[inl])
        inl = np.abs(np.hypot(P[:, 0] - cx, P[:, 1] - cy) - r) < tol
        if len(np.unique(bins(P[inl], cx, cy))) < LARGE_COVER * 72:
            continue
        # corners: the edge's distance from the circle, a median per 5 degrees, read a little wider than the
        # inliers so that a polygon's corners are in it
        W = P[np.abs(np.hypot(P[:, 0] - cx, P[:, 1] - cy) - r) < 0.8 * ppm]
        res = np.hypot(W[:, 0] - cx, W[:, 1] - cy) - r
        b = bins(W, cx, cy)
        th, mv = [], []
        for j in range(72):
            if (b == j).sum() >= 2:
                th.append((j + 0.5) / 72 * 2 * math.pi)
                mv.append(float(np.median(res[b == j])))
        th, mv = np.array(th), np.array(mv)
        if max(2 * abs(np.mean(mv * np.exp(-1j * n * th))) for n in range(3, 13)) > LARGE_CORNERS_M * ppm:
            continue
        x1, x2 = max(0, int(cx - r)), min(w, int(cx + r) + 1)
        y1, y2 = max(0, int(cy - r)), min(h, int(cy + r) + 1)
        yy, xx = np.mgrid[y1:y2, x1:x2]
        disc = np.hypot(xx - cx, yy - cy) < r - 0.5 * ppm
        if not disc.any() or Fc[y1:y2, x1:x2][disc].mean() < LARGE_FILL:
            continue
        out.append(fit_circle(P[inl & rim]) if (inl & rim).sum() >= 12 else (cx, cy, r))
        cv2.circle(taken, (int(round(cx)), int(round(cy))), int(round(r + 0.5 * ppm)), 1, -1)
    return out


# ---------------------------------------------------------------- thin paths

THIN_M = 1.3          # flattened crop narrower than this, standing both sides, is a path: a centre line and a width
PATH_MIN_M = 2.0      # ... at least this long
PATH_EVEN = 0.45      # ... and about as wide all along it (middle 80% of its widths within this share of the
                      # median, and 2.5 px for the widths' rounding to pixels): a triangle's narrow tip widens
                      # steadily, and is left to the areas
ALONE_MIN_M = 6.0     # a path that meets no ring and no other path is one too if it is at least this long ...
ALONE_LAID = 0.8      # ... the map has flattened crop along this share of it (that crop is drawn whatever happens, and left
                      # to the areas it comes out as a ragged outline), ...
ALONE_BOW_M = 0.15    # ... its centre line bows no further than this off straight, and it does not run from one wide area
                      # to another: the pieces of a ring between the spokes of CC-2020-GB-0007 bow 0.3 m
ALONE_STRAY_M = 0.17  # ... the middle of that crop strays no further than this from the line (rms): a trail visitors trod swings from
                      # side to side of it (0.18-0.35 m); of true paths in the roughest crop, 95% stay within it
ALONE_SWELL_M = 0.26  # ... and nowhere, over 1.2 m along it, does the crop reach this much past both its edges on average:
                      # something else is there (a small disc on the path), and one straight path would hide it
SWELL_WIDE_M = 1.6    # crop reaching this far to one side near a path's end is a wide area it runs into, not a small disc
JOIN_M = 3.5          # two pieces on one line, this far apart at most, are one path if the photo shows it between
JOIN_RIDGE = 0.35     # ... the crop there standing out from both sides by this share of how much the
                      # pieces themselves do


def _skeleton(mask):
    from skimage.morphology import skeletonize
    return skeletonize(mask.astype(bool))


def _ridge(c, p, q, w, ppm, step=None):
    """How far the map stands out along p->q (px) from either side of it, w/2 + 0.6 m off: per sample."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    L = float(np.hypot(*(q - p)))
    if L < 1:
        return np.zeros(0)
    u = (q - p) / L
    n = np.array([-u[1], u[0]])
    t = np.arange(0, L, step or max(1.0, 0.1 * ppm))
    mid = p + t[:, None] * u
    off = (w / 2 + 0.6 * ppm) * n
    h, w_ = c.shape

    def at(pts):
        x = np.clip(np.round(pts[:, 0]).astype(int), 0, w_ - 1)
        y = np.clip(np.round(pts[:, 1]).astype(int), 0, h - 1)
        return c[y, x]
    return at(mid) - 0.5 * (at(mid + off) + at(mid - off))


def _beside(painted, p, q, off):
    """The share of p->q with painted crop (a circle's band) within off of it, on either side."""
    L = float(np.hypot(*(q - p)))
    u = (q - p) / max(L, 1e-9)
    n = np.array([-u[1], u[0]])
    h, w = painted.shape
    hit = []
    for t in np.linspace(0, L, max(2, int(L))):
        x = p + t * u
        near = False
        for s in (off, -off, 0.5 * off, -0.5 * off):
            y = x + s * n
            xi, yi = int(round(y[0])), int(round(y[1]))
            if 0 <= xi < w and 0 <= yi < h and painted[yi, xi]:
                near = True
                break
        hit.append(near)
    return float(np.mean(hit))


def thin_paths(c, flat, painted, ppm, inside, alone=False):
    """Straight paths [(p, q, width px)] in what the circles leave unexplained, joined across breaks.

    The map loses a path narrower than a metre or so in places (it is a few pixels wide, and the
    photo's colour is coarser still), so a wall between blocks comes out in pieces; as outlines those
    pieces are ragged areas with gaps. Here the flattened crop narrower than THIN_M is thinned to its
    centre lines, straight runs are found on them, and runs on one line are joined where the gap is
    short and the map, read across it, still stands out as a path does (JOIN_RIDGE): a path is one
    continuous line where the photo shows it. Nothing about angles or spacing is assumed."""
    cand = ((flat == 1) & (painted == 0) & (inside > 0)).astype(np.uint8)
    if cand.sum() == 0:
        return []
    dt = cv2.distanceTransform(cand, cv2.DIST_L2, 5)
    sk = _skeleton(cand) & (2 * dt <= THIN_M * ppm) & (dt > 0)
    # the centre line of a path a few pixels wide wanders a pixel or two: thicken it before the search
    skd = cv2.dilate(sk.astype(np.uint8), np.ones((3, 3), np.uint8))
    segs = cv2.HoughLinesP(skd * 255, 1, np.pi / 180, max(5, int(1.0 * ppm)),
                           minLineLength=max(5, int(1.2 * ppm)), maxLineGap=max(2, int(0.8 * ppm)))
    if segs is None:
        return []
    ys, xs = np.nonzero(sk)
    skp = np.stack([xs, ys], 1).astype(np.float64)
    free = np.ones(len(skp), bool)          # centre-line pixels no accepted path has claimed
    near = 0.35 * ppm
    runs = [(np.array(sg[:2], float), np.array(sg[2:], float)) for sg in np.asarray(segs).reshape(-1, 4)]
    runs.sort(key=lambda r: -np.hypot(*(r[1] - r[0])))
    out, lone = [], []
    # one path at a time, longest run first; each claims the centre-line pixels along it, so a wall
    # the search found at several nearby angles comes out once
    for a, b in runs:
        L0 = float(np.hypot(*(b - a)))
        u = (b - a) / max(L0, 1e-9)
        n = np.array([-u[1], u[0]])
        t = (skp - a) @ u
        k = free & (np.abs((skp - a) @ n) < near) & (t > -0.2 * L0) & (t < 1.2 * L0)
        if k.sum() < 0.5 * L0:
            continue
        m = skp[k].mean(0)
        _, _, vt = np.linalg.svd(skp[k] - m, full_matrices=False)
        u = vt[0]
        n = np.array([-u[1], u[0]])
        on_idx = np.nonzero(free & (np.abs((skp - m) @ n) < near))[0]
        if len(on_idx) < PATH_MIN_M * ppm * 0.5:
            continue
        tt = (skp[on_idx] - m) @ u
        order = np.argsort(tt)
        on_idx, tt = on_idx[order], tt[order]
        # pieces: runs of centre-line pixels with no gap over 0.4 m
        breaks = np.nonzero(np.diff(tt) > 0.4 * ppm)[0]
        pieces = [(i, j) for i, j in zip(np.r_[0, breaks + 1], np.r_[breaks, len(tt) - 1])
                  if tt[j] - tt[i] >= 0.6 * ppm]
        if not pieces:
            continue

        bounds = np.array([tt[i] for i, _ in pieces] + [tt[j] for _, j in pieces])

        def width_of(i, j):
            # the centre line tapers to a point where the map breaks off: leave the last 0.4 m out
            idx = np.arange(i, j + 1)
            keep = np.min(np.abs(tt[idx][:, None] - bounds[None, :]), 1) > 0.4 * ppm
            if keep.sum() >= 5:
                idx = idx[keep]
            q = skp[on_idx[idx]].astype(int)
            return 2 * dt[q[:, 1], q[:, 0]] + 1
        wmed = float(np.median(np.concatenate([width_of(i, j) for i, j in pieces])))
        ref = float(np.median([np.median(_ridge(c, m + tt[i] * u, m + tt[j] * u, wmed, ppm)) for i, j in pieces]))
        # join across breaks the map, read across them, shows as path
        joined = [list(pieces[0])]
        for i, j in pieces[1:]:
            gap = tt[i] - tt[joined[-1][1]]
            if gap <= JOIN_M * ppm and ref > 0:
                r = _ridge(c, m + tt[joined[-1][1]] * u, m + tt[i] * u, wmed, ppm)
                if len(r) and float(np.median(r)) > JOIN_RIDGE * ref:
                    joined[-1][1] = j
                    continue
            joined.append([i, j])
        for i, j in joined:
            t0, t1 = tt[i], tt[j]
            if t1 - t0 < PATH_MIN_M * ppm:
                continue
            w = width_of(i, j)
            if len(w) < 5:
                continue
            lo, mid, hi = np.percentile(w, [10, 50, 90])
            if (hi - lo) > PATH_EVEN * mid + 2.5 or mid > THIN_M * ppm or (t1 - t0) < 2 * mid:
                continue
            if _beside(painted, m + t0 * u, m + t1 * u, mid / 2 + 0.4 * ppm) > 0.5:
                continue                    # a sliver along a ring's edge the circle leaves, not a path
            out.append((m + t0 * u, m + t1 * u, float(mid), ref))
            lone.append(alone and t1 - t0 >= ALONE_MIN_M * ppm and _laid_along(cand, m + t0 * u, m + t1 * u) >= ALONE_LAID
                        and _bow(tt[i:j + 1], (skp[on_idx[i:j + 1]] - m) @ n) <= ALONE_BOW_M * ppm)
            free[on_idx[i:j + 1]] = False
    return extend_ends(c, out, painted, cand & (2 * dt > THIN_M * ppm), ppm, flat=(flat == 1) & (inside > 0),
                       alone=lone)


# ---------------------------------------------------------------- curved paths

BEND_SPUR_M = 0.8       # a side branch of a centre line shorter than this is the path's ragged edge: cut off
BEND_PART_M = 1.2       # a stretch between two junctions shorter than this belongs to a crossing, and is not followed
BEND_CUT_M = 0.4        # ... and the last of a stretch, this far, is drawn aside into what it meets: left out
BEND_CLEAR_M = 0.7      # no centre line is read this close to a circle or ring already drawn: it is the ring's edge, or turns along it
BEND_WIDER = 1.8        # two stretches of one line are not this many times as wide as each other
BEND_CORNER_DEG = 45.0  # a centre line turning this much within BEND_SPUR_M either way of a point has a corner there: cut
BEND_TURN_DEG = 40.0    # two stretches may be one line if each points at the other within this ...
BEND_READ_M = 4.0       # ... and one arc fits the last of both, this far back, ...
BEND_LINK_M = 0.10      # ... within this (rms), across flattened crop or where the photo shows the path between (JOIN_M, JOIN_RIDGE)
BEND_STEP_M = 0.25      # a line is read at places this far apart
BEND_NODE_M = 1.0       # ... and may change from one straight piece or arc to the next at places this far apart
BEND_PIECE_M = 3.0      # ... a straight piece at least this long, and no more arcs than one for each this many metres
BEND_GRAIN_M = 1.0      # a centre line strays independently of itself this far on
BEND_SD_M = 0.05        # ... by this much at least, or by what it strays from a smooth line within a few metres
BEND_PRICE = 3.0        # every number a line takes costs this much (as chi squared), straight pieces and arcs alike
BEND_BETTER = 6.0       # arcs must beat straight pieces by this much: straight paths came to 1.4 at most on the photos tried, true curves to 11 as a rule
BEND_MIN_M = 8.0        # a curve is at least this long, ...
BEND_STRAY_M = 0.07     # ... its centre line within this of the arcs (rms): real petals keep within 0.05, trodden trails swing 0.06 to 0.17
BEND_R_M = 5.0          # ... and none of its arcs of a smaller radius: a line that turns so tightly has run on into a trail or a side path
BEND_WIDE = 2.0         # a line that runs at both ends into crop this many times THIN_M wide which no circle explains is part of
BEND_WIDE_M = 1.5       # ... (looked for this far round an end) that area's edge, a rim between two blades: left to its outline
BEND_RING_DEG = 300.0   # a line this far round one circle is a ring: left to the steps that find rings
BEND_TOLD = 0.8         # a line is told by others that lie along this share of it, ...
BEND_TOLD_M = 0.4       # ... within this of its middle
BEND_FLAT_R_M = 1000.0  # an arc straighter than this is drawn on a circle of this radius (it bows 5 cm in 20 m)


def _prune(sk, ppm):
    """The centre lines sk without the short side branches a ragged edge gives them (BEND_SPUR_M)."""
    sk = sk.astype(np.uint8)
    around = np.ones((3, 3), np.uint8)
    for _ in range(2):
        nb = cv2.filter2D(sk, -1, np.ones((3, 3), np.float32), borderType=cv2.BORDER_CONSTANT) - sk
        knots = cv2.dilate(((sk > 0) & (nb >= 3)).astype(np.uint8), around)
        ends = (sk > 0) & (nb == 1)
        n, lab, st, _ = cv2.connectedComponentsWithStats(sk & (1 - knots), connectivity=8)
        at_knot = np.zeros(n, bool)
        at_knot[np.unique(lab[cv2.dilate(knots, around) > 0])] = True
        at_end = np.zeros(n, bool)
        at_end[np.unique(lab[ends])] = True
        cut = at_knot & at_end & (st[:, cv2.CC_STAT_AREA] < BEND_SPUR_M * ppm)
        cut[0] = False
        if not cut.any():
            break
        sk = _skeleton(sk & ~cut[lab]).astype(np.uint8)
    return sk > 0


def _cut_corners(chain, ppm):
    """A stretch of centre line cut where it turns sharply (BEND_CORNER_DEG): where two lines meet it may run from one into the other."""
    k = max(2, int(BEND_SPUR_M * ppm))
    if len(chain) <= 2 * k:
        return [chain]
    a, b = chain[k:-k] - chain[:-2 * k], chain[2 * k:] - chain[k:-k]
    turn = np.degrees(np.abs(np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1))))
    out = []
    while len(turn) and turn.max() > BEND_CORNER_DEG:
        at = int(np.argmax(turn))
        turn[max(0, at - k):at + k + 1] = 0
        out.append(at + k)
    cuts = [0] + sorted(out) + [len(chain)]
    return [chain[p:q] for p, q in zip(cuts, cuts[1:])]


def _followed(chains, widths, c, flat, ppm):
    """The stretches of centre line (px points in order) that run on into each other, as one: [points]. Two are one line where
    each points at the other, one arc fits the ends of both (a straight line is one too), they are about as wide (widths, px),
    and there is flattened crop between, or the map stands out there as a path does. Each end is joined to one other, the best
    fits first."""
    ends = []
    for i, q in enumerate(chains):
        k = min(len(q) - 1, max(3, int(1.5 * ppm)))
        for e, p in enumerate((q, q[::-1])):
            u = p[0] - p[k]
            ends.append((i, e, p[0], u / max(np.hypot(*u), 1e-9), p[:int(BEND_READ_M * ppm)]))
    pairs, least = [], math.cos(math.radians(BEND_TURN_DEG))
    for n, (i, ei, a, u, p) in enumerate(ends):
        for j, ej, b, v, q in ends[n + 1:]:
            gap = b - a
            far = float(np.hypot(*gap))
            if i == j or far > JOIN_M * ppm or max(widths[i], widths[j]) > BEND_WIDER * min(widths[i], widths[j]):
                continue
            if far > 0.4 * ppm and min(u @ gap, -(v @ gap)) < least * far or -(u @ v) < math.cos(math.radians(2 * BEND_TURN_DEG)):
                continue
            both = np.concatenate([p, q])
            cx, cy, r = fit_circle(both)
            stray = math.sqrt(float(((np.hypot(both[:, 0] - cx, both[:, 1] - cy) - r) ** 2).mean()))
            if r < CURVE_R_M[0] * ppm or stray > BEND_LINK_M * ppm:
                continue
            if _flat_along(flat, a, b) < JOIN_CORNER_FLAT:
                w = (widths[i] + widths[j]) / 2
                ref = float(np.median(np.concatenate([_ridge(c, x[0], x[-1], w, ppm) for x in (p, q)])))
                between = _ridge(c, a, b, w, ppm)
                if ref <= 0 or not len(between) or float(np.median(between)) <= JOIN_RIDGE * ref:
                    continue
            pairs.append((stray + 0.02 * far, (i, ei), (j, ej)))
    mate = {}
    for _, a, b in sorted(pairs):
        if a not in mate and b not in mate:
            mate[a], mate[b] = b, a
    out, used = [], set()
    for i, e in sorted(((i, e) for i in range(len(chains)) for e in (0, 1)), key=lambda q: (q in mate, q)):
        if i in used:
            continue
        parts = []
        while i not in used:
            used.add(i)
            parts.append(chains[i] if e == 0 else chains[i][::-1])
            if (i, 1 - e) not in mate:
                break
            i, e = mate[(i, 1 - e)]
        out.append(np.concatenate(parts))
    return out


def _arc_chain(p, cuts, s):
    """Places s along a smooth chain of arcs, and the way it runs there. p: where it starts (x, y), which way (radians) and
    each arc's curvature; cuts: how far along it one arc gives way to the next (0 first, one more than arcs)."""
    X, th = np.zeros((len(s), 2)), np.zeros(len(s))
    x, a = np.array(p[:2], float), p[2]
    m = len(p) - 3
    for k in range(m):
        on = (s >= cuts[k] if k else s > -np.inf) & (s < cuts[k + 1] if k < m - 1 else s < np.inf)
        kap = p[3 + k]

        def step(d):
            h = kap * d / 2
            return d * np.sinc(h / np.pi), a + h                 # the chord, and the way it runs
        chord, way = step(s[on] - cuts[k])
        X[on] = x + chord[:, None] * np.stack([np.cos(way), np.sin(way)], 1)
        th[on] = a + kap * (s[on] - cuts[k])
        chord, way = step(cuts[k + 1] - cuts[k])
        x = x + chord * np.array([math.cos(way), math.sin(way)])
        a = a + kap * (cuts[k + 1] - cuts[k])
    return X, th


def _fit_arcs(P, s, m, start=None):
    """(the smooth chain of m equally long arcs nearest to the points P (_arc_chain), where one gives way to the next, s along it, how far
    each point lies off to its side). start: such a chain of fewer arcs to begin from."""
    from scipy.optimize import least_squares
    cuts = np.linspace(0, s[-1], m + 1)
    if start is None:
        cx, cy, r = fit_circle(P)
        k, j = min(len(P) - 1, 6), len(P) // 2
        d, u, v = P[k] - P[0], P[-1] - P[0], np.array([cx, cy]) - P[j]
        bend = math.copysign(1 / max(r, 1.0), u[0] * v[1] - u[1] * v[0])
        p = np.array([*P[0], math.atan2(d[1], d[0]) - bend * float(s[k] - s[0]) / 2, bend])
    else:
        old, at = start
        p = np.r_[old[:3], np.interp((cuts[1:] + cuts[:-1]) / 2, (at[1:] + at[:-1]) / 2, old[3:])]

    def off(p, s, held=True):
        X, th = _arc_chain(p, cuts, s)
        d = P - X
        side = d[:, 1] * np.cos(th) - d[:, 0] * np.sin(th)
        # how far off to the side says nothing of where along itself the chain lies: held by the mean of that
        return np.r_[side, (d[:, 0] * np.cos(th) + d[:, 1] * np.sin(th)).mean()] if held else side
    scale = np.r_[1.0, 1.0, 0.01, np.full(m, 1e-4)]
    for _ in range(3):
        p = least_squares(off, p, x_scale=scale, args=(s,), max_nfev=40).x
        X, th = _arc_chain(p, cuts, s)               # where along the chain each point lies, now that it has moved
        s = s + (P[:, 0] - X[:, 0]) * np.cos(th) + (P[:, 1] - X[:, 1]) * np.sin(th)
    return p, cuts, s, off(p, s, False)


def _line_cuts(P, s, nodes, most):
    """[where to cut the points P into 1, 2, ... most straight pieces, each at least BEND_PIECE_M long (nodes' numbers)], each the best
    of its number."""
    n = len(nodes)
    first = np.searchsorted(s, nodes)
    first[-1] = len(s)
    S = np.cumsum(np.r_[[np.zeros(6)], np.stack([np.ones(len(P)), *P.T, P[:, 0] ** 2, P[:, 1] ** 2, P[:, 0] * P[:, 1]], 1)], 0)
    least = max(1, int(math.ceil(BEND_PIECE_M / BEND_NODE_M)))
    miss = np.full((n, n), np.inf)                  # the squares left by one line from node to node
    for i in range(n):
        for j in range(i + least, n):
            c, x, y, xx, yy, xy = S[first[j]] - S[first[i]]
            if c >= 4:
                a, b, d = xx - x * x / c, yy - y * y / c, xy - x * y / c
                miss[i, j] = max(0.0, (a + b) / 2 - math.hypot((a - b) / 2, d))
    cost, back, out = miss[0].copy(), [], []
    for m in range(1, most + 1):
        if m > 1:
            tot = cost[:, None] + miss
            back.append(tot.argmin(0))
            cost = tot.min(0)
        if not np.isfinite(cost[-1]):
            break
        cuts = [n - 1]
        for b in back[::-1]:
            cuts.append(int(b[cuts[-1]]))
        out.append([0] + cuts[::-1])
    return out


def _fit_corners(P, s, cuts):
    """How far each of the points P lies off the nearest line of straight pieces that meet at corners, one corner at each of cuts."""
    k = np.clip(np.searchsorted(cuts, s, side="right") - 1, 0, len(cuts) - 2)
    t = (s - cuts[k]) / (cuts[k + 1] - cuts[k])
    V = np.stack([np.interp(cuts, s, P[:, a]) for a in (0, 1)], 1)
    for _ in range(4):
        d = np.diff(V, axis=0)
        N = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(np.hypot(*d.T), 1e-9)[:, None]
        A = np.zeros((len(P) + 2 * len(V), 2 * len(V)))
        r = np.arange(len(P))
        for a in (0, 1):
            A[r, 2 * k + a], A[r, 2 * k + 2 + a] = (1 - t) * N[k, a], t * N[k, a]
        A[len(P):] = 0.03 * np.eye(2 * len(V))      # a corner of hardly any turn may lie anywhere along the line: held where it was
        V = np.linalg.lstsq(A, np.r_[(P * N[k]).sum(1), 0.03 * V.ravel()], rcond=None)[0].reshape(-1, 2)
    d = np.diff(V, axis=0)
    N = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(np.hypot(*d.T), 1e-9)[:, None]
    return ((P - V[k]) * N[k]).sum(1)


def _curve_of(P, s, ppm):
    """(by how much a smooth chain of arcs along the points P tells what they do better than straight pieces that meet at corners,
    (p, cuts, s) of it (_fit_arcs) if that is BEND_BETTER at least and they keep within BEND_STRAY_M of it, else None).

    Both are one unbroken line, with the same freedom: m straight pieces take 2 m numbers, m arcs running smoothly on 2 m + 1. Each
    number costs BEND_PRICE, and how far the points lie off counts by its square, in units of what a centre line strays by itself."""
    L = s[-1]
    nodes = np.linspace(0, L, max(2, int(round(L / (BEND_NODE_M * ppm))) + 1))
    # what it strays: from a smooth line within 2 m either way
    near, stray = 2.0 * ppm, []
    for a in np.arange(near, L - near + 1, near):
        k = np.abs(s - a) <= near
        if k.sum() >= 8:
            X = np.stack([np.ones(k.sum()), s[k] - a, (s[k] - a) ** 2], 1)
            stray.append(((P[k] - X @ np.linalg.lstsq(X, P[k], rcond=None)[0]) ** 2).sum(1).mean())
    sd = max(BEND_SD_M * ppm, math.sqrt(float(np.median(stray))) if stray else 0.0)
    each = BEND_STEP_M / BEND_GRAIN_M / sd ** 2
    lines = min(float((_fit_corners(P, s, nodes[c]) ** 2).sum()) * each + 2 * (len(c) - 1) * BEND_PRICE
                for c in _line_cuts(P, s, nodes, max(1, int(L / (BEND_PIECE_M * ppm)))))
    best, last = None, None
    for m in range(1, max(1, int(L / (BEND_PIECE_M * ppm))) + 1):
        price = (2 * m + 1) * BEND_PRICE
        if price >= (lines if best is None else best[0]):
            break
        p, cuts, along, off = _fit_arcs(P, s, m, last)
        last = p, cuts
        v = float((off ** 2).sum()) * each + price
        if best is None or v < best[0]:
            best = v, p, cuts, along, off
    better = lines - best[0] if best else lines - 3 * BEND_PRICE        # no arc at all costs less than the straight pieces do
    if better < BEND_BETTER:
        return better, None
    _, p, cuts, along, off = best
    if math.sqrt(float((off ** 2).mean())) > BEND_STRAY_M * ppm or np.abs(p[3:]).max() * BEND_R_M * ppm > 1:
        return better, None
    return better, (p, cuts, along)


def _along(chain, n=60):
    """Points along the middle of a chain of arcs (px), n to each arc."""
    return np.concatenate([np.array(a[:2]) + (a[2] + a[3]) / 2 * np.stack([np.cos(t), np.sin(t)], 1)
                           for a in chain for t in [np.linspace(a[4], a[5], n)]])


def _of_an_area(chain, dt, ppm):
    """Whether a chain of arcs (px) runs at both ends into a wide area of the crop whose distance map is dt (BEND_WIDE): the rim of
    a wheel between two of its blades (CC-2020-GB-0007) is thin crop, but one outline with them tells it, and cutting it out broke that."""
    h, w = dt.shape
    k = int(round(BEND_WIDE_M * ppm))
    y, x = np.mgrid[-k:k + 1, -k:k + 1]
    near = np.hypot(x, y) <= k
    x, y = x[near], y[near]
    # an arc's points run anticlockwise, whichever way the chain goes: its open end is the one further from the next arc's
    tips = [_along([a])[[0, -1]] for a in chain]
    ends = tips[0] if len(tips) == 1 else [max(one, key=lambda p: min(math.dist(p, q) for q in two))
                                           for one, two in ((tips[0], tips[1]), (tips[-1], tips[-2]))]
    return all(2 * dt[np.clip(np.int32(b + y), 0, h - 1), np.clip(np.int32(a + x), 0, w - 1)].max() > BEND_WIDE * THIN_M * ppm
               for a, b in ends)


def _a_ring(chain):
    """Whether a chain of arcs (px) goes round one circle for BEND_RING_DEG or more."""
    if math.degrees(sum(a[5] - a[4] for a in chain)) < BEND_RING_DEG:
        return False
    X = _along(chain)
    cx, cy, r = fit_circle(X)
    return bool(np.abs(np.hypot(X[:, 0] - cx, X[:, 1] - cy) - r).max() < chain[0][3] - chain[0][2])


def _denied(P, straight, curves, copies, ppm):
    """Whether the repeats of a curve along the points P say it is straight: on a map averaged over the symmetry they are the same
    crop read again, so what one of them seems to be by a gap or a crossing the others put right. Each place it is repeated at
    (copies(P)) counts for what one line there, along BEND_TOLD of it, was read as: straight, or curves. Read as neither, or not
    at all, it says nothing."""
    from scipy.spatial import cKDTree
    on = lambda X, lines: any((cKDTree(Q).query(X)[0] < BEND_TOLD_M * ppm).mean() >= BEND_TOLD for Q in lines)  # noqa: E731
    said = [(on(X, straight), on(X, curves)) for X in copies(P)]
    return sum(a and not b for a, b in said) > 1 + sum(b for _, b in said)


def curved_paths(c, flat, painted, ppm, inside, copies=None):
    """Curved paths in what the circles leave unexplained, each a smooth chain of arcs: [[(cx, cy, r_in, r_out, t0, t1)]] (px, as
    ring_arcs gives them).

    thin_paths looks for straight lines only, and thin_curves only in crop the map shows standing: a curved path the map does show
    came out as a string of straight pieces 7 to 9 m long, each as long as fits within its reach of the curve, with gaps and corners
    between (CC-2020-GB-0030's petals). Here the same centre lines are followed across crossings and short gaps, and each is told
    twice: as a smooth chain of arcs, and as straight pieces that meet at corners (_curve_of). It is a curve only if the arcs tell it
    better by BEND_BETTER, it bows CURVE_SAG_M at least and strays no more than BEND_STRAY_M from them, and it is neither a whole ring
    (_a_ring) nor the edge of a wide area (_of_an_area); everything else is left as it was, to thin_paths.
    copies(points): where the map repeats them, if it was averaged over a symmetry. There a curve is left out too if more of its
    repeats are plainly straight than are curves (_denied).
    Nothing about a design's radii, centres or symmetry is assumed. docs/notes/keep-curves-2026-12.md."""
    cand = ((flat == 1) & (painted == 0) & (inside > 0)).astype(np.uint8)
    if cand.sum() == 0:
        return []
    dt = cv2.distanceTransform(cand, cv2.DIST_L2, 5)
    clear = cv2.distanceTransform((painted == 0).astype(np.uint8), cv2.DIST_L2, 5) > BEND_CLEAR_M * ppm
    sk = _prune(_skeleton(cand) & (2 * dt <= THIN_M * ppm) & (dt > 0), ppm) & clear
    laid = ((flat == 1) & (inside > 0)).astype(np.uint8)
    cut = int(BEND_CUT_M * ppm)
    parts = [q[cut:-cut] for whole in _chains(sk) for q in _cut_corners(whole, ppm) if len(q) >= max(BEND_PART_M * ppm, 2 * cut + 4)]
    widths = [float(np.median(2 * dt[q[:, 1].astype(int), q[:, 0].astype(int)])) + 1 for q in parts]
    out, straight = [], []
    for P in _followed(parts, widths, c, laid, ppm):
        if np.hypot(*np.diff(P, axis=0).T).sum() < BEND_MIN_M * ppm:
            continue
        wide = 2 * dt[P[:, 1].astype(int), P[:, 0].astype(int)] + 1
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        # one place each BEND_STEP_M: the mean of the centre line's points there. None where it has none (a gap)
        bins = (s / (BEND_STEP_M * ppm)).astype(int)
        n = np.bincount(bins)
        Q = np.stack([np.bincount(bins, v)[n > 0] / n[n > 0] for v in (*P.T, wide)], 1)
        Q, wide = Q[:, :2], Q[:, 2]
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]
        if len(Q) < 12:
            continue
        better, got = _curve_of(Q, s, ppm)
        # plainly straight: by as much as a curve must be plainly one, or as a whole it bows less than any curve may
        if better < -BEND_BETTER or np.ptp((Q - Q.mean(0)) @ np.linalg.svd(Q - Q.mean(0), full_matrices=False)[2][1]) < CURVE_SAG_M * ppm:
            straight.append(Q)
        if got is None:
            continue
        p, cuts, along = got
        lo, mid, hi = np.percentile(wide, [10, 50, 90])
        if hi - lo > PATH_EVEN * mid + 2.5 or mid > THIN_M * ppm:
            continue
        cuts[0], cuts[-1] = float(along.min()), float(along.max())
        chain = _carried_on(p, cuts, float(mid), laid, painted, ppm)
        if chain is not None and not _a_ring(chain) and not _of_an_area(chain, dt, ppm):
            out.append(chain)
    if copies is not None and straight:
        lines = [_along(chain) for chain in out]
        out = [chain for chain, P in zip(out, lines) if not _denied(P, straight, lines, copies, ppm)]
    return out


def longer_told(curved, arcs, ppm):
    """(the curves, the arcs) left when each path is told once. arcs: pieces drawn by the steps before (ring_arcs, thin_arcs). A curve
    that they already tell along BEND_TOLD of its length is left to them. The pieces that lie along BEND_TOLD of their length on a curve
    that stays are left out."""
    def along(a):
        cx, cy, r0, r1, t0, t1 = a
        t = np.linspace(t0, t1, max(3, int((t1 - t0) * r1 / (BEND_STEP_M * ppm))))
        return np.array([cx, cy]) + (r0 + r1) / 2 * np.stack([np.cos(t), np.sin(t)], 1)

    def on(P, those):                                # the share of the points P with a point of those lines near
        from scipy.spatial import cKDTree
        return float((cKDTree(np.concatenate(those)).query(P)[0] < BEND_TOLD_M * ppm).mean()) if those else 0.0
    pieces = [along(a) for a in arcs]
    lines = [np.concatenate([along(a) for a in chain]) for chain in curved]
    stay = [on(P, pieces) < BEND_TOLD for P in lines]
    lines = [P for P, s in zip(lines, stay) if s]
    return [chain for chain, s in zip(curved, stay) if s], [a for a, P in zip(arcs, pieces) if on(P, lines) < BEND_TOLD]


def _carried_on(p, cuts, width, laid, painted, ppm):
    """The chain of arcs p (_arc_chain) with its ends carried on over flattened crop to what they run into, as arcs (px); None if it
    bows too little, or runs along a circle already painted: the sliver a ring's edge leaves."""
    h, w = laid.shape
    at = lambda m, X: m[np.clip(np.round(X[:, 1]).astype(int), 0, h - 1), np.clip(np.round(X[:, 0]).astype(int), 0, w - 1)] > 0  # noqa: E731
    s = np.arange(cuts[0], cuts[-1], 1.0)
    X, th = _arc_chain(p, np.r_[0.0, cuts[1:]], s)
    N = np.stack([-np.sin(th), np.cos(th)], 1)
    chord = (X[-1] - X[0]) / max(np.hypot(*(X[-1] - X[0])), 1e-9)
    if np.abs((X - X[0]) @ np.array([-chord[1], chord[0]])).max() < CURVE_SAG_M * ppm:
        return None
    off = width / 2 + 0.4 * ppm
    if np.any([at(painted, X + k * off * N) for k in (-1, -0.5, 0.5, 1)], 0).mean() > 0.5:
        return None
    ends = [cuts[0], cuts[-1]]
    base = np.r_[0.0, cuts[1:]]
    for e, sgn in ((0, -1), (1, 1)):
        far = ends[e] + sgn * np.arange(1, int(EXTEND_M * ppm) + 1)
        Y, _ = _arc_chain(p, base, far)
        ok = at(laid, Y)
        stop = np.nonzero(at(painted, Y))[0]
        run = len(ok) if ok.all() else int(np.argmin(ok))
        if len(stop) and stop[0] <= run:
            ends[e] = float(far[stop[0]]) + sgn * 0.5 * width        # into the ring it runs to
        elif run:
            ends[e] = float(far[run - 1])
    edges = np.r_[ends[0], base[1:-1], ends[1]]
    arcs = []
    for k in range(len(p) - 3):
        r = 1 / max(abs(p[3 + k]), 1 / (BEND_FLAT_R_M * ppm))
        (a, b, m), (ta, tb, tm) = _arc_chain(p, base, np.array([edges[k], edges[k + 1], (edges[k] + edges[k + 1]) / 2]))
        side = 1.0 if p[3 + k] >= 0 else -1.0
        o = m + side * r * np.array([-math.sin(tm), math.cos(tm)])
        half = (edges[k + 1] - edges[k]) / 2 / r
        mid = math.atan2(m[1] - o[1], m[0] - o[0])
        arcs.append((float(o[0]), float(o[1]), r - width / 2, r + width / 2, mid - half, mid + half))
    return arcs


WALL_MIN_M = 5.0      # a standing wall (thin_paths on the map turned over) at least this long: a laid band's
                      # ragged edge leaves standing specks a few metres long (CC-2021-GB-0007's outer ring: 2.4-4.9 m;
                      # CC-2022-GB-0012's star walls run 5-14 m)
WALL_MEET_M = 1.0     # ... or shorter, where an end of it meets a wall kept (within this): a chevron's short arm
WALL_SPECK_M2 = 3.0   # a standing piece smaller than this lying along a wall (WALL_SIDE of it within WALL_SIDE_M of
WALL_SIDE = 0.7       # the wall's edge) is the wall's ragged edge in the map: dropped
WALL_SIDE_M = 1.0
WALL_GAP_M = 0.8      # on the averaged map a wall ends where the crop is flattened right across it for this long. The false
                      # ones on CC-2021-GB-0004 cross 1.2-1.3 m of it; true walls on the other designs 0.4 m at most


def split_walls(flat, walls, ppm):
    """The walls (p, q, width) broken where the crop is flattened right across them (0.3 of the width either side of the
    middle) for WALL_GAP_M or more: the pieces between."""
    h, w = flat.shape
    out = []
    for p, q, width in walls:
        L = float(np.hypot(*(q - p)))
        u = (q - p) / max(L, 1e-9)
        n = np.array([-u[1], u[0]])
        s = np.linspace(0, L, max(2, int(L) + 1))
        on = [p + s[:, None] * u + k * width * n for k in (-0.3, -0.15, 0, 0.15, 0.3)]
        laid = np.all([flat[np.clip(np.round(a[:, 1]).astype(int), 0, h - 1),
                            np.clip(np.round(a[:, 0]).astype(int), 0, w - 1)] > 0 for a in on], 0)
        ends = np.nonzero(np.diff(np.r_[0, laid.astype(int), 0]))[0].reshape(-1, 2)      # runs of flattened crop [a, b)
        start = 0.0
        pieces = []
        for a, b in ends:
            if s[b - 1] - s[a] >= WALL_GAP_M * ppm:
                pieces.append((start, s[a]))
                start = s[b - 1]
        if not pieces:
            out.append((p, q, width))
            continue
        out += [(p + a * u, p + b * u, width) for a, b in pieces + [(start, L)] if b - a > width]
    return out


def standing_walls(found, ppm, averaged=None):
    """The standing walls kept of those thin_paths found on the map turned over: WALL_MIN_M long, or
    meeting one kept (WALL_MEET_M), as many times over as that adds one.

    averaged: the map, where it is averaged over the symmetry. thin_paths joins a path across breaks, as the map loses
    parts of one; but a break in one copy is outvoted by the others, so a gap left there is really there: triangles that
    only touch at their corners, not a wall. Walls are broken at such gaps first (split_walls)."""
    if averaged is not None:
        found = split_walls(averaged, found, ppm)
    keep = [k for k, (p, q, _) in enumerate(found) if np.hypot(*(q - p)) >= WALL_MIN_M * ppm]
    added = True
    while added:
        added = False
        for k, (p, q, _) in enumerate(found):
            if k in keep:
                continue
            if any(min(_seg_dist(e, found[j][0], found[j][1]) for e in (p, q)) <= WALL_MEET_M * ppm for j in keep):
                keep.append(k)
                added = True
    return [found[k] for k in sorted(keep)]


EXTEND_M = 2.0        # a path's end is carried on, this far at most, to the path, ring or area it runs into ...


JOIN_CORNER_M = 2.5        # a path's end that meets nothing is carried to where its line crosses another's, this far
JOIN_CORNER_DEG = 25.0     # ... at most, the two at this angle at least, ...
JOIN_CORNER_FLAT = 0.8     # ... and the crop on the way to it flattened along this share


def _cross(p, u, q, v):
    """Where p + s u meets q + t v: (s, t), or None if they're about parallel."""
    den = u[0] * v[1] - u[1] * v[0]
    if abs(den) < 1e-9:
        return None
    d = q - p
    return (d[0] * v[1] - d[1] * v[0]) / den, (d[0] * u[1] - d[1] * u[0]) / den


def _flat_along(flat, a, b):
    L = float(np.hypot(*(b - a)))
    if L < 1:
        return 1.0
    h, w = flat.shape
    t = np.linspace(0, 1, max(2, int(L) + 1))
    x = np.clip(np.round(a[0] + t * (b[0] - a[0])).astype(int), 0, w - 1)
    y = np.clip(np.round(a[1] + t * (b[1] - a[1])).astype(int), 0, h - 1)
    return float((flat[y, x] > 0).mean())


def join_corners(out, ends_free, flat, ppm):
    """Carry path ends that meet nothing to the corner or junction they stop short of: where a path's
    line crosses another's within JOIN_CORNER_M past its end, over flattened crop (JOIN_CORNER_FLAT), at
    JOIN_CORNER_DEG or more. The corner of a ring of blocks is wider than either wall (the walls' bands
    overlap, and the map rounds it), so the centre lines a path is found on stop short of it, and
    the end runs into a blob too wide to be a path, not into the other wall. If the crossing is on
    the other path, the end goes to it (a T); if past the other's end too, both go to it (an L;
    drawn with round ends, the two fill the corner). Closest first; each end joins once.
    out: [[p, q, w, ...]] (changed in place); ends_free: {(i, end)}. Returns the indices joined."""
    cand = []
    lines = []
    for p, q, w, *_ in out:
        L = float(np.hypot(*(q - p)))
        lines.append(((q - p) / max(L, 1e-9), L))
    cos_max = math.cos(math.radians(JOIN_CORNER_DEG))
    for i, e in ends_free:
        u, L = lines[i]
        a = out[i][e]
        d = u if e == 1 else -u
        for j in range(len(out)):
            if j == i or abs(float(u @ lines[j][0])) > cos_max:
                continue
            v, Lj = lines[j]
            st = _cross(a, d, out[j][0], v)
            if st is None:
                continue
            s_i, t_j = st
            if not -0.5 * ppm <= s_i <= JOIN_CORNER_M * ppm:
                continue
            X = a + s_i * d
            s_j = 0.0
            if -0.3 * ppm <= t_j <= Lj + 0.3 * ppm:
                other = None                                    # a T: the end goes on to path j
            else:
                k = 0 if t_j < 0 else 1
                s_j = -t_j if k == 0 else t_j - Lj
                if (j, k) not in ends_free or s_j > JOIN_CORNER_M * ppm:
                    continue
                other = k                                       # an L: both go on to the corner
            if _flat_along(flat, a, X) < JOIN_CORNER_FLAT:
                continue
            if other is not None and _flat_along(flat, out[j][other], X) < JOIN_CORNER_FLAT:
                continue
            cand.append((s_i + s_j, i, e, j, other, X))
    cand.sort(key=lambda t: t[0])
    done, joined = set(), set()
    for _, i, e, j, k, X in cand:
        if (i, e) in done or (k is not None and (j, k) in done):
            continue
        out[i][e] = X
        done.add((i, e))
        joined |= {i, j}
        if k is not None:
            out[j][k] = X
            done.add((j, k))
    return joined


def _laid_along(flat, p, q):
    """The share of p->q (px) that lies on flattened crop, or within a pixel of it."""
    L = float(np.hypot(*(q - p)))
    X = np.round(p + np.linspace(0, 1, max(2, int(L)))[:, None] * (q - p)).astype(int)
    m = cv2.dilate(flat.astype(np.uint8), np.ones((3, 3), np.uint8))
    h, w = m.shape
    return float(m[np.clip(X[:, 1], 0, h - 1), np.clip(X[:, 0], 0, w - 1)].mean())


def _bow(t, off):
    """How far a centre line bows off straight: the height, at its middle, of the parabola that fits it best."""
    k = np.polyfit(t - t.mean(), off, 2)[0]
    return abs(k) * (t.max() - t.min()) ** 2 / 4


def _stray(flat, painted, p, q, ppm):
    """How far the middle of the flattened crop within 1 m of p->q (px) strays from a line along it (px, rms), where no
    circle is drawn as near."""
    L = float(np.hypot(*(q - p)))
    u = (q - p) / max(L, 1e-9)
    e = np.arange(-ppm, ppm + 0.1, 0.5)
    X = np.round(p + np.arange(0, L, 0.5)[:, None, None] * u + e[None, :, None] * np.array([-u[1], u[0]])).astype(int)
    h, w_ = flat.shape
    y, x = np.clip(X[..., 1], 0, h - 1), np.clip(X[..., 0], 0, w_ - 1)
    on, clear = flat[y, x] > 0, ~(painted[y, x] > 0).any(1)
    use = on.any(1) & (clear if clear.sum() >= 10 else True)
    if not use.any():
        return 0.0
    mid = (on[use] * e).sum(1) / on[use].sum(1)
    return float(np.sqrt(np.mean((mid - np.median(mid)) ** 2)))


def _swell(flat, p, q, w, ppm):
    """How far flattened crop reaches past both edges of the path p->q (px) at once, averaged over the 1.2 m along it where it
    does so most (px). Looked for to 1 m past its ends too, as a disc may lie where two paths end; the last 1.5 m at an end
    is left out where the path runs into a wide area there."""
    L = float(np.hypot(*(q - p)))
    u = (q - p) / max(L, 1e-9)
    n = np.array([-u[1], u[0]])
    off = np.arange(0, (SWELL_WIDE_M + 0.5) * ppm, 0.5)
    h, w_ = flat.shape
    along = np.arange(-ppm, L + ppm + 0.5)

    def reach(side):
        X = np.round(p + along[:, None, None] * u + side * off[None, :, None] * n).astype(int)
        gap = flat[np.clip(X[..., 1], 0, h - 1), np.clip(X[..., 0], 0, w_ - 1)] == 0
        return np.where(gap.any(1), gap.argmax(1), len(off)) * 0.5
    a, b = reach(1), reach(-1)
    end, wide = int(2.5 * ppm), np.maximum(a, b) > SWELL_WIDE_M * ppm
    first = end if wide[:end].any() else 0
    last = len(a) - (end if wide[-end:].any() else 0)
    k = max(3, int(1.2 * ppm)) | 1
    both = np.convolve(np.pad(np.minimum(a, b), k // 2, mode="edge"), np.ones(k) / k, mode="valid")[first:last]
    return float(both.max()) - w / 2 if len(both) else 0.0


def extend_ends(c, paths, painted, wide, ppm, flat=None, alone=()):
    """Carry each path's ends on to whatever flattened crop they run into: another path, a circle's band,
    or a wide area, EXTEND_M at most, where the map along the way still stands out as the path does.

    The centre lines a path is found on bend and widen where it meets another (the corner is wider
    than either), so a found path stops short of its corner; carried on, the walls of a ring of blocks
    meet as they do in the field (carried on only where the map along the way stands out as the path
    does). A path is kept only if one of its ends comes within EXTEND_M of a ring or another path:
    streaks in a noisy map (lodged crop, drill rows) are as straight and as bright as a path but lead
    nowhere, and the narrow neck where two areas' points touch, or an area's point, meets only areas. One that
    meets neither is kept only if alone says the map leaves no doubt of it, not between two wide areas, only if the crop
    keeps to its line (_stray), and only if it hides nothing wider lying on it (_swell).
    Returns [(p, q, width)]."""
    h, w_ = painted.shape
    out = [[np.asarray(p, float), np.asarray(q, float), w, ref] for p, q, w, ref in paths]
    meets = [False] * len(out)
    ends_free = set()
    on_wide = [0] * len(out)
    for i, (p, q, w, ref) in enumerate(out):
        others = painted.copy()
        others |= wide.astype(np.uint8)
        others = paint_paths(others, [(a, b, ww) for j, (a, b, ww, _) in enumerate(out) if j != i])
        L = float(np.hypot(*(q - p)))
        if L < 1:
            continue
        u = (q - p) / L
        for end, d in ((0, -u), (1, u)):
            start = out[i][end]
            met = False
            for k in range(1, int(EXTEND_M * ppm / max(1.0, 0.1 * ppm)) + 1):
                x = start + d * k * max(1.0, 0.1 * ppm)
                xi, yi = int(round(x[0])), int(round(x[1]))
                if not (0 <= xi < w_ and 0 <= yi < h):
                    break
                if others[yi, xi]:
                    met = not wide[yi, xi]
                    on_wide[i] += not met
                    meets[i] = meets[i] or met
                    r = _ridge(c, start, x, w, ppm)
                    if k * max(1.0, 0.1 * ppm) < 0.5 * ppm or (len(r) and float(np.median(r)) > JOIN_RIDGE * ref):
                        out[i][end] = x + d * 0.5 * w
                    break
            if not met:
                ends_free.add((i, end))
    if flat is not None:
        for i in join_corners(out, ends_free, flat, ppm):
            meets[i] = True
    # a path is walked from a ring or another path, or stands alone where the photo leaves no doubt of it
    lone = [i for i, sure in enumerate(alone) if sure and not meets[i] and on_wide[i] < 2]
    kept = [i for i in range(len(out)) if meets[i] or i in lone]
    for i in lone:
        # what a path across it covers is that path's; one on the same line may end at the same disc, and is left in
        rest = paint_paths(np.zeros_like(painted), [out[j][:3] for j in kept if j != i and _lies_across(out[i], out[j])])
        left = (flat > 0) & (painted == 0) & (cv2.dilate(rest, np.ones((3, 3), np.uint8)) == 0)
        meets[i] = (_stray(flat, painted, *out[i][:2], ppm) <= ALONE_STRAY_M * ppm
                    and _swell(left, *out[i][:3], ppm) < ALONE_SWELL_M * ppm)
    return [(p, q, w) for (p, q, w, _), m in zip(out, meets) if m]


def _lies_across(a, b):
    """Whether two paths (p, q, ...) run more than 20 degrees apart."""
    u, v = a[1] - a[0], b[1] - b[0]
    return abs(float(u @ v)) < math.cos(math.radians(20)) * float(np.hypot(*u) * np.hypot(*v))


def paint_paths(painted, paths):
    out = painted.copy()
    for p, q, w in paths:
        cv2.line(out, (int(round(p[0] * 16)), int(round(p[1] * 16))), (int(round(q[0] * 16)), int(round(q[1] * 16))),
                 1, max(1, int(round(w))), cv2.LINE_8, 4)
    return out


# ---------------------------------------------------------------- thin curves

CURVE_MIN_M = 10.0    # a curved path at least this long (shorter thin arcs are too easily noise, or the halo
                      # of a small circle, at these photos' 8-10 px a metre) ...
CURVE_SAG_M = 0.3     # ... bowing at least this far off the straight line between its ends (straighter is a path)
CURVE_R_M = (3.0, 80.0)   # ... on a circle of radius between these
CURVE_RUN_Z = 1.2     # the ridge (noise units, averaged over a metre) stays this far above the noise's ...
CURVE_MEAN_Z = 3.0    # ... and is this on average
CURVE_TRACK_M = 0.6   # no ridge is counted this close to a wheel track
CURVE_CLEAR_M = 4.0   # this much of a curve must run further from every wheel track than ...
CURVE_BESIDE_M = 1.3  # ... this: a track's own edge, beside the corridor nothing is read in, is ridge enough on rough crop
CURVE_EDGE_M = 0.35   # nor this close to flattened crop (a ridge filter answers an edge too)
CURVE_GAP_M = 1.5     # a curve carries on across a dip in the ridge this long (and across any wheel track)
CURVE_EXTEND_M = 4.0  # its ends are carried on this far, at most, to the flattened crop they run into; one must
                      # reach it (a curve's faint ends fade before a path's do: it is longer, and well supported)
CURVE_ALONG_M = 1.2   # no more than CURVE_ALONG_SHARE of it lies this close to flattened crop: an edge's halo
CURVE_ALONG_SHARE = 0.25  # runs alongside it (the curves of CC-2020-GB-0021 have 10-16% there, at their ends;
                          # edge halos on four other formations 39% or more)


def ridge_map(c, ppm, stand):
    """How much the map stands out as a thin bright line at each pixel, in units of its noise over the
    standing crop (a Hessian line filter at widths of 0.2-0.45 m)."""
    from skimage.filters import sato
    r = sato(np.asarray(c, np.float64), sigmas=[0.10 * ppm, 0.15 * ppm, 0.22 * ppm], black_ridges=False)
    v = r[stand] if stand.any() else r.ravel()
    med = float(np.median(v))
    mad = 1.4826 * float(np.median(np.abs(v - med))) or 1.0
    return (r - med) / mad


def fill_tracks(c, flat, tracks, ppm):
    """The map with the wheel tracks painted out: each pixel within CURVE_TRACK_M of one, the corridor no curve is
    read in on the map as seen, takes the mean of the crop of its own kind beside it (flattened or standing).

    For averaging over the symmetry. There every copy of a pixel counts, those under a track too, and a track is far
    brighter or darker than a thin curve: averaged over n copies it is still a line, n times round the design."""
    near = np.zeros(flat.shape, np.uint8)
    for a, b in tracks:
        cv2.line(near, (int(round(a[0])), int(round(a[1]))), (int(round(b[0])), int(round(b[1]))), 1,
                 max(1, int(round(2 * CURVE_TRACK_M * ppm))))
    out = np.asarray(c, np.float32).copy()
    for kind in (0, 1):
        beside = ((near == 0) & (flat == kind)).astype(np.float32)
        near_by = lambda v: cv2.GaussianBlur(v, (0, 0), CURVE_TRACK_M * ppm)  # noqa: E731
        weight = near_by(beside)
        at = (near > 0) & (flat == kind) & (weight > 1e-3)
        out[at] = (near_by(out * beside)[at] / weight[at])
    return out


def _circ3(a, b, c):
    (ax, ay), (bx, by), (cx, cy) = a, b, c
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-9:
        return None
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    return ux, uy, math.hypot(ax - ux, ay - uy)


def _run_along(zd, cx, cy, r, a_seed, ppm, known=None, stop=None, T=CURVE_RUN_Z, gap_m=None):
    """The stretch of the circle round angle a_seed (px frame) along which the ridge, averaged over a
    metre, stays at T or above, across stretches where it can't be read (known 0: wheel tracks) and dips
    of up to gap_m, ending at the photo's edge or where stop is set (flattened crop: a curved path runs
    in standing crop and ends where it meets flattened): (t0, t1, length m, sum of ridge x m over what
    is read, mean ridge), or None."""
    gap_m = CURVE_GAP_M if gap_m is None else gap_m
    h, w = zd.shape
    t = np.arange(-math.pi, math.pi, 0.1 * ppm / r)
    x, y = cx + r * np.cos(t), cy + r * np.sin(t)
    ok = (x >= 0) & (x < w - 1) & (y >= 0) & (y < h - 1)
    v = np.zeros(len(t))
    kn = np.ones(len(t))
    st = ~ok
    xi, yi = np.round(x[ok]).astype(int), np.round(y[ok]).astype(int)
    v[ok] = zd[yi, xi]
    if known is not None:
        kn[ok] = known[yi, xi]
    if stop is not None:
        st[ok] = stop[yi, xi] > 0
    kw = 10
    pad = lambda a: np.r_[a[-kw:], a, a[:kw]]  # noqa: E731
    num = np.convolve(pad(v * kn), np.ones(kw), "same")[kw:-kw]
    den = np.convolve(pad(kn), np.ones(kw), "same")[kw:-kw]
    unread = den < 3
    good = unread | (num / np.maximum(den, 1e-9) >= T)
    N = len(t)
    i0 = int(np.argmin(np.abs((t - a_seed + math.pi) % (2 * math.pi) - math.pi)))
    G = int(round(gap_m / 0.1))
    if unread[i0]:                      # start from the nearest stretch that can be read
        near = [i0 + s * k for k in range(1, 3 * G) for s in (1, -1) if not unread[(i0 + s * k) % N]]
        if not near:
            return None
        i0 = near[0] % N
    if st[i0] or not good[i0]:
        return None

    def walk(step):
        last, k, miss = 0, 0, 0
        while abs(k) < N // 2:
            k += step
            if st[(i0 + k) % N]:
                break
            if good[(i0 + k) % N]:
                miss = 0
                if not unread[(i0 + k) % N]:
                    last = k
            else:
                miss += 1
                if miss > G:
                    break
        return last
    i, j = i0 + walk(-1), i0 + walk(1)
    idx = np.arange(i, j + 1) % N
    seen = kn[idx] > 0
    S = float(v[idx][seen].sum()) * 0.1
    return t[i % N], t[i % N] + (j - i) * (t[1] - t[0]), (j - i + 1) * 0.1, S, S / max(0.1 * seen.sum(), 0.1)


def _refit(zd, cx, cy, r, t0, t1, ppm):
    """The circle through the ridge's peaks along t0..t1, each looked for within 0.3 m across it."""
    t = np.linspace(t0, t1, max(8, int((t1 - t0) * r / (0.2 * ppm))))
    off = np.arange(-0.3 * ppm, 0.3 * ppm + 0.5, 1.0)
    h, w = zd.shape
    pts = []
    for a in t:
        u = np.array([math.cos(a), math.sin(a)])
        q = np.array([cx, cy]) + (r + off)[:, None] * u
        xi, yi = np.round(q[:, 0]).astype(int), np.round(q[:, 1]).astype(int)
        ok = (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
        if not ok.any():
            continue
        vals = np.where(ok, zd[np.clip(yi, 0, h - 1), np.clip(xi, 0, w - 1)], -1)
        k = int(np.argmax(vals))
        if vals[k] >= 2.0:
            pts.append(q[k])
    if len(pts) < 10:
        return cx, cy, r
    return fit_circle(np.asarray(pts))


def _along_track(arc, a, b, ppm):
    """Whether an arc (cx, cy, r, t0, t1) runs along the wheel track a to b, whose place is not known to better than
    THIN_LOOSE_M: over half of it lies that close to it, in its direction (THIN_TRACK_DEG). An arc across it does not."""
    cx, cy, r, t0, t1 = arc
    t = np.linspace(t0, t1, 60)
    u = (np.asarray(b, float) - a) / np.linalg.norm(np.asarray(b, float) - a)
    off = np.abs((cy + r * np.sin(t) - a[1]) * u[0] - (cx + r * np.cos(t) - a[0]) * u[1])
    across = np.abs(-np.sin(t) * u[1] - np.cos(t) * u[0])                   # sine of the angle between the two
    return bool(((off < THIN_LOOSE_M * ppm) & (across < math.sin(math.radians(THIN_TRACK_DEG)))).mean() > 0.5)


def thin_curves(c, flat, painted, ppm, inside, tracks, seed=0, loose=(), dropped=None):
    """Thin curved paths [(cx, cy, r, t0, t1, width)] (px; t0 < t1 anticlockwise in the px frame).

    A path a few pixels wide never reaches the flattened-crop map (its colour is coarser than the path),
    so curved ones are looked for on the map itself: a line filter marks thin bright lines in the
    standing crop, away from wheel tracks and the edges of flattened crop; each short stretch of it
    proposes circles through its ends and a third ridge point 2.5-14 m off; each circle is scored along
    its own length (the ridge, averaged over a metre, staying up), refitted through the ridge's peaks,
    and the best kept, strongest first, each wiping out the ridge it explains. A curve must be long,
    strong on average, and bow measurably (straighter lines are thin_paths'); its ends are carried on
    to the flattened crop they run into, and one of them must reach it. Nothing about the design's
    symmetry or the curves' radii is assumed.

    loose: those of the tracks the photo did not show where they were looked for, put in their usual place. The
    track itself is then somewhere beside it, outside the corridor nothing is read in, and gives a ridge of its own
    (spokes, clean, seed 3: a 14.7 m arc of 67 m radius). A curve running along one (_along_track) is that track. Those
    left out for it are added to dropped, if given.

    A curve carries on across what a track hides, so its length is no evidence there, and the edges of a track that was
    found make a ridge of their own. One that does not run CURVE_CLEAR_M clear of every track is left out too
    (docs/notes/false-lines-2026-12.md)."""
    from skimage.filters import apply_hysteresis_threshold
    stand = (flat == 0) & (inside > 0)
    if stand.sum() < 100:
        return []
    z = ridge_map(c, ppm, stand & (painted == 0))
    far = cv2.distanceTransform((stand & (painted == 0)).astype(np.uint8), cv2.DIST_L2, 5) > CURVE_EDGE_M * ppm
    near_track = np.zeros(flat.shape, np.uint8)
    for a, b in tracks:
        cv2.line(near_track, (int(round(a[0])), int(round(a[1]))), (int(round(b[0])), int(round(b[1]))), 1,
                 max(1, int(round(2 * CURVE_TRACK_M * ppm))))
    known = (near_track == 0).astype(np.float32)
    beside = np.zeros(flat.shape, np.uint8)
    for a, b in tracks:
        cv2.line(beside, (int(round(a[0])), int(round(a[1]))), (int(round(b[0])), int(round(b[1]))), 1,
                 max(1, int(round(2 * CURVE_BESIDE_M * ppm))))
    clear = beside == 0
    zz = np.where(far & (near_track == 0), np.maximum(z, 0), 0).astype(np.float32)
    zd = cv2.dilate(zz, np.ones((3, 3), np.uint8))
    # the ridge along a curve must stay this far above what the standing crop's noise reads
    T = float(zd[far & (near_track == 0)].mean()) + CURVE_RUN_Z if (far & (near_track == 0)).any() else CURVE_RUN_Z
    hard = ((flat == 1) | (painted > 0)) & (inside > 0)
    # what is left of a wheel track in the map is not flattened crop a curve stops at
    stop = hard & (near_track == 0)
    m = apply_hysteresis_threshold(zz, 2.5, 4.5)
    sk = _skeleton(m)
    nb = cv2.filter2D(sk.astype(np.uint8), -1, np.ones((3, 3), np.float32)) - sk
    n, lab = cv2.connectedComponents((sk & ~((nb >= 3) & sk)).astype(np.uint8), connectivity=8)
    yy, xx = np.nonzero(m)
    cand = np.stack([xx, yy], 1).astype(np.float64)
    rng = np.random.default_rng(seed)
    rmin, rmax = CURVE_R_M[0] * ppm, CURVE_R_M[1] * ppm
    props = []
    for li in range(1, n):
        ys, xs = np.nonzero(lab == li)
        if len(xs) < 1.5 * ppm:
            continue
        p = np.stack([xs, ys], 1).astype(np.float64)
        mu = p.mean(0)
        _, _, vt = np.linalg.svd(p - mu, full_matrices=False)
        tt = (p - mu) @ vt[0]
        a, b = p[np.argmin(tt)], p[np.argmax(tt)]
        d = np.hypot(*(cand - mu).T)
        pool = cand[(d > 2.5 * ppm) & (d < 14 * ppm)]
        best = None
        for q in pool[rng.choice(len(pool), min(300, len(pool)), replace=False)] if len(pool) else []:
            cc = _circ3(a, b, q)
            if cc is None or not rmin <= cc[2] <= rmax:
                continue
            rr = _run_along(zd, *cc, math.atan2(mu[1] - cc[1], mu[0] - cc[0]), ppm, known, stop, T)
            if rr is not None and (best is None or rr[3] > best[0][3]):
                best = (rr, cc)
        if best is None:
            continue
        (t0, t1, *_), cc = best
        for _ in range(2):              # refit through the ridge's peaks, and score again
            cc2 = _refit(zd, *cc, t0, t1, ppm)
            if not rmin <= cc2[2] <= rmax:
                break
            rr = _run_along(zd, *cc2, 0.5 * (t0 + t1), ppm, known, stop, T)
            if rr is None:
                break
            cc, (t0, t1) = cc2, rr[:2]
        props.append((cc, 0.5 * (t0 + t1)))
    # strongest first; each kept curve wipes out the ridge along it, so a curve is found once
    scored = []
    for cc, a in props:
        rr = _run_along(zd, *cc, a, ppm, known, stop, T)
        if rr is not None:
            scored.append((rr[3], cc, a))
    scored.sort(key=lambda s: -s[0])
    dist = cv2.distanceTransform((~hard).astype(np.uint8), cv2.DIST_L2, 5)
    h, w = flat.shape
    out = []
    for _, cc, a in scored:
        rr = _run_along(zd, *cc, a, ppm, known, stop, T)
        if rr is None:
            continue
        t0, t1, L, _, mz = rr
        cx, cy, r = cc
        sag = r * (1 - math.cos(min(math.pi, 0.5 * (t1 - t0))))
        if L < CURVE_MIN_M or mz < CURVE_MEAN_Z or sag < CURVE_SAG_M * ppm:
            continue
        # ends carried on, CURVE_EXTEND_M at most, to the flattened crop they run into
        meets = False
        ends = [t0, t1]
        for e, sgn in ((0, -1), (1, 1)):
            for k in range(1, int(CURVE_EXTEND_M * ppm) + 1):
                tt = ends[e] + sgn * k / r
                x, y = cx + r * math.cos(tt), cy + r * math.sin(tt)
                xi, yi = int(round(x)), int(round(y))
                if not (0 <= xi < w and 0 <= yi < h) or not inside[yi, xi]:
                    break
                if hard[yi, xi]:
                    ends[e], meets = tt, True
                    break
        if not meets:
            continue
        t0, t1 = ends
        # an arc running alongside flattened crop is the halo of its edge (or a shadow), not a path
        tq = np.linspace(t0, t1, 200)
        xq = np.clip(np.round(cx + r * np.cos(tq)).astype(int), 0, w - 1)
        yq = np.clip(np.round(cy + r * np.sin(tq)).astype(int), 0, h - 1)
        if float((dist[yq, xq] < CURVE_ALONG_M * ppm).mean()) > CURVE_ALONG_SHARE:
            continue
        tq = np.arange(t0, t1, 0.1 * ppm / r)
        xq = np.clip(np.round(cx + r * np.cos(tq)).astype(int), 0, w - 1)
        yq = np.clip(np.round(cy + r * np.sin(tq)).astype(int), 0, h - 1)
        clear_m = 0.1 * float(clear[yq, xq].sum())
        if clear_m < CURVE_CLEAR_M or any(_along_track((cx, cy, r, t0, t1), a, b, ppm) for a, b in loose):
            if dropped is not None:
                dropped.append((cx, cy, r, t0, t1))
            continue
        tt = np.linspace(t0, t1, max(8, int((t1 - t0) * r)))
        # width: where the map across the curve stands out by half its peak
        offs = np.arange(-1.0 * ppm, 1.0 * ppm + 0.25, 0.5)
        prof = []
        for o in offs:
            x, y = cx + (r + o) * np.cos(tt), cy + (r + o) * np.sin(tt)
            ok = (x >= 0) & (x < w - 1) & (y >= 0) & (y < h - 1)
            prof.append(float(np.median(c[np.round(y[ok]).astype(int), np.round(x[ok]).astype(int)])) if ok.any() else 0.0)
        prof = np.asarray(prof)
        base = float(np.median(prof[np.abs(offs) > 0.6 * ppm]))
        top = float(prof[np.abs(offs) <= 0.15 * ppm].max())
        # its equivalent width: the area the profile stands out by, over its height
        core = np.abs(offs) <= 0.6 * ppm
        area = float(np.clip(prof[core] - base, 0, None).sum()) * 0.5
        width = float(np.clip(area / (top - base) if top > base else 0.25 * ppm, 0.2 * ppm, THIN_M * ppm))
        out.append((cx, cy, r, t0, t1, width))
        pts = np.stack([cx + r * np.cos(tt), cy + r * np.sin(tt)], 1)
        cv2.polylines(zd, [np.round(pts).astype(np.int32)], False, 0.0, max(1, int(round(0.8 * ppm))))
    return out


CURVE_COPY_M = 1.0      # a curve's copy is looked for in the photo this far either side of where the symmetry puts it
CURVE_COPY_UP = 0.8     # ... and must stand out along this share of its length
CURVE_BETWEEN = (0.2, 0.35, 0.5, 0.65, 0.8)    # turns between a curve's copies (shares of a repeat), for what chance gives
CURVE_SAME = 0.25        # two curves are taken for one line read twice only if this share of either runs along the other
CURVE_OVER = 2.0         # a curve only the averaged map shows must stand out this many times more at its places than between
CURVE_FAINT_Z = 2.3      # ... and this far above the noise there: false ones on hard photos reached 1.9, true faint ones 2.7


def curve_copies(curves, more, c, flat, painted, ppm, inside, P, sym_at, refused=None):
    """The thin curves of the tidied design: those the photo shows (curves, from thin_curves on the map as
    seen), and their copies under the symmetry where the photo shows a curve there too.

    Averaging cannot be used for a line narrower than the copies are out of place: CC-2020-GB-0021's
    curves are 0.3 m wide and up to 0.6 m off one another's copies, so the average smears them, and what
    is found on it starts and stops in the wrong places. Each copy is looked for within CURVE_COPY_M of
    its place: a curve seen there is taken as it is; else a piece of it at least half its length must have
    been seen, or the ridge there must stand out more than it does anywhere the same curve is turned to
    between its copies, along CURVE_COPY_UP of its length. A copy the photo does not show is not drawn,
    nor is a curve of which the photo shows no copy at all: a stray, as a patch in one repeat is to the
    averaging (the measured trace keeps it). A curve lying along one already taken is a piece of it. more: the curves found on the averaged
    map, added where none of these lies and the photo shows them (in_photo); the rest are added to refused, if given.
    sym_at(radius px): the symmetry there.
    Returns (curves, how many are copies)."""
    if not curves and not more:
        return [], 0
    z = ridge_map(c, ppm, (flat == 0) & (inside > 0) & (painted == 0))
    h, w = z.shape
    k = max(3, int(round(ppm)))

    def pts(q, n=40):
        t = np.linspace(q[3], q[4], n)
        return np.stack([q[0] + q[2] * np.cos(t), q[1] + q[2] * np.sin(t)], 1)

    def shown(q, reach=CURVE_COPY_M * ppm):
        """(mean ridge along q where it is strongest within reach, share of q it stands out along, offset, the middle
        value of the ridge along q where that is highest)"""
        offs = np.arange(-reach, reach + 0.1, 0.5)
        t = np.linspace(q[3], q[4], max(20, int((q[4] - q[3]) * q[2])))
        x = np.clip(np.round(q[0] + (q[2] + offs[:, None]) * np.cos(t)).astype(int), 0, w - 1)
        y = np.clip(np.round(q[1] + (q[2] + offs[:, None]) * np.sin(t)).astype(int), 0, h - 1)
        run = np.array([np.convolve(v, np.ones(k) / k, "same") for v in z[y, x]])
        i = int(run.mean(1).argmax())
        return (float(run.mean(1)[i]), float((run.max(0) > CURVE_RUN_Z).mean()), float(offs[i]),
                float(np.median(run, 1).max()))

    def moved(q, deg, mirror=None):
        cx, cy, r, t0, t1, width = q
        x, y = cx - P[0], cy - P[1]
        if mirror is not None:                      # reflected in the line at `mirror`, then turned
            m = 2 * math.radians(mirror)
            x, y = x * math.cos(m) + y * math.sin(m), x * math.sin(m) - y * math.cos(m)
            t0, t1 = m - t1, m - t0
        a = math.radians(deg)
        return (P[0] + x * math.cos(a) - y * math.sin(a), P[1] + x * math.sin(a) + y * math.cos(a),
                r, t0 + a, t1 + a, width)

    def in_photo(q):
        """Whether the photo shows a curve found on the averaged map only: at more than half its places round the design
        (each turn of the symmetry, mirror lines left out: a mirror image has places of its own) the ridge there is
        over CURVE_FAINT_Z, and CURVE_OVER times what it is at that many of the places the same curve is turned to between
        them, whichever way.
        That many places, not their mean: one strong line in one copy is in the average too. And the middle value
        along the curve, not the mean: turned, it passes the edges of discs, and a few bright spots there hid a true
        faint curve."""
        mid = 0.5 * (q[3] + q[4])
        n = sym_at(math.hypot(q[0] + q[2] * math.cos(mid) - P[0], q[1] + q[2] * math.sin(mid) - P[1]))["order"]
        half = lambda b: sorted((shown(moved(q, 360 * (j + b) / n))[3] for j in range(n)), reverse=True)[n // 2]  # noqa: E731
        at = half(0.0)
        return at > CURVE_FAINT_Z and at > CURVE_OVER * max(half(b) for b in CURVE_BETWEEN)

    def along(q, others, share=0.5):
        """Whether more than `share` of q runs within CURVE_COPY_M of one of others."""
        A = pts(q)
        return any((np.hypot(*(A[:, None] - pts(o)[None]).transpose(2, 0, 1)).min(1) < CURVE_COPY_M * ppm).mean() > share
                   for o in others)

    def once_each(found):
        """found without the weaker of two curves side by side where the other repeats of the design show one: a line
        read twice there. Where another repeat shows two as well, or none shows any, both stay."""
        found = list(found)
        strength = {id(q): shown(q, 0.3 * ppm)[0] for q in found}
        beside = lambda q, o: along(q, [o], CURVE_SAME) or along(o, [q], CURVE_SAME)  # noqa: E731
        for q in sorted(found, key=lambda q: strength[id(q)]):
            for o in [o for o in found if o is not q and strength[id(o)] >= strength[id(q)] and beside(q, o)]:
                mid = 0.5 * (o[3] + o[4])
                sym = sym_at(math.hypot(o[0] + o[2] * math.cos(mid) - P[0], o[1] + o[2] * math.sin(mid) - P[1]))
                there = [sum(along(k, [moved(q, 360 * j / sym["order"]), moved(o, 360 * j / sym["order"])]) for k in found)
                         for j in range(1, sym["order"])]
                if there and max(there) == 1:
                    found = [k for k in found if k is not q]
                    break
        return found

    out, copies, put = [], 0, []
    left = sorted(curves, key=lambda q: -(q[4] - q[3]) * q[2])
    while left:
        q = left.pop(0)
        if along(q, out):
            continue
        # a copy put in earlier and this curve, seen in the photo, may be one line read twice, a little apart
        # (CC-2021-GB-0017): the one seen is kept
        twice = [o for o in put if along(o, [q], CURVE_SAME) or along(q, [o], CURVE_SAME)]
        put = [o for o in put if not any(o is k for k in twice)]
        out = [o for o in out if not any(o is k for k in twice)]
        copies -= len(twice)
        out.append(q)
        mid = 0.5 * (q[3] + q[4])
        sym = sym_at(math.hypot(q[0] + q[2] * math.cos(mid) - P[0], q[1] + q[2] * math.sin(mid) - P[1]))
        n, mirrors = sym["order"], [None] if sym["mirror"] is None else [None, sym["mirror"]]
        alone = True
        between = max(shown(moved(q, 360 * (j + b) / n, m))[0] for j in range(n) for b in (0.35, 0.5, 0.65) for m in mirrors)
        for m in mirrors:
            for j in range(n):
                t = moved(q, 360 * j / n, m)
                if along(t, out):
                    alone = alone and not along(t, [o for o in out if o is not q])
                    continue
                same = next((o for o in left if np.hypot(*(pts(o, 3) - pts(t, 3)).T).max() < CURVE_COPY_M * ppm), None)
                if same is not None:                # seen there: as it was seen
                    out.append(same)
                    alone = False
                    left = [o for o in left if o is not same]
                    continue
                top, share, off, _ = shown(t)
                piece = along(t, [o for o in left if along(o, [t])])
                if piece or (top > between and top >= CURVE_RUN_Z and share >= CURVE_COPY_UP):
                    out.append((t[0], t[1], t[2] + off, *t[3:]))
                    put.append(out[-1])
                    copies += 1
                    alone = False
        if alone:
            out = [o for o in out if o is not q]
    out = once_each(out)
    for q in more:
        if along(q, out, CURVE_SAME):
            continue
        if in_photo(q):
            out.append(q)
        elif refused is not None:
            refused.append(q)
    return out, copies


def curve_shape(arc, M, ppm):
    """A thin curve (px, from thin_curves) as an "arc" shape in metres, on the circle it was found on: its
    ends, middle and width stay where they were seen, however short it is. (A circle fitted again through
    points of the curve itself, each rounded to the millimetre, has nothing to go on when the curve is
    short: a 0.3 degree piece of a 20 m ring came out with a radius of about a metre.)"""
    cx, cy, r, t0, t1, width = arc
    return ring_arc_shape((cx, cy, r - width / 2, r + width / 2, t0, t1), M, ppm)


def ring_arc_shape(arc, M, ppm):
    """An arc about a known centre (px: a piece of a thin ring, from ring_arcs, or a thin curve) as an
    "arc" shape in metres, the way circles are: M of the centre, radii over ppm. M must be a plain scale
    of ppm, y turned over, as it is in vectorise(): the affine that makes the ring round (round_up) is
    applied to the map before anything is traced, and is not in M. The px frame's anticlockwise is
    clockwise in metres (y up), so the piece starts at its t1 end."""
    cx, cy, ri, ro, t0, t1 = arc
    x, y = M((cx, cy))
    mid = (ri + ro) / 2
    ex, ey = M((cx + mid * math.cos(t1), cy + mid * math.sin(t1)))
    a0, sw = math.degrees(math.atan2(ey - y, ex - x)) % 360, math.degrees(t1 - t0)
    if sw >= 359.995:           # all the way round (a curve's ends can run past each other): 0 to 360 exactly
        a0, sw = 0.0, 360.0
    r_in, r_out = round(ri / ppm, 3), round(ro / ppm, 3)
    return {"type": "arc", "cx": x, "cy": y, "r_in": r_in, "r_out": max(r_out, r_in + 0.001),
            "a0": round(a0, 2), "a1": round(a0 + sw, 2), "fill": "flat"}


EXACT_ARC_M = 1.0       # arcs whose ends and middles fall within this of one another's copies are copies


def exact_arcs(shapes, centre, n, mirror_dir=None, tol=EXACT_ARC_M, only=None):
    """Arcs that are copies of one another under the symmetry made exact copies of their mean: each arc
    is taken as three points (its ends and middle, anticlockwise) and a width; an arc's copies under the
    group's maps whose points fall within tol of another's are one set, averaged in one repeat and copied
    back round. Each repeat gives a set one arc at most, so two short arcs side by side stay two. The
    mean's radius is that of the circle through its three points, but never outside its copies' own: on
    arcs a few pixels long the averaged points do not determine a circle, and it can come out near zero.
    Returns how many arcs were made exact."""
    O = np.asarray(centre, float)
    G = _group(n, mirror_dir)
    # (an arc all the way round has no ends to average: left as it was traced)
    idx = [i for i, s in enumerate(shapes) if s["type"] == "arc" and (only is None or i in only) and shp.sweep(s) < 359.99]
    radius = lambda s: 0.5 * (s["r_in"] + s["r_out"])  # noqa: E731

    def three(s):
        return np.array([[s["cx"] + radius(s) * math.cos(math.radians(a)), s["cy"] + radius(s) * math.sin(math.radians(a))]
                         for a in (s["a0"], 0.5 * (s["a0"] + s["a1"]), s["a1"])])
    sets = []           # [[(shape index, map's index in G, points under it, unit vector outward at the middle)]]
    for i in idx:
        P = three(shapes[i]) - O
        u = (P[1] + O - (shapes[i]["cx"], shapes[i]["cy"])) / radius(shapes[i])
        hit = None
        for st in sets:                                 # the set it lies nearest, by the first map that fits
            fits, taken = [], {m[1] for m in st}
            for k, g in enumerate(G):
                if k in taken:
                    continue
                Q, v = P @ g.T, g @ u
                if np.linalg.det(g) < 0:                # a mirror image runs the other way
                    Q = Q[::-1]
                far = np.hypot(*(Q - st[0][2]).T).max()
                if far < tol and v @ st[0][3] > 0:
                    fits.append((far, st, k, Q, v))
            if fits and (hit is None or min(f[0] for f in fits) < near):
                hit, near = fits[0], min(f[0] for f in fits)
        if hit is None:
            sets.append([(i, 0, P, u)])
        else:
            hit[1].append((i, *hit[2:]))
    made = 0
    for st in sets:
        if len(st) < 2:                                 # no copy of it: left as it was traced
            continue
        mean, out = np.mean([m[2] for m in st], 0), np.mean([m[3] for m in st], 0)
        rs = [radius(shapes[m[0]]) for m in st]
        # their width: the mean of those the photo could tell, if it could tell any
        told = [m[0] for m in st if not shapes[m[0]].get("width_uncertain")]
        wm = float(np.mean([shapes[i]["r_out"] - shapes[i]["r_in"] for i in told or [m[0] for m in st]]))
        circle = _circ3(*mean)
        r = float(np.clip(circle[2], max(min(rs), wm / 2), max(rs))) if circle else float(np.mean(rs))
        if circle is None or r != circle[2]:            # through the mean middle, curving as the copies do
            circle = (*(mean[1] - r * out / np.hypot(*out)), r)
        for i, k, _, _ in st:
            Q = mean @ G[k] + O
            cx, cy = np.asarray(circle[:2]) @ G[k] + O
            ang = [math.degrees(math.atan2(q[1] - cy, q[0] - cx)) % 360 for q in Q]
            if np.linalg.det(G[k]) < 0:
                ang.reverse()
            a0, sw = ang[0], (ang[2] - ang[0]) % 360
            shapes[i].update(cx=round(float(cx), 3), cy=round(float(cy), 3), r_in=round(r - wm / 2, 3),
                             r_out=round(r + wm / 2, 3), a0=round(a0, 2), a1=round(a0 + sw, 2))
            if told:
                shapes[i].pop("width_uncertain", None)
            made += 1
    return made


# ---------------------------------------------------------------- polygons

def outline_edges(c, ppm, circles):
    """An outline (closed, px) cut into edges at its corners (Douglas-Peucker): [{"pts", "circle"}], an
    edge running along a kept circle marked with it."""
    ap = cv2.approxPolyDP(c.astype(np.float32).reshape(-1, 1, 2), max(1.5, CORNER_M * ppm), True)[:, 0, :]
    idx = sorted({int(np.argmin(np.hypot(c[:, 0] - p[0], c[:, 1] - p[1]))) for p in ap})
    if len(idx) < 2:
        idx = [0, len(c) // 2]
    n = len(c)
    edges = []
    for a, b in zip(idx, idx[1:] + [idx[0] + n]):
        seg = c[np.arange(a, b + 1) % n]
        on = next(((cx, cy, r) for cx, cy, r, *_ in circles
                   if len(seg) > 6 and np.abs(np.hypot(seg[:, 0] - cx, seg[:, 1] - cy) - r).max() < max(2.0, 0.015 * r)),
                  None)
        edges.append({"pts": seg, "circle": on})
    return edges


HOLE_FILLED = 0.7     # a hole in a leftover piece is a disc's when the disc covers this share of it


def _filled(c, filled):
    if filled is None:
        return False
    x, y, bw, bh = cv2.boundingRect(c)
    m = np.zeros((bh, bw), np.uint8)
    cv2.drawContours(m, [c], -1, 1, -1, offset=(-x, -y))
    return (filled[y:y + bh, x:x + bw][m > 0] > 0).mean() >= HOLE_FILLED


SPECK_M2 = 5.0        # a leftover piece smaller than this whose colour reads between the standing and the
SPECK_MID = (0.25, 0.75)   # flattened crop round it (this share of the way from one to the other) is where the
                      # map's threshold splits crop of one kind, not crop of the other: dropped. CC-2021-GB-0007's
                      # outer ring is faint on its left, and its map speckled: the pieces in it read 0.30-0.71;
                      # crop that is standing reads 0-0.2 (and its ring's notches, 0-0.17)
SPECK_NEAR_M = 3.0    # ... the crop round it read this far out


def _midway(colour, flat, piece, x, y, ppm):
    """Where a piece's mean colour sits from the standing (0) to the flattened (1) crop round it."""
    h, w = flat.shape
    pad = int(round(SPECK_NEAR_M * ppm))
    x0, y0 = max(0, x - pad), max(0, y - pad)
    x1, y1 = min(w, x + piece.shape[1] + pad), min(h, y + piece.shape[0] + pad)
    m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    m[y - y0:y - y0 + piece.shape[0], x - x0:x - x0 + piece.shape[1]] = piece
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * pad + 1, 2 * pad + 1))
    near = (cv2.dilate(m, ker) > 0) & (m == 0)
    C, F = colour[y0:y1, x0:x1], flat[y0:y1, x0:x1]
    if not (near & (F == 0)).any() or not (near & (F == 1)).any():
        return None
    cs, cf = float(np.median(C[near & (F == 0)])), float(np.median(C[near & (F == 1)]))
    if abs(cf - cs) < 1e-9:
        return None
    return (float(C[m > 0].mean()) - cs) / (cf - cs)


SHADE_STEP = 0.5      # standing crop shows a step at its edge. A standing piece, of any size, is flattened crop of
SHADE_MID = (0.25, 0.75)   # another shade if the step across its edge is under this share of the photo's own step
                      # between the two crops and its colour lies between theirs (as SPECK_MID, but against the whole
                      # photo: round a broad shade the crop nearby is shaded too, and _midway is misled). On rough
                      # synthetic photos the false ones read a step of 0.3-0.5, standing crop 0.65-1.1
                      # (docs/notes/wobbly-outlines-2026-12.md)
SHADE_NEAR_M = (0.1, 0.6)  # ... the step read between these distances either side of the edge
SHADE_EVEN = 1.25     # ... and it is no more uneven inside than this many times the flattened crop round it. Rows of
SHADE_ROUND_M = 3.0   # standing crop left between flattened ones read as a shade on average: CC-2021-GB-0017's striped
                      # cells, 1.5-2 times as uneven as the crop within this far of them. Shades: 0.2-0.9


def crop_colours(colour, flat, inside, ppm):
    """The colour map's middle value well inside the standing and the flattened crop, or None if there is too little of either."""
    ker = np.ones((3, 3), np.uint8)
    n = max(1, int(round(0.5 * ppm)))
    out = []
    for v in (0, 1):
        m = cv2.erode(((flat == v) & (inside > 0)).astype(np.uint8), ker, iterations=n) > 0
        if m.sum() < 50:
            return None
        out.append(float(np.median(colour[m])))
    return tuple(out) if abs(out[1] - out[0]) > 1e-9 else None


def only_shade(colour, flat, c, colours, ppm):
    """Whether a standing piece (its outline c, px) is only a shade in flattened crop: no step at its edge, and a colour between the two crops',
    evenly."""
    k = int(round(SHADE_ROUND_M * ppm))
    pad = k + 2
    x, y, bw, bh = cv2.boundingRect(c)
    x0, y0 = max(0, x - pad), max(0, y - pad)
    x1, y1 = min(flat.shape[1], x + bw + pad), min(flat.shape[0], y + bh + pad)
    m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    cv2.drawContours(m, [c], -1, 1, -1, offset=(-x0, -y0))
    C, F = colour[y0:y1, x0:x1], flat[y0:y1, x0:x1]
    lo, hi = (v * ppm for v in SHADE_NEAR_M)

    def ring(mask):
        d = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
        return (d > lo) & (d <= hi)
    within, beyond, body = ring(m) & (F == 0), ring(1 - m) & (F == 1), (m > 0) & (F == 0)
    if not (within.any() and beyond.any()):
        return False
    gap = colours[1] - colours[0]
    step = float(C[beyond].mean() - C[within].mean()) / gap
    level = float(C[body].mean() - colours[0]) / gap
    if step >= SHADE_STEP or not SHADE_MID[0] < level < SHADE_MID[1]:
        return False
    # the crop round it, clear of the map's edges
    clear = cv2.erode(F.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2) > 0
    about = clear & (m == 0) & (cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))) > 0)
    return bool(about.sum() > 20 and C[body].std() <= SHADE_EVEN * C[about].std())


def leftover_pieces(flat, painted, ppm, circles, min_m2=MIN_AREA_M2, keep=None, discs=None, rims=None, filled=None,
                    keep_standing=None, colour=None, dropped=None, wall_sides=None, colours=None):
    """[(edges, fill 1/0, area px, [holes' edges])] for what the circles and paths do not explain.

    keep: pixels left as painted (the paths, joined across the map's breaks on purpose), so no
    standing piece is cut back into them; keep_standing: the same for standing walls and flattened pieces. discs: where only the small discs (small_discs) are painted;
    a flattened piece is traced as if they weren't, and dropped if what the discs leave of it is
    less than min_m2: a disc on a ring explains the half the ring doesn't cover, but cut out of a
    larger area (triangles' points meeting at a disc) it would leave those points as slivers too
    small to keep, so that area is kept whole, disc and all. rims: (a band along the large discs' rims,
    the discs out to that band's outer edge) (large_discs); a piece wholly in the band is the rim's
    raggedness, and one under LARGE_SPECK_M2 in or touching a disc a hole in its lay or a spike of its
    rim: dropped. filled: where discs are drawn (small_discs, large_discs); a piece's hole that one
    fills (HOLE_FILLED of it) is left to the disc, drawn after the piece (repaint_covered). colour: the
    colour map the flattened crop's map was thresholded from; a piece under SPECK_M2 whose colour reads
    mid-way (SPECK_MID) is the threshold's speckle, dropped (counted in dropped["specks"]). wall_sides:
    within WALL_SIDE_M of a standing wall's edge; a standing piece under WALL_SPECK_M2 mostly in it
    (WALL_SIDE) is the wall's ragged edge, dropped. colours: the photo's two crops in the colour map (crop_colours);
    a standing piece, or a standing hole in a flattened one, that is only a shade (only_shade) is dropped, and its middle
    (px) and area (m2) kept in dropped["shades"]."""
    def shade(c):
        if colours is None or colour is None or not only_shade(colour, flat, c, colours, ppm):
            return False
        if dropped is not None:
            x, y = c[:, 0, :].mean(0)
            dropped.setdefault("shades", []).append((float(x), float(y), cv2.contourArea(c) / ppm ** 2))
        return True
    out = []
    k = max(3, int(round(0.35 * ppm)) | 1)
    for val in (1, 0):
        base = painted
        if discs is not None and val == 1:
            base = painted.copy()
            base[discs > 0] = 0
        diff = ((flat == val) & (base != val)).astype(np.uint8)
        if keep is not None and val == 0:
            diff[keep > 0] = 0
        if keep_standing is not None and val == 1:
            diff[keep_standing > 0] = 0
        diff = cv2.morphologyEx(diff, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
        cs, hier = cv2.findContours(diff, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        out_of = edge_out(diff)
        for i, c in enumerate(cs):
            if hier[0][i][3] != -1:
                continue
            area = cv2.contourArea(c)
            if area < min_m2 * ppm * ppm or 2 * area / max(cv2.arcLength(c, True), 1) < SLIVER_M * ppm:
                continue
            if rims is not None:
                x, y, bw, bh = cv2.boundingRect(c)
                piece = np.zeros((bh, bw), np.uint8)
                cv2.drawContours(piece, [c], -1, 1, -1, offset=(-x, -y))
                piece = piece.astype(bool)
                if not (piece & ~rims[0][y:y + bh, x:x + bw]).any() \
                        or (area < LARGE_SPECK_M2 * ppm * ppm and (piece & rims[1][y:y + bh, x:x + bw]).any()):
                    continue
            if wall_sides is not None and val == 0 and area < WALL_SPECK_M2 * ppm * ppm:
                x, y, bw, bh = cv2.boundingRect(c)
                piece = np.zeros((bh, bw), np.uint8)
                cv2.drawContours(piece, [c], -1, 1, -1, offset=(-x, -y))
                if wall_sides[y:y + bh, x:x + bw][piece > 0].mean() >= WALL_SIDE:
                    continue
            if colour is not None and area < SPECK_M2 * ppm * ppm:
                x, y, bw, bh = cv2.boundingRect(c)
                piece = np.zeros((bh, bw), np.uint8)
                cv2.drawContours(piece, [c], -1, 1, -1, offset=(-x, -y))
                zz = _midway(colour, flat, piece, x, y, ppm)
                if zz is not None and SPECK_MID[0] < zz < SPECK_MID[1]:
                    if dropped is not None:
                        dropped["specks"] = dropped.get("specks", 0) + 1
                    continue
            if val == 0 and shade(c):
                continue
            if discs is not None and val == 1:
                piece = np.zeros_like(diff)
                cv2.drawContours(piece, [c], -1, 1, -1)
                rest = cv2.morphologyEx(piece & (discs == 0), cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
                if rest.sum() < min_m2 * ppm * ppm:
                    continue
            holes, j = [], hier[0][i][2]
            while j != -1:
                if cv2.contourArea(cs[j]) >= min_m2 * ppm * ppm and not _filled(cs[j], filled) \
                        and not (val == 1 and shade(cs[j])):
                    holes.append(outline_edges(out_of(cs[j][:, 0, :]), ppm, circles))
                j = hier[0][j][0]
            out.append((outline_edges(out_of(c[:, 0, :]), ppm, circles), val, area, holes))
    return sorted(out, key=lambda t: -t[2])


# ---------------------------------------------------------------- smoothing: shared lines and arcs

LINE_TOL_M = 0.25          # an edge joins a line (or arc) if 90% of its outline lies this close to it
ANGLE_TOL_DEG = 2.0        # ... and it runs within this angle of the line
SHORT_M = 1.0              # a straight edge shorter than this between two others is a bump: dropped
SNAP_M = 0.4               # an edge goes on a construction line or circle if 90% of it lies this close
FREE_GAP_M = 2.5           # an edge on no construction line between two that are: dropped up to this long
KEPT_M2 = FREE_GAP_M ** 2  # an outline that takes in or leaves out more than this, simplified, is drawn plainer: more
                           # than dropping a bump may (at 1 m2 the notches between a hub's spokes came back)
ROUND_SHARE = 0.9          # an outline is a circle only if all of it lies within SNAP_M of that circle and it
                           # goes this share of the way round; a sliver along a circle's edge (star/hard/seed 2: a
                           # piece by the ring's inner edge, its edges all on it) is kept as its own outline
ROUND_GRAIN_M = 0.5        # an outline wanders independently of itself this far on (the map's edges: 0.4-2 m, so
                           # this counts the evidence for straight sides generously), ...
ROUND_SIDES_M = (0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5)  # ... its straight sides being looked for at these
                           # tolerances (Douglas-Peucker); a circle has to explain it better than the best of them ...
ROUND_BETTER = 10.0        # ... by this much, every number either uses costing the same (round_outline)


def _line_fit(p):
    m = p.mean(0)
    _, sv, vt = np.linalg.svd(p - m, full_matrices=False)
    return m, vt[0], float(sv[-1] / math.sqrt(len(p)))


def _line_dist(p, m, d):
    return np.abs((p[:, 0] - m[0]) * d[1] - (p[:, 1] - m[1]) * d[0])


def _circle_dist(p, c):
    return np.abs(np.hypot(p[:, 0] - c[0], p[:, 1] - c[1]) - c[2])


def _meet(a, b, near):
    """Where two supports (line or circle) cross, nearest to near; None if they do not."""
    if a["kind"] == "line" and b["kind"] == "line":
        A = np.array([a["d"], -b["d"]]).T
        if abs(np.linalg.det(A)) < math.sin(math.radians(5)):
            return None
        return a["m"] + np.linalg.solve(A, b["m"] - a["m"])[0] * a["d"]
    if a["kind"] == "circle" and b["kind"] == "line":
        a, b = b, a
    if a["kind"] == "line":                                   # line and circle
        cx, cy, r = b["c"]
        f = a["m"] - np.array([cx, cy])
        B, Cq = 2 * f @ a["d"], f @ f - r * r
        disc = B * B - 4 * Cq
        if disc < 0:
            return None
        pts = [a["m"] + t * a["d"] for t in ((-B - math.sqrt(disc)) / 2, (-B + math.sqrt(disc)) / 2)]
    else:                                                     # two circles
        (x0, y0, r0), (x1, y1, r1) = a["c"], b["c"]
        dd = math.hypot(x1 - x0, y1 - y0)
        if dd < 1e-6 or dd > r0 + r1 or dd < abs(r0 - r1):
            return None
        al = (r0 * r0 - r1 * r1 + dd * dd) / (2 * dd)
        hh = math.sqrt(max(r0 * r0 - al * al, 0))
        px, py = x0 + al * (x1 - x0) / dd, y0 + al * (y1 - y0) / dd
        pts = [np.array([px + hh * (y1 - y0) / dd, py - hh * (x1 - x0) / dd]),
               np.array([px - hh * (y1 - y0) / dd, py + hh * (x1 - x0) / dd])]
    return min(pts, key=lambda q: np.hypot(*(q - near)))


def strays(P, kind, geo, ppm):
    """The largest piece (m2) a simplified outline (kind, geo, as smooth gives) takes in or leaves out against the
    outline traced (P, points px): ground wider than an edge may move when put on a line or circle (SNAP_M either
    way), so straightening does not count."""
    if kind == "polygon":
        pts, mids = geo
        Q = shp.outline({"points": [tuple(map(float, q)) for q in pts], "mids": mids}, 1.0)
    else:
        a = np.linspace(0, 2 * math.pi, 181)[:-1]
        Q = np.c_[geo[0] + geo[2] * np.cos(a), geo[1] + geo[2] * np.sin(a)]
    Q, P = np.asarray(Q, float), np.asarray(P, float)
    lo = np.floor(np.minimum(P.min(0), Q.min(0))) - 1
    size = np.ceil(np.maximum(P.max(0), Q.max(0)) - lo).astype(int) + 2
    a, b = np.zeros((2, size[1], size[0]), np.uint8)
    for m, pts in ((a, P), (b, Q)):
        cv2.fillPoly(m, [np.round((pts - lo) * 16).astype(np.int32)], 1, cv2.LINE_8, 4)
    k = int(round(2 * SNAP_M * ppm)) | 1
    out = cv2.morphologyEx(a ^ b, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    n, _, stats, _ = cv2.connectedComponentsWithStats(out)
    return float(stats[1:, cv2.CC_STAT_AREA].max()) / ppm ** 2 if n > 1 else 0.0


def round_outline(P, circles, ppm):
    """The circle (px) fitted to a closed outline, if the outline is one of those the search found (circles) and
    choose_circles had no use for; or None. Such a circle is dropped when the crop either side of it is mostly
    flattened, as between CC-2020-GB-0024's second ring and its petals; its outline was then traced as
    straight sides.

    The outline must lie on the circle found (90% of it within SNAP_M, ROUND_SHARE of the way round), and a
    circle must explain it better than straight sides do: both are fitted to the outline and compared by the
    Bayesian information criterion, a circle costing 3 numbers and n sides 2n. Roundness is not assumed: rings
    with 9 or 12 straight sides keep them. More sides than the map's raggedness can show read as a circle (at
    a radius of 11 m and 0.1 m of raggedness, about 16)."""
    n = len(P)
    grains = float(np.hypot(*(P - np.roll(P, 1, axis=0)).T).sum()) / ppm / ROUND_GRAIN_M
    if n < 20 or grains < 8:
        return None
    if not any(np.percentile(_circle_dist(P, c), 90) < SNAP_M * ppm and _round_share(P, c) >= ROUND_SHARE for c in circles):
        return None
    fitted = fit_circle(P)
    rms, floor = float(np.sqrt(np.mean(_circle_dist(P, fitted) ** 2))), 0.01 * ppm

    def cost(e, numbers):
        return 2 * grains * math.log(max(e, floor)) + numbers * math.log(grains)
    sides = []
    for tol in ROUND_SIDES_M:
        ap = cv2.approxPolyDP(P.astype(np.float32).reshape(-1, 1, 2), tol * ppm, True)[:, 0, :]
        idx = sorted({int(np.argmin(np.hypot(P[:, 0] - q[0], P[:, 1] - q[1]))) for q in ap})
        if len(idx) < 3:
            continue
        sq = 0.0
        for a, b in zip(idx, idx[1:] + [idx[0] + n]):
            seg = P[np.arange(a, b) % n]
            if len(seg) > 2:
                sq += _line_fit(seg)[2] ** 2 * len(seg)
        sides.append(cost(math.sqrt(sq / n), 2 * len(idx)))
    if sides and min(sides) - cost(rms, 3) <= ROUND_BETTER:
        return None
    return fitted if strays(P, "circle", fitted, ppm) < MIN_AREA_M2 else None


def smooth(loops, ppm, given=(), unused=(), averaged=False):
    """Fit every edge of every outline to the fewest shared supports, then put each corner where its two
    edges' supports cross.

    loops: [[edge, ...], ...] (each edge {"pts", "circle"}). An edge is straight, or curved when a circle
    fits it much better than a line (sagitta over 0.15 m); an edge along a kept circle keeps it. Straight
    edges within ANGLE_TOL_DEG and LINE_TOL_M of one line share it, refitted to all their outline points:
    edges of different shapes on one long construction line become one line. Curved edges on one circle
    likewise share it. No angle, length or symmetry is assumed.
    given: construction lines and circles found across the whole design (construct.find_elements); an
    edge lying along one (90% of its points within LINE_TOL_M) is put on it as found, before anything
    else, so edges of shapes far apart share it exactly.
    unused: circles found that the circle choice dropped. An outline that would come out with corners though
    it is one of them (round_outline) is a circle, and its edges set no line for others to share.
    averaged: the map is averaged over the symmetry, which rounds every point off a little, as the copies' points never
    fall quite together. A curved edge there no longer than half round a circle SHORT_M across is a bump like a straight one.
    Returns ([(corners px, mids px or None per edge, rms px)] per loop, supports)."""
    tol = LINE_TOL_M * ppm
    sups = [dict(e, pts=[], fixed=True, given=True) for e in given]

    def add(kind, pts, **kw):
        sups.append(dict(kind=kind, pts=[pts], **kw))
        return len(sups) - 1

    def refit(s):
        if s.get("given"):
            return
        p = np.vstack(s["pts"])
        if s["kind"] == "line":
            s["m"], s["d"], _ = _line_fit(p)
        elif not s.get("fixed"):
            s["c"] = fit_circle(p)

    is_round = [None] * len(loops)
    if unused:
        plain = smooth(loops, ppm, given, averaged=averaged)
        if len(plain[0]) == len(loops):
            is_round = [None if kind == "circle" else round_outline(np.vstack([e["pts"][:-1] for e in loop]), unused, ppm)
                        for loop, (kind, _, _) in zip(loops, plain[0])]
        if not any(is_round):
            return plain
    edges = [e for loop, c in zip(loops, is_round) if c is None for e in loop]
    for e in edges:
        p = e["pts"]
        m, d, rms = _line_fit(p)
        e["len"] = float(np.hypot(*(p[-1] - p[0])))
        e["kind"] = "line"
        if e["circle"] is not None:
            e["kind"], e["c"] = "circle", e["circle"]
        elif len(p) >= 8 and rms > 0.04 * ppm:
            c = fit_circle(p)
            sag = c[2] - math.sqrt(max(c[2] ** 2 - (e["len"] / 2) ** 2, 0))
            if np.sqrt(np.mean(_circle_dist(p, c) ** 2)) < 0.5 * rms and sag > 0.15 * ppm and c[2] < 400 * ppm:
                e["kind"], e["c"] = "circle", c
        e["m"], e["d"] = m, d
    # longest first, so short edges join the lines long ones set
    for e in sorted(edges, key=lambda e: -len(e["pts"])):
        p = e["pts"]
        best = None
        for i, s in enumerate(sups):
            if s.get("given"):
                if s["kind"] == "line" and e["len"] > 2 * tol and abs(e["d"] @ s["d"]) < math.cos(math.radians(ANGLE_TOL_DEG * 2)):
                    continue
                dist = _line_dist(p, s["m"], s["d"]) if s["kind"] == "line" else _circle_dist(p, s["c"])
                q = float(np.percentile(dist, 90))
                if q < SNAP_M * ppm and (best is None or not best[2] or q < best[0]):
                    best = (q, i, True)
                continue
            if best is not None and best[2]:
                continue
            if s["kind"] != e["kind"]:
                continue
            if s["kind"] == "line":
                if abs(e["d"] @ s["d"]) < math.cos(math.radians(ANGLE_TOL_DEG)) and e["len"] > 2 * tol:
                    continue
                dist = _line_dist(p, s["m"], s["d"])
            else:
                if math.hypot(e["c"][0] - s["c"][0], e["c"][1] - s["c"][1]) > 3 * tol or abs(e["c"][2] - s["c"][2]) > 2 * tol:
                    continue
                dist = _circle_dist(p, s["c"])
            q = float(np.percentile(dist, 90))
            if q < tol and (best is None or q < best[0]):
                best = (q, i, False)
        if best is None:
            if e["kind"] == "line":
                e["sup"] = add("line", p, m=e["m"], d=e["d"])
            else:
                e["sup"] = add("circle", p, c=e["c"], fixed=e["circle"] is not None)
        else:
            e["sup"] = best[1]
            sups[best[1]]["pts"].append(p)
            refit(sups[best[1]])
    out = []
    for loop, c in zip(loops, is_round):
        if c is not None:
            P = np.vstack([e["pts"] for e in loop])
            out.append(("circle", c, float(np.sqrt(np.mean(_circle_dist(P, c) ** 2)))))
            sups.append(dict(kind="circle", pts=[], c=c, outline=True))
            continue
        # neighbouring edges on one support are one edge
        merged = []
        for e in loop:
            if merged and merged[-1]["sup"] == e["sup"]:
                merged[-1] = dict(merged[-1], pts=np.vstack([merged[-1]["pts"], e["pts"][1:]]))
            else:
                merged.append(dict(e))
        if len(merged) > 1 and merged[0]["sup"] == merged[-1]["sup"]:
            merged[-1] = dict(merged[-1], pts=np.vstack([merged[-1]["pts"], merged[0]["pts"][1:]]))
            merged.pop(0)
        # the whole outline on one circle, round it: that circle (a standing centre a wheel track touched,
        # flower/typical/seed 1, is a circle edge and a short straight one, whose corners meet in one point)
        P = np.vstack([e["pts"] for e in loop])
        whole = next((sups[e["sup"]]["c"] for e in merged if sups[e["sup"]]["kind"] == "circle"
                      and np.percentile(_circle_dist(P, sups[e["sup"]]["c"]), 90) < SNAP_M * ppm
                      and _round_share(P, sups[e["sup"]]["c"]) >= ROUND_SHARE
                      and strays(P, "circle", sups[e["sup"]]["c"], ppm) < MIN_AREA_M2), None)
        if whole is not None:
            out.append(("circle", whole, float(np.sqrt(np.mean(_circle_dist(P, whole) ** 2)))))
            continue
        if len(merged) == 1 and sups[merged[0]["sup"]]["kind"] == "circle":
            raw = _as_traced(loop)
            if raw is not None:
                out.append(raw)
            continue
        full = merged
        # drop bumps: a short straight edge whose neighbours' supports meet close by; up to FREE_GAP_M
        # when it lies on no construction line but both neighbours do (a notch where shapes touch)
        merged = [dict(e) for e in full]
        changed = True
        while changed and len(merged) > 2:
            changed = False
            for i, e in enumerate(merged):
                prv, nxt = merged[i - 1], merged[(i + 1) % len(merged)]
                free = (not sups[e["sup"]].get("given") and sups[prv["sup"]].get("given")
                        and sups[nxt["sup"]].get("given"))
                L = float(np.hypot(*(e["pts"][-1] - e["pts"][0])))
                blunt = (averaged and e["circle"] is None
                         and np.hypot(*np.diff(e["pts"], axis=0).T).sum() <= math.pi / 2 * SHORT_M * ppm)
                if len(merged) == 3 and not (averaged and "circle" in (sups[prv["sup"]]["kind"], sups[nxt["sup"]]["kind"])):
                    break                   # two edges left enclose something only if one is curved
                if not (sups[e["sup"]]["kind"] == "line" or blunt) or L > (FREE_GAP_M if free else SHORT_M) * ppm or prv["sup"] == nxt["sup"]:
                    continue
                q = _meet(sups[prv["sup"]], sups[nxt["sup"]], e["pts"][len(e["pts"]) // 2])
                if q is not None and np.hypot(*(q - e["pts"][len(e["pts"]) // 2])) < max(2 * SHORT_M * ppm, 1.5 * L):
                    prv["pts"] = np.vstack([prv["pts"], e["pts"][1:]])
                    merged.pop(i)
                    changed = True
                    break
        geo = _cornered(merged, sups, ppm)
        if strays(P, "polygon", geo, ppm) >= KEPT_M2:
            # simplified, it no longer encloses what was traced: every edge kept, and its ends where they were traced
            sups.append(dict(kind="outline", pts=[], plainer=True))
            merged, geo = full, _cornered(full, sups, ppm, meet=False)
            if strays(P, "polygon", geo, ppm) >= KEPT_M2:
                geo = (_as_traced(loop) or (None, geo))[1]
        pts, mids = geo
        lens = averaged and len(pts) == 2 and any(m is not None for m in mids)
        if len({(round(float(q[0])), round(float(q[1]))) for q in pts}) < (2 if lens else 3):
            # the corners collapsed (fewer than three apart): the outline as traced, not a shape with no area
            raw = _as_traced(loop)
            if raw is not None:
                out.append(raw)
            continue
        out.append(("polygon", (pts, mids), _rms(merged, sups)))
    return out, sups


def _cornered(edges, sups, ppm, meet=True):
    """An outline's (corners, mids) from its edges: each corner where its two edges' supports cross, if that is near
    where the edges were traced to end (or always there: meet=False)."""
    k, corners = len(edges), []
    for i in range(k):
        a, b = edges[i], edges[(i + 1) % k]
        near = a["pts"][-1]
        q = _meet(sups[a["sup"]], sups[b["sup"]], near) if meet else None
        corners.append(q if q is not None and np.hypot(*(q - near)) < (FREE_GAP_M + 0.5) * ppm else near)
    mids = [arc_mid(sups[e["sup"]]["c"], corners[i - 1], corners[i], e["pts"], ppm)
            if sups[e["sup"]]["kind"] == "circle" else None for i, e in enumerate(edges)]
    return [corners[i - 1] for i in range(k)], mids


def _round_share(pts, c, n=72):
    """The share of the way round circle c (cx, cy, r) that the points cover, in n equal angles."""
    a = np.arctan2(pts[:, 1] - c[1], pts[:, 0] - c[0])
    return len(np.unique(np.floor((a + math.pi) / (2 * math.pi) * n).astype(int) % n)) / n


def _as_traced(loop):
    """An outline kept as traced: a polygon on its edges' own corners, with the rms of its points from it.
    None when it has fewer than three corners."""
    pts = [e["pts"][0] for e in loop]
    if len(pts) < 3:
        allp = np.vstack([e["pts"] for e in loop])
        pts = list(allp[np.linspace(0, len(allp) - 1, min(len(allp), 12), endpoint=False).astype(int)])
    if len(pts) < 3:
        return None
    k = len(pts)
    P = np.vstack([e["pts"] for e in loop])
    d = np.min([[_seg_dist(q, pts[i], pts[(i + 1) % k]) for i in range(k)] for q in P], axis=1)
    return ("polygon", (pts, [None] * k), float(np.sqrt(np.mean(d ** 2))))


def arc_mid(c, p, q, pts, ppm):
    """The point on circle c halfway between corners p and q, round the way the edge's own points go. None (a
    straight edge) when the arc bulges under 2 cm.

    The corners are where the edge's neighbours meet it, so they turn the arc a little further or less far than
    its points: going the short way round between them took an edge 175 degrees long, its corners 181 apart, round
    the other side, and one nearly all the way round whose corners met or crossed to nothing (a disc joined to
    the ring by a neck, painted over)."""
    cx, cy, r = c
    wrap = lambda a: (a + math.pi) % (2 * math.pi) - math.pi  # noqa: E731
    ang = lambda v: math.atan2(v[1] - cy, v[0] - cx)  # noqa: E731
    a0 = ang(p)
    sweep = wrap(ang(q) - a0)
    k = np.unwrap(np.arctan2(pts[:, 1] - cy, pts[:, 0] - cx))
    own = float(k[-1] - k[0])
    # the long way round only where that is close to the way the points go: a speck's corners can move past each
    # other, and then neither way is, and it is drawn short
    sweep = next((v for v in (sweep - 2 * math.pi, sweep + 2 * math.pi) if abs(v - own) < math.pi / 2), sweep)
    if r * (1 - math.cos(sweep / 2)) < 0.02 * ppm:
        return None
    a = a0 + sweep / 2
    return (cx + r * math.cos(a), cy + r * math.sin(a))


def _rms(edges, sups):
    d = []
    for e in edges:
        s = sups[e["sup"]]
        d.append(_line_dist(e["pts"], s["m"], s["d"]) if s["kind"] == "line" else _circle_dist(e["pts"], s["c"]))
    d = np.concatenate(d)
    return float(np.sqrt(np.mean(d ** 2)))


# ---------------------------------------------------------------- the whole

def vectorise(bgr, f, weights_rgb, ring_m, tramlines, seed=0, fit=True, idealise=False, extent=None):
    """Vectorise a corrected photo.

    f: the draft's frame (trace.frame) before any rounding; ring_m: the outermost ring as (r_in, r_out) in
    metres about the frame's centre; tramlines: the design's tramline layer (metres, same frame).
    idealise: when the map matches itself turned (and mirrored) about the design's centre well enough
    (choose_symmetry), the map is averaged over those turns before any shape is fitted, so a break or
    a stray patch in one copy is outvoted by the others; info["symmetry"] says what was found either way.
    extent: an outline (px) a person drawing the marks put round the whole design, where parts of it lie outside the
    ring: the crop is read everywhere within it too. It only says where to look. The crops' levels, the rounding and
    the wheel tracks are still read from the ring; the symmetry is asked of the whole design. Without it nothing
    beyond the ring is read.
    Returns {"shapes", "tramlines", "round_affine" (or None), "info"} with metres in the rounded frame."""
    f = dict(f, A=None, Ainv=None)
    ppm = trace.px_per_m(f)
    C = trace.to_px(f, (0, 0))
    r_in, R = ring_m[0] * ppm, ring_m[1] * ppm
    h, w = bgr.shape[:2]
    yy, xx = np.mgrid[:h, :w]
    d0 = np.hypot(xx - C[0], yy - C[1])
    ring_disc = inside = d0 < R * 1.04
    if extent is not None:
        inside = inside | extent_mask(extent, (h, w))
    c = colour_image(bgr, weights_rgb)
    flat = threshold(c, ring_disc)
    band = (d0 > r_in) & (d0 < R)
    field = (d0 > R * 1.06) & (d0 < R * 1.2)
    info = {}
    # The marked ring is flattened and the field beyond it standing: flip the map if the ring reads lower.
    # Compared on the map's values, not on how much of the band is over the threshold, so that a ring a
    # little out of round (the band then lying half on the field) can't flip it.
    if band.any() and field.any() and c[band].mean() < c[field].mean():
        c = -c
        flat = threshold(c, ring_disc)
        info["map"] = "flattened crop darker"
    # the field: known standing crop, which tells a wrong level (field_level). Nothing of the design outlined beyond the ring, and no wheel tracks
    shown = cv2.erode((bgr.max(axis=2) > 8).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    around = (d0 > R * FIELD_M[0]) & (d0 < R * FIELD_M[1]) & shown
    if extent is not None:
        around &= ~extent_mask(extent, (h, w))
    wheels = np.zeros((h, w), np.uint8)
    for t in tramlines:
        ends = [tuple(int(round(v)) for v in trace.to_px(f, t["points"][k])) for k in (0, -1)]
        cv2.line(wheels, *ends, 1, max(1, int(round(2 * FIELD_TRACK_M * ppm))))
    clear = wheels == 0
    parted = lambda c, where: threshold(c, ring_disc, where)  # noqa: E731
    asked = (c, threshold(c, ring_disc, ring_disc | around), ring_disc & clear, around & clear, C, R)
    by_field = field_level(*asked)
    by_shine = shine_level(*asked) if by_field is None else None
    if by_field is not None:
        c, level, info["level_from_field"] = by_field
        parted = lambda c, where: ((c > level) & where).astype(np.uint8)  # noqa: E731
        flat = parted(c, ring_disc)
    elif by_shine is not None:
        c, (level, stand), info["level_from_shine"] = by_shine
        parted = lambda c, where: shine_map(c, level, stand, where, ppm)  # noqa: E731
        flat = parted(c, ring_disc)
    A, k = round_up(flat, C, R)
    info["out_of_round_pct"] = round(100 * (k - 1), 2)
    if A is not None:
        helps, before, after = rounding_helps(flat, A, C, R, ppm)
        if not helps:
            info["rounding_undone"] = {"on_a_circle": before, "after": after}
            A = None
    to_round = (lambda q: q) if A is None else (lambda q: tuple(A @ np.array([q[0], q[1], 1.0])))
    if A is not None:
        c = cv2.warpAffine(c, A, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    flat = parted(c, inside)
    bright = bgr.astype(np.float32).mean(axis=2)
    if A is not None:
        bright = cv2.warpAffine(bright, A, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if weights_rgb is not None:         # a colour mix: brightness places its edges (with brightness alone, no need)
        flat, info["edges"] = place_edges(flat, bright, inside, ppm)
    tram = [dict(t, points=[trace.to_m(f, to_round(trace.to_px(f, p))) for p in t["points"]]) for t in tramlines]
    tracks, missing, loose = [], [], []
    marked = [(trace.to_px(f, t["points"][0]), trace.to_px(f, t["points"][-1])) for t in tram]
    found, doubt, again = all_tracks(c, marked, C, R, ppm)
    if again:
        info["tracks_looked_for_again"] = again
    for t, line, tr in zip(tram, marked, found):
        if tr is None:
            tr = usual_tracks(line, ppm)
            missing.append(t.get("id", "?"))
            loose += tr
        tracks += tr
    # where no curve is read as one (thin_curves): along a track not found, or perhaps found in the wrong place
    unsure = loose + [q for i in doubt for q in usual_tracks(marked[i], ppm)]
    info["tracks_not_found"] = missing
    raw = remove_tracks(flat, tracks, ppm)
    flat = clean(raw.copy(), ppm) & inside.astype(np.uint8)
    flat, thin, lines, rel, info_thin = thin_crop(raw, flat, bright, inside, tracks, loose, ppm)
    info.update(info_thin)
    blur = photo_blur(flat, bright, ppm)
    if extent is not None:          # from here on the design is all there is within the outline, not the ring alone
        far = d0[flat > 0]
        ring_R, R = R, max(R, float(far.max()) if len(far) else R)
        info["beyond_ring"] = {"reach_m": round(R / ppm, 1), "ring_m": round(ring_R / ppm, 1),
                               "flattened_m2": round(float((flat.astype(bool) & ~ring_disc).sum()) / ppm ** 2, 1)}
    P = symmetry_centre(flat, C, R, ppm)
    sym = choose_symmetry(symmetry_scores(flat, P, R, ppm))
    P = finer_centre(flat, P, R, ppm, sym["order"])
    sym = true_mirror(flat, P, R, ppm, sym)
    info["symmetry"] = dict(sym, centre=[round(v, 3) for v in trace.to_m(f, P)], applied=False)
    flat_seen, c_seen, thin_seen = flat, c, thin
    bands_c, syms = [(0.0, float(R) * 2, tuple(P))], [sym]
    if idealise and sym["order"] > 1:
        bands_c = band_centres(flat, P, R, ppm, sym)
        if len({b[2] for b in bands_c}) > 1:
            info["symmetry"]["ring_centres"] = [[round(lo / ppm, 1), round(hi / ppm, 1),
                                                 [round(v, 3) for v in trace.to_m(f, Q)]] for lo, hi, Q in bands_c]
        syms = band_symmetries(flat, sym, bands_c, ppm)
        if any(s["order"] != sym["order"] for s in syms):
            info["symmetry"]["ring_orders"] = [
                dict({k: v for k, v in s.items()}, from_m=round(lo / ppm, 1), to_m=round(hi / ppm, 1))
                for (lo, hi, _), s in zip(bands_c, syms) if s["order"] != sym["order"]]
        # a thin ring about another centre than the design's is laid aside while the rest is averaged
        off_centre = rings_off_centre(flat, symmetrise_bands(flat, P, sym, bands_c, ppm, syms) >= 0.5, P, R, inside,
                                      ppm, seed)
        # thin curves are looked for on an average the wheel tracks are left out of
        c_curves, _, put_curves = lay_aside(fill_tracks(c, flat, tracks, ppm), flat, off_centre, ppm)
        c_curves = symmetrise_bands(c_curves, P, sym, bands_c, ppm, syms)
        c, flat, put_back = lay_aside(c, flat, off_centre, ppm)
        c = symmetrise_bands(c, P, sym, bands_c, ppm, syms)
        flat = clean((symmetrise_bands(flat, P, sym, bands_c, ppm, syms) >= 0.5).astype(np.uint8), ppm) & inside.astype(np.uint8)
        c_curves, _ = put_curves(c_curves, flat)
        c, flat = put_back(c, flat)
        if thin.any():                  # the cleaning would take the thin crop out again
            thin = (symmetrise_bands(thin, P, sym, bands_c, ppm, syms) >= 0.5).astype(np.uint8) & inside.astype(np.uint8) & (1 - flat)
            flat |= thin
        kept = thin_kept(flat_seen, flat, ppm)
        if kept is not None and kept < TIDY_KEEPS:
            flat, c, thin = flat_seen, c_seen, thin_seen        # traced as measured, with no tidied layer
            info["symmetry"]["not_tidied"] = {"thin_crop_kept": round(kept, 2)}
        else:
            info["symmetry"]["applied"] = True
            info["symmetry"]["rings_as_seen"] = len(off_centre)
    ring_cands = []
    found = find_circles(flat, ppm, R * 1.1, seed, rings=ring_cands)
    if thin.any():                      # thin lines joining a disc break up its edge: looked for without them too
        found += [q for q in find_circles(flat & (1 - thin), ppm, R * 1.1, seed)
                  if not any(math.dist(q[:3], k[:3]) < max(2.0, 0.2 * ppm) for k in found)]
    circles = (seen_circles if info["symmetry"]["applied"] else choose_circles)(flat, found, inside, ppm)
    # judged on the map as seen: averaging turns one bump of a ragged edge into a bump in every repeat, like corners
    circles, found, straight, told = drop_sided(flat_seen, circles, found, ppm)
    info.update(told)
    unused = [q[:3] for q in found if not any(q is k for k in circles)]
    painted, bands = paint_circles(flat, circles)
    # the round other edge of a ring whose sided edge was turned down: kept, but with the ring no longer painted it
    # sets nothing off, and the ring may be found as straight paths or walls (round_sided)
    round_side = [q[:3] for q in circles if not any(q[:3] == b[:3] for b in bands)] if straight else []
    # a thin ring whose edges were found but not kept: not round enough after correction for two circles
    # to explain it, or broken; traced as the arcs the map shows of it
    arcs = [a for ring in thin_ring_pairs(flat, found, circles, ppm, ring_cands) for a in ring_arcs(flat, ring, ppm)]
    # thin lines that bend, each on its own circle (the ones a ring or circle does not explain). Not on a map
    # averaged over the symmetry: they are where the photo shows them, not where the average puts them
    with_arcs = np.maximum(painted, paint_arcs(flat.shape, arcs))
    bent = thin_arcs(lines, rel, flat, with_arcs, ppm) if not info["symmetry"]["applied"] else []
    # paths that bend, on the map without either: those often tell half of such a path, up to where another crosses it.
    # And before the search for straight ones, which would cut them into straight pieces
    curved = curved_paths(c, flat, painted, ppm, inside, (lambda X: repeats(X, P, sym, bands_c, syms)) if info["symmetry"]["applied"] else None)
    unbent = np.maximum(painted, paint_arcs(flat.shape, arcs + bent))        # what is told with no such path read
    if curved and (arcs or bent):
        curved, left = longer_told(curved, arcs + bent, ppm)
        arcs, bent = [a for a in arcs if a in left], [a for a in bent if a in left]
    on_curved = paint_arcs(flat.shape, [a for chain in curved for a in chain])
    if curved:
        info["curved_paths"] = len(curved)
    if arcs:
        info["ring_arcs"] = len(arcs)
    if bent:
        info["thin_arcs"] = len(bent)
    painted = np.maximum(painted, paint_arcs(flat.shape, arcs + bent))
    on_circles = painted.copy()
    def disc_paint(ds):
        m = np.zeros_like(painted)
        for cx, cy, r in ds:
            cv2.circle(m, (int(round(cx * 16)), int(round(cy * 16))), int(round(r * 16)), 1, -1, cv2.LINE_8, 4)
        return m
    large = [q for q in large_discs(flat, painted, ppm, inside, seed=seed) if not on_sided(q, straight, ppm, -1)]
    small = [q for q in small_discs(flat, np.maximum(painted, disc_paint(large)), ppm, inside, tracks=tracks)
             if not on_sided(q, straight, ppm, -1)]
    discs = large + small
    disc_mask = disc_paint(discs)
    painted = np.maximum(painted, disc_mask)
    info["small_discs"] = len(small)
    if large:
        info["large_discs"] = len(large)
    paths = thin_paths(c, flat, np.maximum(on_circles, on_curved), ppm, inside, alone=True)
    if paths:
        paths, bends = round_sided(paths, flat, unused + round_side, ppm)
        if bends:
            info["paths_round"] = bends
    on_paths = np.maximum(paint_paths(np.zeros_like(painted), paths), on_curved)
    told = painted = np.maximum(painted, on_paths)
    if curved and info["symmetry"]["applied"]:
        # the search for faint curves tries circles by chance: what is told shifts its luck everywhere, and one false curve found is
        # copied round the design (loose_curves, hard, seed 398). It is given what it would be with no curved path read
        plain = round_sided(thin_paths(c, flat, unbent, ppm, inside, alone=True), flat, unused + round_side, ppm)[0]
        told = np.maximum(np.maximum(unbent, disc_mask), paint_paths(np.zeros_like(painted), plain))
    # standing walls in flattened crop (the dark lines of CC-2022-GB-0012's star): the same search on the
    # map turned over, in standing crop that a circle painted flattened leaves unexplained
    explained_standing = ((on_circles == 0) | (disc_mask > 0) | (on_paths > 0)).astype(np.uint8)
    walls = standing_walls(thin_paths(-c, ((flat == 0) & (inside > 0)).astype(np.uint8), explained_standing, ppm,
                                      inside), ppm, flat if info["symmetry"]["applied"] else None)
    if round_side:
        walls, bends = round_sided(walls, flat, round_side, ppm)
        if bends:
            info["walls_round"] = bends
    on_walls = paint_paths(np.zeros_like(painted), walls)
    painted[on_walls > 0] = 0
    told[on_walls > 0] = 0
    # a large disc is painted like a circle found by the circle search: what its ragged edge leaves round
    # it is too small to keep. Only a small one may be cut out of a larger area (leftover_pieces)
    disc_only = (disc_paint(small) > 0) & (on_circles == 0) & (on_paths == 0)
    M = lambda q: trace.to_m(f, q)  # noqa: E731
    fill = lambda v: "flat" if v else "standing"  # noqa: E731
    shapes = []
    for cx, cy, r, m in bands:
        x, y = M((cx, cy))
        shapes.append({"type": "circle", "cx": x, "cy": y, "r": round(r / ppm, 3), "fill": fill(m)})
    for cx, cy, r in discs:
        x, y = M((cx, cy))
        shapes.append({"type": "circle", "cx": x, "cy": y, "r": round(r / ppm, 3), "fill": "flat"})
    shapes += [ring_arc_shape(a, M, ppm) for a in arcs]
    shapes += [dict(ring_arc_shape(a, M, ppm), curve=True) for a in bent]
    for p, q, w in paths:
        shapes.append({"type": "path", "points": [M(p), M(q)], "width": round(w / ppm, 3)})
    for p, q, w in walls:
        shapes.append({"type": "path", "points": [M(p), M(q)], "width": round(w / ppm, 3), "fill": "standing"})
    info["paths"] = len(paths)
    if walls:
        info["standing_paths"] = len(walls)

    elems = construct.find_elements(flat, C, R, ppm, circles, seed=seed) if fit else []
    elems = [e for e in elems if e["kind"] != "circle" or not on_sided(e["c"], straight, ppm)]
    dropped = {}
    wall_sides = None
    if walls:
        ks = int(round(WALL_SIDE_M * ppm)) * 2 + 1
        wall_sides = cv2.dilate(on_walls, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ks, ks))) > 0
    rims = None
    if large:
        rims = (np.zeros(flat.shape, bool), np.zeros(flat.shape, bool))
        for cx, cy, r in large:
            x1, x2 = max(0, int(cx - r - LARGE_RIM_M * ppm)), min(flat.shape[1], int(cx + r + LARGE_RIM_M * ppm) + 1)
            y1, y2 = max(0, int(cy - r - LARGE_RIM_M * ppm)), min(flat.shape[0], int(cy + r + LARGE_RIM_M * ppm) + 1)
            yy, xx = np.mgrid[y1:y2, x1:x2]
            dd = np.hypot(xx - cx, yy - cy) - r
            rims[0][y1:y2, x1:x2] |= np.abs(dd) < LARGE_RIM_M * ppm
            rims[1][y1:y2, x1:x2] |= dd < LARGE_RIM_M * ppm
    pieces = leftover_pieces(flat, painted, ppm, circles, keep=on_paths, keep_standing=on_walls, discs=disc_only if small else None, rims=rims,
                             filled=disc_mask if discs else None, colour=c, dropped=dropped,
                             wall_sides=wall_sides,
                             # on a map averaged over the symmetry every step is blurred: not judged there
                             colours=None if info["symmetry"]["applied"] else crop_colours(c, flat, inside, ppm))
    if "specks" in dropped:
        info["specks_dropped"] = dropped["specks"]
    if "shades" in dropped:             # said, not silent: where each was, in metres, and its size
        info["shades_dropped"] = [{"at": [round(v, 2) for v in M((x, y))], "m2": round(a, 1)} for x, y, a in dropped["shades"]]
    loops, fills = [], []
    for edges, val, _, holes in pieces:
        loops.append(edges)
        fills.append(val)
        for h in holes:
            loops.append(h)
            fills.append(1 - val)
    traced, sups = smooth(loops, ppm, given=elems, unused=unused, averaged=info["symmetry"]["applied"])
    rounded = sum(bool(q.get("outline")) for q in sups)
    if rounded:
        info["outlines_round"] = rounded
    plainer = sum(bool(q.get("plainer")) for q in sups)
    if plainer:                     # simplified, they no longer enclosed what was traced (strays)
        info["outlines_kept_plainer"] = plainer
    for (kind, geo, rms), val in zip(traced, fills):
        if kind == "circle":
            x, y = M(geo[:2])
            s = {"type": "circle", "cx": x, "cy": y, "r": round(geo[2] / ppm, 3), "fill": fill(val)}
        else:
            pts, mids = geo
            s = {"type": "polygon", "points": [M(p) for p in pts], "fill": fill(val)}
            if any(m is not None for m in mids):
                s["mids"] = [M(m) if m is not None else None for m in mids]
        s["err"] = round(rms / ppm, 3)
        shapes.append(s)
    shapes, moved = repaint_covered(shapes, f, flat, C, R, each=info["symmetry"]["applied"])
    # a ring is drawn with an open hole: two circles are one only where the hole lies on standing crop
    shapes = _rings(shapes, lambda before, hole: not (paint(before, f, flat.shape)
                                                        & paint([dict(hole, fill="flat")], f, flat.shape)).any())
    if moved:
        info["moved_over_areas"] = moved
    # on a map averaged over the symmetry the ridge under a track is read from the other repeats
    on_track = []
    if not info["symmetry"]["applied"]:
        curves = thin_curves(c, flat, painted, ppm, inside, tracks, seed=seed, loose=unsure, dropped=on_track)
    else:
        curves = thin_curves(c_curves, flat, told, ppm, inside, [], seed=seed)
    if info["symmetry"]["applied"]:
        # those the photo shows, thin crop on the map (thin_crop) among them
        bare = flat_seen & (1 - thin_seen)
        seen = thin_curves(c_seen, bare, told & (1 - thin_seen), ppm, inside, tracks, seed=seed, loose=unsure,
                           dropped=on_track)

        def sym_at(r):
            return next((s for (_, hi, _), s in zip(bands_c, syms) if r < hi), syms[-1])
        refused = []
        curves, copied = curve_copies(seen, curves, c_seen, bare, told & (1 - thin_seen), ppm, inside, P, sym_at, refused)
        info["curves_seen"], info["curves_copied"] = len(seen), copied
        if refused:                 # found on the averaged map, but too faint in the photo to be told from chance
            info["curves_not_in_photo"] = len(refused)
    if on_track:                    # a wheel track read as a curve, or a curve mostly hidden by one: left out, and said
        info["curves_on_tracks"] = len(on_track)
    # drawn after the areas, as the faint ones are: a standing area round such a path would paint it out
    shapes += [dict(ring_arc_shape(a, M, ppm), curve=True) for chain in curved for a in chain]
    shapes += [dict(curve_shape(a, M, ppm), curve=True) for a in curves]
    info["widths"] = dict(measure_widths(shapes, f, bright, blur, ppm), blur_px=None if blur is None else round(blur, 2))
    for s in shapes:
        s.pop("curve", None)
    info["curves"] = len(curves)
    if info["symmetry"]["applied"]:
        before = disagreement(shapes, f, flat_seen, C, R)
        Pm = np.array(trace.to_m(f, P))

        def mirror_dir(deg):
            if deg is None:
                return None
            a = math.radians(deg)
            v = np.array(trace.to_m(f, (P[0] + 100 * math.cos(a), P[1] + 100 * math.sin(a)))) - Pm
            return tuple(v / np.hypot(*v))
        drop_straight(shapes)
        # each shape is made exact about the centre of the ring it lies in, and under that ring's symmetry
        rings_m = [(lo / ppm, hi / ppm, (tuple(trace.to_m(f, Q)), s["order"], mirror_dir(s["mirror"])))
                   for (lo, hi, Q), s in zip(bands_c, syms)]

        def ring_of(sh):
            if sh["type"] == "arc":
                q = float(np.hypot(*(np.asarray(shp.centroid(sh)) - Pm)))
            elif sh["type"] in ("polygon", "path"):
                q = float(np.median(np.hypot(*(np.asarray(sh["points"], float) - Pm).T)))
            elif np.hypot(sh["cx"] - Pm[0], sh["cy"] - Pm[1]) < 1.0:
                q = sh.get("r", sh.get("r_out", 0))
            else:
                q = float(np.hypot(sh["cx"] - Pm[0], sh["cy"] - Pm[1]))
            return next((i for i, (lo, hi, _) in enumerate(rings_m) if q < hi), len(rings_m) - 1)
        which = [ring_of(sh) for sh in shapes]
        sets, arcs_exact, ex = 0, 0, {"points": 0, "distinct": 0}
        for key in dict.fromkeys(b[2] for b in rings_m):
            Qm, order, mdir = key
            only = {i for i, w in enumerate(which) if rings_m[w][2] == key and shapes[i]["type"] != "arc"}
            arcs_exact += exact_arcs(shapes, Qm, order, mdir,
                               only={i for i, w in enumerate(which) if rings_m[w][2] == key and shapes[i]["type"] == "arc"})
            sets += replicate(shapes, Qm, order, mdir, score=lambda sh: disagreement(sh, f, flat, C, R), only=only,
                              price=copy_price(f, flat, C, R))
            e = exact_symmetry(shapes, Qm, order, mdir, only=only)
            ex = {k: ex[k] + e[k] for k in ex}
        drop_straight(shapes)
        ex["sets_made_exact"] = sets
        if arcs_exact:
            ex["arcs_made_exact"] = arcs_exact
        ex["disagree_pct_before"] = round(100 * before, 2)
        info["exact"] = ex
    # measured against the map as seen, before any averaging over the symmetry
    info["disagree_pct"] = round(100 * disagreement(shapes, f, flat_seen, C, R), 2)
    if fit:
        info["construction_found"] = {"lines": sum(e["kind"] == "line" for e in elems),
                                      "circles": sum(e["kind"] == "circle" for e in elems)}
        info["construction"] = construction(sups, M, ppm)
    used = [s for s in sups if len(s["pts"]) > 1 or (s.get("given") and s["pts"])]
    info["shared_lines"] = sum(s["kind"] == "line" for s in used)
    info["shared_arcs"] = sum(s["kind"] == "circle" for s in used)
    errs = [sh["err"] for sh in shapes if "err" in sh]
    info["edge_rms_m"] = round(float(np.median(errs)), 3) if errs else 0
    counts = {}
    for s in shapes:
        counts[s["type"]] = counts.get(s["type"], 0) + 1
        s["id"] = f"{'area' if s['type'] == 'polygon' else s['type']}{counts[s['type']]:02d}"
    info["circles"] = [round(float(r) / ppm, 2) for _, _, r, _ in circles]
    info["left_to_polygons"] = round(float(((painted != flat) & inside).mean()), 4)
    return {"shapes": shapes, "tramlines": tram, "round_affine": None if A is None else A.tolist(),
            "info": info, "construction": info.pop("construction", None), "flat_map": flat}


def paint(shapes, f, hw):
    """The shapes painted in order onto a standing field (1 flattened), px of frame f."""
    m = np.zeros(hw, np.uint8)
    for s in shapes:
        v = 1 if s.get("fill", "flat") == "flat" else 0
        if s["type"] == "polygon":
            P = shp.outline(s, 0.1) if s.get("mids") else s["points"]
            cv2.fillPoly(m, [np.round(np.array([trace.to_px(f, p) for p in P]) * 16).astype(np.int32)], v, cv2.LINE_8, 4)
        elif s["type"] == "path":
            k = trace.px_per_m(f)
            P = np.round(np.array([trace.to_px(f, p) for p in s["points"]]) * 16).astype(np.int32)
            for a, b in zip(P, P[1:]):
                cv2.line(m, tuple(int(v) for v in a), tuple(int(v) for v in b), v, max(1, int(round(s["width"] * k))),
                         cv2.LINE_8, 4)
        elif s["type"] == "arc":
            sw = shp.sweep(s)
            t = np.radians(s["a0"] + sw * np.linspace(0, 1, max(8, int(sw))))
            ring_pts = [(s["cx"] + rr * math.cos(a), s["cy"] + rr * math.sin(a))
                        for rr, ts in ((s["r_out"], t), (s["r_in"], t[::-1])) for a in ts]
            cv2.fillPoly(m, [np.round(np.array([trace.to_px(f, p) for p in ring_pts]) * 16).astype(np.int32)], v,
                         cv2.LINE_8, 4)
        elif s["type"] in ("circle", "ring"):
            c = trace.to_px(f, (s["cx"], s["cy"]))
            k = trace.px_per_m(f)
            r = s.get("r", s.get("r_out"))
            cv2.circle(m, (int(round(c[0] * 16)), int(round(c[1] * 16))), int(round(r * k * 16)), v, -1, cv2.LINE_8, 4)
            if s["type"] == "ring":
                cv2.circle(m, (int(round(c[0] * 16)), int(round(c[1] * 16))), int(round(s["r_in"] * k * 16)), 0, -1, cv2.LINE_8, 4)
    return m


def disagreement(shapes, f, flat, C, R):
    """The share of the disc (radius R px about C) where the painted shapes and the map differ."""
    h, w = flat.shape
    yy, xx = np.mgrid[:h, :w]
    disc = np.hypot(xx - C[0], yy - C[1]) < R
    # thin curves are narrower than the map can show (thin_curves): they are left out of the comparison
    drawn = paint([s for s in shapes if s["type"] != "arc"], f, flat.shape)
    return float(((drawn != flat) & disc).sum() / max(disc.sum(), 1))


def construction(sups, M, ppm):
    """The construction lines and circles the shapes' edges were put on, in metres: each line by the two
    ends of the stretch its edges cover, with "used_m" (edge length on it) and "rms_m" (how far the
    photo's edge points lie from it)."""
    out = []
    for s in sups:
        if not s.get("given") or not s["pts"]:
            continue
        p = np.vstack(s["pts"])
        used = round(sum(float(np.hypot(*(q[-1] - q[0]))) for q in s["pts"]) / ppm, 1)
        if s["kind"] == "line":
            t = (p - s["m"]) @ s["d"]
            a, b = M(s["m"] + t.min() * s["d"]), M(s["m"] + t.max() * s["d"])
            out.append({"type": "line", "points": [list(a), list(b)], "used_m": used, "rms_m": s.get("rms_m")})
        else:
            cx, cy, r = s["c"]
            x, y = M((cx, cy))
            out.append({"type": "circle", "cx": x, "cy": y, "r": round(r / ppm, 3), "used_m": used, "rms_m": s.get("rms_m")})
    for e in out:
        if e["rms_m"] is not None:
            e["rms_m"] = round(e["rms_m"], 3)
    return out


def _inside(poly, pts):
    """True if every point lies inside the polygon (even-odd rule)."""
    P = np.asarray(poly, dtype=np.float64)
    for x, y in pts:
        x1, y1 = P[:, 0], P[:, 1]
        x2, y2 = np.roll(x1, -1), np.roll(y1, -1)
        cross = (y1 > y) != (y2 > y)
        xs = x1 + (y - y1) * (x2 - x1) / np.where(y2 != y1, y2 - y1, 1e-12)
        if np.count_nonzero(cross & (x < xs)) % 2 == 0:
            return False
    return True


COVER_SLACK_M = 0.25    # an area covers a circle if the circle, drawn this much smaller, lies inside it: an area
                        # traced round a circle's edge cuts a corner here and there


def repaint_covered(shapes, f, flat, C, R, each=False):
    """Move circles, rings and paths that a later area covers whole to just after it.

    Areas are traced from what the circles leave unexplained; an area with a hole is drawn, and its hole
    drawn over it the other way, so a hole round the design's middle (a ring of blades round an inner ring
    and disc) paints out the inner circles that were already right, or a thin ring traced as short paths
    (CC-2020-GB-0007). An area is a polygon, or a circle where
    its outline is one. Shapes are drawn in order, so those circles go after the last area covering them.
    Tried with and without the paths, with the covering exact and with COVER_SLACK_M of give; the drawing that matches the flattened map
    best is kept, and only if it matches better than the shapes as they came. To be done before two circles
    are made one ring (_rings): the standing one, the ring's hole, may be all that is covered.
    each: then every path that a later area still lies over, in whole or in part, is asked about on its own, and moved to
    just after the last such area if the drawing then matches the map better. Paths run on into what they meet, so
    one can stick out of the area that hides nearly all of it (six of the nine on CC-2024-GB-0007).
    Returns (shapes, number moved)."""
    areas = {j: None if a["type"] == "circle" else (shp.outline(a, 0.1) if a.get("mids") else a["points"])
             for j, a in enumerate(shapes) if a["type"] in ("polygon", "circle")}

    def edge(s, slack):
        """Points round a circle or ring, or along a path, drawn in by slack."""
        if s["type"] != "path":
            r = max(s.get("r", s.get("r_out")) - slack, 0.0)
            return [(s["cx"] + r * math.cos(t), s["cy"] + r * math.sin(t))
                    for t in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
        pts = np.array(s["points"], float)
        at = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
        q = np.linspace(min(slack, at[-1] / 2), at[-1] - min(slack, at[-1] / 2), max(3, int(at[-1] / 0.5)))
        return list(zip(np.interp(q, at, pts[:, 0]), np.interp(q, at, pts[:, 1])))

    def covers(j, pts):
        if areas[j] is None:
            return all(math.dist(p, (shapes[j]["cx"], shapes[j]["cy"])) <= shapes[j]["r"] for p in pts)
        return _inside(areas[j], pts)
    best, kept, seen = None, (shapes, 0), []
    for kinds, slack in ((k, g) for k in (("circle", "ring"), ("circle", "ring", "path")) for g in (0.0, COVER_SLACK_M)):
        anchor = list(range(len(shapes)))
        for i, s in enumerate(shapes):
            if s["type"] in kinds:
                pts = edge(s, slack)
                anchor[i] = max([i] + [j + 0.5 for j in areas if j > i and covers(j, pts)])
        if anchor == list(range(len(shapes))) or anchor in seen:
            continue
        seen.append(anchor)
        moved = [shapes[i] for i in sorted(range(len(shapes)), key=lambda i: (anchor[i], i))]
        best = disagreement(shapes, f, flat, C, R) if best is None else best
        z = disagreement(moved, f, flat, C, R)
        if z < best:
            best, kept = z, (moved, sum(a != i for i, a in enumerate(anchor)))
    return _uncover(*kept, f, flat, C, R) if each else kept


def _uncover(shapes, n, f, flat, C, R):
    """repaint_covered's last step: each path that a later area lies over, put after it if that matches the map better."""
    shapes, best = list(shapes), None
    for s in [s for s in shapes if s["type"] == "path"]:
        i = next(k for k, q in enumerate(shapes) if q is s)
        own = paint([dict(s, fill="flat")], f, flat.shape) > 0
        over = [j for j in range(i + 1, len(shapes)) if shapes[j]["type"] in ("polygon", "circle")
                and shapes[j].get("fill", "flat") != s.get("fill", "flat")
                and (paint([dict(shapes[j], fill="flat")], f, flat.shape)[own] > 0).any()]
        if not over:
            continue
        best = disagreement(shapes, f, flat, C, R) if best is None else best
        moved = shapes[:i] + shapes[i + 1:over[-1] + 1] + [s] + shapes[over[-1] + 1:]
        z = disagreement(moved, f, flat, C, R)
        if z < best:
            shapes, best, n = moved, z, n + 1
    return shapes, n


def _rings(shapes, clear=None):
    """A flattened circle followed by a standing one about the same centre (within 0.3 m) is a ring.
    clear(shapes drawn before, the standing circle): whether the ring's hole may be left open; else the
    two stay circles."""
    out, i = [], 0
    while i < len(shapes):
        s = shapes[i]
        nxt = shapes[i + 1] if i + 1 < len(shapes) else None
        if (s["type"] == "circle" and s["fill"] == "flat" and nxt and nxt["type"] == "circle"
                and nxt["fill"] == "standing" and math.dist((s["cx"], s["cy"]), (nxt["cx"], nxt["cy"])) < 0.3
                and (clear is None or clear(out, nxt))):
            out.append({"type": "ring", "cx": round((s["cx"] + nxt["cx"]) / 2, 3), "cy": round((s["cy"] + nxt["cy"]) / 2, 3),
                        "r_in": nxt["r"], "r_out": s["r"]})
            i += 2
            continue
        out.append(s)
        i += 1
    return out


def extent_mask(extent, shape):
    m = np.zeros(shape, np.uint8)
    cv2.fillPoly(m, [np.round(np.asarray(extent, float)).astype(np.int32)], 1)
    return m > 0


def outer_ring(design):
    """(r_in, r_out) in metres of the outermost ring or disc."""
    best = max((s for s in design["shapes"] if s["type"] in ("ring", "circle")),
               key=lambda s: s.get("r_out", s.get("r", 0)), default=None)
    if best is None:
        return None
    return (best.get("r_in", 0.8 * best.get("r", 0)), best.get("r_out", best.get("r")))


def revectorise(draft, image_path, idealise=True):
    """Replace a tracer draft's shapes with the vectoriser's, in place. Returns the info.

    With idealise, a design the photo shows to be symmetric is traced again from its map averaged
    over the symmetry (vectorise), and the trace before that is kept as design["measured"]."""
    from geometry import shapes as shp
    ring = outer_ring(draft["design"])
    if ring is None:
        raise ValueError(f"{draft['formation_id']}: no ring in the draft to start from")
    bgr = cv2.imread(str(image_path))
    if bgr is None:
        raise ValueError(f"cannot read {image_path}")
    f = trace.frame(dict(draft, work=dict(draft["work"], round_affine=None)))
    args = (bgr, f, (draft["work"].get("colour_map") or {}).get("weights_rgb"), ring, draft["design"].get("tramlines", []))
    extent = draft["work"].get("extent")
    res = vectorise(*args, extent=extent)
    measured = None
    if idealise and res["info"]["symmetry"]["order"] > 1:
        measured, shades = res["shapes"], res["info"].get("shades_dropped")
        res = vectorise(*args, idealise=True, extent=extent)
        if not res["info"]["symmetry"]["applied"]:          # averaging would lose too much: one layer, as measured
            measured = None
        elif shades:          # left out of the measured layer (the tidied one is not judged): the record kept is the tidied one's
            res["info"]["shades_dropped"] = shades
    design = dict(draft["design"], shapes=res["shapes"], tramlines=res["tramlines"])
    design.pop("measured", None)
    design.pop("idealised", None)
    if measured is not None:
        # the trace as measured, for the symmetry analysis: the idealised shapes have the symmetry put in
        sy = res["info"]["symmetry"]
        design["idealised"] = {"rotation": sy["order"], "mirror_deg": sy["mirror"], "centre": sy["centre"],
                               "score": sy["score"], "mirror_score": sy["mirror_score"]}
        design["measured"] = {"shapes": measured}
    src = dict(design.get("source", {}))
    fitted = (res["info"].get("fit") or {}).get("used")
    src["method"] = ("src/geometry/vectorise.py: flattened-crop map, wheel tracks removed, "
                     + ("fewest shared lines and circles (construct.py)" if fitted else "fewest circles, polygons for the rest")
                     + (f"; outer ring made round ({res['info']['out_of_round_pct']}% out)"
                                                 if res["round_affine"] else "")
                     + (f"; idealised: map averaged over {res['info']['symmetry']['order']}-fold turns"
                        + (" and mirror lines" if res['info']['symmetry']['mirror'] is not None else "")
                        if res["info"]["symmetry"]["applied"] else "")
                     + "; " + src.get("method", "").split("; paths traced on")[0].replace("src/geometry/trace.py: ", ""))
    design["source"] = src
    shp.validate(design)
    draft["design"] = design
    draft["work"]["round_affine"] = res["round_affine"]
    draft["work"]["vectorise"] = res["info"]
    draft["work"]["construction"] = res["construction"]
    return res["info"]


def main():
    import argparse
    from geometry import rectify
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("formation_id", nargs="+")
    ap.add_argument("--measured", action="store_true",
                    help="trace as measured only, without averaging over the design's symmetry")
    a = ap.parse_args()
    for fid in a.formation_id:
        d = trace.load_draft(fid)
        if not d:
            raise SystemExit(f"{fid}: no draft; run trace.py trace first")
        info = revectorise(d, rectify.IMAGES / f"{fid}.jpg", idealise=not a.measured)
        trace.save_draft(d)
        print(f"{fid}: {len(d['design']['shapes'])} shapes; {info}")


if __name__ == "__main__":
    main()
