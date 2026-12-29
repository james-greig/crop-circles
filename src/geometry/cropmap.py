"""The flattened-crop probability map: evidence for a trace, not yet read by it.

For each pixel of a corrected photo near the formation (within ROI_R outer radii of its ring's centre, and
within GROW_M of flattened crop joined to it, so a design with no outer ring is covered too: grow):
  p_flat    the probability that the crop there is flattened (NaN where unknown or outside the map);
  unknown   0 where the photo shows the crop, else why it does not:
              1 outside the photo   the corrected image has no photo pixel behind it (exact, from the
                                    correction and the lens: rectify.warp's own rule);
              2 wheel track         within TRACK_HALF_M of a wheel track found in the field (bare soil);
              3 low contrast        the two crops cannot be told apart there. Decided per area: the light
                                    found near by is far from the field's (LIGHT_OFF), as under a deep shadow,
                                    and in it one of the crops would lie too close to the midway line between
                                    them, or past it (contrast, MIN_MARGIN). In the field's own light a faint
                                    or grainy crop is not low contrast: p_flat says how unsure each pixel is.
                                    And for the whole map, where two crops explain the photo no better than
                                    one (MIN_GAIN).

The model (docs/vectoriser-review-2026-12.md, "Probability map plan"):
  - the colour mix the tracer learnt (trace.colour_map), turned so flattened crop reads higher, as in
    vectorise.vectorise;
  - two classes, flattened and standing, each a normal distribution, with ONE shared spread and EVEN
    odds, refined from the vectoriser's threshold by EM. With a shared spread and even odds the 50% line
    lies midway between the crops, where a pixel half of each falls, so edges are not pushed either way
    (a spread per class pushed every edge out by about a pixel). Even odds: the share of flattened crop
    is what is measured, so it is not assumed;
  - edges: a learnt colour mix's edges are soft (JPEG keeps colour at half resolution), so within 2 px of
    them brightness decides, each crop's being read beside that edge (edge_odds);
  - the crops' levels are taken from readable areas only: crop in a deep shadow would otherwise be read as
    one "crop" and crop in the light as the other (_read);
  - light: "field" (one brightness per crop over the whole map) or "local" (each crop's brightness
    estimated within about LOCAL_M, falling back to the whole field's, in the light found there, where little
    of it is near: _em_local). The local version handles gradients and cloud shadow, and is weakest where
    broad laid crop changes brightness with the direction it was laid (it can call dark petals standing) and
    in faint, grainy crop far from anything flattened. "field" is the default; "local" is
    scored beside it on the benchmark (src/benchmark/map_bench.py).

Visitors' damage is flattened crop and the map says so: whether a flattened patch belongs to the design
is a later layer's question.

Needs numpy and OpenCV: the tracing environment (README.md).
`python src/geometry/cropmap.py <id>` maps a traced formation into the private cache (maps/<id>.npz, and
a picture, maps/<id>.png) and prints its summary and hash.
"""

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import cv2

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from geometry import homography as hg, trace, vectorise as vz  # noqa: E402

KNOWN, OUTSIDE, TRACK, LOW_CONTRAST = 0, 1, 2, 3
REASONS = {OUTSIDE: "outside the photo", TRACK: "wheel track", LOW_CONTRAST: "low contrast"}
ROI_R = 1.15            # the map covers this many outer radii about the design's centre
ITERATIONS = 6          # EM rounds from the threshold
LOCAL_M = 6.0           # local light: each crop's brightness estimated over this scale (Gaussian sd, metres) ...
LOCAL_PRIOR = 0.02      # ... weighed against the whole field's as if this share of the window were that crop
MIN_SHARE = 1e-3        # ... of each crop is allowed for everywhere, so that neither can be ruled out
ONE_LIGHT = 4           # local light's first rounds, with both crops held to one light (_em_local)
SETTLE = 2              # local light's last rounds, which place the levels without pushing edges (_em_local)
MIN_GAIN = 0.02         # two crops must explain the readable map better than one by this much (mean log likelihood
                        # a pixel), else the whole map is low contrast. Measured: pure noise -0.002 to -0.004; the
                        # faintest real formations so far 0.058-0.062 (CC-2021-GB-0007, -2022-GB-0012, -2020-GB-0024);
                        # synthetic star, hard, 0.84. (Splitting one bell curve gives the halves' means a separation
                        # of about 2.6 sd however alike the crops, so separation cannot be the test.)
AREA_M = 3.0            # low contrast is decided at each pixel from the light within about this far (Gaussian sd, metres)
MIN_MARGIN = 1.1        # ... and is where either crop, in that light, would lie less than this many sd on its own side
                        # of the midway line. Two crops 2.2 sd apart, 1.1 each side, are what gives MIN_GAIN.
LIGHT_OFF = 0.75        # ... provided the light there is under this share of the field's, or over 1 / this. Without it
                        # the test asks only how noisy a single pixel is, and grainy crop in good light fails: on real
                        # photos it blanked 16-93% of 6 formations of 20 that can be read (light 0.9-1.1 of the field's)
LIGHT_CORE = 0.1        # ... in at least this share of an unbroken patch that fails: then the whole patch is marked
SECTORS = 72            # the marked ring and its field are compared in this many directions, to find the lit ones
LIT_SHARE = 0.75        # a direction is lit when its field is at least this share of the brightest directions'
GROW_M = 4.0            # the map reaches this far past flattened crop joined to the design ...
JOIN_M = 10.0           # ... a piece being joined when it is this close to one already in
GROW_THIN_M = 0.8       # ... but does not follow flattened-looking lines thinner than this (wheel tracks are 0.45 m,
                        # and look wider in a learnt colour mix), nor anything this close to a known track:
GROW_TRACK_M = 1.0      # (metres either side of its centre)
TRACK_TURN_DEG = 2      # an unmarked track lies within this many degrees of the marked tramlines' direction ...
TRACK_SHOWN = 0.6       # ... and at least this share of its length shows
TRACK_RUN_M, TRACK_WIDE_M = 12.0, 1.5   # an unmarked track is a run at least this long and under this wide
LINE_WIDE_M = 3.2       # a line across the field (field_lines): narrower than this (a tramline's two tracks run together
                        # are about 2.4 m) ...
LINE_SHOWN = 0.6        # ... showing over this share of the way from one edge of the photo to the other, both past the
                        # design's surroundings and in all (broad flattened crop on the way left out) ...
