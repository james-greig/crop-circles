"""Correct two photos of one formation together.

Each photo's own correction (rectify.py) leaves an error of about 1%: rings are marked by eye, and a photo
that shows only two tramlines leaves its tilt open. Two photos of the same formation show the same flat
design from different places, so once they are lined up on the design, every ring and tramline marked or
found in either photo constrains one correction of the ground. Nothing is assumed about the design: only
that both photos show the same ground, and that it is flat over the formation.

Steps:

1. Register.  Each photo is first corrected on its own. The two corrected images are lined up by a
   similarity from their outer rings (centre and size) and a search over rotation, then by a homography
   refined on the design's edges (ECC on gradient magnitude, which does not care whether the flattened
   crop is lit brighter or darker in either photo). The homography R maps corrected photo 2 to corrected
   photo 1; G = H1^-1 R H2 maps photo 2's pixels to photo 1's.
2. Measure.  If both corrections were right, R would be a similarity. How far it is not is how far the two
   photos' own corrections disagree (largest relative change in a distance across the outer ring, %). This
   is measured on the photos, with no tracing in between. The registration's leftover misfit, measured patch
   by patch, is how far the ground is from one flat plane (or the design changed between the photos).
   With a lens. A photo corrected with the camera (camera.py) has its own lens taken out first, so "photo
   px" above and below means lens-free photo px, G included: photo 2 through its lens, G, then photo 1's
   lens backwards is the way from photo 2 to photo 1. Each lens stays as its own photo's tracks measured
   it: the other photo says nothing about it.
3. Solve together.  Photo 2's rings and tramlines are carried into photo 1 by G and solved with photo 1's in
   one weighted, checked solve (rectify.solve_checked). Photo 2's correction is that same correction carried
   back through G, so both corrected images share one frame and overlay directly.
   With a lens, the one solve is the camera's (camera.solve), fitted to the wheel tracks and ring marks of
   both photos in photo 1's px, a tramline both show counted once; it also gives the scale in metres.

Needs the tracing environment (numpy, OpenCV).
"""
import math

import numpy as np
import cv2

from geometry import homography as hg
from geometry import rectify

ROT_STEP_DEG = 1.0      # coarse rotation search step
ROT_MASK = 1.5          # coarse search compares the images out to this many outer radii (tramlines break symmetry)
ECC_MASK = 1.15         # the homography is refined on the design out to this many outer radii
ECC_LEVELS = (4, 2, 1)  # downscales, coarse to fine
BLUR_PER_R = 1 / 150    # edge-map blur, as a share of the outer radius
PATCH_PER_R = 0.16      # residual check: patch size, as a share of the outer radius
MIN_RESPONSE = 0.15     # ... patches whose phase correlation is weaker than this are not counted
MIN_MATCH = 0.3         # the registered edge maps must correlate at least this well (over the outer ring)
TURN_NEAR_DEG = 4.0     # with tramlines in both photos, the turn is searched this close to lining them up
AMBIGUOUS = 0.7         # without them, a rival turn scoring this share of the best leaves the turn unknown (on
                        # the 8 test pairs, wrong turns of symmetric designs scored 0.75-0.97 of the best)
LATTICE = 0.1           # photo 2's tramlines must land within this share of the spacing of photo 1's (or of
                        # their even multiples), and within SAME_SET_DEG of their direction
SAME_CIRCLE = 0.05      # circles of the two photos are one ring if centres and radii agree within this share
SAME_SET_DEG = 3.0      # tramline sets of the two photos are one set if their directions agree within this
SAME_LINE = 0.3         # ... and two lines are one tramline if they lie within this share of the set's gap
SAME_TRAM_M = 0.4       # wheel tracks of the two photos are one tramline if their midlines are this close (m) ...
DISPUTED_M = 3.0        # ... and further than that but within this, one photo snapped to the wrong track (they are
                        # 1.9 m apart, tramlines 10 m or more): which one is not known, so neither is used


# ---------------------------------------------------------------- small helpers

def to_np(h):
    return np.array(h, dtype=np.float64)


def to_list(h):
    h = np.asarray(h, dtype=np.float64)
    h = h / h[2, 2]
    return [[float(f"{v:.10g}") for v in row] for row in h]


