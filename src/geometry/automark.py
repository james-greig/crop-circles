"""Find a photo's tramlines automatically, for the perspective correction and the scale.

    ~/research/crop-circles-env/bin/python src/geometry/automark.py <formation id>            # solve, save
    ~/research/crop-circles-env/bin/python src/geometry/automark.py <formation id> --dry-run  # seeds only

Takes the circle marks of the formation's saved correction (src/geometry/rectify.py), finds the
field's tramlines in the photo, and solves the correction again with them as an evenly spaced set
in place of any marked ones. The rest is rectify's. Where the whole-field finder can run
(wheeltracks.py: numpy, OpenCV and SciPy) the seeds only say which of the field's directions is
meant, and the finder places the tramlines. Without it, and when an older record is worked through
again, each seed is snapped to the middle of its pair of wheel tracks, the field is searched for the
set's other tramlines, and lines that disagree are dropped. The record is saved as solved; accept it on the rectify page as usual.

The scale (scale(), and trace.py's default) is from the wheel gauge, not the tramline spacing.
Tramlines are as far apart as the sprayer is wide, 12 to 36 m or more, so assuming 24 m is out by
up to half; and a missed or extra tramline halves or doubles a spacing. The two tracks of a
tramline are about 1.9 m apart whatever the sprayer, so the formation's size in gauges, measured
through the correction, gives its size in metres to about 10%, from a single tramline if need be.
On fourteen traced formations this agreed with Crop Decoder's rounded sizes (median ratio 1.02,
spread 0.09) where the 24 m assumption was out by 0.67 to 1.29 (docs/vectorisation.md).

How the seeds are found. Wheel tracks are long straight thin lines, darker or lighter than the
crop on either side: a black-hat and a top-hat (11 px) pick out thin dark and light lines. For
every direction (0.25 degree steps) the photo is turned so that lines in that direction are rows,
and each row's mean response is taken over the photo less a 20 px border (logos and frames) and
less the formation (1.1 times its outer circle, where the design's own straight paths would
answer). A track is a row whose response stands out from the rows within 15 px of it, along at
least 0.3 of the photo's longer side. The direction with the most track response (within 3
degrees) is the tramlines'. Taking its tracks strongest first, those within 45 px of a stronger one
belong to that one's tramline; the strongest of them, if it has at least half the response, is
the other wheel, and the two are merged (the rest is texture beside them, and is not counted).
The strongest tramlines (up to 8, each with at least 0.15 of the strongest's response) are the seeds.
On the eight photos whose tramlines were also marked by hand, the scale agreed to within 3.5%
(docs/vectorisation.md, "Automatic scale").

Needs numpy and OpenCV (the tracing environment, README.md).
"""

import argparse
import math
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingest"))

from geometry import homography as hg, trace  # noqa: E402

RIDGE_PX = 11            # black-hat / top-hat size: wider than a wheel track, narrower than a path
BORDER_PX = 20           # left out round the photo's edge (frames, logos at the edge)
DISC_OUT = 1.10          # left out round the formation: its outer circle times this
ANGLE_STEP = 0.25        # degrees between the directions tried
BASE_PX = 31             # a track stands out from the rows within half this of it
MIN_LEN = 0.3            # a track runs at least this share of the photo's longer side
PEAK = (9, 7)            # local maxima over this many directions x rows
FAMILY_DEG = 3.0         # tracks within this of the strongest direction are the tramlines'
PAIR_PX = 45             # tracks within this of the strongest are one tramline's two wheels
PAIR_SHARE = 0.5         # ... the next strongest of them, if at least this share of its response
KEEP = 0.15              # a seed's response is at least this share of the strongest's
MAX_SEEDS = 8
TRACKS = 40              # the strongest 2 x this tracks are weighed (3 x this of each sign first): more lets
                         # many weak rows of texture outvote the tramlines' direction


def ridges(gray):
    """Thin dark (-1) and thin light (+1) line response."""
    se = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (RIDGE_PX, RIDGE_PX))
    return {-1: cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, se).astype(np.float32),
            +1: cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, se).astype(np.float32)}