LINE_SIDE = 0.4         # ... and over this share on each side of the design ...
LINE_CLEAR = 0.4        # ... by this much more than the field LINE_BESIDE_M to either side of it ...
LINE_BESIDE_M = (3.0, 5.0)
LINE_SOLID = 0.3        # ... and its middle, blurred by 0.5 m, this solid (loose grain: 0.25 at most; pale tracks: 0.47 up)
LINE_LEAST_M = (8.0, 20.0)      # ... where at least this much of the way can be seen, past the surroundings and in all
LINE_APART_M = 1.0      # a line has a partner when another runs the same way (TRACK_TURN_DEG), at least this far from it
LINE_PPM = 4.0          # looked for at this many pixels a metre, in every direction, a degree apart
RING_AGREE = 0.1        # the draft's outermost ring is used if its radius is within this share of the marked circle's ...
MARKED_BAND_M = 0.5     # ... else the marked circle, the crop this far inside it being taken as flattened
FIELD_SHARE = 0.1       # flattened crop along more than this share of the photo's edge means the field is read as flattened
                        # (a marked disc in shade, the field in sun): nothing is followed. Real designs: 0-0.012;
                        # that fault: 0.48 (pictogram, shadow_60)
GROW_ROUNDS = 3         # the levels are read again over the wider area, and the area found again, at most this often
TRACK_HALF_M = vz.TRACK_HALF_M
TRACK_FALLBACK_M = 0.9  # a tramline whose tracks are not found: tracks assumed this far either side of the mark
MIN_VAR = 1.0
EDGE_SPREAD = 0.25      # an edge pixel's own uncertainty, as a share of the two crops' difference in brightness (edge_odds)
EDGE_NEAR_M = 0.7       # each crop's brightness beside an edge is that of its own pixels within about this far (Gaussian sd) ...
EDGE_PRIOR = 0.02       # ... weighed against its brightness further off as if this share of the window showed that
EDGE_BLUR_PX = 1.0      # the photo's blur (Gaussian sd), for crop too narrow to have pixels clear of its edges ...
NARROW_SHOWN = 0.7      # ... whose brightness is read only where this share of what a pixel shows is its own ...
CHANCE = 0.05           # ... and only in pieces of a size that the grain alone makes at most this often, against those read
VERSION = 7             # 2: brightness places the edges, low contrast per area, the whole design covered
                        # 3: low contrast only where the light is far from the field's
                        # 4: local light no longer follows the crop; lines across the whole field are not followed
                        # 5: those lines run with the marked tramlines; a design's own path is not one of them
                        # 6: at an edge, each crop's brightness is read beside that edge
                        # 7: ... but not by narrow pieces that may be grain (on trial: docs/notes/map-grain-2026-12.md)

ASSUMPTIONS = [
    "flattened and standing crop each have one brightness distribution (normal), with a shared spread",
    "even odds of flattened and standing before the photo is read",
    "the marked ring is flattened crop and the field just beyond it standing (which way round the colours go)",
    "where a tramline's tracks are not found, they lie 0.9 m either side of the marked line",
    "beside an edge each crop is as bright as its own pixels within about 0.7 m, the photo's blur being about a pixel",
    "a crop's colour values scale with the light (which areas are too dark or too bright to read)",
    "flattened crop within 10 m of flattened crop already in belongs to the area to map (not to the design)",
    "two long thin parallel lines a wheel gauge apart, along the tramlines, are wheel tracks: not followed",
    "a narrow line from one edge of the photo to the other, past the design on both sides, is the field's: not followed",
    "tramlines run side by side: such a line runs with the marked ones; with none marked, one alone through broad "
    "flattened crop is taken for the design's path",
]


def photo_px(H, lens, out_wh):
    """Where each corrected-image pixel looks in the photo, by rectify.warp's rule: (x, y, ok) arrays of the
    corrected image's shape, x and y as photo pixel indices; ok False where no photo point lies behind it
    (behind the camera, or past the lens's reach). H: the correction (lens-free photo px -> corrected px,
    rectify's result.H); lens: result.lens or None; out_wh: the corrected image's size."""
    w, h = out_wh
    inv = np.linalg.inv(np.asarray(H, float))
    xc, yc = np.meshgrid(np.arange(w, dtype=np.float64) + 0.5, np.arange(h, dtype=np.float64) + 0.5)
    X = inv[0, 0] * xc + inv[0, 1] * yc + inv[0, 2]
    Y = inv[1, 0] * xc + inv[1, 1] * yc + inv[1, 2]
    W = inv[2, 0] * xc + inv[2, 1] * yc + inv[2, 2]
    ok = W > 0
    W = np.where(ok, W, 1.0)
    px, py = X / W, Y / W
    if lens and lens.get("k"):                      # homography.distort, on arrays
        (cx, cy), R, k = lens["centre"], lens["R"], lens["k"]
        dx, dy = (px - cx) / R, (py - cy) / R
        ru = np.hypot(dx, dy)
        disc = 1 - 4 * k * ru * ru
        ok &= disc >= 0
        safe = np.maximum(ru, 1e-12)
        rd = np.where(ru < 1e-12, ru, (1 - np.sqrt(np.maximum(disc, 0))) / (2 * k * safe))
        sc = np.where(ru < 1e-12, 1.0, rd / safe)
        px, py = cx + R * dx * sc, cy + R * dy * sc
    return px - 0.5, py - 0.5, ok


def seen(H, lens, photo_wh, out_wh):
    """Corrected-image pixels with a photo pixel behind them (photo_px; photo_wh: the photo's size). The photo
    is taken at full size (warp reads a large photo downscaled, which moves this border by under a pixel)."""
    px, py, ok = photo_px(H, lens, out_wh)
    return ok & (px >= 0) & (py >= 0) & (px < photo_wh[0] - 1) & (py < photo_wh[1] - 1)


def two_crops_gain(c, m1, m0, v, share):
    """How much better (mean log likelihood a pixel) two crops, share of it flattened, explain values c than
    one normal distribution fitted to them. (The share here is only for this test: each pixel is still read
    at even odds.)"""
    c = c.astype(np.float64)
    share = min(max(share, 1e-3), 1 - 1e-3)
    l1 = -0.5 * (c - m1) ** 2 / v - 0.5 * np.log(2 * math.pi * v)
    l0 = -0.5 * (c - m0) ** 2 / v - 0.5 * np.log(2 * math.pi * v)
    two = np.logaddexp(l1 + math.log(share), l0 + math.log(1 - share))
    var = max(float(c.var()), MIN_VAR)
    one = -0.5 * (c - c.mean()) ** 2 / var - 0.5 * math.log(2 * math.pi * var)
    return float(two.mean() - one.mean())


def _blur(a, s):
    return cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)