def apply(h, pts):
    pts = np.asarray(pts, dtype=np.float64).reshape(-1, 2)
    q = np.c_[pts, np.ones(len(pts))] @ np.asarray(h, dtype=np.float64).T
    return q[:, :2] / q[:, 2:3]


def lens_of(rec):
    """The lens a record was corrected with, or None."""
    lens = rec["result"].get("lens")
    return lens if lens and lens.get("k") else None


def lens_free(lens, pts):
    return [hg.undistort(lens, p) for p in pts]


def outer_ring(rec):
    """(cx, cy, r) of the largest marked circle, in the record's corrected image."""
    best = None
    for c in rectify.used_circles(rec):
        if len(c) < hg.MIN_POINTS:
            continue
        f = hg.fit_circle([rectify.to_corrected(rec, p) for p in c])
        if f and (best is None or f[2] > best[2]):
            best = f
    if best is None:
        raise ValueError(f"{rec['formation_id']}: no circle marked")
    return best


def edges(img, r):
    """Gradient magnitude of the blurred grey image, scaled to about 0..1 (sign-free: lit either way)."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) if img.ndim == 3 else img.astype(np.float32)
    g = cv2.GaussianBlur(g, (0, 0), max(1.0, r * BLUR_PER_R))
    m = cv2.magnitude(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1))
    return np.clip(m / (np.percentile(m, 99) + 1e-6), 0, 1).astype(np.float32)


def disc(shape, c, r):
    yy, xx = np.mgrid[:shape[0], :shape[1]]
    return ((xx - c[0]) ** 2 + (yy - c[1]) ** 2 <= r * r).astype(np.uint8)


def similarity(c1, c2, scale, deg):
    """3x3 map from image 2 to image 1: c2 -> c1, scaled, turned by deg."""
    a = math.radians(deg)
    ca, sa = scale * math.cos(a), scale * math.sin(a)
    return np.array([[ca, -sa, c1[0] - ca * c2[0] + sa * c2[1]],
                     [sa, ca, c1[1] - sa * c2[0] - ca * c2[1]],
                     [0, 0, 1]])


def ncc(a, b, mask):
    m = mask.astype(bool)
    x, y = a[m] - a[m].mean(), b[m] - b[m].mean()
    return float((x * y).sum() / (math.sqrt((x * x).sum() * (y * y).sum()) + 1e-12))


# ---------------------------------------------------------------- 1. register

def register(img1, ring1, img2, ring2, turns=None):
    """Homography R (3x3 numpy) from corrected image 2 to corrected image 1, and figures on the fit.

    ring1, ring2  (cx, cy, r) of the outer ring in each corrected image
    turns         None to search every turn, or turns (deg) to search within TURN_NEAR_DEG of"""
    c1, r1 = ring1[:2], ring1[2]
    c2, r2 = ring2[:2], ring2[2]
    e1, e2 = edges(img1, r1), edges(img2, r2)
    h1, w1 = e1.shape
    scale = r1 / r2

    # coarse: rotation, at about 160 px across the outer ring
    k = min(1.0, 80.0 / r1)
    small1 = cv2.resize(e1, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    sk = np.diag([k, k, 1.0])
    mask_s = disc(small1.shape, (c1[0] * k, c1[1] * k), ROT_MASK * r1 * k)
    inside1 = (cv2.resize(cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY) if img1.ndim == 3 else img1, (small1.shape[1], small1.shape[0]),
                          interpolation=cv2.INTER_NEAREST) > 0).astype(np.uint8)

    inside2 = np.ones_like(e2, np.uint8)

    def score(deg):
        # compared only where both images have picture: their black borders would otherwise favour one turn
        m = sk @ similarity(c1, c2, scale, deg)
        size = (small1.shape[1], small1.shape[0])
        warped = cv2.warpPerspective(e2, m, size, flags=cv2.INTER_AREA)
        valid = cv2.warpPerspective(inside2, m, size, flags=cv2.INTER_NEAREST)
        return ncc(small1, warped, mask_s & valid & inside1)
    grid = (np.arange(0, 360, ROT_STEP_DEG) if turns is None else
            [t + d for t in turns for d in np.arange(-TURN_NEAR_DEG, TURN_NEAR_DEG + 1e-9, ROT_STEP_DEG)])
    coarse = [(score(d % 360), d % 360) for d in grid]
    coarse.sort(reverse=True)
    best_deg = coarse[0][1]
    fine = max((score(d), d) for d in np.arange(best_deg - ROT_STEP_DEG, best_deg + ROT_STEP_DEG + 1e-9, 0.1))
    best_deg = fine[1]
    # the strongest rival turn more than 10 degrees away: a symmetric design gives several near-equal turns
    rival = next((s for s, d in coarse if abs((d - coarse[0][1] + 180) % 360 - 180) > 10), float("nan"))

    # fine: photo 2's edges are first turned and scaled into image 1's frame, then a homography is refined
    # on them by ECC, coarse to fine (W maps image 1 -> the turned image)
    sim = similarity(c1, c2, scale, best_deg)
    e2s = cv2.warpPerspective(e2, sim, (w1, h1))
    mask_full = disc(e1.shape, c1, ECC_MASK * r1) & (cv2.warpPerspective(np.ones_like(e2, np.uint8), sim, (w1, h1)))
    w = np.eye(3)
    cc = float("nan")
    for lev in ECC_LEVELS:
        s = 1.0 / lev
        a = cv2.resize(e1, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if lev > 1 else e1
        b = cv2.resize(e2s, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if lev > 1 else e2s
        m = cv2.resize(mask_full, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_NEAREST)
        S = np.diag([s, s, 1.0])
        ws = (S @ w @ np.linalg.inv(S)).astype(np.float32)
        try:
            cc, ws = cv2.findTransformECC(a, b, ws, cv2.MOTION_HOMOGRAPHY,
                                          (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), m, 5)
        except cv2.error:            # did not converge: keep the level before
            cc = float("nan")
            break
        w = np.linalg.inv(S) @ ws.astype(np.float64) @ S
    R = np.linalg.inv(w) @ sim
    R = R / R[2, 2]
    warped = cv2.warpPerspective(e2, R, (w1, h1))
    mask_r = disc(e1.shape, c1, 1.02 * r1)
    match, match_sim = ncc(e1, warped, mask_r), ncc(e1, e2s, mask_r)
    ok = not math.isnan(cc) and match >= MIN_MATCH and match > match_sim
    return R, {"ok": bool(ok), "turn_deg": round(float(best_deg), 2), "turn_score": round(coarse[0][0], 3),
               "rival_turn_score": round(rival, 3), "ecc": round(float(cc), 3),
               "edge_match": round(match, 3), "edge_match_similarity": round(match_sim, 3),
               "residual": residual(e1, warped, c1, r1)}


def residual(e1, e2w, c, r):
    """Leftover shift between the registered edge maps, patch by patch over the outer ring (pixels of image 1):
    how far the ground is from one plane, or the design changed between the photos."""
    p = int(round(PATCH_PER_R * r))
    p += p % 2
    win = cv2.createHanningWindow((p, p), cv2.CV_32F)
    shifts = []
    for y in range(int(c[1] - r), int(c[1] + r) - p + 1, p // 2):
        for x in range(int(c[0] - r), int(c[0] + r) - p + 1, p // 2):
            if (x + p / 2 - c[0]) ** 2 + (y + p / 2 - c[1]) ** 2 > (r - p / 2) ** 2:
                continue
            if y < 0 or x < 0 or y + p > e1.shape[0] or x + p > e1.shape[1]:
                continue
            a, b = e1[y:y + p, x:x + p], e2w[y:y + p, x:x + p]
            if a.std() < 0.03 or b.std() < 0.03:
                continue
            (dx, dy), resp = cv2.phaseCorrelate(a, b, win)
            if resp >= MIN_RESPONSE and math.hypot(dx, dy) < p / 3:
                shifts.append(math.hypot(dx, dy))
    if not shifts:
        return {"patches": 0}
    shifts.sort()
    return {"patches": len(shifts), "median_px": round(shifts[len(shifts) // 2], 2),
            "p90_px": round(shifts[int(0.9 * (len(shifts) - 1))], 2)}


def disagreement_pct(R, ring2, n=9):
    """Largest relative change in a distance across corrected photo 2's outer ring when carried by R (%):
    zero when the two photos' own corrections agree up to a similarity."""
    cx, cy, r = ring2
    pts = [(cx + r * u, cy + r * v) for u in np.linspace(-0.95, 0.95, n) for v in np.linspace(-0.95, 0.95, n)
           if u * u + v * v <= 0.95 ** 2]
    ident = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    return round(100 * hg.distortion(ident, to_list(R), pts), 2)