def search_area(shape, ring):
    """1 where tracks are looked for: the photo less its border and less the formation."""
    h, w = shape
    m = np.zeros(shape, np.uint8)
    m[BORDER_PX:h - BORDER_PX, BORDER_PX:w - BORDER_PX] = 1
    cx, cy, r = ring
    cv2.circle(m, (int(round(cx)), int(round(cy))), int(round(r * DISC_OUT)), 0, -1)
    return m


def profiles(resp, area):
    """For each direction theta (degrees, image coordinates, y down) and each offset rho (px from the
    photo's centre along the normal (-sin, cos)): the mean response along that line within the area,
    and the length of line within it."""
    h, w = resp.shape
    c = (w / 2, h / 2)
    d = int(math.ceil(math.hypot(w, h)))
    thetas = np.arange(0, 180, ANGLE_STEP)
    mean = np.zeros((len(thetas), d), np.float32)
    length = np.zeros_like(mean)
    r = (resp * area).astype(np.float32)
    a = area.astype(np.float32)
    for i, t in enumerate(thetas):
        rot = cv2.getRotationMatrix2D(c, t, 1.0)       # direction t onto +x: lines of constant rho are rows
        rot[0, 2] += d / 2 - c[0]
        rot[1, 2] += d / 2 - c[1]
        rs = cv2.warpAffine(r, rot, (d, d), flags=cv2.INTER_LINEAR).sum(1)
        ln = cv2.warpAffine(a, rot, (d, d), flags=cv2.INTER_LINEAR).sum(1)
        mean[i] = rs / np.maximum(ln, 1)
        length[i] = ln
    return thetas, mean, length, d


def tracks(gray, ring):
    """Candidate wheel tracks, strongest first: {theta, rho, score, sign}."""
    h, w = gray.shape
    area = search_area(gray.shape, ring)
    out = []
    for sign, resp in ridges(gray).items():
        thetas, mean, length, d = profiles(resp, area)
        long_enough = (length >= MIN_LEN * max(w, h)).astype(np.uint8)
        # not near where the lines get short: the edges of the area answer there
        long_enough = cv2.erode(long_enough, np.ones((1, BASE_PX), np.uint8))
        score = (mean - cv2.blur(mean, (BASE_PX, 1))) * long_enough
        peaks = np.argwhere((score == cv2.dilate(score, np.ones(PEAK, np.uint8))) & (score > 0))
        vals = score[peaks[:, 0], peaks[:, 1]]
        for j in np.argsort(-vals)[:3 * TRACKS]:
            ti, ri = peaks[j]
            out.append({"theta": float(thetas[ti]), "rho": float(ri - d / 2), "score": float(vals[j]), "sign": sign})
    out.sort(key=lambda c: -c["score"])
    return out[:2 * TRACKS]


def angle_apart(a, b):
    d = abs(a - b) % 180
    return min(d, 180 - d)


def seeds(cands):
    """Tramlines from track candidates: the strongest direction's tracks, a wheel pair merged into one
    line, strongest first. {theta, rho, score, tracks}."""
    if not cands:
        return []
    best = max(cands, key=lambda c: sum(d["score"] for d in cands if angle_apart(d["theta"], c["theta"]) <= FAMILY_DEG))

    def folded(c):                  # the same line, as a direction within 90 degrees of the best's
        if abs(c["theta"] - best["theta"]) <= 90:
            return c
        return dict(c, theta=c["theta"] - math.copysign(180, c["theta"] - best["theta"]), rho=-c["rho"])
    fam = [folded(c) for c in cands if angle_apart(c["theta"], best["theta"]) <= FAMILY_DEG]
    # one tramline per strongest track: the tracks within PAIR_PX of it are its pair (and texture beside it)
    groups = []
    for c in sorted(fam, key=lambda c: -c["score"]):
        g = next((g for g in groups if abs(c["rho"] - g[0]["rho"]) <= PAIR_PX), None)
        if g:
            g.append(c)
        else:
            groups.append([c])
    out = []
    for g in groups:
        g = [c for c in g[:2] if c["score"] >= PAIR_SHARE * g[0]["score"]]    # its wheels: never a sum of texture
        total = sum(c["score"] for c in g)
        theta = sum(c["score"] * c["theta"] for c in g) / total
        rho = sum(c["score"] * c["rho"] for c in g) / total
        if not 0 <= theta < 180:        # back into [0, 180): the opposite direction has the opposite offset
            theta, rho = theta % 180, -rho
        out.append({"theta": theta, "rho": rho, "score": total, "tracks": len(g)})
    top = max(o["score"] for o in out)
    return sorted((o for o in out if o["score"] >= KEEP * top), key=lambda o: -o["score"])[:MAX_SEEDS]