def _wide_blur(a, s):
    """_blur for a wide s (a smooth answer), worked at a quarter of the size: about 15 times faster."""
    h, w = a.shape
    k = 4 if s >= 12 else 1
    small = cv2.resize(a.astype(np.float32), (max(1, w // k), max(1, h // k)), interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(small, (0, 0), s / k), (w, h), interpolation=cv2.INTER_LINEAR)


def _disc(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)


def narrow_crop(mask):
    """How strongly crop too narrow to have pixels clear of its edges shows at each of its pixels: the share of that
    pixel's brightness that is its own, after the photo's blur (EDGE_BLUR_PX); 0 elsewhere, and where under
    NARROW_SHOWN of it is (too narrow for its brightness to be told from its width)."""
    shown = _blur(mask, EDGE_BLUR_PX)
    broad = cv2.morphologyEx(mask, cv2.MORPH_OPEN, _disc(vz.EDGE_BAND_PX + 1)).astype(bool)
    return np.where(mask.astype(bool) & ~broad & (shown >= NARROW_SHOWN), shown, 0).astype(np.float32)


def opposite_grain(c, m1, m0):
    """Where each crop's grain strays as far from its own level as a misread pixel's does, but the other way:
    (standing crop's, flattened crop's). c: the map's values; m1, m0: the levels of flattened and standing crop. No crop
    reads there, so it is grain and nothing else, and its pieces show the sizes that chance makes."""
    half = (m1 - m0) / 2
    way = np.sign(half)
    return (way * (c - m0 + half) < 0).astype(np.uint8), (way * (c - m1 - half) > 0).astype(np.uint8)


def doubtful(mask, grain, fit):
    """The pixels of narrow crop (mask) in pieces no larger than the grain alone makes. grain: opposite_grain's for the
    crop round them. A piece is told from grain when, of the pieces its size or larger, those of the grain number at most
    CHANCE of those read."""
    def pieces(m):
        m = m & fit
        broad = cv2.morphologyEx(m, cv2.MORPH_OPEN, _disc(vz.EDGE_BAND_PX + 1))
        n, lab, stats, _ = cv2.connectedComponentsWithStats(m & ~broad & 1, connectivity=8)
        return lab, stats[:, cv2.CC_STAT_AREA]
    fit = fit.astype(np.uint8)
    lab, size = pieces(mask)
    got, chance = np.sort(size[1:]), np.sort(pieces(grain)[1][1:])
    if not len(got) or not len(chance):
        return np.zeros(mask.shape, bool)
    count = lambda a: len(a) - np.searchsorted(a, got)  # noqa: E731
    fails = got[count(chance) > CHANCE * count(got)]
    small = size <= (fails.max() if len(fails) else 0)
    small[0] = False
    return small[lab]


def edge_levels(flat, bright, fit, ppm, doubt=(False, False)):
    """Each crop's brightness beside each edge: {"near": (flattened, standing), "wide": the same from further off,
    "own": the pixels of each clear of any edge, "weight": the share of the wide window those are}, or None where one
    crop has none.

    wide: the mean of a crop's own clear pixels within about vz.EDGE_LOCAL_M, as in the trace. near: the same within
    about EDGE_NEAR_M, as laid crop's brightness turns with the direction it lies, right round a swirl; with it
    narrow crop's own pixels (narrow_crop), the other crop's share of their brightness taken off. Where
    little of the crop is that near, near leans on wide (EDGE_PRIOR). doubt: the narrow pixels of each crop that may
    be the other's grain (doubtful), which are not read."""
    clear = _disc(vz.EDGE_BAND_PX + 1)
    masks = (flat, (1 - flat).astype(np.uint8))
    own = [cv2.erode(m, clear).astype(bool) & fit for m in masks]
    if not own[0].any() or not own[1].any():
        return None
    s, near = vz.EDGE_LOCAL_M * ppm, EDGE_NEAR_M * ppm
    w = [_blur(o, s) for o in own]
    wide = [_blur(bright * o, s) / np.maximum(k, 1e-6) for o, k in zip(own, w)]
    out = []
    for m, o, mine, other, unsure in zip(masks, own, wide, wide[::-1], doubt):
        c = np.where(o, 1, narrow_crop(m) * (fit & ~np.asarray(unsure)))        # the share of each pixel's brightness that is this crop's
        step = _blur(c * (bright - other), near) + EDGE_PRIOR * (mine - other)
        out.append(other + step / (_blur(c * c, near) + EDGE_PRIOR))
    return {"near": out, "wide": wide, "own": own, "weight": w}


def edge_odds(flat, bright, fit, ppm, grain=None):
    """The log odds of flattened crop at the reading's edges, from brightness.

    flat: the colour mix's reading (1 flattened) over the whole image; bright: the photo's brightness,
    unblurred; fit: the pixels that show crop. The rule is the trace's (vectorise.place_edges): only pixels within
    vz.EDGE_BAND_PX of an edge of flat, each going to the crop whose brightness it is nearer, and only where the two
    differ by vz.EDGE_MIN_SD noise sd. But each crop's brightness is read beside the edge (edge_levels), where the
    trace takes it over 3 m. The edge is where brightness is halfway between the two crops, so a level wrong by the
    crop's own shading moves it, and moves it further in where the crop is darker than thought than out where it is
    brighter: the trace's way reads flattened crop small, and discs laid in a swirl oval as well.
    The odds are as the map's elsewhere (normal, one spread, even odds), the spread being the noise the clear
    pixels near by show about their own crop's brightness, and with it EDGE_SPREAD of the crops' difference: an
    edge pixel holds some of each crop, so how sure it is depends on where in the pixel the edge falls, not only
    on noise (noise alone made edge pixels far too sure).

    grain: opposite_grain's answer. A bright grain in standing crop can be read as flattened by the colour mix; read
    for its own brightness, it would confirm itself and grow (docs/notes/map-grain-2026-12.md). So round narrow pieces
    not told from grain (doubtful) both levels are those from further off. Returns (log odds, where they apply, info)."""
    band = _disc(vz.EDGE_BAND_PX)
    near = (cv2.dilate(flat, band) != cv2.erode(flat, band)) & fit
    doubt = (False, False)
    if grain is not None:
        doubt = [doubtful(m, g, fit) for m, g in ((flat, grain[0]), ((1 - flat).astype(np.uint8), grain[1]))]
    got = edge_levels(flat, bright, fit, ppm, doubt)
    if got is None:
        return np.zeros(flat.shape, np.float32), np.zeros(flat.shape, bool), {"placed_px": 0, "moved_px": 0}
    (mf, ms), (far_f, far_s), (own_f, own_s), (wf, ws) = (got[k] for k in ("near", "wide", "own", "weight"))
    if grain is not None:
        beside = cv2.dilate((doubt[0] | doubt[1]).astype(np.uint8), band).astype(bool)
        mf, ms = np.where(beside, far_f, mf), np.where(beside, far_s, ms)
    noise = 1.4826 * float(np.median(np.abs(bright[own_s] - far_s[own_s])))
    at = near & (wf > 1e-3) & (ws > 1e-3) & (np.abs(mf - ms) > vz.EDGE_MIN_SD * noise) & ((mf > ms) == (far_f > far_s))
    v = _blur(own_f * (bright - mf) ** 2 + own_s * (bright - ms) ** 2, vz.EDGE_LOCAL_M * ppm) / np.maximum(wf + ws, 1e-6)
    v = v + (EDGE_SPREAD * (mf - ms)) ** 2
    lo = (mf - ms) * (bright - (mf + ms) / 2) / np.maximum(v, MIN_VAR)
    moved = (lo > 0) != flat.astype(bool)
    return lo, at, {"edge_px": int(near.sum()), "placed_px": int(at.sum()), "moved_px": int((moved & at).sum())}


def _odds(lo):
    return (1 / (1 + np.exp(-np.clip(lo, -50, 50)))).astype(np.float32)


def lit_levels(c, bright, d0, ang, r_in, R, shown):
    """The two crops' levels in the photo's better light, from the marked ring and the field just beyond it,
    compared direction by direction: {"flat", "standing", "sd" (map values), "bright_flat",
    "bright_standing"}, or None where they cannot be had. A direction is in
    the light when its field is at least LIT_SHARE as bright as the brightest directions' (90th percentile)."""
    k = ((ang + math.pi) / (2 * math.pi) * SECTORS).astype(int) % SECTORS
    band, field = (d0 > r_in) & (d0 < R) & shown, (d0 > R * 1.06) & (d0 < R * 1.2) & shown
    b = [float(np.median(bright[field & (k == i)])) if (field & (k == i)).sum() >= 10 else np.nan
         for i in range(SECTORS)]
    if np.isnan(b).all():
        return None
    lit = np.nan_to_num(np.array(b), nan=0.0) >= LIT_SHARE * np.nanpercentile(b, 90)
    band, field = band & lit[k], field & lit[k]
    if band.sum() < 100 or field.sum() < 100:
        return None
    f, s = float(np.median(c[band])), float(np.median(c[field]))
    sd = 1.4826 * float(np.median(np.abs(c[field] - s)))
    if f - s < 2 * MIN_MARGIN * sd:
        return None
    return {"flat": f, "standing": s, "sd": max(sd, 1.0), "bright_flat": float(np.median(bright[band])),
            "bright_standing": float(np.median(bright[field]))}


def contrast(c, p, bright, fit, over, m1, m0, s, levels=None):
    """(margin, light). margin: how surely each crop would be read as itself in the light found at each pixel,
    in sd: the smaller of the two crops' distances from the reading's midway line, on its own side of it (below
    zero: the wrong side). light: the light there as a share of the field's.

    The light at a pixel is the brightness near by (Gaussian, s px) over what the crops read there would show
    in the field's light; a crop's value there is its field value in that light (the values are mixes of the
    photo's channels, so they scale with it). The sd is that of the map's values near by about their own
    crop's level there. It asks what the two crops would look like, not whether both are there, so plain
    standing crop in good light passes.
    p: the reading, midway between m1 and m0; fit: the pixels in the field's light; over: every pixel that
    shows crop; levels: the field's (flat, standing) map values and brightnesses, or None to take those of the
    crops as read over fit."""
    if levels is None:
        w1, w0 = p * fit, (1 - p) * fit
        n1, n0 = max(float(w1.sum()), 1e-6), max(float(w0.sum()), 1e-6)
        levels = (float((c * w1).sum()) / n1, float((c * w0).sum()) / n0,
                  float((bright * w1).sum()) / n1, float((bright * w0).sum()) / n0)
    g1, g0, b1, b0 = levels
    L = _wide_blur(bright * over, s) / np.maximum(_wide_blur((p * b1 + (1 - p) * b0) * over, s), 1e-6)
    w1, w0 = p * over, (1 - p) * over
    n1, n0 = _wide_blur(w1, s), _wide_blur(w0, s)
    r1 = c - _wide_blur(c * w1, s) / np.maximum(n1, 1e-6)
    r0 = c - _wide_blur(c * w0, s) / np.maximum(n0, 1e-6)
    v = _wide_blur(w1 * r1 ** 2 + w0 * r0 ** 2, s) / np.maximum(n1 + n0, 1e-6)
    mid = (np.asarray(m1) + np.asarray(m0)) / 2
    return np.minimum(L * g1 - mid, mid - L * g0) / np.sqrt(np.maximum(v, MIN_VAR)), L


def poor_light(over, *a, **kw):
    """The pixels of over whose light is too far from the field's to tell the crops apart (contrast's other
    arguments follow): the patches of failing margin with a changed light (LIGHT_OFF) in at least LIGHT_CORE
    of them. The whole patch, not only its dark core: a shadow's soft edge fails too, and flattened crop in
    shade passes for standing crop in good light, so the light there looks unchanged."""
    c, p, bright, fit = a[:4]
    margin, light = contrast(c, p, bright, fit, over, *a[4:], **kw)
    fails = over & (margin < MIN_MARGIN)
    off = fails & ((light < LIGHT_OFF) | (light > 1 / LIGHT_OFF))
    if not off.any():
        return off
    n, lab = cv2.connectedComponents(fails.astype(np.uint8), connectivity=8)
    size, core = np.bincount(lab.ravel(), minlength=n), np.bincount(lab[off], minlength=n)
    keep = core >= np.maximum(1, LIGHT_CORE * size)
    keep[0] = False
    return keep[lab]


def _em(c, bright, start, fit, light, S):
    """Two crops, one spread, even odds, from the reading start: (p over the image, m1, m0, v)."""
    if light == "local":
        return _em_local(c, bright, start, fit, S)
    p = start.astype(np.float32)
    for _ in range(ITERATIONS):
        w1, w0 = p * fit, (1 - p) * fit
        n1, n0 = _both(w1, w0)
        m1, m0 = float((c * w1).sum() / n1), float((c * w0).sum() / n0)
        v = max(float((w1 * (c - m1) ** 2 + w0 * (c - m0) ** 2).sum() / (n1 + n0)), MIN_VAR)
        # even odds and one spread: the log odds are linear in c, zero midway between the means
        p = _odds(((c - m0) ** 2 - (c - m1) ** 2) / (2 * v))
    return p, m1, m0, v


def _both(w1, w0):
    n1, n0 = float(w1.sum()), float(w0.sum())
    if n1 < 1 or n0 < 1:
        raise ValueError("the map reads one crop only: flattened and standing cannot be told apart")
    return n1, n0


def _em_local(c, bright, start, fit, S):
    """_em in local light: each crop's level, and the spread, estimated within about S px (Gaussian) of each pixel.

    How much a pixel counts towards a crop's level depends on how much of that crop there is near by (share), not
    on even odds. At even odds the grain of open field alone counts as a few % of flattened crop there; with no
    real flattened crop near to outweigh it, the flattened level sinks to the grain's, more field passes for
    flattened crop, and round after round the light follows the crop (CC-2021-GB-0017). The reading itself
    stays at even odds.

    Where there is little of a crop near by, its level is the whole field's (as if LOCAL_PRIOR of the window were
    that crop there) in the light found near by, and the light is the brightness there over what the crops read
    there would show in the field's.

    For the first ONE_LIGHT rounds the shares are judged with both crops at the field's levels in that one light, and
    so as far apart as they are in the field: two levels free to move can split the grain of a single crop
    between them. After that each crop's own level counts, as crop laid another way is brighter or darker in the
    same light (one light throughout read 11% of standing_islands wrongly).

    The last SETTLE rounds count a pixel towards the crops by the reading (even odds), scaled so that each crop
    keeps the total its share gives it: a crop's own share alone gives a mixed edge pixel to whichever crop there
    is more of, which pushes the edges of thin flattened crop inwards."""
    blur = lambda a: _wide_blur(a, S)  # noqa: E731
    p = r = start.astype(np.float32)
    near, share = np.maximum(blur(fit), 1e-6), None
    rounds = ONE_LIGHT + ITERATIONS
    for k in range(rounds + SETTLE):
        w1, w0 = r * fit, (1 - r) * fit
        if k >= rounds:
            e1, e0 = p * fit, (1 - p) * fit
            w1 = e1 * np.minimum(blur(w1) / np.maximum(blur(e1), 1e-6), 1)
            w0 = e0 * np.minimum(blur(w0) / np.maximum(blur(e0), 1e-6), 1)
        n1, n0 = _both(w1, w0)
        g1, g0 = float((c * w1).sum() / n1), float((c * w0).sum() / n0)
        b1, b0 = float((bright * w1).sum() / n1), float((bright * w0).sum() / n0)
        here = ((blur(bright * fit) + LOCAL_PRIOR * b0) / (blur((r * b1 + (1 - r) * b0) * fit) + LOCAL_PRIOR * b0))
        m1 = (blur(c * w1) + LOCAL_PRIOR * g1 * here) / (blur(w1) + LOCAL_PRIOR)
        m0 = (blur(c * w0) + LOCAL_PRIOR * g0 * here) / (blur(w0) + LOCAL_PRIOR)
        off = w1 * (c - m1) ** 2 + w0 * (c - m0) ** 2
        v_all = float(off.sum() / (n1 + n0))
        v = np.maximum((blur(off) + LOCAL_PRIOR * v_all) / (blur(fit) + LOCAL_PRIOR), MIN_VAR)
        odds = ((c - m0) ** 2 - (c - m1) ** 2) / (2 * v)
        p = _odds(odds)                                     # at even odds
        if k < ONE_LIGHT:
            odds = ((c - g0 * here) ** 2 - (c - g1 * here) ** 2) / (2 * max(v_all, MIN_VAR))
        now = p if share is None else _odds(odds + np.log((share + MIN_SHARE) / (1 - share + MIN_SHARE)))
        share = blur(now * fit) / near
        r = _odds(odds + np.log((share + MIN_SHARE) / (1 - share + MIN_SHARE)))
    return p, m1, m0, v


def _tracks(c, f, tramlines, C, R, ppm):
    """Each tramline's two tracks in corrected px (vectorise.find_tracks), or the fallback; and the ids of
    tramlines whose tracks were not found."""
    tracks, missing = [], []
    for t in tramlines:
        line = (trace.to_px(f, t["points"][0]), trace.to_px(f, t["points"][-1]))
        tr = vz.find_tracks(c, line, C, R, ppm)
        if tr is None:
            a, b = np.asarray(line[0], float), np.asarray(line[1], float)
            u = (b - a) / np.linalg.norm(b - a)
            n = np.array([-u[1], u[0]])
            tr = [(a + n * s * TRACK_FALLBACK_M * ppm, b + n * s * TRACK_FALLBACK_M * ppm) for s in (-1, 1)]
            missing.append(t.get("id", "?"))
        tracks += [(tuple(map(float, a)), tuple(map(float, b))) for a, b in tr]
    return tracks, missing


def track_mask(tracks, shape, ppm, half_m=TRACK_HALF_M):
    h, w = shape
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    m = np.zeros(shape, bool)
    for a, b in tracks:
        a, b = np.asarray(a, float), np.asarray(b, float)
        u = (b - a) / np.linalg.norm(b - a)
        n = np.array([-u[1], u[0]])
        m |= np.abs((xx - a[0]) * n[0] + (yy - a[1]) * n[1]) < half_m * ppm
    return m


def _read(c, bright, fit, ref, light, ppm):
    """The two crops read over the pixels fit, and where among them the reading cannot be trusted (low
    contrast, per area). ref: lit_levels' answer. An area is low contrast when it fails (contrast) both against
    the levels the marked ring and its field show in the light and against the map's own: the map's levels
    drift where flattened crop of many brightnesses fills it, and then fail areas that can be read (tried:
    standing_islands, hard, lost 2-5% of its map that way, nearly all of it read right). Returns {"p" (over the
    whole image), "m1", "m0", "v", "low", "lit" (the pixels the crops' levels come from), "start", "gain"}."""
    low = np.zeros(fit.shape, bool)
    if ref is not None:
        # first against the ring's levels: a deep shadow left in the fit makes the two "crops" light and shade
        p = (c > (ref["flat"] + ref["standing"]) / 2).astype(np.float32)
        low = poor_light(fit, c, p, bright, fit, ref["flat"], ref["standing"], AREA_M * ppm,
                         levels=(ref["flat"], ref["standing"], ref["bright_flat"], ref["bright_standing"]))
    first = low if ref is not None else fit
    for _ in range(2):
        lit = fit & ~low
        if lit.sum() < 100:
            lit = fit
        start = begin = vz.threshold(c, lit)
        if light == "local" and ref is not None:
            # where little is flattened the threshold splits the field's own grain, and local light, unlike the
            # field's, can settle on that: it starts from the ring's levels instead
            begin = ((c > (ref["flat"] + ref["standing"]) / 2) & lit).astype(np.uint8)
        p, m1, m0, v = _em(c, bright, begin, lit, light, LOCAL_M * ppm)
        was, low = low, first & poor_light(fit, c, p, bright, lit, m1, m0, AREA_M * ppm)
        if (was == low).all():
            break
    on = [np.broadcast_to(a, c.shape)[lit] for a in (m1, m0, v)]
    return {"p": p, "m1": m1, "m0": m0, "v": v, "low": low, "lit": lit, "start": start,
            "gain": two_crops_gain(c[lit], *on, float(p[lit].mean()))}


def field_lines(flat, roi, shown, ppm, tracks=()):
    """The straight lines that cross the whole photo: [(a, b)], along the line's middle, in px.

    A tramline runs right across a field, past the design on both sides; a design's own path starts at the design
    and ends. So a line counts (LINE_*) when it is narrow, reads as flattened along most of the way from one edge
    of the photo to the other, on both sides of the design, and the field beside it does not; that field must be in
    the photo on both sides of the line, as in grainy crop a strip along the photo's edge can pass for one.

    A design's own paths can do all that where they leave a tightly cropped photo, or where they line up with
    something in the field. Tramlines run side by side, so where some are marked (tracks: their wheel tracks) a
    line must run within TRACK_TURN_DEG of one of them. Where none is, its direction need not be known, but a
    line with no other beside it that runs into broad flattened crop near the design is left out: it may be the
    path to it. flat: the reading (1 flattened); roi: the design's surroundings; shown: the pixels with the
    photo behind them."""
    h, w = flat.shape
    k = int(round(LINE_WIDE_M * ppm)) | 1
    wide = cv2.morphologyEx(flat.astype(np.uint8), cv2.MORPH_OPEN,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))).astype(bool)
    q = min(1.0, LINE_PPM / ppm)
    size = (max(1, int(round(w * q))), max(1, int(round(h * q))))
    small = lambda m: cv2.resize(m.astype(np.float32), size, interpolation=cv2.INTER_AREA)  # noqa: E731
    broad = small(wide & roi) > 0.5
    line, see, past = small(flat.astype(bool) & ~wide & shown), small(shown & ~wide), small(~roi)
    mid = np.nonzero(small(roi) > 0.5)
    if not len(mid[0]) or not line.any():
        return []
    m = ppm * q                                             # px a metre in the small picture
    D = int(math.ceil(math.hypot(*size)))
    c, middle = ((size[0] - 1) / 2, (size[1] - 1) / 2), (mid[1].mean(), mid[0].mean(), 1.0)
    near, far = (int(round(v * m)) for v in LINE_BESIDE_M)
    line = (line >= 0.5).astype(np.float32)                 # single misread pixels do not make a line
    thick = cv2.dilate(line, np.ones((3, 3)))               # a degree's step, and a rough edge, are forgiven
    core = cv2.GaussianBlur(line, (0, 0), 0.5 * m)          # highest along a line's middle
    found = []
    way_of = lambda a, b: math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))  # noqa: E731
    turn = lambda a, b: abs((a - b + 90) % 180 - 90)  # noqa: E731
    marked = [way_of(a, b) for a, b in tracks]
    for deg in range(180):
        if marked and min(turn(deg, v) for v in marked) > TRACK_TURN_DEG:
            continue
        M = cv2.getRotationMatrix2D(c, deg, 1.0)            # so that lines in this direction run along the rows
        M[:, 2] += D / 2 - c[0], D / 2 - c[1]
        on, clear, out = (cv2.warpAffine(v, M, (D, D)) for v in (thick, see, past))
        way, all_on = clear.sum(1), (on * clear).sum(1)
        on, field = on * out, clear * out
        x0 = int(np.clip(round(float(M[0] @ middle)), 0, D))
        n = np.array([field[:, :x0].sum(1), field[:, x0:].sum(1)])
        s = np.array([on[:, :x0].sum(1), on[:, x0:].sum(1)])
        N, S = n.sum(0), s.sum(0)
        ok = (N >= LINE_LEAST_M[0] * m) & (S >= LINE_SHOWN * N)
        ok &= (way >= LINE_LEAST_M[1] * m) & (all_on >= LINE_SHOWN * way)
        ok &= ((s >= LINE_SIDE * n) | (n < LINE_LEAST_M[0] / 4 * m)).all(0)     # hardly in the photo: says nothing
        if not ok.any():
            continue
        cs, cn = np.concatenate([[0], np.cumsum(S)]), np.concatenate([[0], np.cumsum(N)])
        band = lambda i, j: ((cs[np.clip(j, 0, D)] - cs[np.clip(i, 0, D)])  # noqa: E731
                             / max(1.0, cn[np.clip(j, 0, D)] - cn[np.clip(i, 0, D)]))
        seen = lambda i, j: cn[np.clip(j, 0, D)] - cn[np.clip(i, 0, D)] >= LINE_LEAST_M[0] * m * (far - near)  # noqa: E731
        height = cv2.warpAffine(core, M, (D, D)).sum(1) / np.maximum(way, 1)
        back = cv2.invertAffineTransform(M)
        for i in np.nonzero(ok)[0]:
            if height[i] < LINE_SOLID:                          # loose grain, not a line
                continue
            if not (seen(i - far, i - near) and seen(i + near, i + far)):       # along the photo's edge: cannot be told
                continue
            if S[i] / N[i] - max(band(i - far, i - near), band(i + near, i + far)) >= LINE_CLEAR:
                found.append((float(height[i]), deg, int(i), way[i], back))
    lines, left = [], thick.copy()
    for _, _, i, way, back in sorted(found, key=lambda r: (-r[0], r[1], r[2])):
        x, y = np.round(back @ np.vstack([np.arange(D), np.full(D, i), np.ones(D)])).astype(int)
        inside = (x >= 0) & (y >= 0) & (x < size[0]) & (y < size[1])
        if left[y[inside], x[inside]].sum() < LINE_SHOWN * way:               # one found before accounts for it
            continue
        a, b = back @ (0, i, 1.0), back @ (D, i, 1.0)
        cv2.line(left, tuple(int(v) for v in np.round(a)), tuple(int(v) for v in np.round(b)), 0,
                 int(round(LINE_WIDE_M * m)))
        lines.append((tuple(tuple(float(v) for v in (e + 0.5) / q - 0.5) for e in (a, b)),
                      float(broad[y[inside], x[inside]].sum()) >= m))
    if not marked:
        x, y = ((middle[0] + 0.5) / q - 0.5, (middle[1] + 0.5) / q - 0.5)

        def beside(one, other):
            """Whether other runs the same way as one, and apart from it where they pass the design's middle."""
            to = [math.radians(way_of(*one))] * 2
            to[1] += math.radians((way_of(*other) - way_of(*one) + 90) % 180 - 90)
            off = [(x - a[0]) * math.sin(t) - (y - a[1]) * math.cos(t) for (a, _), t in zip((one, other), to)]
            return abs(to[1] - to[0]) <= math.radians(TRACK_TURN_DEG + 0.01) and abs(off[1] - off[0]) >= LINE_APART_M * ppm
        lines = [(ln, into) for ln, into in lines if not into or any(beside(ln, o) for o, _ in lines if o is not ln)]
    return [ln for ln, _ in lines]