# ---------------------------------------------------------------- 3. solve together

def _scale_at(g, p):
    """Local linear scale of homography g at point p (pixels of the target per pixel of the source)."""
    d = 1.0
    a, b, c = apply(g, [p, (p[0] + d, p[1]), (p[0], p[1] + d)])
    (u1, v1), (u2, v2) = b - a, c - a
    return math.sqrt(abs(u1 * v2 - v1 * u2))


def carried_marks(rec, g):
    """A record's circles and used tramline sets, its lens taken out, carried by g into another photo's
    (lens-free) pixels, with the tramlines' typical error scaled to match."""
    lens = lens_of(rec)
    circles = [apply(g, lens_free(lens, c)).tolist() for c in rectify.used_circles(rec) if len(c) >= hg.MIN_POINTS]
    sets, even = rectify.used_tramlines(rec)
    check = rec["result"].get("tramline_check") or {}
    noise = [t for t in check.get("tramline_noise_px") or [] if t is not None]
    t_px = sorted(noise)[len(noise) // 2] if noise else None
    out_sets, out_px = [], []
    for s in sets:
        out_sets.append([apply(g, lens_free(lens, ln)).tolist() for ln in s])
        if t_px is None:
            out_px.append(None)
        else:
            mid = np.mean([p for ln in s for p in ln], axis=0)
            out_px.append(t_px * _scale_at(g, mid))
    return circles, out_sets, list(even), out_px


def _tls_line(points):
    """The line through points (total least squares), as its two extreme points along it."""
    p = np.asarray(points, dtype=np.float64)
    m = p.mean(axis=0)
    _, _, vt = np.linalg.svd(p - m)
    d = vt[0]
    t = (p - m) @ d
    return [(m + t.min() * d).tolist(), (m + t.max() * d).tolist()]


def merge_marks(h1, own, carried):
    """Photo 1's marks with photo 2's (already carried into photo 1's pixels) added, without counting one
    ring or one tramline twice: a ring both photos show becomes one circle with both photos' points, a
    tramline both show becomes one line fitted through both, and only tramlines photo 1 does not show are
    added to its sets. h1 is photo 1's own correction, used only to compare positions and directions.

    own, carried  (circles, sets, even, tram_px) as carried_marks gives them
    Returns the merged (circles, sets, even, tram_px) and what was matched: per carried tramline that
    matched one of photo 1's, its angle (deg) and offset (photo 1's corrected pixels) from it."""
    circles, sets, even, tram_px = [list(map(list, x)) for x in own[0]], [list(g) for g in own[1]], \
        list(own[2]), list(own[3])
    fits = [hg.fit_circle([hg.apply(h1, p) for p in c]) for c in circles]
    rings = {"same": 0, "added": 0}
    for c in carried[0]:
        f = hg.fit_circle([hg.apply(h1, p) for p in c])
        hit = next((i for i, g in enumerate(fits) if g and f and math.dist(g[:2], f[:2]) < SAME_CIRCLE * g[2]
                    and abs(g[2] - f[2]) < SAME_CIRCLE * g[2]), None)
        if hit is None:
            circles.append(c)
            fits.append(f)
            rings["added"] += 1
        else:
            circles[hit] = circles[hit] + c
            rings["same"] += 1

    def mapped(ln):
        return [hg.apply(h1, p) for p in ln]

    def direction(g):
        angs = [math.atan2(q[1] - p[1], q[0] - p[0]) % math.pi for p, q in map(mapped, g)]
        ref = angs[0]
        return ref + sum(((a - ref + math.pi / 2) % math.pi) - math.pi / 2 for a in angs) / len(angs)

    def offset(ln, ang):
        p, q = mapped(ln)
        n = (-math.sin(ang), math.cos(ang))
        return ((p[0] + q[0]) / 2) * n[0] + ((p[1] + q[1]) / 2) * n[1]
    lines = {"same": [], "added": 0, "new_sets": 0}
    for g2, e2, t2 in zip(carried[1], carried[2], carried[3]):
        a2 = direction(g2)
        hit = next((i for i, g in enumerate(sets)
                    if abs(((direction(g) - a2 + math.pi / 2) % math.pi) - math.pi / 2) < math.radians(SAME_SET_DEG)),
                   None)
        if hit is None:
            sets.append(list(g2))
            even.append(e2)
            tram_px.append(t2)
            lines["new_sets"] += 1
            continue
        a1 = direction(sets[hit])
        offs = sorted(offset(ln, a1) for ln in sets[hit])
        gap = min((b - a for a, b in zip(offs, offs[1:]) if b - a > 1e-6), default=float("inf"))
        for ln in g2:
            o = offset(ln, a1)
            j = min(range(len(sets[hit])), key=lambda k: abs(offset(sets[hit][k], a1) - o))
            d = o - offset(sets[hit][j], a1)
            if abs(d) < SAME_LINE * gap:
                p, q = mapped(ln)
                ang = math.degrees(((math.atan2(q[1] - p[1], q[0] - p[0]) - a1 + math.pi / 2) % math.pi) - math.pi / 2)
                lines["same"].append({"deg": round(ang, 3), "offset_px": round(d, 2)})
                sets[hit][j] = _tls_line([*sets[hit][j], *ln])
            else:
                sets[hit].append(ln)
                lines["added"] += 1
        even[hit] = bool(even[hit] or e2)
    return circles, sets, even, tram_px, {"rings": rings, "tramlines": lines}


def solve_pair(rec1, rec2, G):
    """One correction from both photos' marks, in photo 1's pixels. G maps photo 2's pixels to photo 1's.

    Returns (result, check, uncertainty, h_out1, h_out2, out_w, out_h, merged): h_out1 maps photo 1, h_out2
    photo 2, into one corrected frame (framed on photo 1's circles, as rectify frames a single photo)."""
    own = carried_marks(rec1, np.eye(3))
    circles, sets, even, tram_px, merged = merge_marks(rec1["result"]["H"], own, carried_marks(rec2, G))
    w, h = rec1["photo_size"]
    n1 = len(own[1])
    uses = [[f"{'photo 1' if i < n1 else 'photo 2'} set {i + 1} line {j + 1}" for j in range(len(g))]
            for i, g in enumerate(sets)]
    sets_t = [[[tuple(p) for p in ln] for ln in g] for g in sets]
    circles_t = [[tuple(p) for p in c] for c in circles]
    result, check, sets_u, even_u, weights, tp = rectify.solve_checked(circles_t, sets_t, even, w, h, tram_px, uses)
    kept = [g for g in sets_u if len(g) >= 2]
    unc = hg.uncertainty(circles_t, kept, w, h, result,
                         even=[e for g, e in zip(sets_u, even_u) if len(g) >= 2], tram_px=tp, weights=weights)
    c_frame = [[tuple(p) for p in c] for c in own[0]]
    t, out_w, out_h = rectify.output_frame(result["H"], w, h, c_frame)
    h_out1 = to_np(hg.mat_mul(t, result["H"]))
    h_out2 = h_out1 @ G
    return result, check, unc, h_out1, h_out2 / h_out2[2, 2], out_w, out_h, merged


def carry_points(lens2, g, lens1, pts):
    """Photo 2's points (px) in photo 1's px: out of photo 2's lens, through G, into photo 1's lens. Points
    past photo 1's lens's reach are left out."""
    out = [hg.distort(lens1, q) for q in apply(g, lens_free(lens2, pts)).tolist()]
    return [q for q in out if q is not None]


def merge_tracks(tracks1, tracks2, to_m):
    """Both photos' wheel tracks, all in photo 1's px, a tramline both show made one: its two tracks then hold
    both photos' points. to_m maps photo 1's px to its own correction's metres, used only to compare.

    Returns (tracks, what was matched). Photo 2's tramlines running another way than photo 1's are left out:
    the camera takes one direction of tracks. So is a tramline the two photos put in different places."""
    def line(pts):
        q = np.asarray([to_m(p) for p in pts])
        c = q.mean(0)
        return c, np.linalg.svd(q - c, full_matrices=False)[2][0]
    u = line(max((t for tr in tracks1 for t in tr), key=len))[1]
    n = np.array([-u[1], u[0]])

    def ordered(tr):
        """(midline offset, the pair with the lower offset first)"""
        o = [float(line(t)[0] @ n) for t in tr]
        return sum(o) / 2, (tr if o[0] <= o[1] else (tr[1], tr[0]))
    out = [ordered(tr) for tr in tracks1]
    info = {"same": [], "added": 0, "other_direction": 0, "disputed": []}
    drop = set()
    for tr in tracks2:
        d = line(max(tr, key=len))[1]
        if abs(d @ n) > math.sin(math.radians(SAME_SET_DEG)):
            info["other_direction"] += 1
            continue
        o, tr = ordered(tr)
        j = min(range(len(out)), key=lambda k: abs(out[k][0] - o))
        if SAME_TRAM_M <= abs(out[j][0] - o) < DISPUTED_M:
            info["disputed"].append(round(o - out[j][0], 3))
            drop.add(j)
            continue
        if abs(out[j][0] - o) < SAME_TRAM_M:
            info["same"].append(round(o - out[j][0], 3))
            out[j] = (out[j][0], tuple(list(a) + list(b) for a, b in zip(out[j][1], tr)))
        else:
            out.append((o, tr))
            info["added"] += 1
    return [tr for j, (_, tr) in enumerate(out) if j not in drop], info


def solve_pair_camera(rec1, tracks1, rec2, tracks2, G):
    """One camera from both photos' wheel tracks and ring marks, in photo 1's px, photo 1's lens held.

    tracks1, tracks2: each photo's own wheel tracks (px), the ones its camera was fitted to. Returns a dict:
    lens and record of photo 1's camera, h_out1 and h_out2 (lens-free px of each photo into one corrected
    frame), the frame's size, and what was merged."""
    from geometry import camera
    lens1, lens2 = lens_of(rec1), lens_of(rec2)
    w, h = rec1["photo_size"]
    centre, R = camera.frame(w, h)
    frame_lens = lens1 or {"k": 0.0, "centre": centre.tolist(), "R": float(R)}
    ppm = (rec1["result"].get("camera") or {}).get("px_per_m")
    if not ppm or not tracks1:
        raise ValueError(f"{rec1['formation_id']}: photo 1 was not corrected by the camera, so its scale and tracks "
                         "cannot carry photo 2's")

    def to_m(p):
        x, y = rectify.to_corrected(rec1, p)
        return x / ppm, y / ppm
    moved = [tuple(carry_points(lens2, G, lens1, t) for t in tr) for tr in tracks2]
    moved = [tr for tr in moved if min(len(t) for t in tr) >= 3]
    tracks, merged = merge_tracks(tracks1, moved, to_m)
    if not tracks:
        raise ValueError("the two photos agree on no tramline, so there is no scale to solve for")
    big1 = rectify.outermost([c for c in rectify.used_circles(rec1) if len(c) >= hg.MIN_POINTS])
    f1 = hg.fit_circle([to_m(p) for p in big1])
    ring = [list(p) for p in big1]
    merged["ring"] = "photo 1's marks only"
    for c in rectify.used_circles(rec2):
        c = carry_points(lens2, G, lens1, c) if len(c) >= hg.MIN_POINTS else []
        f2 = hg.fit_circle([to_m(p) for p in c]) if len(c) >= hg.MIN_POINTS else None
        if f1 and f2 and math.dist(f1[:2], f2[:2]) < SAME_CIRCLE * f1[2] and abs(f1[2] - f2[2]) < SAME_CIRCLE * f1[2]:
            ring += [list(p) for p in c]
            merged["ring"] = "both photos' marks"
            break
    even = len(tracks) >= 3 and all(any(rectify.used_tramlines(r)[1]) for r in (rec1, rec2))
    sol = camera.solve(tracks, ring, w, h, even=even, hold_k=frame_lens["k"])
    f = sol["ring_assumed"]
    lens, Hm = camera.lens_and_homography(f)
    if lens1:
        lens = dict(lens1)                    # held: the photo's own, not the fit's copy of it
    circles = [c for c in rectify.formation_circles(rec1) if len(c) >= hg.MIN_POINTS]
    t, out_w, out_h = rectify.output_frame(Hm.tolist(), w, h, circles, lens1)
    h1 = to_np(hg.mat_mul(t, Hm.tolist()))
    h2 = h1 @ G
    d = camera.describe(sol)
    why = camera.doubts(sol)
    record = {"used": True, "pair": True, "even": sol["even"], "fit_for_image": "ring_assumed", "px_per_m": t[0][0],
              "tracks_only": d["tracks_only"], "ring_assumed": d["ring_assumed"], "ring_pull": d.get("ring_pull"),
              "gauges_m": d["gauges_m"], "kept": [k + 1 for k in sol["kept"]], "notes": d["notes"] + ["how well the two photos were lined up is not in these numbers either"] + ([
                  f"{len(merged['disputed'])} tramline(s) left out: the two photos put them "
                  + ", ".join(f"{abs(v):.2f} m" for v in merged["disputed"]) + " apart"] if merged["disputed"] else []),
              "assumptions": sol["assumptions"] + ["both photos show the same flat ground"]}
    return {"doubts": why, "lens1": lens1, "lens2": lens2, "camera": rectify._plain(record), "merged": merged, "h_out1": h1 / h1[2, 2],
            "h_out2": h2 / h2[2, 2], "out_size": [out_w, out_h]}


def tramline_frame(rec):
    """Photo's main tramline set (the one with most lines) in its corrected image: lines as point pairs."""
    sets, _ = rectify.used_tramlines(rec)
    sets = [g for g in sets if len(g) >= 1]
    if not sets:
        return None
    g = max(sets, key=len)
    return [[rectify.to_corrected(rec, p) for p in ln] for ln in g]


def _angle(lines):
    angs = [math.atan2(q[1] - p[1], q[0] - p[0]) % math.pi for p, q in lines]
    ref = angs[0]
    return (ref + sum(((a - ref + math.pi / 2) % math.pi) - math.pi / 2 for a in angs) / len(angs)) % math.pi


def lattice_check(t1, t2, R, ring1=None):
    """How well photo 2's tramlines (t2, its corrected image), carried by R, land on photo 1's (t1): the
    largest angle between them (deg), and how far each lands from a tramline of photo 1, or from a place a
    whole number of spacings from the nearest one (corrected pixels of photo 1; None if photo 1 shows one
    line). The spacing is the middle gap, and only ever counted from the nearest line: the smallest gap, as
    likely as not the worst measured, repeated across a whole field put good pairs metres out.

    ring1  photo 1's outer ring (cx, cy, r). With it, only the tramlines that cross the ring are judged (the
           two nearest its centre if fewer do): R was measured on the design and is a guess far outside it."""
    t2 = [apply(R, ln).tolist() for ln in t2]
    a1 = _angle(t1)
    n = (-math.sin(a1), math.cos(a1))

    def off(ln):
        (x1, y1), (x2, y2) = ln
        return (x1 + x2) / 2 * n[0] + (y1 + y2) / 2 * n[1]
    if ring1:
        c = ring1[0] * n[0] + ring1[1] * n[1]
        t2 = sorted(t2, key=lambda ln: abs(off(ln) - c))
        t2 = t2[:max(2, sum(abs(off(ln) - c) <= ring1[2] for ln in t2))]
    deg = max(abs(math.degrees(((_angle([ln]) - a1 + math.pi / 2) % math.pi) - math.pi / 2)) for ln in t2)
    o1 = sorted(off(ln) for ln in t1)
    gaps = [b - a for a, b in zip(o1, o1[1:]) if b - a > 1e-6]
    if not gaps:
        return {"deg": round(deg, 3), "lattice_px": None, "gap_px": None, "judged": len(t2)}
    gap = float(np.median(gaps))
    miss = []
    for ln in t2:
        d = min((off(ln) - o for o in o1), key=abs)
        miss.append(abs(d - round(d / gap) * gap))
    return {"deg": round(deg, 3), "lattice_px": round(max(miss), 2), "gap_px": round(gap, 2), "judged": len(t2)}


def best_registration(img1, ring1, rec1, img2, ring2, rec2):
    """register(), with the turn settled by the tramlines where both photos show them: a symmetric design
    lines up almost as well turned by one of its symmetries, the field's tramlines do not. Of the two turns
    that line the tramlines' directions up, the one whose tramlines also land on photo 1's spacing wins."""
    t1, t2 = tramline_frame(rec1), tramline_frame(rec2)
    if t1 and t2:
        base = math.degrees(_angle(t1) - _angle(t2))
        tried = []
        for turn in (base, base + 180):
            R, reg = register(img1, ring1, img2, ring2, turns=[turn])
            lat = lattice_check(t1, t2, R, ring1)
            fit = lat["deg"] / SAME_SET_DEG + (lat["lattice_px"] / (LATTICE * lat["gap_px"])
                                               if lat["lattice_px"] is not None else 0.0)
            tried.append((fit, R, dict(reg, tramlines=lat)))
        tried.sort(key=lambda x: x[0])
        fit, R, reg = tried[0]
        reg["turn_by"] = "tramlines"
        reg["other_turn"] = {"tramlines": tried[1][2]["tramlines"], "edge_match": tried[1][2]["edge_match"]}
        lat = reg["tramlines"]
        if reg["ok"] and (lat["deg"] > SAME_SET_DEG or (lat["lattice_px"] is not None
                                                        and lat["lattice_px"] > LATTICE * lat["gap_px"])):
            reg["ok"], reg["why"] = False, "the tramlines do not line up"
        return R, reg
    R, reg = register(img1, ring1, img2, ring2)
    reg["turn_by"] = "design"
    if reg["ok"] and reg["rival_turn_score"] > AMBIGUOUS * reg["turn_score"]:
        reg["ok"], reg["why"] = False, "the design lines up about as well at another turn, and no tramlines settle it"
    return R, reg


def correct_pair(rec1, img1, rec2, img2, tracks1=None, tracks2=None):
    """Register two photos' own corrections and solve them together.

    rec1, rec2        rectify records of the two photos, each solved on its own
    img1, img2        their corrected images (BGR arrays), as rectify rendered them
    tracks1, tracks2  each photo's wheel tracks (rectify.camera_tracks), needed when either has a lens
    Returns a report dict, with numpy h_out1/h_out2 for rendering. G and h_out1/h_out2 map lens-free photo px
    (lens1, lens2 in the report: homography.undistort first); without a lens those are the photos' own px."""
    lensed = bool(lens_of(rec1) or lens_of(rec2))
    if lensed and not lens_of(rec1) and not (rec1["result"].get("camera") or {}).get("used"):
        raise ValueError("photo 1 was not corrected by the camera: pass the photo that was as photo 1")
    if lensed and (tracks1 is None or tracks2 is None):
        raise ValueError("a photo corrected with a lens is paired through the wheel tracks: pass both photos' "
                         "tracks (rectify.camera_tracks)")
    ring1, ring2 = outer_ring(rec1), outer_ring(rec2)
    R, reg = best_registration(img1, ring1, rec1, img2, ring2, rec2)
    if not reg["ok"]:
        reg.setdefault("why", "the photos do not line up on the design")
    own = disagreement_pct(R, ring2)
    H1, H2 = to_np(rec1["result"]["H"]), to_np(rec2["result"]["H"])
    G = np.linalg.inv(H1) @ R @ H2
    G = G / G[2, 2]
    rep = {"registration": reg, "own_corrections_disagree_pct": own if reg["ok"] else None, "G": to_list(G),
           "lens1": lens_of(rec1), "lens2": lens_of(rec2), "joint": bool(reg["ok"])}
    if not reg["ok"]:
        return rep
    if lensed:
        got = solve_pair_camera(rec1, tracks1, rec2, tracks2, G)
        doubts = got.pop("doubts")
        if doubts:
            return dict(rep, joint=False, why="; ".join(doubts))
        rep.update(got, distance_error_pct=got["camera"]["ring_assumed"].get("scale_sd_pct"))
    else:
        result, check, unc, h_out1, h_out2, out_w, out_h, merged = solve_pair(rec1, rec2, G)
        rep.update({"merged": merged, "projective": result["projective"], "constraints": result["constraints"],
                    "tramline_check": check, "after": result["after"], "noise_px": unc["noise_px"],
                    "distance_error_pct": unc["distance_error_pct"], "out_size": [out_w, out_h],
                    "h_out1": h_out1, "h_out2": h_out2})
    # how far the joint correction moved each photo from its own, across its outer ring
    moved = []
    for rec, h_new in ((rec1, rep["h_out1"]), (rec2, rep["h_out2"])):
        big = rectify.outermost([c for c in rectify.used_circles(rec) if len(c) >= hg.MIN_POINTS])
        moved.append(round(100 * hg.distortion(rec["result"]["H"], to_list(h_new),
                                               [tuple(p) for p in lens_free(lens_of(rec), big)]), 2))
    return dict(rep, moved_from_own_pct=moved)