def to_line(seed, width, height):
    """A seed as the stretch of its line inside the photo: [[x, y], [x, y]], or None if it misses."""
    t = math.radians(seed["theta"])
    u = (math.cos(t), math.sin(t))
    n = (-u[1], u[0])
    c = (width / 2 + n[0] * seed["rho"], height / 2 + n[1] * seed["rho"])
    lo, hi = -1e9, 1e9
    for p0, du, lim in ((c[0], u[0], width - 1), (c[1], u[1], height - 1)):
        if abs(du) < 1e-9:
            if not 0 <= p0 <= lim:
                return None
            continue
        a, b = (0 - p0) / du, (lim - p0) / du
        lo, hi = max(lo, min(a, b)), min(hi, max(a, b))
    if hi - lo < 1:
        return None
    return [[round(c[0] + u[0] * s, 1), round(c[1] + u[1] * s, 1)] for s in (lo, hi)]


def tramline_lines(gray, circles):
    """Seed lines (photo px) for the field's tramlines, strongest first."""
    h, w = gray.shape
    lines = [to_line(s, w, h) for s in seeds(tracks(gray, trace.marked_circle(circles)))]
    return [ln for ln in lines if ln]


def marks(photo, circles):
    """Correction marks: the given circles and the automatic tramlines, as one evenly spaced set."""
    gray = cv2.imread(str(photo), cv2.IMREAD_GRAYSCALE)
    if gray is None:
        raise ValueError(f"cannot read {photo}")
    lines = tramline_lines(gray, circles)
    return {"circles": circles, "tramlines": [lines] if lines else [], "even": [True] if lines else []}


def scale(rec):
    """The formation's size from a solved correction's tramlines: {diameter_m: of the largest marked
    circle, from the wheel gauge (trace.GAUGE_M); lines: how many tramlines it was measured on;
    spacing_m: the tramlines' spacing at that gauge, where there is an evenly spaced set (a check: it
    should be a sprayer's width), else None}. None without a snapped tramline."""
    from geometry import rectify
    g, n = trace.wheel_gauge(rec)
    if not g:
        return None
    h = rec["result"]["H"]
    r = trace.marked_circle([[trace._tc(rec, h, p) for p in c] for c in rectify.formation_circles(rec) if c])[2]
    spacing = trace.tramline_scale(rec, h)
    return {"diameter_m": 2 * r / g * trace.GAUGE_M, "lines": n,
            "spacing_m": spacing / g * trace.GAUGE_M if spacing else None}


def main():
    from geometry import rectify
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("formation_id")
    ap.add_argument("--dry-run", action="store_true", help="find and report; save nothing")
    a = ap.parse_args()
    old = rectify.load(a.formation_id)
    if not old or not old.get("marks", {}).get("circles"):
        raise SystemExit(f"{a.formation_id}: mark its circles on the rectify page first")
    url, m = rectify.picked_photo(a.formation_id)
    if not m:
        raise SystemExit(f"{a.formation_id}: no picked photo in the cache")
    mk = marks(rectify.photo_fetch.DIR / m["path"], old["marks"]["circles"])
    print(f"{a.formation_id}: {len(mk['tramlines'][0]) if mk['tramlines'] else 0} tramline seeds")
    if a.dry_run or not mk["tramlines"]:
        return
    rec = rectify.solve_formation(a.formation_id, mk)
    used = sum(len(g) for g in rectify.used_tramlines(rec)[0])
    sc = scale(rec)
    print(f"correction {rec['result']['projective']}, {used} tramlines used, likely distance error "
          f"{rec['result']['distance_error_pct']}%")
    if sc:
        apart = f"; tramlines {sc['spacing_m']:.1f} m apart" if sc["spacing_m"] else ""
        print(f"outer circle {sc['diameter_m']:.1f} m across, from the wheel gauge ({trace.GAUGE_M:g} m) "
              f"on {sc['lines']} tramline(s){apart}")
    else:
        print("not scaled: no tramline snapped")

if __name__ == "__main__":
    main()
