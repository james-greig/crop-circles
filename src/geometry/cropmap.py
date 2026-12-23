"""The flattened-crop probability map: evidence for a trace, not yet read by it.

For each pixel of a corrected photo near the formation (within ROI_R outer radii of its centre):
  p_flat    the probability that the crop there is flattened (NaN where unknown or outside the map);
  unknown   0 where the photo shows the crop, else why it does not:
              1 outside the photo   the corrected image has no photo pixel behind it (exact, from the
                                    correction and the lens: rectify.warp's own rule);
              2 wheel track         within TRACK_HALF_M of a wheel track found in the field (bare soil);
              3 low contrast        the photo does not show two crops: two explain it no better than one
                                    (MIN_GAIN). Decided for the whole map for now, not per area.

The model (docs/vectoriser-review-2026-12.md, "Probability map plan"):
  - the colour mix the tracer learnt (trace.colour_map), turned so flattened crop reads higher, as in
    vectorise.vectorise;
  - two classes, flattened and standing, each a normal distribution, with ONE shared spread and EVEN
    odds, refined from the vectoriser's threshold by EM. With a shared spread and even odds the 50% line
    lies midway between the crops, where a pixel half of each falls, so edges are not pushed either way
    (a spread per class pushed every edge out by about a pixel). Even odds: the share of flattened crop
    is what is measured, so it is not assumed;
  - light: "field" (one brightness per crop over the whole map) or "local" (each crop's brightness
    estimated within about LOCAL_M, falling back to the whole field's where little of it is near). The
    local version handles gradients and cloud shadow, and fails where laid crop changes brightness with
    the direction it was laid (it then calls dark petals standing). "field" is the default; "local" is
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

from geometry import trace, vectorise as vz  # noqa: E402

KNOWN, OUTSIDE, TRACK, LOW_CONTRAST = 0, 1, 2, 3
REASONS = {OUTSIDE: "outside the photo", TRACK: "wheel track", LOW_CONTRAST: "low contrast"}
ROI_R = 1.15            # the map covers this many outer radii about the design's centre
ITERATIONS = 6          # EM rounds from the threshold
LOCAL_M = 6.0           # local light: each crop's brightness estimated over this scale (Gaussian sd, metres) ...
LOCAL_PRIOR = 0.02      # ... weighed against the whole field's as if this share of the window were that crop
MIN_GAIN = 0.02         # two crops must explain the map better than one by this much (mean log likelihood a
                        # pixel), else the whole map is low contrast. Measured: pure noise -0.002 to -0.004; the
                        # faintest real formations so far 0.058-0.062 (CC-2021-GB-0007, -2022-GB-0012, -2020-GB-0024);
                        # synthetic star, hard, 0.84. (Splitting one bell curve gives the halves' means a separation
                        # of about 2.6 sd however alike the crops, so separation cannot be the test.)
AREA_M = 3.0            # low contrast is decided at each pixel from the light within about this far (Gaussian sd, metres)
MIN_MARGIN = 1.1        # ... and is where either crop, in that light, would lie less than this many sd on its own side
                        # of the midway line. Two crops 2.2 sd apart, 1.1 each side, are what gives MIN_GAIN.
SECTORS = 72            # the marked ring and its field are compared in this many directions, to find the lit ones
LIT_SHARE = 0.75        # a direction is lit when its field is at least this share of the brightest directions'
TRACK_HALF_M = vz.TRACK_HALF_M
TRACK_FALLBACK_M = 0.9  # a tramline whose tracks are not found: tracks assumed this far either side of the mark
MIN_VAR = 1.0
EDGE_SPREAD = 0.25      # an edge pixel's own uncertainty, as a share of the two crops' difference in brightness (edge_odds)
VERSION = 1

ASSUMPTIONS = [
    "flattened and standing crop each have one brightness distribution (normal), with a shared spread",
    "even odds of flattened and standing before the photo is read",
    "the marked ring is flattened crop and the field just beyond it standing (which way round the colours go)",
    "where a tramline's tracks are not found, they lie 0.9 m either side of the marked line",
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


def edge_odds(flat, bright, fit, ppm):
    """The log odds of flattened crop at the reading's edges, from brightness: vectorise.place_edges with
    probabilities.

    flat: the colour mix's reading (1 flattened) over the whole image; bright: the photo's brightness,
    unblurred; fit: the pixels that show crop. The same rule as the trace's: only pixels within
    vz.EDGE_BAND_PX of an edge of flat, each crop's brightness from its own pixels clear of the edge and
    near by, and only where the two differ by vz.EDGE_MIN_SD noise sd. So the 50% line is the trace's edge;
    the odds are as the map's elsewhere (normal, one spread, even odds), the spread being the noise the clear
    pixels near by show about their own crop's brightness, and with it EDGE_SPREAD of the crops' difference: an
    edge pixel holds some of each crop, so how sure it is depends on where in the pixel the edge falls, not only
    on noise (noise alone made edge pixels far too sure). Returns (log odds, where they apply, info)."""
    band = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * vz.EDGE_BAND_PX + 1,) * 2)
    near = (cv2.dilate(flat, band) != cv2.erode(flat, band)) & fit
    clear = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * (vz.EDGE_BAND_PX + 1) + 1,) * 2)
    own_f = cv2.erode(flat, clear).astype(bool) & fit
    own_s = cv2.erode((1 - flat).astype(np.uint8), clear).astype(bool) & fit
    if not own_f.any() or not own_s.any():
        return np.zeros(flat.shape, np.float32), np.zeros(flat.shape, bool), {"placed_px": 0, "moved_px": 0}
    s = vz.EDGE_LOCAL_M * ppm
    wf, ws = _blur(own_f, s), _blur(own_s, s)
    mf = _blur(bright * own_f, s) / np.maximum(wf, 1e-6)
    ms = _blur(bright * own_s, s) / np.maximum(ws, 1e-6)
    noise = 1.4826 * float(np.median(np.abs(bright[own_s] - ms[own_s])))
    at = near & (wf > 1e-3) & (ws > 1e-3) & (np.abs(mf - ms) > vz.EDGE_MIN_SD * noise)
    v = (_blur(own_f * (bright - mf) ** 2 + own_s * (bright - ms) ** 2, s) / np.maximum(wf + ws, 1e-6)) + (EDGE_SPREAD * (mf - ms)) ** 2
    lo = (mf - ms) * (bright - (mf + ms) / 2) / np.maximum(v, MIN_VAR)
    moved = (lo > 0) != flat.astype(bool)
    return lo, at, {"edge_px": int(near.sum()), "placed_px": int(at.sum()), "moved_px": int((moved & at).sum())}


def _odds(lo):
    return (1 / (1 + np.exp(-np.clip(lo, -50, 50)))).astype(np.float32)


def lit_levels(c, bright, d0, ang, r_in, R, shown):
    """The two crops' levels in the photo's better light, from the marked ring and the field just beyond it,
    compared direction by direction: {"flat", "standing", "sd" (map values), "bright_flat",
    "bright_standing"}, or None where they cannot be had. A direction is in the light when its field is at
    least LIT_SHARE as bright as the brightest directions' (90th percentile)."""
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
    """How surely each crop would be read as itself in the light found at each pixel, in sd: the smaller of
    the two crops' distances from the reading's midway line, on its own side of it (below zero: the wrong
    side).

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
    return np.minimum(L * g1 - mid, mid - L * g0) / np.sqrt(np.maximum(v, MIN_VAR))


def _em(c, start, fit, light, S):
    """Two crops, one spread, even odds, from the reading start: (p over the image, m1, m0, v)."""
    p = start.astype(np.float32)
    for _ in range(ITERATIONS):
        w1, w0 = p * fit, (1 - p) * fit
        n1, n0 = float(w1.sum()), float(w0.sum())
        if n1 < 1 or n0 < 1:
            raise ValueError("the map reads one crop only: flattened and standing cannot be told apart")
        g1, g0 = float((c * w1).sum() / n1), float((c * w0).sum() / n0)
        if light == "local":
            m1 = (_blur(c * w1, S) + LOCAL_PRIOR * g1) / (_blur(w1, S) + LOCAL_PRIOR)
            m0 = (_blur(c * w0, S) + LOCAL_PRIOR * g0) / (_blur(w0, S) + LOCAL_PRIOR)
            vg = float((w1 * (c - m1) ** 2 + w0 * (c - m0) ** 2).sum() / (n1 + n0))
            v = (_blur(w1 * (c - m1) ** 2 + w0 * (c - m0) ** 2, S) + LOCAL_PRIOR * vg) / (_blur(fit, S) + LOCAL_PRIOR)
        else:
            m1, m0 = g1, g0
            v = float((w1 * (c - m1) ** 2 + w0 * (c - m0) ** 2).sum() / (n1 + n0))
        v = np.maximum(v, MIN_VAR)
        # even odds and one spread: the log odds are linear in c, zero midway between the means
        p = _odds(((c - m0) ** 2 - (c - m1) ** 2) / (2 * v))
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


def crop_map(bgr, f, weights_rgb, ring_m, tramlines, seen_mask=None, light="field", centre_m=(0.0, 0.0)):
    """The map of a corrected photo. f: the draft's frame (trace.frame) without its rounding; ring_m: the
    outermost ring (r_in, r_out) in metres about centre_m (a draft's frame is centred on its marked ring, so
    (0, 0) there); tramlines: the design's tramline layer (metres, same frame); seen_mask: seen()'s answer,
    or None when every pixel has the photo behind it. The map covers ROI_R ring radii about the ring: a
    design reaching beyond its largest ring (a pictogram) is mapped there only.
    Returns {"p_flat", "unknown", "roi", "tracks", "threshold" (the vectoriser's map it starts from), "info"}."""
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
    fit = roi & (unknown == KNOWN)
    if fit.sum() < 100:
        raise ValueError("too little of the formation shows to map it")
    bright = bgr.astype(np.float32).mean(axis=2)
    ref = lit_levels(c, bright, d0, np.arctan2(yy - C[1], xx - C[0]), r_in, R, shown)
    low = np.zeros((h, w), bool)
    if ref is not None:
        # first with the levels the marked ring and the field beyond it show in the light: a deep shadow left
        # in the fit makes the two "crops" light and shade
        p0 = (c > (ref["flat"] + ref["standing"]) / 2).astype(np.float32)
        m = contrast(c, p0, bright, fit, fit, ref["flat"], ref["standing"], AREA_M * ppm,
                     levels=(ref["flat"], ref["standing"], ref["bright_flat"], ref["bright_standing"]))
        low = fit & (m < MIN_MARGIN)
    for _ in range(2):
        lit = fit & ~low
        if lit.sum() < 100:
            lit = fit
        start = vz.threshold(c, lit)
        p, m1, m0, v = _em(c, start, lit, light, LOCAL_M * ppm)
        was, low = low, fit & (contrast(c, p, bright, lit, fit, m1, m0, AREA_M * ppm) < MIN_MARGIN)
        if (was == low).all():
            break
    sep = np.abs(np.asarray(m1) - np.asarray(m0)) / np.sqrt(v)
    gain = two_crops_gain(c[lit], np.broadcast_to(m1, (h, w))[lit], np.broadcast_to(m0, (h, w))[lit],
                          np.broadcast_to(v, (h, w))[lit], float(p[lit].mean()))
    if gain < MIN_GAIN:
        low = roi & (unknown == KNOWN)
    unknown[low] = LOW_CONTRAST
    edges = {"placed_by": "the map's own values"}
    if weights_rgb is not None:         # a colour mix: brightness places its edges, as in the trace
        elo, at, edges = edge_odds((p > 0.5).astype(np.uint8), bright, fit, ppm)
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
        "edges": edges, "tracks_not_found": missing,
        "assumptions": ASSUMPTIONS,
    }
    return {"p_flat": p_flat, "unknown": unknown, "roi": roi, "tracks": tracks, "threshold": start, "info": info}


def digest(m):
    """sha256 of the map's arrays: the same map gives the same hash however it is stored."""
    hsh = hashlib.sha256()
    for k in ("p_flat", "unknown"):
        a = np.ascontiguousarray(m[k])
        hsh.update(f"{k}:{a.dtype.str}:{a.shape}".encode())
        hsh.update(a.tobytes())
    return hsh.hexdigest()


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
    ring = vz.outer_ring(d["design"])
    if ring is None:
        raise SystemExit(f"{fid}: no ring in the draft")
    return crop_map(bgr, f, (d["work"].get("colour_map") or {}).get("weights_rgb"), ring,
                    d["design"].get("tramlines", []), sm, light), bgr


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