def unmarked_tracks(flat, tracks, ppm):
    """Where flat holds wheel tracks nobody marked, or marked in the wrong place: long thin runs (TRACK_RUN_M,
    under TRACK_WIDE_M) within TRACK_TURN_DEG of the marked tramlines' direction, with another such run beside
    them at a wheel gauge's distance (1.2-2.6 m, as vectorise.find_tracks). One line alone, however
    straight, is not taken for a track: it may be the design's."""
    out = np.zeros(flat.shape, bool)
    disc = lambda m: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(round(m * ppm / 2)) + 1,) * 2)  # noqa: E731
    thin = flat & ~cv2.morphologyEx(flat, cv2.MORPH_OPEN, disc(TRACK_WIDE_M))
    if not thin.any():
        return out
    h, w = flat.shape
    turns = {round(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 180 + t)
             for a, b in tracks for t in (-TRACK_TURN_DEG, 0, TRACK_TURN_DEG)}
    for deg in sorted(turns):
        u = np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))])
        n = np.array([-u[1], u[0]])
        half = int(round(TRACK_RUN_M * ppm / 2))
        line = np.zeros((2 * half + 1,) * 2, np.uint8)
        d = u * half
        cv2.line(line, tuple(int(v) for v in np.round(half - d)), tuple(int(v) for v in np.round(half + d)), 1, 1)
        # noise and shade break a run: at least TRACK_SHOWN of its length must show
        share = cv2.filter2D(cv2.dilate(thin, np.ones((3, 3), np.uint8)).astype(np.float32), -1,
                             line.astype(np.float32) / line.sum(), borderType=cv2.BORDER_CONSTANT)
        run = ((share >= TRACK_SHOWN) & thin.astype(bool)).astype(np.float32)
        for side in (-1, 1):
            for g in np.arange(1.2, 2.61, 0.2) * ppm * side:
                M = np.float32([[1, 0, g * n[0]], [0, 1, g * n[1]]])
                pair = (run > 0) & (cv2.warpAffine(run, M, (w, h)) > 0.5)
                if pair.any():                # and the stretches just past its ends
                    out |= cv2.dilate(pair.astype(np.uint8), line).astype(bool) & thin.astype(bool)
    return out


