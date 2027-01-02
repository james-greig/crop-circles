"""Trace a perspective-corrected photo into a draft vector (vectorisation steps 3 to 7, rings and straight paths).

    python3 src/geometry/trace.py trace <formation id> [--tramline-spacing 24 | --diameter 63.3]
    python3 src/geometry/trace.py overlay <formation id>    # the draft drawn on the corrected photo (private cache)
    python3 src/geometry/trace.py rescale <formation id> --factor 0.83 --how ...   # a better scale, found later
    python3 src/geometry/trace.py accept <formation id> [--note ...]
    python3 src/geometry/trace.py reject <formation id> --note ...
    python3 src/geometry/trace.py status

Input: an accepted perspective correction (src/geometry/rectify.py), its
corrected image in the private cache, and the circles and tramlines marked
for it.

Run in the tracing environment (README.md), the shapes come from the
vectoriser, src/geometry/vectorise.py (--method mask, the default there):
a map of flattened crop explained as the fewest circles and polygons. This
tracer then only sets up the scale, centre, colour map and tramlines. Under
plain python3, or with --method lines, the shapes come from its own line and
area search, below. Steps:

  scale     px per metre from a given outer diameter, or from the evenly
            spaced tramline set at a given spacing; else from the wheel
            gauge, the distance between a tramline's two wheel tracks
            (1.9 m: the tractors and sprayers that make tramlines run on
            about 1.8 to 2.0 m), which is the same whatever the sprayer's
            width and is right to about 10% (src/geometry/automark.py,
            docs/vectorisation.md); only without a snapped tramline, from
            the spacing at 24 m, which is out by up to half (sprayers are
            12 to 36 m wide). The image is resampled to 8 px per metre, the
            scale the thresholds below were set at.
  rings     each marked circle refitted to its rising and falling edges
            (a ring, or a disc when only the outer edge is there); a bright
            disc at the rings' centre is found too. The image is smoothed
            (3 x 3 mean) against crop texture first, and where the flattened
            crop is darker than the standing crop (a rape field) it is
            inverted.
  paths     every straight bright path inside the outermost ring: a Hough
            search over ridge pixels, each candidate refitted from brightness
            profiles across it, thick ones with a wider window; candidates
            no line explains are searched again.
  tramlines a candidate within 2 deg and 2.5 m of a marked tramline is a
            wheel track, not design: it goes into a separate "tramlines"
            layer, never into the shapes.
  extents   each path is split where it crosses the ring or another path; a
            stretch is drawn when the path shows along it well above the
            rate on control lines 1 m either side. A path runs from its first
            drawn stretch to its last, as one continuous cut: faint stretches
            (shadow, crossings, leaning crop) are bridged. It is split into
            pieces only across 8 m or more of clear standing crop (measured
            on CC-2012-GB-0039: faint stretches of real lines reach 4.2 m,
            the gap inside its star 15.6 m). Each piece is refitted on its
            own, and an end within 3 m of the ring or a thick path is
            carried onto it.

Output: a draft in data/geometry/drafts/<id>.json, the vector (docs/analysis.md
format, tramlines in their own layer) plus how it was traced. A person
checks the overlay and accepts it; only then is it written to
data/geometry/<id>.json, which the exploration analyses read. Nothing outside
the outermost ring is traced unless the marks hold an extent, an outline round
the whole design (vectorise.py).

Exploration formations only unless --holdout is given (docs/analysis.md).
Standard library only.
"""

import argparse
import json
import math
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "src" / "ingest"))
from geometry import homography as hg  # noqa: E402

WORK = 8.0               # px per metre the tracing runs at
RIDGE_BOX = 10           # px: local mean for ridge contrast (1.25 m: wide enough for 1 m paths)
RIDGE_MIN = 10           # brightness above the local mean for a ridge pixel
FIT_RMS_MAX = 1.15       # px: a candidate line must fit its ridge this well
THICK_PX = 3.0           # half-maximum width at which a path counts as thick
CONTROL = 8.0            # px (1 m): control lines either side
DRAWN = (0.4, 0.3)       # a stretch is drawn: path rate >= 0.4 and >= control + 0.3
BLANK = 0.1              # a stretch is plain crop: path rate no more than control + 0.1
BREAK_M = 10.0           # split a path only across this much plain crop
TRAM_DEG, TRAM_M = 4.0, 2.5
MIN_PIECE_M = 3.0


# ---------------------------------------------------------------- image

class Image:
    """Brightness (0-255) as rows of floats, with bilinear lookup and a box mean."""

    def __init__(self, gray):
        self.g = gray
        self.h, self.w = len(gray), len(gray[0])
        ii = [[0.0] * (self.w + 1) for _ in range(self.h + 1)]
        for y in range(self.h):
            run = 0.0
            row, above, cur = gray[y], ii[y], ii[y + 1]
            for x in range(self.w):
                run += row[x]
                cur[x + 1] = above[x + 1] + run
        self.ii = ii

    @classmethod
    def from_rows(cls, w, h, bpp, rows):
        return cls([[(r[i] + r[i + 1] + r[i + 2]) / 3 for i in range(0, w * bpp, bpp)] for r in rows])

    def at(self, x, y):
        if not (0 <= x < self.w - 1 and 0 <= y < self.h - 1):
            return None
        x0, y0 = int(x), int(y)
        fx, fy = x - x0, y - y0
        r0, r1 = self.g[y0], self.g[y0 + 1]
        return (r0[x0] * (1 - fx) + r0[x0 + 1] * fx) * (1 - fy) + (r1[x0] * (1 - fx) + r1[x0 + 1] * fx) * fy

    def box(self, x, y, r):
        x0, y0 = max(0, x - r), max(0, y - r)
        x1, y1 = min(self.w, x + r + 1), min(self.h, y + r + 1)
        ii = self.ii
        return (ii[y1][x1] - ii[y0][x1] - ii[y1][x0] + ii[y0][x0]) / ((x1 - x0) * (y1 - y0))

    def contrast(self, x, y, r):
        v = self.at(x, y)
        return None if v is None else v - self.box(int(x), int(y), r)

    def resample(self, s):
        """The image scaled by s (area mean when shrinking, bilinear when enlarging)."""
        w2, h2 = max(1, round(self.w * s)), max(1, round(self.h * s))
        out = []
        for y in range(h2):
            row = []
            for x in range(w2):
                if s < 1:
                    x0, x1 = int(x / s), max(int(x / s) + 1, int((x + 1) / s))
                    y0, y1 = int(y / s), max(int(y / s) + 1, int((y + 1) / s))
                    x1, y1 = min(x1, self.w), min(y1, self.h)
                    ii = self.ii
                    row.append((ii[y1][x1] - ii[y0][x1] - ii[y1][x0] + ii[y0][x0]) / ((x1 - x0) * (y1 - y0)))
                else:
                    v = self.at(min((x + 0.5) / s - 0.5, self.w - 1.001), min((y + 0.5) / s - 0.5, self.h - 1.001))
                    row.append(v if v is not None else 0.0)
            out.append(row)
        return Image(out)


# ---------------------------------------------------------------- small geometry

def tls(pts):
    """Total-least-squares line: (centroid, unit direction, rms perpendicular residual)."""
    n = len(pts)
    mx, my = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
    sxx = sum((p[0] - mx) ** 2 for p in pts)
    syy = sum((p[1] - my) ** 2 for p in pts)
    sxy = sum((p[0] - mx) * (p[1] - my) for p in pts)
    t = 0.5 * math.atan2(2 * sxy, sxx - syy)
    u = (math.cos(t), math.sin(t))
    res = [-(p[0] - mx) * u[1] + (p[1] - my) * u[0] for p in pts]
    return (mx, my), u, math.sqrt(sum(r * r for r in res) / n)


def robust_circle(pts):
    keep = list(pts)
    if hg.fit_circle(keep) is None:
        return {"cx": 0.0, "cy": 0.0, "r": 0.0, "n": 0, "of": len(pts), "rms": float("inf")}
    for _ in range(6):
        x, y, r = hg.fit_circle(keep)
        res = [math.dist(p, (x, y)) - r for p in keep]
        rms = math.sqrt(sum(e * e for e in res) / len(res))
        nxt = [p for p, e in zip(keep, res) if abs(e) < max(0.8, 2.5 * rms)]
        if len(nxt) == len(keep) or len(nxt) < 8 or hg.fit_circle(nxt) is None:
            break
        keep = nxt
    x, y, r = hg.fit_circle(keep)
    res = [math.dist(p, (x, y)) - r for p in keep]
    return {"cx": x, "cy": y, "r": r, "n": len(keep), "of": len(pts),
            "rms": math.sqrt(sum(e * e for e in res) / len(res))}


def line_key(p, u, centre):
    """(direction in degrees 0-180, signed offset of the line from the centre)."""
    a = math.atan2(u[1], u[0]) % math.pi
    n = (-math.sin(a), math.cos(a))
    return math.degrees(a), (p[0] - centre[0]) * n[0] + (p[1] - centre[1]) * n[1]


def similar(k1, k2, deg, px):
    da = abs(k1[0] - k2[0])
    if da > 90:
        return 180 - da < deg and abs(k1[1] + k2[1]) < px
    return da < deg and abs(k1[1] - k2[1]) < px


def circle_ts(p, u, c, r):
    """t where p + t u meets the circle (c, r), or None."""
    dx, dy = p[0] - c[0], p[1] - c[1]
    b = dx * u[0] + dy * u[1]
    disc = b * b - (dx * dx + dy * dy - r * r)
    if disc <= 0:
        return None
    s = math.sqrt(disc)
    return -b - s, -b + s


def line_t(p, u, q, v):
    """t where p + t u meets the line through q along v, or None if nearly parallel."""
    n = (-v[1], v[0])
    den = u[0] * n[0] + u[1] * n[1]
    if abs(den) < 0.05:
        return None
    return ((q[0] - p[0]) * n[0] + (q[1] - p[1]) * n[1]) / den


def at_t(p, u, t):
    return (p[0] + u[0] * t, p[1] + u[1] * t)


# ---------------------------------------------------------------- rings

def ring_edges(img, c, r0, half):
    """Per angle, the strongest rising and falling edge of a bright band around radius r0."""
    rise, fall = [], []
    n_ang = max(180, int(2 * math.pi * r0 / 1.5))
    for k in range(n_ang):
        a = 2 * math.pi * k / n_ang
        ca, sa = math.cos(a), math.sin(a)
        rs = [max(1.0, r0 - half) + i * 0.5 for i in range(int(2 * half / 0.5) + 1)]
        v = [img.at(c[0] + r * ca, c[1] + r * sa) for r in rs]
        if None in v:
            continue
        v = [(v[max(0, i - 1)] + v[i] + v[min(len(v) - 1, i + 1)]) / 3 for i in range(len(v))]
        g = [v[i + 1] - v[i - 1] for i in range(1, len(v) - 1)]
        i_up = max(range(len(g)), key=lambda i: g[i])
        i_dn = min(range(len(g)), key=lambda i: g[i])
        if g[i_dn] < -3:
            fall.append((c[0] + rs[i_dn + 1] * ca, c[1] + rs[i_dn + 1] * sa))
            if g[i_up] > 3 and rs[i_up + 1] < rs[i_dn + 1]:
                rise.append((c[0] + rs[i_up + 1] * ca, c[1] + rs[i_up + 1] * sa))
    return rise, fall, n_ang


def find_rings(img, circles):
    """Rings and discs from marked circles (work px): marks on the two edges of one ring are one ring."""
    fits = [hg.fit_circle(c) for c in circles if len(c) >= hg.MIN_POINTS]
    groups = []
    for cx, cy, r in sorted(fits, key=lambda f: f[2]):
        for g in groups:
            gx, gy, gr = g["c"][0], g["c"][1], g["r"][-1]
            if math.hypot(cx - gx, cy - gy) < 0.05 * r and abs(r - gr) < max(12, 0.15 * r):
                g["r"].append(r)
                break
        else:
            groups.append({"c": (cx, cy), "r": [r]})
    out = []
    for g in groups:
        r0 = sum(g["r"]) / len(g["r"])
        half = max(14.0, (max(g["r"]) - min(g["r"])) / 2 + 10)
        rise, fall, n_ang = ring_edges(img, g["c"], r0, half)
        if len(fall) < 0.4 * n_ang:
            continue
        fo = robust_circle(fall)
        if len(rise) >= 0.4 * n_ang:
            fi = robust_circle(rise)
            if 1.5 < fo["r"] - fi["r"] < 0.3 * fo["r"]:
                out.append({"kind": "ring", "cx": (fi["cx"] + fo["cx"]) / 2, "cy": (fi["cy"] + fo["cy"]) / 2,
                            "r_in": fi["r"], "r_out": fo["r"], "rms": max(fi["rms"], fo["rms"]),
                            "n": [fi["n"], fo["n"]]})
                continue
        out.append({"kind": "disc", "cx": fo["cx"], "cy": fo["cy"], "r_in": 0.0, "r_out": fo["r"],
                    "rms": fo["rms"], "n": [0, fo["n"]]})
    return sorted(out, key=lambda r: -r["r_out"])


def centre_disc(img, c, r_max):
    """A bright disc at the rings' centre: its falling edge, if it is clear all round."""
    if r_max < 8:
        return None
    pts = []
    for k in range(360):
        a = math.radians(k)
        rs = [2 + i * 0.5 for i in range(int((r_max - 6) / 0.5))]
        v = [img.at(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for r in rs]
        if None in v or len(v) < 6:
            continue
        v = [(v[max(0, i - 1)] + v[i] + v[min(len(v) - 1, i + 1)]) / 3 for i in range(len(v))]
        g = [v[i + 1] - v[i - 1] for i in range(1, len(v) - 1)]
        i = min(range(len(g)), key=lambda i: g[i])
        if g[i] < -8:
            pts.append((c[0] + rs[i + 1] * math.cos(a), c[1] + rs[i + 1] * math.sin(a)))
    if len(pts) < 200:
        return None
    f = robust_circle(pts)
    inside = img.at(f["cx"], f["cy"]) or 0
    ring_out = statistics.mean(img.at(f["cx"] + (f["r"] + 4) * math.cos(a), f["cy"] + (f["r"] + 4) * math.sin(a)) or 0
                               for a in [2 * math.pi * k / 36 for k in range(36)])
    if f["rms"] > 3 or f["n"] < 200 or inside - ring_out < 20:
        return None
    return {"kind": "disc", "cx": f["cx"], "cy": f["cy"], "r_in": 0.0, "r_out": f["r"], "rms": f["rms"], "n": [0, f["n"]]}


def in_sweep(b, x, y):
    """Whether (x, y) lies within a band's angular range (a full ring has none)."""
    if "a0" not in b:
        return True
    a = (math.atan2(y - b["cy"], x - b["cx"]) - b["a0"]) % (2 * math.pi)
    return a <= b["sweep"]


class Region:
    """Where paths are searched: inside the outermost ring's inner edge, off the other rings and discs."""

    def __init__(self, rings):
        outer = rings[0]
        self.c = (outer["cx"], outer["cy"])
        self.r = outer["r_in"] if outer["kind"] == "ring" else outer["r_out"]
        self.bands = [r for r in rings[1:]]
        self.tracks = []          # (point, direction, half-width px): wheel tracks, masked once traced
        self.blocked = None       # rows of bools: flattened areas (traced as polygons), kept out of the path search

    def inside(self, x, y, margin=3):
        if math.hypot(x - self.c[0], y - self.c[1]) >= self.r - margin:
            return False
        if self.blocked is not None:
            xi, yi = int(x + 0.5), int(y + 0.5)
            if 0 <= yi < len(self.blocked) and 0 <= xi < len(self.blocked[0]) and self.blocked[yi][xi]:
                return False
        for q, v, hw in self.tracks:
            if abs(-(x - q[0]) * v[1] + (y - q[1]) * v[0]) <= hw:
                return False
        for b in self.bands:
            d = math.hypot(x - b["cx"], y - b["cy"])
            if b["r_in"] - margin < d < b["r_out"] + margin and in_sweep(b, x, y):
                return False
        return True

    def chord(self, p, u, margin=3):
        return circle_ts(p, u, self.c, self.r - margin)


# ---------------------------------------------------------------- paths

def ridge(img, x, y, n, half, boxr):
    """Centre offset, half-maximum width and height of the bright ridge across n at (x, y), or None."""
    step = 0.5
    os = [i * step for i in range(-int(half / step), int(half / step) + 1)]
    v = [img.contrast(x + n[0] * o, y + n[1] * o, boxr) for o in os]
    if None in v:
        return None
    i = max(range(len(v)), key=lambda k: v[k])
    if v[i] < RIDGE_MIN or i in (0, len(v) - 1):
        return None
    lvl = v[i] / 2
    lo, hi = i, i
    while lo > 0 and v[lo] > lvl:
        lo -= 1
    while hi < len(v) - 1 and v[hi] > lvl:
        hi += 1
    if v[lo] > lvl or v[hi] > lvl:
        return None
    a = os[lo] + step * (v[lo] - lvl) / (v[lo] - v[lo + 1]) if v[lo] != v[lo + 1] else os[lo]
    b = os[hi] - step * (v[hi] - lvl) / (v[hi] - v[hi - 1]) if v[hi] != v[hi - 1] else os[hi]
    return (a + b) / 2, b - a, v[i]


def fit_segment(img, region, p, u, t0, t1, half=4, boxr=RIDGE_BOX, iters=5):
    """Refit a line to the ridge between t0 and t1 along p + t u. Returns a line dict or None."""
    pts = keep = []
    for it in range(iters):
        n = (-u[1], u[0])
        pts = []
        t = t0
        while t <= t1:
            x, y = at_t(p, u, t)
            if region.inside(x, y):
                pk = ridge(img, x, y, n, half, boxr)
                if pk and abs(pk[0]) < half - 0.6:
                    pts.append((x + n[0] * pk[0], y + n[1] * pk[0]))
            t += 1.0
        if len(pts) < 15:
            return None
        c, u2, rms = tls(pts)
        if u2[0] * u[0] + u2[1] * u[1] < 0:
            u2 = (-u2[0], -u2[1])
        res = [-(q[0] - c[0]) * u2[1] + (q[1] - c[1]) * u2[0] for q in pts]
        keep = [q for q, r in zip(pts, res) if abs(r) < max(1.0, 2.5 * rms)]
        if len(keep) < 15:
            return None
        c, u2, rms = tls(keep)
        if u2[0] * u[0] + u2[1] * u[1] < 0:
            u2 = (-u2[0], -u2[1])
        shift = (c[0] - p[0]) * u[0] + (c[1] - p[1]) * u[1]
        t0, t1 = t0 - shift, t1 - shift
        p, u = c, u2
        if it >= 1:
            half = max(3, half * 0.8)
    n = (-u[1], u[0])
    sup, wid = [], []
    t = t0
    while t <= t1:
        x, y = at_t(p, u, t)
        if region.inside(x, y):
            pk = ridge(img, x, y, n, max(4, half), boxr)
            if pk and abs(pk[0]) < 1.3:
                sup.append(t)
                wid.append(pk[1])
        t += 1.0
    if not sup:
        return None
    return {"p": p, "u": u, "rms": rms, "support": sup, "t0": t0, "t1": t1,
            "half_max_px": sorted(wid)[len(wid) // 2]}


def ridge_pixels(img, region, explained=None, margin=3):
    c, r = region.c, region.r
    pix = []
    for y in range(max(0, int(c[1] - r)), min(img.h, int(c[1] + r) + 1)):
        for x in range(max(0, int(c[0] - r)), min(img.w, int(c[0] + r) + 1)):
            if not region.inside(x, y, margin):
                continue
            v = img.g[y][x] - img.box(x, y, RIDGE_BOX)
            if v > RIDGE_MIN and (explained is None or not explained(x, y)):
                pix.append((x - c[0], y - c[1], v))
    return pix


def hough(pix, centre, min_votes, n_theta=360, max_peaks=700, sep=(3, 5)):
    acc = [dict() for _ in range(n_theta)]
    cs = [(math.cos(math.pi * k / n_theta), math.sin(math.pi * k / n_theta)) for k in range(n_theta)]
    for x, y, v in pix:
        wgt = min(v, 40)
        for k, (ct, st) in enumerate(cs):
            r = int(round(x * ct + y * st))
            a = acc[k]
            a[r] = a.get(r, 0) + wgt
    cands = sorted(((v, k, r) for k in range(n_theta) for r, v in acc[k].items() if v >= min_votes), reverse=True)
    peaks = []
    for v, k, r in cands:
        if all(min(abs(k - k2), n_theta - abs(k - k2)) > sep[0] or abs(r - r2) > sep[1] for _, k2, r2 in peaks):
            peaks.append((v, k, r))
            if len(peaks) >= max_peaks:
                break
    out = []
    for v, k, r in peaks:
        th = math.pi * k / n_theta
        nrm = (math.cos(th), math.sin(th))
        out.append(((centre[0] + r * nrm[0], centre[1] + r * nrm[1]), (-nrm[1], nrm[0]), v))
    return out


def runs(ts, gap=14):
    out = []
    for t in sorted(ts):
        if out and t - out[-1][1] <= gap:
            out[-1][1] = t
        else:
            out.append([t, t])
    return out


def core(f):
    """f's ridge support in stretches of 3 m or more: where the path really shows."""
    rr = [(a, b) for a, b in runs(f["support"]) if b - a >= 24]
    return [t for t in f["support"] if any(a <= t <= b for a, b in rr)]


def good_candidate(img, region, f, rms_max=FIT_RMS_MAX, min_on=80, min_above=60):
    """A close fit, shown along 10 m of its chord and along 7.5 m more than lines 1 m either side of it."""
    if f is None or f["rms"] > rms_max:
        return False
    ch = region.chord(f["p"], f["u"])
    if not ch:
        return False
    on = hit_count(img, region, f["p"], f["u"], ch[0], ch[1])
    if on < min_on:
        return False
    ctl = max(hit_count(img, region, f["p"], f["u"], ch[0], ch[1], s) for s in (-CONTROL, CONTROL))
    if on - ctl < min_above:
        return False
    f["core"] = core(f) or f["support"]
    return True


def candidates_from(img, region, peaks, rms_max=FIT_RMS_MAX):
    found = []
    for p, u, v in peaks:
        ch = region.chord(p, u)
        if not ch:
            continue
        f = fit_segment(img, region, p, u, ch[0], ch[1], half=5)
        if not good_candidate(img, region, f, rms_max=rms_max):
            continue
        ch = region.chord(f["p"], f["u"])
        if f["half_max_px"] >= THICK_PX:           # thick path: refit with a wider window
            g = fit_segment(img, region, f["p"], f["u"], ch[0], ch[1], half=9, boxr=12)
            if g and g["rms"] <= 1.3:
                g["thick"] = True
                g["core"] = core(g) or g["support"]
                f = g
        f.setdefault("thick", False)
        f["votes"] = v
        found.append(f)
    return found


def near_frac(f, q, v, tol):
    """Share of f's ridge support lying within tol px of the line through q along v."""
    pts = [at_t(f["p"], f["u"], t) for t in (f.get("core") or f["support"])]
    return sum(abs(-(x - q[0]) * v[1] + (y - q[1]) * v[0]) <= tol for x, y in pts) / len(pts)


def angle_between(u, v):
    d = abs(math.degrees(math.atan2(u[1], u[0]) - math.atan2(v[1], v[0]))) % 180
    return min(d, 180 - d)


def same_path(f, g, region=None):
    """f lies along g: within 4 deg, and 70% of what f was fitted to lies within 1 m of g."""
    if angle_between(f["u"], g["u"]) > 4:
        return False
    tol = WORK + (edge_half(g) if g.get("thick") else 0.0)
    return near_frac(f, g["p"], g["u"], tol) >= 0.7


def dedupe(lines, region, keep=None):
    """Drop lines that lie along a line already kept (best supported first)."""
    keep = list(keep or [])
    out = []
    for f in sorted(lines, key=lambda f: -len(f["support"])):
        if not any(same_path(f, g, region) for g in keep + out):
            out.append(f)
    return out


def edge_half(f):
    return (f.get("width_px") or f.get("half_max_px") or 2) / 2


# ---------------------------------------------------------------- extents

def hits(img, region, p, u, lo, hi, shift=0.0, thick=False):
    """(px where the ridge shows on the line, px of the line inside the region), from t = lo to hi."""
    half, boxr, tol = (9, 12, 2.5) if thick else (4, RIDGE_BOX, 1.3)
    n = (-u[1], u[0])
    q = (p[0] + n[0] * shift, p[1] + n[1] * shift)
    on = tot = 0
    t = lo
    while t <= hi:
        x, y = at_t(q, u, t)
        if region.inside(x, y, 1):
            tot += 1
            pk = ridge(img, x, y, n, half, boxr)
            if pk and abs(pk[0]) < tol:
                on += 1
        t += 1.0
    return on, tot


def hit_count(img, region, p, u, lo, hi, shift=0.0, thick=False):
    return hits(img, region, p, u, lo, hi, shift, thick)[0]


def hit_rate(img, region, p, u, lo, hi, shift=0.0, thick=False):
    on, tot = hits(img, region, p, u, lo, hi, shift, thick)
    return on / tot if tot else None


def crossings(line, others, region):
    """Sorted (t, what, index) where the line meets the region's edge, ring bands and the other lines' extents."""
    p, u = line["p"], line["u"]
    ch = circle_ts(p, u, region.c, region.r)
    out = [(ch[0], "ring", -1), (ch[1], "ring", -1)]
    for b in region.bands:
        for r in (b["r_in"], b["r_out"]):
            if r > 0:
                ts = circle_ts(p, u, (b["cx"], b["cy"]), r)
                if ts:
                    out += [(t, "ring", -1) for t in ts if ch[0] < t < ch[1] and in_sweep(b, *at_t(p, u, t))]
    for j, g in enumerate(others):
        t = line_t(p, u, g["p"], g["u"])
        if t is None or not ch[0] < t < ch[1]:
            continue
        x, y = at_t(p, u, t)
        s = (x - g["p"][0]) * g["u"][0] + (y - g["p"][1]) * g["u"][1]
        lo, hi = g.get("ends") or region.chord(g["p"], g["u"], 0)
        if lo - 4 <= s <= hi + 4:
            out.append((t, "thick" if g.get("thick") else "thin", j))
    return sorted(out)


def stretches(img, region, line, others):
    cr = crossings(line, others, region)
    out = []
    for a, b in zip(cr, cr[1:]):
        if b[0] - a[0] < 6:
            out.append({"a": a, "b": b, "f": None, "fc": None})
            continue
        lo, hi = a[0] + 3, b[0] - 3
        th = bool(line.get("thick"))
        f = hit_rate(img, region, line["p"], line["u"], lo, hi, thick=th)
        if f is not None and hits(img, region, line["p"], line["u"], lo, hi, thick=th)[1] < 6:
            f = None              # almost all masked: too little to judge
        ctl = [hit_rate(img, region, line["p"], line["u"], lo, hi, s * (2.5 if th else 1), thick=th)
               for s in (-CONTROL, CONTROL)]
        ctl = [c for c in ctl if c is not None]
        out.append({"a": a, "b": b, "f": f, "fc": max(ctl) if ctl else 0.0})
    return out


def is_drawn(s):
    return s["f"] is not None and s["f"] >= DRAWN[0] and s["f"] - s["fc"] >= DRAWN[1]


def is_blank(s):
    return s["f"] is not None and not is_drawn(s) and s["f"] <= s["fc"] + BLANK


def parts_of(st):
    """Index ranges of the pieces: drawn stretches, joined unless BREAK_M or more between them is plain crop
    (stretches showing the path no more than the controls; stretches too short to judge are passed over)."""
    drawn = [i for i, s in enumerate(st) if is_drawn(s)]
    if not drawn:
        return []
    parts, start = [], drawn[0]
    for i, j in zip(drawn, drawn[1:]):
        run = longest = 0.0
        for s in st[i + 1:j]:
            if s["f"] is None:
                continue          # a crossing or masked stretch: neither breaks nor bridges
            if is_blank(s):
                run += s["b"][0] - s["a"][0]
                longest = max(longest, run)
            else:
                run = 0.0
        if longest >= BREAK_M * WORK:
            parts.append((start, i))
            start = j
    parts.append((start, drawn[-1]))
    return parts


def push_end(st, k, step):
    """From stretch k's outer end, outward through every stretch that shows the path more than the control
    lines (or is too short to judge), to the last crossing before plain crop."""
    end = st[k]["b"] if step > 0 else st[k]["a"]
    j = k + step
    while 0 <= j < len(st) and not is_blank(st[j]):
        if st[j]["f"] is None and st[j]["b"][0] - st[j]["a"][0] > 3 * WORK:
            break                 # 3 m that cannot be judged (masked by a wheel track): no evidence to go on
        end = st[j]["b"] if step > 0 else st[j]["a"]
        j += step
    return end


def piece(st, a, b):
    """The piece made of drawn stretches a..b, its ends pushed out: t ends, what they end on, share shown."""
    ea, eb = push_end(st, a, -1), push_end(st, b, +1)
    inner = [s for s in st if ea[0] - 1e-6 <= s["a"][0] and s["b"][0] <= eb[0] + 1e-6 and s["f"] is not None]
    span = sum(s["b"][0] - s["a"][0] for s in inner) or 1.0
    shown = sum((s["b"][0] - s["a"][0]) * s["f"] for s in inner) / span
    return {"t": [ea[0], eb[0]], "on": [ea[1], eb[1]], "shown": shown}


def extents(img, region, lines):
    """Pieces of every line: {line index, t ends, what they end on, share shown}."""
    out = []
    for i, f in enumerate(lines):
        others = [g for j, g in enumerate(lines) if j != i]
        st = stretches(img, region, f, others)
        f["stretches"] = st
        for a, b in parts_of(st):
            pc = piece(st, a, b)
            if pc["t"][1] - pc["t"][0] >= MIN_PIECE_M * WORK:
                out.append(dict(pc, line=i))
    return out


def edge_width(img, region, f, lo, hi, half=10):
    """Median distance between the strongest rising and falling edges across the path, in px."""
    n = (-f["u"][1], f["u"][0])
    ws = []
    t = lo
    while t <= hi:
        x, y = at_t(f["p"], f["u"], t)
        if region.inside(x, y, 2):
            os = [i * 0.5 for i in range(-2 * half, 2 * half + 1)]
            v = [img.at(x + n[0] * o, y + n[1] * o) for o in os]
            if None not in v:
                v = [(v[max(0, i - 1)] + v[i] + v[min(len(v) - 1, i + 1)]) / 3 for i in range(len(v))]
                g = [v[i + 1] - v[i - 1] for i in range(1, len(v) - 1)]
                c = len(os) // 2
                up = max(range(0, c), key=lambda i: g[i])
                dn = min(range(c - 1, len(g)), key=lambda i: g[i])
                if g[up] > 6 and g[dn] < -6:
                    ws.append(os[dn + 1] - os[up + 1])
        t += 2
    return statistics.median(ws) if ws else None


# ---------------------------------------------------------------- the whole trace

def drop_doubles(paths):
    """Drop a path lying along a wider or longer one: within 6 deg, 70% of it within both half-widths + 6 px."""
    def length(p):
        return math.dist(*p["points"])
    kept = []
    for p in sorted(paths, key=lambda p: (-p["thick"], -length(p))):
        a, b = p["points"]
        n = max(2, int(length(p) / 2))
        samples = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
        u = ((b[0] - a[0]) / length(p), (b[1] - a[1]) / length(p))
        double = False
        for q in kept:
            qa, qb = q["points"]
            v = ((qb[0] - qa[0]) / length(q), (qb[1] - qa[1]) / length(q))
            if angle_between(u, v) > 6:
                continue
            tol = (p["width_px"] + q["width_px"]) / 2 + 6
            near = sum(seg_dist(x, qa, qb) <= tol for x in samples) / len(samples)
            if near >= 0.7:
                double = True
                break
        if not double:
            kept.append(p)
    return kept


def seg_dist(x, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((x[0] - a[0]) * dx + (x[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x[0] - a[0] - t * dx, x[1] - a[1] - t * dy)


# ---------------------------------------------------------------- colour map

def _mean_cov(pts):
    n = len(pts)
    m = [sum(p[i] for p in pts) / n for i in range(3)]
    c = [[sum((p[i] - m[i]) * (p[j] - m[j]) for p in pts) / n for j in range(3)] for i in range(3)]
    return m, c


def _inv3(a):
    det = (a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1]) - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
           + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]))
    if abs(det) < 1e-9:
        return None
    adj = [[a[1][1] * a[2][2] - a[1][2] * a[2][1], a[0][2] * a[2][1] - a[0][1] * a[2][2], a[0][1] * a[1][2] - a[0][2] * a[1][1]],
           [a[1][2] * a[2][0] - a[1][0] * a[2][2], a[0][0] * a[2][2] - a[0][2] * a[2][0], a[0][2] * a[1][0] - a[0][0] * a[1][2]],
           [a[1][0] * a[2][1] - a[1][1] * a[2][0], a[0][1] * a[2][0] - a[0][0] * a[2][1], a[0][0] * a[1][1] - a[0][1] * a[1][0]]]
    return [[adj[i][j] / det for j in range(3)] for i in range(3)]


def _mv(a, v):
    return [sum(a[i][j] * v[j] for j in range(3)) for i in range(3)]


MIX_SMOOTH_PX = 1.0       # where saving has hidden colour's texture the mix is learnt from the crop smoothed as vectorise.colour_image smooths it
                          # before reading it (Gaussian sd)


def colour_map(w, h, bpp, rows, circles, hidden=False):
    """A map of flattened crop from the photo's colours, flattened bright (200) and standing dark (80).

    The colour mix used is learnt from the photo itself: Fisher's discriminant in RGB between the band
    where the outermost marked circle runs (found as the radii whose colour differs most from the crop
    15-30% outside it) and that surrounding crop. It works whether flattened crop is brighter (wheat in
    sun) or darker (oilseed rape), and where the two differ in colour more than in brightness.
    Returns (Image, info); falls back to brightness when no band stands out.

    hidden: the photo's file keeps colour at half the detail of brightness and is well compressed, as ordinary JPEGs are (rectify.texture_hidden).
    Each colour value is then an average over four pixels, the crop's texture gone from it, while brightness still has all
    of it. Judged pixel by pixel, colour looks far surer than it is, and the mix all but leaves brightness out. The map is
    read from a smoothed picture, in which brightness has lost most of that texture too, so there the mix is learnt from
    the crop smoothed alike (docs/notes/jpeg-compression-2027-01.md). Everything else, the band found included, is as for
    any photo.
    """
    gray = lambda: Image.from_rows(w, h, bpp, rows)  # noqa: E731
    fits = [hg.fit_circle(c) for c in circles if len(c) >= hg.MIN_POINTS]
    if not fits:
        return gray(), {"used": "brightness", "why": "no circle marked"}
    cx, cy, R = max(fits, key=lambda f: f[2])

    def rgb(x, y):
        xi, yi = int(x), int(y)
        if 0 <= xi < w and 0 <= yi < h:
            r = rows[yi]
            i = xi * bpp
            return (r[i + 2], r[i + 1], r[i])
        return None
    n_ang = 360
    angles = [(math.cos(2 * math.pi * k / n_ang), math.sin(2 * math.pi * k / n_ang)) for k in range(n_ang)]
    outside = [q for f in (1.15, 1.2, 1.25, 1.3) for ca, sa in angles
               for q in [rgb(cx + f * R * ca, cy + f * R * sa)] if q]
    if len(outside) < 200:
        return gray(), {"used": "brightness", "why": "too little crop around the circle"}
    m_o, c_o = _mean_cov(outside)
    ci = _inv3([[c_o[i][j] + (1.0 if i == j else 0.0) for j in range(3)] for i in range(3)])
    if ci is None:
        return gray(), {"used": "brightness", "why": "no colour variation"}
    dr = max(0.5, R / 400)
    radii = [0.8 * R + k * dr for k in range(int(0.28 * R / dr))]
    bins, dist = [], []
    for rr in radii:
        pts = [q for ca, sa in angles for q in [rgb(cx + rr * ca, cy + rr * sa)] if q]
        bins.append(pts)
        if not pts:
            dist.append(0.0)
            continue
        m = [sum(p[i] for p in pts) / len(pts) - m_o[i] for i in range(3)]
        dist.append(math.sqrt(max(0.0, sum(m[i] * _mv(ci, m)[i] for i in range(3)))))
    k = max(range(len(dist)), key=lambda i: dist[i])
    if dist[k] < 1.0:
        return gray(), {"used": "brightness", "why": f"no band stands out ({dist[k]:.2f} sd)"}
    lo = hi = k
    while lo > 0 and dist[lo - 1] >= 0.5 * dist[k]:
        lo -= 1
    while hi < len(dist) - 1 and dist[hi + 1] >= 0.5 * dist[k]:
        hi += 1
    flat = [q for b in bins[lo:hi + 1] for q in b]
    m_f, c_f = _mean_cov(flat)
    (mix_f, spread_f), (mix_o, spread_o) = (m_f, c_f), (m_o, c_o)
    if hidden:
        reach = int(3 * MIX_SMOOTH_PX)
        part = [math.exp(-(d / MIX_SMOOTH_PX) ** 2 / 2) for d in range(-reach, reach + 1)]

        def smoothed(x, y):
            xi, yi = int(x), int(y)
            if not (0 <= xi < w and 0 <= yi < h):
                return None
            total, got = [0.0, 0.0, 0.0], 0.0
            for dy, a in zip(range(-reach, reach + 1), part):
                if not 0 <= yi + dy < h:
                    continue
                r = rows[yi + dy]
                for dx, b in zip(range(-reach, reach + 1), part):
                    if 0 <= xi + dx < w:
                        i = (xi + dx) * bpp
                        total[0] += a * b * r[i + 2]
                        total[1] += a * b * r[i + 1]
                        total[2] += a * b * r[i]
                        got += a * b
            return tuple(t / got for t in total)
        mix_f, spread_f = _mean_cov([q for rr in radii[lo:hi + 1] for ca, sa in angles for q in [smoothed(cx + rr * ca, cy + rr * sa)] if q])
        mix_o, spread_o = _mean_cov([q for f in (1.15, 1.2, 1.25, 1.3) for ca, sa in angles
                                     for q in [smoothed(cx + f * R * ca, cy + f * R * sa)] if q])
    sw = _inv3([[spread_f[i][j] + spread_o[i][j] + (1.0 if i == j else 0.0) for j in range(3)] for i in range(3)])
    v = _mv(sw, [mix_f[i] - mix_o[i] for i in range(3)])
    p_f, p_o = sum(v[i] * m_f[i] for i in range(3)), sum(v[i] * m_o[i] for i in range(3))
    var = lambda c: sum(v[i] * c[i][j] * v[j] for i in range(3) for j in range(3))  # noqa: E731
    sep = (p_f - p_o) / math.sqrt(max(1e-9, (var(c_f) + var(c_o)) / 2))
    a = 120.0 / (p_f - p_o)
    b = 80.0 - a * p_o
    va, vb, vc = v[0] * a, v[1] * a, v[2] * a
    out = []
    for r in rows:
        row = []
        for i in range(0, w * bpp, bpp):
            val = va * r[i + 2] + vb * r[i + 1] + vc * r[i] + b
            row.append(0.0 if val < 0 else 255.0 if val > 255 else val)
        out.append(row)
    nv = math.sqrt(sum(x * x for x in v)) or 1.0
    gsep = None
    gm = lambda pts: [sum(p) / 3 for p in pts]  # noqa: E731
    gf, go = gm(flat), gm(outside)
    sf, so = statistics.pstdev(gf), statistics.pstdev(go)
    if sf + so > 0:
        gsep = (statistics.mean(gf) - statistics.mean(go)) / math.sqrt((sf * sf + so * so) / 2)
    return Image(out), {"used": "colour", "separation_sd": round(sep, 2),
                        "brightness_separation_sd": None if gsep is None else round(gsep, 2),
                        "weights_rgb": [round(x / nv, 3) for x in v], "band_px": [round(radii[lo], 1), round(radii[hi], 1)],
                        **({"mix_learnt": f"from the crop smoothed by {MIX_SMOOTH_PX:g} px: the photo's file keeps colour at half the detail, well compressed"}
                           if hidden else {})}


PATH_BRIGHTNESS_MIN_SD = 0.25   # below this, brightness cannot tell flattened from standing: paths on the map


def path_image(rows, cmap_img, cmap):
    """The images paths and areas are traced on: (path image, area image, what paths are traced on).

    Paths are traced on brightness, turned over when flattened crop is the darker: colour in a JPEG is
    stored at half resolution, so thin paths are sharper in brightness than in the colour map. Areas are
    traced on the colour map, which separates flattened from standing crop better over larger patches.
    Where brightness cannot tell the two apart at all, paths go on the map too.
    """
    sep = cmap.get("brightness_separation_sd")
    if cmap["used"] != "colour":
        return cmap_img, cmap_img, "brightness"
    if sep is None or abs(sep) < PATH_BRIGHTNESS_MIN_SD:
        return cmap_img, cmap_img, "the colour map"
    gray = Image.from_rows(*rows)
    if sep < 0:
        gray = Image([[255.0 - v for v in r] for r in gray.g])
        return gray, cmap_img, "brightness, turned over (flattened crop darker than standing)"
    return gray, cmap_img, "brightness"


# ---------------------------------------------------------------- areas

AREA_CORE_M = 1.0        # a flattened area has crop more than 1 m from any standing crop (paths are narrower)
AREA_MARGIN_M = 0.4       # the path search keeps this far off a traced area (its edges are no paths)
MIN_AREA_M2 = 4.0        # smaller flattened patches are not traced as areas
EDGE_TOL_M = 0.4         # straight edges are found to within this before refitting
TRAM_FILL_M = 3.0        # half-width either side of a tramline midline where wheel tracks are filled (marks may be 2 m out)
TRACK_GAP_M = 0.75       # a wheel track is at most this wide where it crosses flattened crop
TRACK_SHARE = 0.3         # a wheel track at an offset from its tramline: this share of the pixels there
EDGE_PX = 2               # a patch within this of the region's edge reaches the edge
GROUND_FLAT = 0.5         # the ground is flattened when more than this of the band inside the edge is
GROUND_ROUND = 0.7        # and flattened areas reach the edge round at least this share of it
SHORT_EDGE_M = 2.5       # outline edges shorter than this may be a rounded point
POINT_REACH_M = 4.0      # how far a point may reach past its rounded outline


def otsu(vals):
    hist = [0] * 256
    for v in vals:
        hist[max(0, min(255, int(v)))] += 1
    n = len(vals)
    tot = sum(i * c for i, c in enumerate(hist))
    best, t, wb, sb = -1.0, 128, 0, 0.0
    for i in range(256):
        wb += hist[i]
        if wb == 0 or wb == n:
            continue
        sb += i * hist[i]
        mb, mf = sb / wb, (tot - sb) / (n - wb)
        between = wb * (n - wb) * (mb - mf) ** 2
        if between > best:
            best, t = between, i
    return t + 0.5


def chamfer(mask):
    """Distance (px, 3-4 chamfer / 3) from each True pixel to the nearest False one."""
    h, w = len(mask), len(mask[0])
    big = 10 ** 9
    d = [[big if mask[y][x] else 0 for x in range(w)] for y in range(h)]
    for y in range(h):
        for x in range(w):
            if d[y][x]:
                v = d[y][x]
                if x > 0: v = min(v, d[y][x - 1] + 3)
                if y > 0:
                    v = min(v, d[y - 1][x] + 3)
                    if x > 0: v = min(v, d[y - 1][x - 1] + 4)
                    if x < w - 1: v = min(v, d[y - 1][x + 1] + 4)
                d[y][x] = v
    for y in range(h - 1, -1, -1):
        for x in range(w - 1, -1, -1):
            if d[y][x]:
                v = d[y][x]
                if x < w - 1: v = min(v, d[y][x + 1] + 3)
                if y < h - 1:
                    v = min(v, d[y + 1][x] + 3)
                    if x < w - 1: v = min(v, d[y + 1][x + 1] + 4)
                    if x > 0: v = min(v, d[y + 1][x - 1] + 4)
                d[y][x] = v
    return [[v / 3.0 for v in row] for row in d]


def components(mask):
    """4-connected components of True pixels: lists of (x, y)."""
    h, w = len(mask), len(mask[0])
    seen = [[False] * w for _ in range(h)]
    out = []
    for y0 in range(h):
        for x0 in range(w):
            if mask[y0][x0] and not seen[y0][x0]:
                comp, stack = [], [(x0, y0)]
                seen[y0][x0] = True
                while stack:
                    x, y = stack.pop()
                    comp.append((x, y))
                    for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if 0 <= nx < w and 0 <= ny < h and mask[ny][nx] and not seen[ny][nx]:
                            seen[ny][nx] = True
                            stack.append((nx, ny))
                out.append(comp)
    return out


def boundary(pixels):
    """The outer boundary of a 4-connected pixel set, in order, following the cracks between its pixels
    and the rest; points are pixel corners, in the same coordinates as pixel centres (x, y)."""
    ps = set(pixels)
    out_of = {}
    for x, y in ps:
        if (x, y - 1) not in ps:
            out_of.setdefault((x + 1, y), []).append((x, y))
        if (x, y + 1) not in ps:
            out_of.setdefault((x, y + 1), []).append((x + 1, y + 1))
        if (x - 1, y) not in ps:
            out_of.setdefault((x, y), []).append((x, y + 1))
        if (x + 1, y) not in ps:
            out_of.setdefault((x + 1, y + 1), []).append((x + 1, y))
    sx, sy = min(ps, key=lambda p: (p[1], p[0]))
    first = ((sx + 1, sy), (sx, sy))               # the top edge of the topmost pixel: on the outer boundary
    pts, (a, b) = [], first
    for _ in range(4 * len(ps) + 8):
        pts.append(a)
        nxt = out_of[b]
        if len(nxt) == 1:
            c = nxt[0]
        else:                                      # two pixels touching at a corner: keep to this one
            h = (b[0] - a[0], b[1] - a[1])
            inner = (b[0] + h[1], b[1] - h[0])
            c = inner if inner in nxt else nxt[0]
        a, b = b, c
        if (a, b) == first:
            break
    return [(x - 0.5, y - 0.5) for x, y in pts]


def simplify(pts, tol):
    """Douglas-Peucker on a closed outline: indices of the kept corners."""
    n = len(pts)
    if n < 4:
        return list(range(n))
    a = 0
    b = max(range(n), key=lambda i: math.dist(pts[i], pts[a]))

    def dp(i, j):
        if j - i < 2:
            return []
        p, q = pts[i % n], pts[j % n]
        L = math.dist(p, q) or 1e-9
        best, k = -1.0, None
        for m in range(i + 1, j):
            r = pts[m % n]
            dd = abs((q[0] - p[0]) * (p[1] - r[1]) - (p[0] - r[0]) * (q[1] - p[1])) / L
            if dd > best:
                best, k = dd, m
        if best <= tol:
            return []
        return dp(i, k) + [k] + dp(k, j)
    return [a] + dp(a, b) + [b] + dp(b, a + n)


ARC_RMS_PX = 1.0          # an outline stretch may be an arc when a circle fits its pixel outline this well
ARC_MIN_R_M = 1.5        # and no tighter than this (a point rounded off by the tracing is about 1 m round)
ARC_MIN_M = 2.5           # an edge is curved only along this length or more
CIRCLE_MIN_R_M = 0.6      # a whole outline may be a circle this small
ROUND_CORNERS = 8         # an outline that straight edges would need more corners than this for may be a rough circle
ARC_SUB_RMS = 0.7         # and when a circle fits its sub-pixel edge this well
ARC_GAIN = 2.0            # and a straight line fits it this many times worse


def geo_circle(pts, init=None):
    """Geometric least-squares circle (cx, cy, r, rms): a few Gauss-Newton steps from the algebraic fit."""
    f = init or hg.fit_circle(pts)
    if f is None:
        return None
    cx, cy, r = f
    for _ in range(8):
        a = [[0.0] * 3 for _ in range(3)]
        b = [0.0] * 3
        for x, y in pts:
            d = math.hypot(x - cx, y - cy) or 1e-9
            j = (-(x - cx) / d, -(y - cy) / d, -1.0)
            e = d - r
            for i in range(3):
                b[i] -= j[i] * e
                for k in range(3):
                    a[i][k] += j[i] * j[k]
        ai = _inv3(a)
        if ai is None:
            break
        dx = _mv(ai, b)
        cx, cy, r = cx + dx[0], cy + dx[1], r + dx[2]
        if abs(dx[0]) + abs(dx[1]) + abs(dx[2]) < 1e-4:
            break
    if not (r > 0 and math.isfinite(cx) and math.isfinite(cy) and math.isfinite(r)):
        return None
    res = [math.hypot(x - cx, y - cy) - r for x, y in pts]
    return cx, cy, r, math.sqrt(sum(e * e for e in res) / len(res))


def _arc_fits(pts, line_rms):
    """A circle for an outline stretch, if it fits within ARC_RMS_PX and better than straight edges do."""
    if len(pts) < 6:
        return None
    c = geo_circle(pts)
    if c is None or c[2] < ARC_MIN_R_M * WORK or c[3] > min(ARC_RMS_PX, line_rms):
        return None
    return c


def _subpixel(img, t, pts, normal):
    """Threshold crossings near each outline point along normal(point), within 2 px."""
    sub = []
    for r in pts:
        nrm = normal(r)
        prev = None
        for k in range(-12, 13):
            o = k / 4
            v = img.at(r[0] + nrm[0] * o, r[1] + nrm[1] * o)
            if v is None:
                prev = None
                continue
            if prev is not None and (prev[1] - t) * (v - t) <= 0 and prev[1] != v:
                oo = prev[0] + (o - prev[0]) * (t - prev[1]) / (v - prev[1])
                if abs(oo) <= 2.0:
                    sub.append((r[0] + nrm[0] * oo, r[1] + nrm[1] * oo))
                    break
            prev = (o, v)
    return sub


def curved(sub, length):
    """A circle (cx, cy, r) for an edge's sub-pixel points when it is clearly curved, else None. The points
    within 1 m of either end are left out (a rounded corner is no curve)."""
    if length < ARC_MIN_M * WORK or len(sub) < 10:
        return None
    a, b = sub[0], sub[-1]
    L = math.dist(a, b) or 1e-9
    u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    mid = [q for q in sub if WORK <= (q[0] - a[0]) * u[0] + (q[1] - a[1]) * u[1] <= L - WORK] if L > 3 * WORK else sub
    if len(mid) < 10:
        return None
    line_rms = tls(mid)[2]
    c = geo_circle(mid)
    if c is None or c[2] < ARC_MIN_R_M * WORK or c[3] > ARC_SUB_RMS or line_rms < max(0.6, ARC_GAIN * c[3]):
        return None
    return c[:3]


def meet(e1, e2, near):
    """Where two outline elements (a line (point, direction) or an arc (cx, cy, r)) meet nearest near."""
    if e1 is None or e2 is None:
        return None
    if len(e1) == 2 and len(e2) == 2:
        if angle_between(e1[1], e2[1]) < 10:
            return None
        tt = line_t(e1[0], e1[1], e2[0], e2[1])
        return at_t(e1[0], e1[1], tt) if tt is not None else None
    if len(e1) == 3 and len(e2) == 2:
        e1, e2 = e2, e1
    if len(e1) == 2:                       # a line and an arc
        ts = circle_ts(e1[0], e1[1], e2[:2], e2[2])
        pts = [at_t(e1[0], e1[1], tt) for tt in ts] if ts else []
    else:                                  # two arcs
        (x0, y0, r0), (x1, y1, r1) = e1[:3], e2[:3]
        d = math.hypot(x1 - x0, y1 - y0)
        if d < 1e-9 or d > r0 + r1 or d < abs(r0 - r1):
            return None
        a = (r0 * r0 - r1 * r1 + d * d) / (2 * d)
        hh = math.sqrt(max(0.0, r0 * r0 - a * a))
        mx, my = x0 + a * (x1 - x0) / d, y0 + a * (y1 - y0) / d
        pts = [(mx + hh * (y1 - y0) / d, my - hh * (x1 - x0) / d), (mx - hh * (y1 - y0) / d, my + hh * (x1 - x0) / d)]
    return min(pts, key=lambda q: math.dist(q, near)) if pts else None


def outline_polygon(img, t, pix):
    """A pixel region's outline as corners and, per edge, None (straight) or a point on its curve.

    The outline is simplified to straight edges; runs of edges that a circle fits better than straight
    lines become arcs. Each edge is refitted to the sub-pixel threshold crossings along it, and corners
    go where neighbouring edges meet. Returns (corners, mids), or ("circle", (cx, cy, r)) when one circle
    takes the whole outline, or None."""
    ring = boundary(pix)
    if len(ring) < 8:
        return None
    keep = sorted(set(k % len(ring) for k in simplify(ring, EDGE_TOL_M * WORK)))
    if len(keep) < 2:
        return None
    n, m = len(ring), len(keep)
    span = lambda i, j: [ring[q % n] for q in range(keep[i % m], keep[(j + 1) % m] + (n if (j + 1) % m <= i % m else 0) + 1)]  # noqa: E731

    def lines_rms(i, j):
        sq = cnt = 0
        for k in range(i, j + 1):
            pts = span(k, k)
            if len(pts) >= 3:
                rr = tls(pts)[2]
                sq, cnt = sq + rr * rr * len(pts), cnt + len(pts)
        return math.sqrt(sq / cnt) if cnt else 0.0
    c = geo_circle(ring)                      # the whole outline round: a circle
    if c and c[2] >= CIRCLE_MIN_R_M * WORK and c[3] <= ARC_RMS_PX:
        sub = _subpixel(img, t, ring[::2], lambda q: _radial(q, c))
        f = geo_circle(sub, c[:3]) if len(sub) >= 12 else None
        if f and f[3] <= ARC_SUB_RMS:
            return "circle", f[:3]
    if len(keep) > ROUND_CORNERS:            # or round to within the tolerance, where straight edges would need many corners
        rc = robust_circle(ring)
        if rc["rms"] <= EDGE_TOL_M * WORK and rc["n"] >= 0.9 * rc["of"]:
            return "circle", (rc["cx"], rc["cy"], rc["r"])
    pair_ok = [_arc_fits(span(i, i + 1), lines_rms(i, i + 1)) is not None for i in range(m)]
    s0 = next((i for i in range(m) if not pair_ok[i - 1]), 0)
    chains, i = [], s0
    while i < s0 + m:
        j = i
        while j + 1 < s0 + m and pair_ok[j % m] and _arc_fits(span(i, j + 1), lines_rms(i, j + 1)):
            j += 1
        chains.append((i, j))
        i = j + 1
    elems = []

    def straight(k):
        pts = span(k, k)
        p, q = pts[0], pts[-1]
        L = math.dist(p, q)
        if L < 1e-6:
            return {"el": None, "start": p, "len": 0.0, "mid": None}
        u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        sub = _subpixel(img, t, pts[2:-2], lambda r: (-u[1], u[0]))
        c = curved(sub, L)                     # a gentle curve: one simplified edge, but bowed
        if c:
            return {"el": c, "start": p, "len": L, "mid": pts[len(pts) // 2]}
        if len(sub) >= 4:
            cc, u2, _ = tls(sub)
            return {"el": (cc, u2), "start": p, "len": L, "mid": None}
        return {"el": (((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), u), "start": p, "len": L, "mid": None}
    for i, j in chains:
        if j == i:
            elems.append(straight(i))
            continue
        pts = span(i, j)
        length = sum(math.dist(span(k, k)[0], span(k, k)[-1]) for k in range(i, j + 1))
        c0 = _arc_fits(pts, ARC_RMS_PX)
        sub = _subpixel(img, t, pts[2:-2], lambda r: _radial(r, c0)) if c0 else []
        c = curved(sub, length) if c0 else None
        if c:
            f = geo_circle(sub, c) or c
            elems.append({"el": f[:3], "start": pts[0], "len": length, "mid": pts[len(pts) // 2]})
        else:                                  # not clearly an arc after all: its straight edges
            elems += [straight(k) for k in range(i, j + 1)]
    # neighbouring arcs on one circle are one arc; one arc all round is a circle
    def same_circle(a, b):
        return (a is not None and b is not None and len(a) == 3 and len(b) == 3 and
                math.hypot(a[0] - b[0], a[1] - b[1]) <= 1.5 and abs(a[2] - b[2]) <= 1.5)
    i = 0
    while len(elems) > 1 and i < len(elems):
        j = (i + 1) % len(elems)
        if same_circle(elems[i]["el"], elems[j]["el"]):
            e, f = elems[i], elems[j]
            e["el"] = tuple((e["el"][k] * e["len"] + f["el"][k] * f["len"]) / (e["len"] + f["len"]) for k in range(3))
            e["len"] += f["len"]
            del elems[j]
            if j < i:
                i -= 1
            continue
        i += 1
    if len(elems) == 1 and elems[0]["mid"] is not None:
        return "circle", elems[0]["el"]
    # a sharp point comes out of the pixel outline rounded, as one or two short straight edges: drop a short
    # edge when the edges either side of it meet near it, so the point is where those two edges meet
    while len(elems) > 2:
        drop = None
        for i in sorted(range(len(elems)), key=lambda i: elems[i]["len"]):
            if elems[i]["len"] >= SHORT_EDGE_M * WORK:
                break
            if elems[i]["mid"] is not None:
                continue
            a, b = elems[i]["start"], elems[(i + 1) % len(elems)]["start"]
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            x = meet(elems[i - 1]["el"], elems[(i + 1) % len(elems)]["el"], mid)
            if x is not None and math.dist(x, mid) <= POINT_REACH_M * WORK:
                drop = (i, mid)
                break
        if drop is None:
            break
        i, mid = drop
        del elems[i]
        elems[i % len(elems)]["start"] = mid
    if len(elems) < 2 or (len(elems) == 2 and all(e["mid"] is None for e in elems)):
        return None
    corners = []
    for i in range(len(elems)):
        fallback = elems[i]["start"]
        x = meet(elems[i - 1]["el"], elems[i]["el"], fallback)
        corners.append(x if x is not None and math.dist(x, fallback) <= POINT_REACH_M * WORK else fallback)
    mids = []
    for i, e in enumerate(elems):
        if e["mid"] is None or e["el"] is None:
            mids.append(None)
            continue
        cx, cy, r = e["el"]
        a0 = math.atan2(corners[i][1] - cy, corners[i][0] - cx)
        a1 = (math.atan2(corners[(i + 1) % len(elems)][1] - cy, corners[(i + 1) % len(elems)][0] - cx) - a0) % (2 * math.pi)
        ab = (math.atan2(e["mid"][1] - cy, e["mid"][0] - cx) - a0) % (2 * math.pi)
        sw = a1 if ab <= a1 else a1 - 2 * math.pi            # the way round the outline went
        mids.append((cx + r * math.cos(a0 + sw / 2), cy + r * math.sin(a0 + sw / 2)))
    # a corner on the straight line between its neighbours, both edges straight (an edge split where a
    # wheel track crossed it), is no corner
    changed = True
    while changed and len(corners) > 3:
        changed = False
        for i in range(len(corners)):
            if mids[i - 1] is not None or mids[i] is not None:
                continue
            p, q, r = corners[i - 1], corners[i], corners[(i + 1) % len(corners)]
            if seg_dist(q, p, r) <= EDGE_TOL_M * WORK:
                del corners[i]
                del mids[i]
                changed = True
                break
    return corners, mids


def _radial(q, c):
    d = math.hypot(q[0] - c[0], q[1] - c[1]) or 1e-9
    return ((q[0] - c[0]) / d, (q[1] - c[1]) / d)


def split_at_necks(area, core):
    """Areas that touch only at a narrow neck (two star points meeting, a point touching the centre) are
    separate shapes: label the connected pieces of the core, then give every area pixel the label of the
    core piece it is nearest to, walking through the area (a breadth-first flood from all cores at once)."""
    h, w = len(area), len(area[0])
    label = [[-1] * w for _ in range(h)]
    front = []
    for k, comp in enumerate(components(core)):
        for x, y in comp:
            if area[y][x]:
                label[y][x] = k
                front.append((x, y))
    while front:
        nxt = []
        for x, y in front:
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < w and 0 <= ny < h and area[ny][nx] and label[ny][nx] < 0:
                    label[ny][nx] = label[y][x]
                    nxt.append((nx, ny))
        front = nxt
    groups = {}
    for y in range(h):
        for x in range(w):
            if label[y][x] >= 0:
                groups.setdefault(label[y][x], []).append((x, y))
    return list(groups.values())


def area_shape(img, t, pix):
    """A traced area as a shape: a circle when one circle takes its whole outline, otherwise a polygon whose
    edges may be arcs. Points are in image px; fit is the share of the outline within 1.5 EDGE_TOL of it."""
    out = outline_polygon(img, t, pix)
    if not out:
        return None
    edge = boundary(pix)
    if out[0] == "circle":
        x, y, r = out[1]
        near = sum(abs(math.hypot(q[0] - x, q[1] - y) - r) <= 1.5 * EDGE_TOL_M * WORK for q in edge)
        return {"circle": (x, y, r), "fit": round(near / len(edge), 2)}
    poly, mids = out
    from geometry import shapes as shp
    dense = shp.outline({"points": poly, "mids": mids}, 1.0)
    grid = {}
    for q in dense:
        grid.setdefault((int(q[0] // 4), int(q[1] // 4)), []).append(q)
    tol = 1.5 * EDGE_TOL_M * WORK
    near = 0
    for q in edge:
        gx, gy = int(q[0] // 4), int(q[1] // 4)
        if any(math.dist(q, d) <= tol for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2)
               for d in grid.get((gx + dx, gy + dy), ())):
            near += 1
    shape = {"points": poly, "fit": round(near / len(edge), 2)}
    if any(q is not None for q in mids):
        shape["mids"] = mids
    return shape


CONC_ANGLES = 720         # rays round the centre
CONC_STEP = 0.5           # px along each ray
CONC_MIN_SWEEP = 40       # degrees: an edge circle must show over at least this much of its round
CONC_MIN_ARC_M = 6.0      # and along at least this length
CONC_CENTRE_M = 1.5       # an edge circle's centre is within this of the design's: concentric
CONC_EDGE_PX = 2.5        # a transition this near an edge circle along a ray lies on it
BAND_PURE = 0.85          # a band between two edges is one class along this much of each ray across it
BAND_MIN_SWEEP = 10       # degrees
BAND_MIN_ARC_M = 3.0
BAND_BRIDGE_M = 2.0       # gaps along a band shorter than this are bridged


def _rays(cls, c, r_max):
    """cls (1 flat, 0 standing, -1 outside) sampled along CONC_ANGLES rays from c, tiny runs cleaned up."""
    h, w = len(cls), len(cls[0])
    nr = int(r_max / CONC_STEP)
    out = []
    for k in range(CONC_ANGLES):
        a = 2 * math.pi * k / CONC_ANGLES
        ca, sa = math.cos(a), math.sin(a)
        row = []
        for i in range(nr):
            x, y = int(c[0] + i * CONC_STEP * ca + 0.5), int(c[1] + i * CONC_STEP * sa + 0.5)
            row.append(cls[y][x] if 0 <= x < w and 0 <= y < h else -1)
        runs_ = []
        for i, v in enumerate(row):
            if runs_ and runs_[-1][0] == v:
                runs_[-1][2] = i
            else:
                runs_.append([v, i, i])
        for j in range(1, len(runs_) - 1):          # a speck of crop texture: under 1.5 px between two like runs
            v, a0, a1 = runs_[j]
            if v >= 0 and a1 - a0 < 3 and runs_[j - 1][0] == runs_[j + 1][0] == 1 - v:
                for i in range(a0, a1 + 1):
                    row[i] = 1 - v
        out.append(row)
    return out


def _edge_points(img, t, c, cand, r_of):
    """Sub-pixel crossings of the threshold t along each ray, near the radius r_of(k) on ray k."""
    pts = []
    for k in cand:
        a = 2 * math.pi * k / CONC_ANGLES
        ca, sa = math.cos(a), math.sin(a)
        r0 = r_of(k)
        prev = None
        for j in range(-12, 13):
            r = r0 + j / 4
            v = img.at(c[0] + r * ca, c[1] + r * sa)
            if v is None:
                prev = None
                continue
            if prev is not None and (prev[1] - t) * (v - t) <= 0 and prev[1] != v:
                rr = prev[0] + (r - prev[0]) * (t - prev[1]) / (v - prev[1])
                pts.append((k, (c[0] + rr * ca, c[1] + rr * sa)))
                break
            prev = (r, v)
    return pts


CONC_SEARCH_M = 4.0       # the rings' common centre is looked for this far from the outer ring's


def concentric_centre(cls, region):
    """The centre round which the crop's edges line up into circles most sharply, within CONC_SEARCH_M of
    the outer ring's centre (where the rings inside were set out from a slightly different peg, or the
    correction left a little perspective). Searched coarse to fine; scored by the sharpest radii at which
    rays from the centre cross from one class to the other."""
    h, w = len(cls), len(cls[0])
    n_rays = 120
    dirs = [(math.cos(2 * math.pi * k / n_rays), math.sin(2 * math.pi * k / n_rays)) for k in range(n_rays)]
    r_max = int(region.r - 2)

    def score(c):
        hist = {}
        for ca, sa in dirs:
            prev = None
            for r in range(r_max):
                x, y = int(c[0] + r * ca + 0.5), int(c[1] + r * sa + 0.5)
                v = cls[y][x] if 0 <= x < w and 0 <= y < h else -1
                if v < 0:
                    prev = None
                    continue
                if prev is not None and v != prev:
                    key = (r, v)
                    hist[key] = hist.get(key, 0) + 1
                prev = v
        sm = sorted((sum(hist.get((r + d, v), 0) for d in (-1, 0, 1)), r, v) for r, v in hist)
        peaks = []
        for val, r, v in reversed(sm):
            if all(abs(r - r2) > 3 or v != v2 for _, r2, v2 in peaks):
                peaks.append((val, r, v))
            if len(peaks) == 4:
                break
        return sum(p[0] for p in peaks)
    best = (score(region.c), region.c)
    reach = int(CONC_SEARCH_M * WORK)
    for step in (8, 2):
        c0 = best[1]
        span_ = reach if step == 8 else 8
        for dy in range(-span_, span_ + 1, step):
            for dx in range(-span_, span_ + 1, step):
                c = (c0[0] + dx, c0[1] + dy)
                if (dx or dy) and math.hypot(c[0] - region.c[0], c[1] - region.c[1]) <= reach:
                    sc = score(c)
                    if sc > best[0]:
                        best = (sc, c)
    return best[1]


def find_concentric(img, cls, region, t, ground):
    """Rings, arcs and a centre disc round the design's centre that were not marked: (bands, edges).

    Along rays from the centre, the radii where flattened crop starts (rise) or stops (fall) are counted;
    a radius where many rays have one is an edge circle, refitted to sub-pixel crossings and kept if it is
    centred within CONC_CENTRE_M. Between two edges that follow each other along a ray, crop of one class
    is a band at that angle; a band that holds over a run of angles is an arc, all round a ring (or the
    centre disc). Standing bands are kept only where the ground is flattened crop."""
    c = concentric_centre(cls, region)
    R = region.r + math.hypot(c[0] - region.c[0], c[1] - region.c[1])
    rays = _rays(cls, c, R - 1)
    trans = {"rise": {}, "fall": {}}             # kind -> {k: [r, ...]}
    for k, row in enumerate(rays):
        prev = None
        for i, v in enumerate(row):
            if v < 0:
                prev = None
                continue
            if prev is not None and row[prev] != v:
                trans["rise" if v == 1 else "fall"].setdefault(k, []).append((prev + i) / 2 * CONC_STEP)
            prev = i
    edges = []
    for kind, by_k in trans.items():
        hist = {}
        for k, rs in by_k.items():
            for r in set(int(r) for r in rs):
                hist[r] = hist.get(r, 0) + 1
        sm = {r: sum(hist.get(r + d, 0) for d in range(-3, 4)) for r in hist}
        peaks = []
        for r in sorted(sm, key=lambda r: -sm[r]):
            need = max(CONC_MIN_SWEEP / 360, CONC_MIN_ARC_M * WORK / (2 * math.pi * max(r, 1))) * CONC_ANGLES
            if sm[r] < min(need, 0.85 * CONC_ANGLES):
                break
            if all(abs(r - q) > 6 for q in peaks):
                peaks.append(r)
        for r0 in peaks:
            def near(k, rr, tol):
                return [q for q in by_k.get(k, []) if abs(q - rr) <= tol]
            cand = {k: min(near(k, r0, 6), key=lambda q: abs(q - r0)) for k in by_k if near(k, r0, 6)}
            fit = None
            for _ in range(2):
                pts = _edge_points(img, t, c, cand, lambda k: cand[k])
                if len(pts) < 12:
                    break
                fit = robust_circle([q for _, q in pts])
                if not fit["r"] > 0:
                    fit = None
                    break
                cx, cy, rr = fit["cx"], fit["cy"], fit["r"]

                def r_at(k, cx=cx, cy=cy, rr=rr):
                    a = 2 * math.pi * k / CONC_ANGLES
                    ts = circle_ts(c, (math.cos(a), math.sin(a)), (cx, cy), rr)
                    return ts[1] if ts else rr
                cand = {k: min(near(k, r_at(k), CONC_EDGE_PX), key=lambda q: abs(q - r_at(k)))
                        for k in by_k if near(k, r_at(k), CONC_EDGE_PX)}
            if fit is None or not cand:
                continue
            need = max(CONC_MIN_SWEEP / 360, CONC_MIN_ARC_M * WORK / (2 * math.pi * fit["r"])) * CONC_ANGLES
            if (math.hypot(fit["cx"] - c[0], fit["cy"] - c[1]) > CONC_CENTRE_M * WORK or fit["rms"] > 1.0
                    or len(cand) < min(need, 0.85 * CONC_ANGLES)):
                continue
            if any(e["kind"] == kind and abs(e["r"] - fit["r"]) < 3 for e in edges):
                continue
            edges.append({"kind": kind, "cx": fit["cx"], "cy": fit["cy"], "r": fit["r"], "rms": fit["rms"],
                          "at": cand})
    if not edges:
        return [], []
    # the fixed edges: the centre, the marked bands, the region's edge (flattened crop beyond each)
    fixed = [{"kind": "centre", "r": 0.0, "cx": c[0], "cy": c[1]},
             {"kind": "rise", "r": region.r, "cx": region.c[0], "cy": region.c[1]}]
    for b in region.bands:
        if math.hypot(b["cx"] - c[0], b["cy"] - c[1]) <= CONC_CENTRE_M * WORK and "a0" not in b:
            if b["r_in"] > 0:
                fixed.append({"kind": "rise", "r": b["r_in"], "cx": b["cx"], "cy": b["cy"]})
            fixed.append({"kind": "fall", "r": b["r_out"], "cx": b["cx"], "cy": b["cy"]})

    def along(e, k):
        """How far along ray k a fixed edge is."""
        if e["kind"] == "centre":
            return 0.0
        a = 2 * math.pi * k / CONC_ANGLES
        ts = circle_ts(c, (math.cos(a), math.sin(a)), (e["cx"], e["cy"]), e["r"])
        return ts[1] if ts else e["r"]
    alle = edges + fixed
    runs_by = {}
    for k, row in enumerate(rays):
        present = sorted([(e["at"][k], i) for i, e in enumerate(edges) if k in e["at"]] +
                         [(along(e, k), len(edges) + j) for j, e in enumerate(fixed)])
        for (ra, ia), (rb, ib) in zip(present, present[1:]):
            ka, kb = alle[ia]["kind"], alle[ib]["kind"]
            if ka in ("rise", "centre") and kb == "fall":
                want = 1
            elif ka in ("fall", "centre") and kb == "rise":
                want = 0
            else:
                continue
            seg = [v for v in row[int((ra + 1.5) / CONC_STEP):int((rb - 1.5) / CONC_STEP) + 1] if v >= 0]
            if len(seg) >= 2 and sum(v == want for v in seg) >= BAND_PURE * len(seg):
                runs_by.setdefault((ia, ib, want), []).append(k)
    bands = []
    for (ia, ib, want), ks in runs_by.items():
        if want == 0 and ground != "flat":
            continue
        ea, eb = alle[ia], alle[ib]
        ks = sorted(ks)
        # a gap of up to BAND_BRIDGE_M along the band (a tramline crossing it, a blurred stretch of edge) is
        # bridged, unless another band of the same crop holds those angles
        r_mid = (ea["r"] + eb["r"]) / 2 if ea["kind"] != "centre" else eb["r"] / 2
        bridge = max(4, int(BAND_BRIDGE_M * WORK / max(r_mid, 1) / (2 * math.pi) * CONC_ANGLES))
        others = set()
        for key2, ks2 in runs_by.items():
            if key2 != (ia, ib, want) and key2[2] == want:
                others.update(ks2)
        groups = [[ks[0], ks[0]]]
        for k in ks[1:]:
            gap = range(groups[-1][1] + 1, k)
            if k - groups[-1][1] <= 4 or (k - groups[-1][1] <= bridge and not any(g in others for g in gap)):
                groups[-1][1] = k
            else:
                groups.append([k, k])
        wrap = range(groups[-1][1] + 1, groups[0][0] + CONC_ANGLES)
        if len(groups) > 1 and (len(wrap) <= 3 or (len(wrap) < bridge and not any(g % CONC_ANGLES in others for g in wrap))):
            groups[0][0] = groups[-1][0] - CONC_ANGLES
            groups.pop()
        cx = (ea["cx"] + eb["cx"]) / 2 if ea["kind"] != "centre" else eb["cx"]
        cy = (ea["cy"] + eb["cy"]) / 2 if ea["kind"] != "centre" else eb["cy"]
        r_in = ea["r"] if ea["kind"] != "centre" else 0.0
        r_out = eb["r"]
        if r_out - r_in < 1.5:
            continue
        for g0, g1 in groups:
            n = g1 - g0 + 1
            sweep = 2 * math.pi * n / CONC_ANGLES
            full = n >= CONC_ANGLES - 4
            along = sweep * ((r_in + r_out) / 2 if r_in > 0 else r_out)
            if not full and (math.degrees(sweep) < BAND_MIN_SWEEP or along < BAND_MIN_ARC_M * WORK):
                continue
            b = {"kind": "ring" if r_in > 0 else "disc", "cx": cx, "cy": cy, "r_in": r_in, "r_out": r_out,
                 "fill": "flat" if want == 1 else "standing", "concentric": True}
            if not full:
                b["a0"] = (2 * math.pi * (g0 - 0.5) / CONC_ANGLES) % (2 * math.pi)
                b["sweep"] = 2 * math.pi * n / CONC_ANGLES
            bands.append(b)
    return bands, edges


def find_areas(img, region, trams):
    """Flattened areas wider than a path: (polygons [{points, fill}], mask of their pixels)."""
    h, w = img.h, img.w
    c, r = region.c, region.r
    vals = [img.g[y][x] for y in range(max(0, int(c[1] - r)), min(h, int(c[1] + r) + 1), 2)
            for x in range(max(0, int(c[0] - r)), min(w, int(c[0] + r) + 1), 2) if region.inside(x, y, 0)]
    if len(vals) < 100:
        return [], None, None
    t = otsu(vals)
    F = [[region.inside(x, y, 0) and img.g[y][x] > t for x in range(w)] for y in range(h)]
    # a wheel track would split what it crosses, flattened or standing: near a marked tramline, a pixel
    # takes the class found TRACK_GAP_M either side of it along the normal when both sides agree. Only on the
    # tracks themselves: offsets from the tramline where such pixels run along much of its length (a thin
    # band crossing the tramline makes them only for a moment)
    hw, gap = TRAM_FILL_M * WORK, TRACK_GAP_M * WORK
    F0 = [row[:] for row in F]

    def cl(px, py):
        X, Y = int(round(px)), int(round(py))
        return F0[Y][X] if 0 <= X < w and 0 <= Y < h else None
    for q, v in trams:
        nrm = (-v[1], v[0])
        odd, tot, todo = {}, {}, []
        for y in range(h):
            for x in range(w):
                off = (x - q[0]) * nrm[0] + (y - q[1]) * nrm[1]
                if abs(off) > hw or not region.inside(x, y, 0):
                    continue
                sa, sb = cl(x + nrm[0] * gap, y + nrm[1] * gap), cl(x - nrm[0] * gap, y - nrm[1] * gap)
                if sa is None or sa != sb:
                    continue
                key = (int(round(off)), sa)
                tot[key] = tot.get(key, 0) + 1
                if F0[y][x] != sa:
                    odd[key] = odd.get(key, 0) + 1
                    todo.append((x, y, int(round(off)), sa))
        track = {o for (o, sa), n in odd.items() if tot[(o, sa)] >= 2 * WORK and n >= TRACK_SHARE * tot[(o, sa)]}
        track |= {o + d for o in track for d in (-1, 1)}
        for x, y, o, sa in todo:
            if o in track:
                F[y][x] = sa
    # flattened and standing crop are traced alike: wide patches of either are shapes. Which of the two
    # is the ground (standing crop inside a ring, flattened crop in a filled disc) decides which standing
    # patches are drawn: in a flattened ground all of them; in a standing ground only those cut into a
    # flattened area, not the ground itself nor the standing crop between paths.
    c, r = region.c, region.r
    S = [[region.inside(x, y, 0) and not F[y][x] for x in range(w)] for y in range(h)]
    edge_px = lambda comp: sum(r - math.hypot(x - c[0], y - c[1]) <= EDGE_PX for x, y in comp)  # noqa: E731

    def patches(F, S):
        found = {}
        for fill, M in (("flat", F), ("standing", S)):
            dist = chamfer(M)
            core = [[dist[y][x] >= AREA_CORE_M * WORK for x in range(w)] for y in range(h)]
            if not any(any(row) for row in core):
                found[fill] = []
                continue
            near_core = chamfer([[not v for v in row] for row in core])
            area = [[M[y][x] and near_core[y][x] <= AREA_CORE_M * WORK + 1.5 for x in range(w)] for y in range(h)]
            found[fill] = [comp for comp in split_at_necks(area, core) if len(comp) >= MIN_AREA_M2 * WORK * WORK]
        return found
    found = patches(F, S)
    # the ground: what most of a band just inside the region's edge is (0.80 to 0.97 of its radius, clear
    # of a ring's blurred inner edge)
    band = [F[y][x] for y in range(0, h, 2) for x in range(0, w, 2)
            if region.inside(x, y, 0) and 0.80 * r <= math.hypot(x - c[0], y - c[1]) <= 0.97 * r]
    # and only where flattened areas run unbroken round most of the edge (a blurred ring is no disc)
    seen = set()
    for comp in found["flat"]:
        for x, y in comp:
            if r - math.hypot(x - c[0], y - c[1]) <= 0.05 * r:
                seen.add(int(math.degrees(math.atan2(y - c[1], x - c[0]))) % 360)
    ground = "flat" if band and sum(band) > GROUND_FLAT * len(band) and len(seen) >= GROUND_ROUND * 360 else "standing"
    # rings and arcs round the centre that were not marked are traced as such, and taken out of the patches
    cls = [[1 if F[y][x] else (0 if S[y][x] else -1) for x in range(w)] for y in range(h)]
    bands, _ = find_concentric(img, cls, region, t, ground)
    if bands:
        region.bands += bands
        F = [[F[y][x] and region.inside(x, y, 0) for x in range(w)] for y in range(h)]
        S = [[S[y][x] and region.inside(x, y, 0) for x in range(w)] for y in range(h)]
        found = patches(F, S)
    if not found["flat"] and not bands:
        return [], None, t
    flat_px = set()
    for comp in found["flat"]:
        if not (ground == "flat" and edge_px(comp) > 0):
            flat_px.update(comp)
    polys = [{"band": b, "fill": b["fill"]} for b in bands]
    keep_mask = [[False] * w for _ in range(h)]
    for fill in ("flat", "standing"):
        for comp in found[fill]:
            if fill == "standing" and ground == "standing" and (edge_px(comp) > 0 or not bordered_by(comp, flat_px, 0.5)):
                continue                           # the standing ground, or standing crop between paths
            if fill == "flat":                     # no paths are searched in flattened areas
                for x, y in comp:
                    keep_mask[y][x] = True
            shape = area_shape(img, t, comp)
            if shape:
                polys.append(dict(shape, fill=fill, px=len(comp)))
    return polys, keep_mask, t


def bordered_by(comp, other, share):
    """Whether at least share of a pixel set's outer edge pixels touch the other set."""
    cs = set(comp)
    edge = [(x, y) for x, y in comp if any(q not in cs for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))]
    if not edge:
        return False
    near = sum(any((x + dx, y + dy) in other for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2)) for x, y in edge)
    return near >= share * len(edge)


def dilate(mask, r):
    """Pixels within r px of a True pixel."""
    d = chamfer([[not v for v in row] for row in mask])
    return [[v <= r for v in row] for row in d]


def trace_image(img, circles, tramlines, debug=None, area_img=None, predicted=()):
    """Trace an image already at WORK px per metre.

    circles    marked circles, lists of (x, y) in image px
    tramlines  marked tramlines, ((x1, y1), (x2, y2)) in image px
    Flattened crop must be the brighter in img, which paths are traced on, and in area_img (default img),
    which flattened areas are traced on. Returns rings, areas (polygons), paths (p, u, t ends, kind, width,
    seen) and tramline tracks, all in image px. Both are smoothed (3 x 3 mean) first against crop texture.
    """
    smooth = lambda g: Image([[g.box(x, y, 1) for x in range(g.w)] for y in range(g.h)])  # noqa: E731
    area_img = smooth(area_img) if area_img is not None else None
    img = smooth(img)
    rings = find_rings(img, circles)
    if not rings:
        raise ValueError("no ring or circle found where the circles were marked")
    region = Region(rings)
    inner = min(rings, key=lambda r: r["r_out"])
    disc = None
    if inner["kind"] == "ring":
        disc = centre_disc(img, (inner["cx"], inner["cy"]), inner["r_in"])
        if disc:
            rings.append(disc)
            region = Region(rings)
    c = region.c
    trams = []
    n_marked = len(tramlines)
    for a, b in list(tramlines) + list(predicted):
        L = math.dist(a, b)
        trams.append((a, ((b[0] - a[0]) / L, (b[1] - a[1]) / L)))

    # flattened areas wider than a path become polygons, and are kept out of the path search
    areas, amask, threshold = find_areas(area_img if area_img is not None else img, region, trams)
    if amask is not None and areas:
        region.blocked = dilate(amask, AREA_MARGIN_M * WORK)

    def tramline_like(f):
        """Along a marked tramline: within TRAM_DEG, and most of its ridge within TRAM_M of the midline."""
        return any(angle_between(f["u"], v) <= TRAM_DEG and near_frac(f, q, v, TRAM_M * WORK) >= 0.7
                   for q, v in trams[:n_marked])

    pix = ridge_pixels(img, region)
    lines = candidates_from(img, region, hough(pix, c, min_votes=2000))
    if debug is not None:
        debug["candidates"] = list(lines)
    tracks = [f for f in lines if tramline_like(f)]
    lines = [f for f in lines if not tramline_like(f)]
    # wheel tracks are masked from here on: crossing one is no evidence for a path, nor its absence
    region.tracks = [(f["p"], f["u"], edge_half(f) + 2.5) for f in dedupe(tracks, region)]
    thick = dedupe([f for f in lines if f["thick"]], region)
    lines = thick + dedupe([f for f in lines if not f["thick"]], region, keep=thick)

    # ridge pixels nothing explains: search them again, twice
    for _ in range(2):
        def explained(x, y, ls=lines):
            for f in ls + tracks:
                d = abs(-(x - f["p"][0]) * f["u"][1] + (y - f["p"][1]) * f["u"][0])
                if d <= edge_half(f) + 2.5:
                    return True
            return False
        rest = ridge_pixels(img, region, explained, margin=5)
        new = candidates_from(img, region, hough(rest, c, min_votes=1200, max_peaks=40, sep=(4, 6)), rms_max=1.0)
        tracks += [f for f in new if tramline_like(f)]
        new = dedupe([f for f in new if not tramline_like(f)], region, keep=lines + tracks)
        if not new:
            break
        lines += new

    for f in lines:
        ch = region.chord(f["p"], f["u"])
        f["width_px"] = (edge_width(img, region, f, ch[0] + 10, ch[1] - 10) if f["thick"] else f["half_max_px"])
        f["ends"] = None
    # extents twice: the second time each line is crossed only where the others actually run
    for _ in range(2):
        pieces = extents(img, region, lines)
        by_line = {}
        for pc in pieces:
            by_line.setdefault(pc["line"], []).append(pc["t"])
        for i, f in enumerate(lines):
            ts = by_line.get(i)
            f["ends"] = [min(t[0] for t in ts), max(t[1] for t in ts)] if ts else [0.0, 0.0]

    if debug is not None:
        debug["lines"], debug["pieces"], debug["tracks"] = lines, pieces, tracks
    paths = []
    for pc in pieces:
        f = lines[pc["line"]]
        n_pieces = sum(q["line"] == pc["line"] for q in pieces)
        g = f
        if n_pieces > 1:
            # refit the piece on its own (a piece may be bent off its partner), then find its ends again on it
            a, b = pc["t"]
            g2 = fit_segment(img, region, f["p"], f["u"], a, b,
                             half=7 if f["thick"] else 4, boxr=10 if f["thick"] else RIDGE_BOX)
            if g2 is not None:
                g2.update(thick=f["thick"], ends=None)
                mid = at_t(f["p"], f["u"], (a + b) / 2)
                t_mid = (mid[0] - g2["p"][0]) * g2["u"][0] + (mid[1] - g2["p"][1]) * g2["u"][1]
                st = stretches(img, region, g2, [h for k, h in enumerate(lines) if k != pc["line"]])
                parts = [piece(st, i, j) for i, j in parts_of(st)]
                near = [q for q in parts if q["t"][0] - 1 <= t_mid <= q["t"][1] + 1]
                if near:
                    g, pc = g2, dict(near[0], line=pc["line"])
        ends = [at_t(g["p"], g["u"], t) for t in pc["t"]]
        if n_pieces == 1:
            width = f["width_px"]
        elif f["thick"]:
            width = edge_width(img, region, g, pc["t"][0] + 6, pc["t"][1] - 6, half=7) or f["width_px"]
        else:
            width = g["half_max_px"]
        paths.append({"points": ends, "width_px": width, "thick": f["thick"], "rms": g["rms"],
                      "seen": "clear" if pc["shown"] >= 0.6 else "faint", "ends_on": pc["on"],
                      "piece_of_line": pc["line"], "pieces_in_line": n_pieces})
    paths = drop_doubles(paths)

    def explained_all(x, y):
        for f in lines + tracks:
            d = abs(-(x - f["p"][0]) * f["u"][1] + (y - f["p"][1]) * f["u"][0])
            if d <= edge_half(f) + 2.5:
                return True
        return False
    curves = find_curves(img, region, explained_all)
    track_lines = []
    tracks = [f for f in dedupe(tracks, region) if f["rms"] <= 0.8 and
              any(angle_between(f["u"], v) <= 1.0 for _, v in trams)]
    for f in tracks:
        ch = circle_ts(f["p"], f["u"], c, math.hypot(img.w, img.h))
        track_lines.append({"points": [at_t(f["p"], f["u"], ch[0]), at_t(f["p"], f["u"], ch[1])], "found": "traced"})
    for k, (q, v) in enumerate(trams):   # a tramline with no wheel track traced (outside the ring, say)
        if not any(angle_between(f["u"], v) <= TRAM_DEG and near_frac(f, q, v, TRAM_M * WORK) >= 0.7 for f in tracks):
            ch = circle_ts(q, v, c, math.hypot(img.w, img.h))
            if ch:
                track_lines.append({"points": [at_t(q, v, ch[0]), at_t(q, v, ch[1])],
                                    "found": "marked midline" if k < n_marked else "predicted from spacing"})
    return {"rings": rings, "areas": areas, "paths": paths, "curves": curves, "tramlines": track_lines,
            "centre": c, "threshold": threshold}


CURVE_MIN_PX = 40         # ridge pixels in a stretch worth fitting a curve to
CURVE_RMS_PX = 1.2        # a curved path's ridge fits its circle this well
CURVE_R_M = (2.0, 80.0)   # radius range of a curved path (tighter is a blob, wider is a line)
CURVE_MIN_SWEEP = 15      # degrees
CURVE_MIN_M = 4.0         # length


def _ridge_on_circle(img, region, c, a, half=4):
    """The ridge across a circle (cx, cy, r) at angle a: (point, half-max width) or None."""
    cx, cy, r = c
    x, y = cx + r * math.cos(a), cy + r * math.sin(a)
    if not region.inside(x, y):
        return None
    pk = ridge(img, x, y, (math.cos(a), math.sin(a)), half, RIDGE_BOX)
    if pk is None or abs(pk[0]) > half - 0.6:
        return None
    return (x + math.cos(a) * pk[0], y + math.sin(a) * pk[0]), pk[1]


def _sweep_of(c, pts):
    """The angles of pts round c as (start, sweep) of the shortest arc holding them all."""
    angs = sorted(math.atan2(q[1] - c[1], q[0] - c[0]) % (2 * math.pi) for q in pts)
    gaps = [(angs[(i + 1) % len(angs)] - angs[i]) % (2 * math.pi) for i in range(len(angs))]
    i = max(range(len(gaps)), key=lambda k: gaps[k])
    start = angs[(i + 1) % len(angs)]
    return start, (2 * math.pi - gaps[i]) if len(angs) > 1 else 0.0


def find_curves(img, region, explained):
    """Thin curved paths: stretches of ridge pixels nothing else explains, fitted with circles, then
    followed along their circle as far as the path shows (gaps under BREAK_M bridged). Returns
    [{circle (cx, cy, r), a0, sweep, width_px, seen}] in image px and radians."""
    pix = {(int(x + region.c[0]), int(y + region.c[1])) for x, y, _ in ridge_pixels(img, region, explained, margin=5)}
    seen_px, comps = set(), []
    for p0 in pix:
        if p0 in seen_px:
            continue
        comp, stack = [], [p0]
        seen_px.add(p0)
        while stack:
            x, y = stack.pop()
            comp.append((x, y))
            for dx in (-2, -1, 0, 1, 2):
                for dy in (-2, -1, 0, 1, 2):
                    q = (x + dx, y + dy)
                    if q in pix and q not in seen_px:
                        seen_px.add(q)
                        stack.append(q)
        if len(comp) >= CURVE_MIN_PX:
            comps.append(comp)
    curves = []
    for comp in sorted(comps, key=len, reverse=True):
        f = geo_circle(comp)
        if f is None or not CURVE_R_M[0] * WORK <= f[2] <= CURVE_R_M[1] * WORK:
            continue
        c = f[:3]
        a0, sw = _sweep_of(c, comp)
        if sw * c[2] < CURVE_MIN_M * WORK / 2:
            continue
        # refit to the ridge across the circle, twice
        for _ in range(2):
            step = 1.0 / c[2]
            pts = [q for q in (_ridge_on_circle(img, region, c, a0 + k * step) for k in range(int(sw / step) + 1)) if q]
            if len(pts) < 20:
                break
            g = geo_circle([q for q, _ in pts], c)
            if g is None or g[3] > CURVE_RMS_PX:
                pts = []
                break
            c = g[:3]
            a0, sw = _sweep_of(c, [q for q, _ in pts])
        if len(pts) < 20 or not CURVE_R_M[0] * WORK <= c[2] <= CURVE_R_M[1] * WORK:
            continue
        # straight sides joined at corners (a U, a key) can fit a circle roughly; where each third of the
        # sweep would bow visibly, its thirds must not fit straight lines better than the whole fits the circle
        if c[2] * (1 - math.cos(sw / 6)) >= 2.0:
            by = sorted(((math.atan2(q[1] - c[1], q[0] - c[0]) - a0) % (2 * math.pi), q) for q, _ in pts)
            thirds = [[q for a, q in by if k * sw / 3 <= a < (k + 1) * sw / 3 + 1e-9] for k in range(3)]
            if all(len(th) >= 6 for th in thirds) and \
                    statistics.mean(tls(th)[2] for th in thirds) < 1.2 * g[3]:
                continue
        if any(math.hypot(c[0] - d["circle"][0], c[1] - d["circle"][1]) < 3 and abs(c[2] - d["circle"][2]) < 3
               and _overlap(d, a0, sw) for d in curves):
            continue
        # follow the circle both ways while the path shows, across gaps of plain crop under BREAK_M
        step = 1.0 / c[2]
        hits = {}
        for k in range(int(sw / step) + 1):
            q = _ridge_on_circle(img, region, c, a0 + k * step)
            if q and math.dist(q[0], (c[0] + c[2] * math.cos(a0 + k * step), c[1] + c[2] * math.sin(a0 + k * step))) <= 1.3:
                hits[k] = q[1]
        for sign in (1, -1):
            k = (int(sw / step) if sign > 0 else 0)
            last = k
            while abs(k - last) * 1.0 <= BREAK_M * WORK and abs(k) * step < 2 * math.pi:
                k += sign
                a = a0 + k * step
                x, y = c[0] + c[2] * math.cos(a), c[1] + c[2] * math.sin(a)
                if not region.inside(x, y):
                    break
                q = _ridge_on_circle(img, region, c, a)
                if q and math.dist(q[0], (x, y)) <= 1.3:
                    hits[k] = q[1]
                    last = k
        ks = sorted(hits)
        k0, k1 = ks[0], ks[-1]
        n = k1 - k0 + 1
        if n * step * 180 / math.pi < CURVE_MIN_SWEEP or n < CURVE_MIN_M * WORK:
            continue
        # it must show more than concentric circles 1 m either side of it
        ctl = max(sum(1 for k in range(k0, k1 + 1)
                      if (q := _ridge_on_circle(img, region, (c[0], c[1], c[2] + sg * CONTROL), a0 + k * step)))
                  for sg in (-1, 1))
        if len(hits) < 0.4 * n or len(hits) - ctl < 0.3 * n:
            continue
        widths = sorted(hits.values())
        curves.append({"circle": c, "rms": round(g[3], 2), "a0": (a0 + k0 * step) % (2 * math.pi), "sweep": n * step,
                       "width_px": widths[len(widths) // 2], "seen": "clear" if len(hits) >= 0.6 * n else "faint"})
    return curves


def _overlap(d, a0, sw):
    """Whether an angular range overlaps a found curve's."""
    for k in range(9):
        a = a0 + sw * k / 8
        if (a - d["a0"]) % (2 * math.pi) <= d["sweep"]:
            return True
    return False


def fill_tramline_set(lines, centre, reach):
    """The tramlines of an evenly spaced set that were not marked: the midlines at every whole spacing
    from the marked ones, out to reach px from centre. lines are the marked midlines, ((x, y), (x, y))."""
    if len(lines) < 2:
        return []
    u0 = None
    sx = sy = 0.0
    for a, b in lines:
        L = math.dist(a, b)
        u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        if u0 is not None and u[0] * u0[0] + u[1] * u0[1] < 0:
            u = (-u[0], -u[1])
        u0 = u0 or u
        sx, sy = sx + u[0], sy + u[1]
    L = math.hypot(sx, sy)
    u = (sx / L, sy / L)
    n = (-u[1], u[0])
    offs = sorted(((a[0] + b[0]) / 2 - centre[0]) * n[0] + ((a[1] + b[1]) / 2 - centre[1]) * n[1] for a, b in lines)
    gaps = [y - x for x, y in zip(offs, offs[1:])]
    if min(gaps) <= 0:
        return []
    mult = [max(1, round(g / min(gaps))) for g in gaps]
    unit = sum(gaps) / sum(mult)
    out = []
    k0 = -int((reach + offs[0]) / unit) - 1
    for k in range(k0, k0 + int(2 * reach / unit) + 4):
        o = offs[0] + k * unit
        if abs(o) > reach or any(abs(o - x) < unit / 4 for x in offs):
            continue
        p = (centre[0] + n[0] * o, centre[1] + n[1] * o)
        out.append(((p[0] - u[0] * reach, p[1] - u[1] * reach), (p[0] + u[0] * reach, p[1] + u[1] * reach)))
    return out


def band_shape(b, m, px_per_m):
    """A concentric band (image px, angles in image radians) as a circle, ring or arc in metres, y up."""
    c = m((b["cx"], b["cy"]))
    r_in, r_out = round(b["r_in"] / px_per_m, 3), round(b["r_out"] / px_per_m, 3)
    if "a0" not in b:
        if r_in <= 0:
            return {"type": "circle", "cx": c[0], "cy": c[1], "r": r_out}
        return {"type": "ring", "cx": c[0], "cy": c[1], "r_in": r_in, "r_out": r_out}
    # y flips, so an image arc from a0 sweeping s runs in the design from -(a0 + s) to -a0
    sw = math.degrees(b["sweep"])
    a0 = (-math.degrees(b["a0"]) - sw) % 360
    return {"type": "arc", "cx": c[0], "cy": c[1], "r_in": r_in, "r_out": r_out,
            "a0": round(a0, 2), "a1": round(a0 + sw, 2)}


def to_design(res, fid, source, err_m, scale_rel_err, px_per_m=WORK):
    """The traced result as a design in metres: origin at the outermost ring's centre, y up."""
    cx, cy = res["centre"]

    def m(p):
        return [round((p[0] - cx) / px_per_m, 3), round(-(p[1] - cy) / px_per_m, 3)]
    shapes = []
    for k, r in enumerate(res["rings"]):
        c = m((r["cx"], r["cy"]))
        if r["kind"] == "ring":
            shapes.append({"id": f"ring{k + 1}", "type": "ring", "cx": c[0], "cy": c[1],
                           "r_in": round(r["r_in"] / px_per_m, 3), "r_out": round(r["r_out"] / px_per_m, 3)})
        else:
            shapes.append({"id": f"disc{k + 1}", "type": "circle", "cx": c[0], "cy": c[1],
                           "r": round(r["r_out"] / px_per_m, 3)})
    areas = res.get("areas") or []
    for k, a in enumerate(sorted(areas, key=lambda a: (a["fill"] != "flat", "band" not in a)), 1):
        if "band" in a:
            shapes.append(dict(band_shape(a["band"], m, px_per_m), id=f"area{k:02d}", fill=a["fill"]))
        elif "circle" in a:
            x, y, r = a["circle"]
            c = m((x, y))
            shapes.append({"id": f"area{k:02d}", "type": "circle", "cx": c[0], "cy": c[1],
                           "r": round(r / px_per_m, 3), "fill": a["fill"]})
        else:
            shapes.append({"id": f"area{k:02d}", "type": "polygon", "points": [m(q) for q in a["points"]],
                           **({"mids": [None if q is None else m(q) for q in a["mids"]]} if a.get("mids") else {}),
                           "fill": a["fill"]})
    paths = sorted(res["paths"], key=lambda p: (not p["thick"], math.degrees(math.atan2(
        p["points"][1][1] - p["points"][0][1], p["points"][1][0] - p["points"][0][0])) % 180))
    for k, p in enumerate(paths, 1):
        shapes.append({"id": f"path{k:02d}", "type": "path", "points": [m(q) for q in p["points"]],
                       "width": round(max(p["width_px"] or 0, 0.5) / px_per_m, 2), "seen": p["seen"],
                       "ends_on": p["ends_on"], **({"piece": True} if p["pieces_in_line"] > 1 else {})})
    for k, cv in enumerate(res.get("curves") or [], 1):
        cx_, cy_, r = cv["circle"]
        w = max(cv["width_px"], 0.5)
        sh = band_shape({"cx": cx_, "cy": cy_, "r_in": r - w / 2, "r_out": r + w / 2, "a0": cv["a0"],
                         "sweep": cv["sweep"]}, m, px_per_m)
        shapes.append(dict(sh, id=f"curve{k:02d}", seen=cv["seen"]))
    trams = [{"id": f"tramline{k + 1}", "type": "path", "points": [m(q) for q in t["points"]], "width": 0.25,
              "found": t["found"]} for k, t in enumerate(res["tramlines"])]
    return {"formation_id": fid, "units": "m", "north_deg": None, "err_m": err_m, "scale_rel_err": scale_rel_err,
            "source": source, "shapes": shapes, "tramlines": trams}


# ---------------------------------------------------------------- formations

DRAFTS = REPO / "data" / "geometry" / "drafts"
FINAL = REPO / "data" / "geometry"


def draft_path(fid):
    return DRAFTS / f"{fid}.json"


def load_draft(fid):
    p = draft_path(fid)
    return json.loads(p.read_text()) if p.exists() else None


def save_draft(rec):
    from geometry import rectify
    DRAFTS.mkdir(parents=True, exist_ok=True)
    draft_path(rec["formation_id"]).write_text(rectify._compact(json.dumps(rec, indent=1)) + "\n")


def check_side(fid, include_holdout):
    from geometry import pick
    side = pick.splits().get(fid)
    if side not in pick.allowed_sides(include_holdout):
        raise SystemExit(f"{fid} is in the {side or 'unknown'} split: tracing it would weaken the holdout seal "
                         f"(docs/analysis.md); pass --holdout only when the confirmatory tests call for it")


def _tc(rec, h, p):
    """A photo point into the corrected image through h, by way of the record's lens (if any)."""
    return hg.apply(h, hg.undistort((rec.get("result") or {}).get("lens"), p))


def tramline_scale(rec, h_out):
    """px of the corrected image per tramline spacing, from the evenly spaced set; None without one."""
    from geometry import rectify
    sets, even = rectify.used_tramlines(rec)
    for g, ev, sp in zip(sets, even, rec["result"].get("spacing") or []):
        if not ev or not sp:
            continue
        order, mult = sp
        lines = [(_tc(rec, h_out, a), _tc(rec, h_out, b)) for a, b in g]
        gaps = hg.gaps(lines, order)
        return statistics.median(gp / m for gp, m in zip(gaps, mult))
    return None


GAUGE_M = 1.9            # metres between a tramline's wheel tracks (track centres)
GAUGE_ERR = 0.1          # the scale from it: how far out it may be (machines' 1.8-2.0 m, and the measuring)
SPACING_GUESS_ERR = 0.3  # the scale from tramlines assumed 24 m apart: how far out (sprayers 12-36 m)


def marked_circle(circles):
    """(cx, cy, r) of the largest of the marked circles: the mean of its points and their mean distance."""
    def fit(c):
        cx, cy = statistics.fmean(x for x, _ in c), statistics.fmean(y for _, y in c)
        return cx, cy, statistics.fmean(math.dist(p, (cx, cy)) for p in c)
    return max((fit(c) for c in circles if c), key=lambda f: f[2])


def _line_key(line):
    return tuple(tuple(round(float(v), 2) for v in p) for p in line)


def wheel_gauge(rec, h_out=None):
    """(px, n): the distance between a tramline's two wheel tracks in the corrected image (h_out, by
    default the record's H), the median over n snapped tramlines, each measured across its tracks at
    the point nearest the formation's centre and carried through the correction. A set of two or
    more counts the lines the correction used (its agreement check drops the rest); a lone line,
    which it cannot check, counts as snapped. (None, 0) without any."""
    from geometry import rectify
    res = rec["result"]
    h = h_out or res["H"]
    used = {_line_key(ln) for g in res.get("tramlines") or [] for ln in g}
    cx, cy, _ = marked_circle(rectify.formation_circles(rec))
    lines = []
    for s in res.get("snapped") or []:
        ok = [e for e in s if e.get("ok") and e.get("half_width_px")]
        lines += ok if len(ok) == 1 else [e for e in ok if _line_key(e["line"]) in used]
    out = []
    for e in lines:
        (x1, y1), (x2, y2) = e["line"]
        length = math.hypot(x2 - x1, y2 - y1)
        u = ((x2 - x1) / length, (y2 - y1) / length)
        n = (-u[1], u[0])
        t = min(max((cx - x1) * u[0] + (cy - y1) * u[1], 0.0), length)
        f = (x1 + u[0] * t, y1 + u[1] * t)
        hw = e["half_width_px"]
        a = _tc(rec, h, (f[0] + n[0] * hw, f[1] + n[1] * hw))
        b = _tc(rec, h, (f[0] - n[0] * hw, f[1] - n[1] * hw))
        f0, f1 = _tc(rec, h, f), _tc(rec, h, (f[0] + u[0], f[1] + u[1]))
        v = (f1[0] - f0[0], f1[1] - f0[1])
        out.append(abs(v[0] * (a[1] - b[1]) - v[1] * (a[0] - b[0])) / math.hypot(*v))   # across the corrected line
    return (statistics.median(out), len(out)) if out else (None, 0)


def trace_formation(fid, spacing_m=None, diameter_m=None, include_holdout=False, method=None):
    from geometry import rectify
    check_side(fid, include_holdout)
    rec = rectify.load(fid)
    if not rec or rec.get("status") != "accepted":
        raise SystemExit(f"{fid}: no accepted perspective correction (src/geometry/rectify.py)")
    h_out = rec["result"]["H"]
    from geometry import evidence
    image = rectify.IMAGES / f"{fid}.jpg"
    if not image.exists():
        rectify.solve_formation(fid)          # draws the corrected image again from the saved marks
        rec = rectify.load(fid)
        h_out = rec["result"]["H"]
    marks = rec["marks"]
    circles = [[_tc(rec, h_out, p) for p in c] for c in rectify.formation_circles(rec)]
    rows = rectify.read_image(image)
    cmap_img, cmap = colour_map(*rows, circles, hidden=rectify.texture_hidden(rec))
    img, area_img, on = path_image(rows, cmap_img, cmap)
    if diameter_m:
        rings = find_rings(img, circles)
        if not rings:
            raise SystemExit(f"{fid}: no ring found to take the diameter from")
        px_per_m, how, scale_err = 2 * rings[0]["r_out"] / diameter_m, f"outer diameter given as {diameter_m} m", 0.02
    else:
        spacing_px = tramline_scale(rec, h_out)
        cam = rec["result"].get("camera") or {}
        gauge_px, n_gauge = wheel_gauge(rec, h_out) if not cam.get("used") else (None, 0)
        if spacing_m is None and cam.get("used"):
            # the camera's scale: fitted to every snapped wheel track at once, the lens modelled, with
            # its measured spread; the gauge itself (GAUGE_M) is still an assumption
            ra = cam.get("ring_assumed") or cam["tracks_only"]
            sd = ra.get("scale_sd_pct") or ra.get("across_sd_pct") or 0.0
            px_per_m = cam["px_per_m"]
            scale_err = math.hypot(GAUGE_ERR, 2 * sd / 100)
            how = (f"camera fitted to the wheel tracks of {len(cam['kept'])} tramline"
                   f"{'s' if len(cam['kept']) > 1 else ''} (src/geometry/camera.py; lens k {ra['k']:+.4f}, "
                   f"scale sd {sd:.1f}%), wheel gauge assumed {GAUGE_M} m; outer ring assumed round "
                   f"for the image; about {scale_err:.0%} uncertain"
                   + (f"; {'; '.join(cam['notes'])}" if cam.get("notes") else ""))
        elif spacing_m is not None and spacing_px:
            px_per_m, scale_err = spacing_px / spacing_m, 0.02
            how = f"tramline spacing given as {spacing_m} m ({spacing_px:.1f} px)"
        elif spacing_m is None and gauge_px:
            px_per_m, scale_err = gauge_px / GAUGE_M, GAUGE_ERR
            how = (f"wheel gauge assumed {GAUGE_M} m ({gauge_px:.2f} px, median of {n_gauge} tramline"
                   f"{'s' if n_gauge > 1 else ''}; about {GAUGE_ERR:.0%} uncertain)")
        elif spacing_px:
            px_per_m, scale_err = spacing_px / 24.0, SPACING_GUESS_ERR
            how = f"tramline spacing assumed 24 m ({spacing_px:.1f} px; sprayers are 12 to 36 m wide)"
        elif spacing_m is not None:
            raise SystemExit(f"{fid}: no evenly spaced tramline set for the given spacing; pass --diameter")
        else:
            raise SystemExit(f"{fid}: no tramline to scale from; pass --diameter")
    s = WORK / px_per_m
    work, area_work = img.resample(s), area_img.resample(s)
    to_w = lambda p: ((p[0] + 0.5) * s - 0.5, (p[1] + 0.5) * s - 0.5)  # noqa: E731
    circles_w = [[to_w(p) for p in c] for c in circles]
    sets, even = rectify.used_tramlines(rec)
    trams_w = [(to_w(_tc(rec, h_out, a)), to_w(_tc(rec, h_out, b))) for g in sets for a, b in g]
    # an evenly spaced set (marked e) runs under the whole field: its unmarked tramlines are predicted
    predicted = []
    fits = [hg.fit_circle(cc) for cc in circles_w if len(cc) >= hg.MIN_POINTS]
    if fits:
        cx, cy, r = max(fits, key=lambda f: f[2])
        if marks.get("extent"):
            r = max([r] + [math.dist(to_w(_tc(rec, h_out, p)), (cx, cy)) for p in marks["extent"]])
        for g, ev in zip(sets, even):
            if ev:
                predicted += fill_tramline_set([(to_w(_tc(rec, h_out, a)), to_w(_tc(rec, h_out, b))) for a, b in g],
                                               (cx, cy), r + 2 * WORK)
    res = trace_image(work, circles_w, trams_w, area_img=area_work, predicted=predicted)
    fit = statistics.median(p["rms"] for p in res["paths"]) / WORK if res["paths"] else 0.1
    corr = (rec["result"].get("distance_error_pct") or 1.0) / 100 * res["rings"][0]["r_out"] / WORK
    err_m = round(max(0.2, math.hypot(fit, corr)), 2)
    how += f"; paths traced on {on}"
    if cmap["used"] == "colour":
        how += (f"; areas on a colour map learnt from the ring (separation {cmap['separation_sd']} sd, "
                f"brightness alone {cmap['brightness_separation_sd']} sd)")
    else:
        how += f"; areas on brightness ({cmap['why']})"
    source = {"photo": rec["photo_url"], "method": "src/geometry/trace.py: " + how,
              "by": "trace.py (automatic draft)", "reviewed": False, "evidence": evidence.named(rec),
              "correction_distance_error_pct": rec["result"].get("distance_error_pct")}
    design = to_design(res, fid, source, err_m, scale_err)
    from geometry import shapes as sh
    sh.validate(design)
    draft = {"formation_id": fid, "status": "draft", "note": "",
             "traced_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "work": {"px_per_m": WORK, "scale_from_corrected": s, "centre_px": list(res["centre"]), "colour_map": cmap,
                      "h_out": h_out, "image": str(image.relative_to(rectify.photo_fetch.CACHE_ROOT))},
             "design": design}
    if method is None:
        method = "mask" if vectoriser_available() else "lines"
    if marks.get("extent"):         # px of the corrected image, as vectorise reads it
        draft["work"]["extent"] = [[round(v, 1) for v in _tc(rec, h_out, p)] for p in marks["extent"]]
    if method == "mask":
        # the shapes come from the vectoriser (vectorise.py); this tracer's setup (scale, centre, colour
        # map, tramlines) stays, and its own shapes are kept only as a count, for comparison
        from geometry import vectorise
        draft["work"]["lines_tracer_shapes"] = len(design["shapes"])
        vectorise.revectorise(draft, image)
    draft["work"]["method"] = method
    save_draft(draft)
    return draft


def vectoriser_available():
    try:
        import numpy  # noqa: F401
        import cv2  # noqa: F401
        return True
    except ImportError:
        return False


# ---------------------------------------------------------------- frames

def frame(draft):
    """How a draft's design metres map to corrected-photo pixels.

    Metres map to the work frame (centre_px, px_per_m) and from there to the corrected photo by
    scale_from_corrected. When the vectoriser made the outermost ring round (work.round_affine, a 2x3 map
    from corrected px to rounded px), metres are in the rounded frame and that map is undone last."""
    w = draft["work"]
    A = w.get("round_affine")
    return {"cx": w["centre_px"][0], "cy": w["centre_px"][1], "s": w["scale_from_corrected"],
            "work": w.get("px_per_m", WORK), "A": A, "Ainv": affine_inverse(A) if A else None}


def affine_apply(A, q):
    return (A[0][0] * q[0] + A[0][1] * q[1] + A[0][2], A[1][0] * q[0] + A[1][1] * q[1] + A[1][2])


def affine_inverse(A):
    (a, b, c), (d, e, f) = A
    det = a * e - b * d
    return [[e / det, -b / det, (b * f - c * e) / det], [-d / det, a / det, (c * d - a * f) / det]]


def to_px(f, p):
    """Design metres to corrected-photo pixels."""
    q = ((f["cx"] + p[0] * f["work"] + 0.5) / f["s"] - 0.5, (f["cy"] - p[1] * f["work"] + 0.5) / f["s"] - 0.5)
    return affine_apply(f["Ainv"], q) if f.get("Ainv") else q


def to_m(f, q):
    """Corrected-photo pixels to design metres (rounded to the millimetre)."""
    if f.get("A"):
        q = affine_apply(f["A"], q)
    return [round(float(((q[0] + 0.5) * f["s"] - 0.5 - f["cx"]) / f["work"]), 3),
            round(float(-((q[1] + 0.5) * f["s"] - 0.5 - f["cy"]) / f["work"]), 3)]


def px_per_m(f):
    return f["work"] / f["s"]


def overlay(fid):
    """Draw the draft on the corrected photo: private cache, traced/<id>.png. Returns the path."""
    from geometry import rectify
    from geometry import shapes as shp
    d = load_draft(fid)
    if not d:
        raise SystemExit(f"{fid}: no draft; run trace first")
    image = rectify.IMAGES / f"{fid}.jpg"
    w, h, bpp, rows = rectify.read_image(image)
    big = [bytearray(b for x in range(w) for b in r[x * bpp:x * bpp + 3]) for r in rows]
    design = d["design"]
    f = frame(d)
    k = px_per_m(f)                      # corrected px per metre

    def px(p):
        return to_px(f, p)

    def put(x, y, col):
        X, Y = int(round(x)), int(round(y))
        if 0 <= X < w and 0 <= Y < h:
            big[Y][3 * X:3 * X + 3] = bytes(col)

    def seg(a, b, col, dash=False):
        n = int(math.dist(a, b) * 2) + 1
        for i in range(n + 1):
            t = i / n
            if dash and int(t * math.dist(a, b) / 4) % 2:
                continue
            put(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, col)
    for sh in design["shapes"]:
        if sh["type"] == "path":
            col = (0, 255, 255) if sh.get("seen") == "faint" else (255, 255, 0) if sh["width"] >= 0.45 else (0, 0, 255)
            a, b = px(sh["points"][0]), px(sh["points"][1])
            seg(a, b, col)
            for e in (a, b):
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        put(e[0] + dx, e[1] + dy, (0, 255, 0))
        elif sh["type"] == "polygon":    # an area's outline: magenta flattened, white standing
            col = (255, 0, 255) if sh.get("fill", "flat") == "flat" else (255, 255, 255)
            pts = [px(q) for q in (shp.outline(sh, 0.25) if sh.get("mids") else sh["points"])]
            for a, b in zip(pts, pts[1:] + pts[:1]):
                seg(a, b, col)
        elif sh["type"] == "arc":         # its two curves and its two ends
            col = (0, 220, 0) if sh.get("fill", "flat") == "flat" else (255, 255, 255)
            sw = shp.sweep(sh)
            for r in (sh["r_in"], sh["r_out"]):
                n = int(math.radians(sw) * r * k * 2) + 8
                for i in range(n + 1):
                    an = math.radians(sh["a0"] + sw * i / n)
                    put(*px((sh["cx"] + r * math.cos(an), sh["cy"] + r * math.sin(an))), col)
            for an in (math.radians(sh["a0"]), math.radians(sh["a0"] + sw)):
                seg(px((sh["cx"] + sh["r_in"] * math.cos(an), sh["cy"] + sh["r_in"] * math.sin(an))),
                    px((sh["cx"] + sh["r_out"] * math.cos(an), sh["cy"] + sh["r_out"] * math.sin(an))), col)
        else:
            for r in ((sh["r_in"], sh["r_out"]) if sh["type"] == "ring" else (sh["r"],)):
                for i in range(int(2 * math.pi * r * k * 2) + 8):
                    an = 2 * math.pi * i / (int(2 * math.pi * r * k * 2) + 8)
                    put(*px((sh["cx"] + r * math.cos(an), sh["cy"] + r * math.sin(an))), (0, 220, 0))
    for t in design.get("tramlines", []):
        seg(px(t["points"][0]), px(t["points"][1]), (0, 140, 255), dash=True)
    out = rectify.photo_fetch.CACHE_ROOT / "traced" / f"{fid}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    rectify.write_image(out, w, h, big)
    return out


def rescale(fid, k, how, scale_rel_err):
    """A better scale found after tracing: every length of the draft's design, and of the accepted
    trace if there is one, times k. The draft's work frame follows (metres per work pixel), so the
    overlay and the review editor still line up; how replaces the old scale in the method, and the
    accepted trace keeps its review."""
    from geometry import shapes as sh
    d = load_draft(fid)
    if not d:
        raise SystemExit(f"{fid}: no draft")

    def redo(design):
        out = sh.scaled(design, k)
        method = design["source"]["method"]
        at = [i for i in (method.find("; outer diameter given as"), method.find("; tramline spacing"),
                          method.find("; wheel gauge"), method.find("; scale ")) if i >= 0]
        out["source"] = dict(design["source"], method=(method[:min(at)] if at else method) + "; " + how)
        out["scale_rel_err"] = scale_rel_err
        sh.validate(out)
        return out
    d["design"] = redo(d["design"])
    w = d["work"]
    w["px_per_m"] = w.get("px_per_m", WORK) / k
    for c in w.get("construction") or []:          # the vectoriser's construction lines and circles
        if "points" in c:
            c["points"] = [[round(x * k, 3), round(y * k, 3)] for x, y in c["points"]]
        for key in ("cx", "cy", "r", "used_m", "rms_m"):
            if key in c:
                c[key] = round(c[key] * k, 3)
    v = w.get("vectorise") or {}
    if "circles" in v:
        v["circles"] = [round(r * k, 2) for r in v["circles"]]
    if "edge_rms_m" in v:
        v["edge_rms_m"] = round(v["edge_rms_m"] * k, 3)
    if (v.get("symmetry") or {}).get("centre"):
        v["symmetry"]["centre"] = [round(x * k, 3) for x in v["symmetry"]["centre"]]
    save_draft(d)
    final = FINAL / f"{fid}.json"
    if final.exists():
        final.write_text(json.dumps(redo(json.loads(final.read_text())), indent=1) + "\n")
    return d


# Accepting traces into data/geometry is paused while the vectoriser is rebuilt as a measuring instrument
# (docs/vectoriser-review-2026-12.md, phase 0): no trace is accepted, or an accepted one replaced, until
# there is a benchmark to judge it by. Rejecting still works. Set to "" to accept again.
ACCEPT_PAUSED = ("accepting traces is paused until the vectoriser is rebuilt and benchmarked "
                 "(docs/vectoriser-review-2026-12.md)")


def decide(fid, status, note=""):
    if status == "accepted" and ACCEPT_PAUSED:
        raise ValueError(ACCEPT_PAUSED)
    d = load_draft(fid)
    if not d:
        raise SystemExit(f"{fid}: no draft")
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    d["status"], d["note"], d["reviewed_at"] = status, note, now
    save_draft(d)
    drawn_from = d["design"].get("source", {}).get("evidence") or ""
    if drawn_from and not drawn_from.startswith("legacy"):
        from geometry import evidence
        evidence.decide(drawn_from, "trace", status, note)
    final = FINAL / f"{fid}.json"
    if status == "accepted":
        design = dict(d["design"])
        design["source"] = dict(design["source"], reviewed=True, reviewed_at=now, note=note)
        final.write_text(json.dumps(design, indent=1) + "\n")
    elif final.exists():
        final.unlink()
    return d


def status():
    drafts = [json.loads(p.read_text()) for p in sorted(DRAFTS.glob("*.json"))] if DRAFTS.exists() else []
    by = {}
    for d in drafts:
        by[d["status"]] = by.get(d["status"], 0) + 1
    print(f"traces: {len(drafts)} {by}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["trace", "overlay", "rescale", "accept", "reject", "status"])
    ap.add_argument("formation_id", nargs="?")
    ap.add_argument("--tramline-spacing", type=float, help="metres between tramlines, if known (default: assume 24)")
    ap.add_argument("--diameter", type=float, help="outer diameter of the outermost ring in metres, if surveyed")
    ap.add_argument("--method", choices=["mask", "lines"],
                    help="mask: the vectoriser (needs numpy and OpenCV, the default where they are); lines: this "
                         "tracer's own line and area search")
    ap.add_argument("--factor", type=float, help="rescale: every length times this")
    ap.add_argument("--how", help="rescale: where the new scale comes from, for the method")
    ap.add_argument("--scale-err", type=float, help="rescale: the new scale's relative uncertainty")
    ap.add_argument("--note", default="")
    ap.add_argument("--holdout", action="store_true", help="allow holdout formations")
    a = ap.parse_args()
    if a.command == "status":
        status()
        return
    if not a.formation_id:
        ap.error(f"{a.command} needs a formation id")
    if a.command == "trace":
        if a.method is None and not vectoriser_available():
            print("numpy/OpenCV not found: tracing with the line search (run in the tracing environment, "
                  "README.md, for the vectoriser)")
        d = trace_formation(a.formation_id, a.tramline_spacing, a.diameter, a.holdout, a.method)
        sh = d["design"]["shapes"]
        print(f"{a.formation_id}: {sum(s['type'] != 'path' for s in sh)} rings and discs, "
              f"{sum(s['type'] == 'path' for s in sh)} paths ({sum(s.get('seen') == 'faint' for s in sh)} faint), "
              f"{len(d['design']['tramlines'])} tramline tracks; draft in {draft_path(a.formation_id).relative_to(REPO)}")
        print("overlay:", overlay(a.formation_id))
    elif a.command == "overlay":
        print(overlay(a.formation_id))
    elif a.command == "rescale":
        if not (a.factor and a.how and a.scale_err is not None):
            ap.error("rescale needs --factor, --how and --scale-err")
        rescale(a.formation_id, a.factor, a.how, a.scale_err)
        print(f"{a.formation_id}: lengths times {a.factor:g}")
    elif a.command in ("accept", "reject"):
        if a.command == "reject" and not a.note:
            ap.error("say why with --note")
        try:
            decide(a.formation_id, "accepted" if a.command == "accept" else "rejected", a.note)
        except ValueError as e:
            raise SystemExit(f"{a.formation_id}: {e}")
        print(f"{a.formation_id}: {a.command}ed")


if __name__ == "__main__":
    main()