def grow(got, c, bright, roi, known, shown, tracks, ppm):
    """The area to map: roi, and everything within GROW_M of flattened crop that is joined to it, a piece
    being joined when it lies within JOIN_M of flattened crop already in. What does not count: pieces narrower
    than GROW_THIN_M, what is too faint or grainy to be sure of (MIN_MARGIN, whatever the light), and, outside
    roi, anything within GROW_TRACK_M of a wheel track, marked or not (unmarked_tracks), or half LINE_WIDE_M of a
    line that crosses the whole field (field_lines): bare soil can read
    like flattened crop, and a track can stray from the straight line it is masked along. A path across a
    tramline is still followed, the gap being under JOIN_M. shown: the pixels with the photo behind them.
    Returns (area, field_flat, lines); field_flat True: the field itself reads as flattened (FIELD_SHARE), and the
    area is roi alone; lines: field_lines' answer."""
    # stricter than what is marked unknown: grainy crop is mapped where the design is, and not followed out of it
    sure = known & (contrast(c, got["p"], bright, got["lit"], known, got["m1"], got["m0"], AREA_M * ppm)[0] >= MIN_MARGIN)
    flat = ((got["p"] > 0.5) & sure).astype(np.uint8)
    within = lambda m, d: cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5) <= d * ppm  # noqa: E731
    reads = (got["p"] > 0.5).astype(np.uint8)       # masked tracks too: one of a pair may be
    lines = field_lines(reads, roi, shown, ppm, tracks)
    trams = track_mask(tracks, flat.shape, ppm, GROW_TRACK_M)
    found = unmarked_tracks(reads, tracks + lines, ppm)
    if found.any():
        trams |= within(found, GROW_TRACK_M)
    flat[trams & ~roi] = 0
    flat[track_mask(lines, flat.shape, ppm, LINE_WIDE_M / 2)] = 0       # in roi too: nothing is reached from these
    k = max(1, int(round(GROW_THIN_M * ppm)))
    flat = cv2.morphologyEx(flat, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    _, lab = cv2.connectedComponents(flat, connectivity=8)
    edge = known & ~cv2.erode(shown.astype(np.uint8), np.ones((3, 3), np.uint8), borderValue=0).astype(bool)
    if (lab[edge] > 0).mean() > FIELD_SHARE:
        return roi, True, lines
    ids = np.unique(lab[roi])
    while True:
        joined = np.isin(lab, ids[ids > 0])
        if not joined.any():
            return roi, False, lines
        more = np.unique(lab[within(joined, JOIN_M) | roi])
        if len(more) == len(ids):
            return roi | within(joined, GROW_M), False, lines
        ids = more


def crop_map(bgr, f, weights_rgb, ring_m, tramlines, seen_mask=None, light="field", centre_m=(0.0, 0.0)):
    """The map of a corrected photo. f: the draft's frame (trace.frame) without its rounding; ring_m: the
    outermost ring (r_in, r_out) in metres about centre_m (a draft's frame is centred on its marked ring, so
    (0, 0) there); tramlines: the design's tramline layer (metres, same frame); seen_mask: seen()'s answer,
    or None when every pixel has the photo behind it. The map covers ROI_R ring radii about the ring, and
    from there follows flattened crop joined to it (grow), so a design with no outer ring is covered too.
    Returns {"p_flat", "unknown", "roi" (the area mapped), "core" (the part of it within ROI_R ring radii),
    "reading" (the probabilities before anything is marked unknown, for the benchmark only), "tracks",
    "threshold" (the vectoriser's map it starts from), "info"}."""
    if light not in ("field", "local"):
        raise ValueError(f"light is 'field' or 'local', not {light!r}")
    f = dict(f, A=None, Ainv=None)
    ppm = trace.px_per_m(f)
    C = trace.to_px(f, centre_m)
    r_in, R = ring_m[0] * ppm, ring_m[1] * ppm
    h, w = bgr.shape[:2]
    yy, xx = np.mgrid[:h, :w]
    d0 = np.hypot(xx - C[0], yy - C[1])
    roi = d0 < R * ROI_R
    unknown = np.zeros((h, w), np.uint8)
    if seen_mask is not None:
        unknown[~seen_mask] = OUTSIDE
    shown = unknown == KNOWN
    c = vz.colour_image(bgr, weights_rgb)
    band, field = (d0 > r_in) & (d0 < R) & shown, (d0 > R * 1.06) & (d0 < R * 1.2) & shown
    flipped = bool(band.any() and field.any() and c[band].mean() < c[field].mean())
    if flipped:
        c = -c
    tracks, missing = _tracks(c, f, tramlines, C, R, ppm)
    unknown[track_mask(tracks, (h, w), ppm) & shown] = TRACK
    known = unknown == KNOWN
    if (roi & known).sum() < 100:
        raise ValueError("too little of the formation shows to map it")
    bright = bgr.astype(np.float32).mean(axis=2)
    ref = lit_levels(c, bright, d0, np.arctan2(yy - C[1], xx - C[0]), r_in, R, shown)
    start_roi = roi
    for _ in range(GROW_ROUNDS):
        got = _read(c, bright, roi & known, ref, light, ppm)
        wider, field_flat, lines = grow(got, c, bright, start_roi, known, shown, tracks, ppm)
        if not (wider & ~roi).any():
            break
        roi = roi | wider
    else:
        got = _read(c, bright, roi & known, ref, light, ppm)
    p, m1, m0, v, low, start, gain = (got[k] for k in ("p", "m1", "m0", "v", "low", "start", "gain"))
    fit = roi & known
    sep = np.abs(np.asarray(m1) - np.asarray(m0)) / np.sqrt(v)
    unknown[fit if gain < MIN_GAIN else low] = LOW_CONTRAST
    edges = {"placed_by": "the map's own values"}
    if weights_rgb is not None:         # a colour mix: brightness places its edges, as in the trace
        elo, at, edges = edge_odds((p > 0.5).astype(np.uint8), bright, fit, ppm, opposite_grain(c, m1, m0))
        p = np.where(at, _odds(elo), p)
        edges = dict({"placed_by": f"brightness, within {vz.EDGE_BAND_PX} px of the colour mix's edges"}, **edges)
    p_flat = np.where(roi & (unknown == KNOWN), p, np.nan).astype(np.float32)
    n_roi = int(roi.sum())
    info = {
        "version": VERSION, "light": light, "px_per_m": round(float(ppm), 4), "flattened_darker": flipped,
        "flat_mean": round(float(np.median(m1)), 2), "standing_mean": round(float(np.median(m0)), 2),
        "sd": round(float(np.sqrt(np.median(v))), 2),
        "separation": round(float(np.median(sep)), 2), "two_crops_gain": round(gain, 4),
        "unknown_pct": {REASONS[k]: round(100 * float((unknown[roi] == k).sum()) / n_roi, 2) for k in REASONS},
        "uncertain_pct": round(100 * float(((p_flat > 0.1) & (p_flat < 0.9)).sum()) / n_roi, 2),
        "flat_pct": (round(100 * float(np.nansum(p_flat)) / int(np.isfinite(p_flat).sum()), 2)
                     if np.isfinite(p_flat).any() else None),
        "beyond_ring_pct": round(100 * float((roi & ~start_roi).sum()) / n_roi, 2),
        "field_reads_flat": field_flat, "edges": edges, "tracks_not_found": missing,
        "field_lines": [[[round(v, 1) for v in e] for e in ln] for ln in lines],        # px; seen, and not followed
        "assumptions": ASSUMPTIONS,
    }
    return {"p_flat": p_flat, "unknown": unknown, "roi": roi, "core": start_roi, "reading": p, "tracks": tracks,
            "threshold": start, "info": info}


def digest(m):
    """sha256 of the map's arrays: the same map gives the same hash however it is stored."""
    hsh = hashlib.sha256()
    for k in ("p_flat", "unknown"):
        a = np.ascontiguousarray(m[k])
        hsh.update(f"{k}:{a.dtype.str}:{a.shape}".encode())
        hsh.update(a.tobytes())
    return hsh.hexdigest()


def settings():
    """Every setting the map rests on, for its evidence record: this module's, and those it takes from the
    vectoriser. The scale it works at and its colour mix come with each map ("inputs", for_formation)."""
    from geometry import evidence
    return {"cropmap": evidence.settings_of(sys.modules[__name__]),
            "vectorise": {k: getattr(vz, k) for k in ("EDGE_BAND_PX", "EDGE_LOCAL_M", "EDGE_MIN_SD", "TRACK_HALF_M")}}


def save(m, path):
    """Write the map (compressed) and return its digest."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, p_flat=m["p_flat"], unknown=m["unknown"],
                        info=np.array(json.dumps(m["info"], sort_keys=True)))
    return digest(m)


def load(path):
    z = np.load(path, allow_pickle=False)
    return {"p_flat": z["p_flat"], "unknown": z["unknown"], "info": json.loads(str(z["info"]))}


def picture(m, bgr=None):
    """BGR picture: p_flat from standing (dark green) to flattened (pale), unknown in its own colours."""
    p = m["p_flat"]
    h, w = p.shape
    out = np.zeros((h, w, 3), np.uint8) if bgr is None else (bgr * 0.35).astype(np.uint8)
    lo, hi = np.array([40, 90, 30], float), np.array([200, 235, 240], float)
    ok = np.isfinite(p)
    out[ok] = (lo + (hi - lo) * p[ok, None]).astype(np.uint8)
    for k, col in ((OUTSIDE, (60, 60, 60)), (TRACK, (40, 60, 150)), (LOW_CONTRAST, (200, 60, 200))):
        out[m["unknown"] == k] = col
    return out


def formation_ring(rec, draft, f):
    """The outermost ring to start from, (r_in, r_out) and its centre in the draft's frame (metres): the
    draft's, or, where the draft has none within RING_AGREE of the circle marked on the photo (the trace lost
    it, or took a smaller one), the marked circle, its last MARKED_BAND_M taken as the flattened band. The
    circles are the trace's own (rectify.formation_circles): the ring's edge as found in the photo, else the marks."""
    from geometry import rectify
    ring = vz.outer_ring(draft["design"])
    fits = [hg.fit_circle([trace._tc(rec, rec["result"]["H"], p) for p in c])
            for c in rectify.formation_circles(rec) if len(c) >= hg.MIN_POINTS]
    if not fits:
        return ring, (0.0, 0.0)
    cx, cy, R = max(fits, key=lambda q: q[2])
    R /= trace.px_per_m(f)
    if ring is not None and abs(ring[1] / R - 1) <= RING_AGREE:
        return ring, (0.0, 0.0)
    return (max(0.0, R - MARKED_BAND_M), R), tuple(trace.to_m(f, (cx, cy)))


def for_formation(fid, light="field"):
    """The map of a traced formation, from its saved correction and draft."""
    from geometry import rectify
    rec, d = rectify.load(fid), trace.load_draft(fid)
    if not rec or not d:
        raise SystemExit(f"{fid}: needs a saved correction and a draft (rectify.py, trace.py)")
    bgr = cv2.imread(str(rectify.IMAGES / f"{fid}.jpg"))
    if bgr is None:
        raise SystemExit(f"{fid}: no corrected image in the cache")
    res = rec["result"]
    sm = seen(res["H"], res.get("lens"), rec["photo_size"], res.get("out_size") or (bgr.shape[1], bgr.shape[0]))
    f = trace.frame(dict(d, work=dict(d["work"], round_affine=None)))
    ring, centre = formation_ring(rec, d, f)
    if ring is None:
        raise SystemExit(f"{fid}: no ring in the draft and no circle marked")
    given = {"frame": f, "weights_rgb": (d["work"].get("colour_map") or {}).get("weights_rgb"), "ring_m": ring,
             "tramlines": d["design"].get("tramlines", []), "light": light, "centre_m": centre}
    m = crop_map(bgr, seen_mask=sm, **{"f" if k == "frame" else k: v for k, v in given.items()})
    return dict(m, inputs=given), bgr


def main():
    import argparse
    from geometry import rectify
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("formation_id", nargs="+")
    ap.add_argument("--light", choices=("field", "local"), default="field")
    a = ap.parse_args()
    out = rectify.IMAGES.parent / "maps"
    for fid in a.formation_id:
        m, bgr = for_formation(fid, a.light)
        h = save(m, out / f"{fid}.npz")
        cv2.imwrite(str(out / f"{fid}.png"), picture(m, bgr))
        print(f"{fid}: sha256 {h}\n  {json.dumps({k: v for k, v in m['info'].items() if k != 'assumptions'})}")


if __name__ == "__main__":
    main()
