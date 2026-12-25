"""Suggest shapes for the joint fit to start from: step 3 of docs/phase-3-plan.md (2.2, 2.6).

    from geometry import propose
    doc = propose.propose(propose.look(bgr, frame, weights_rgb, ring_m, tramlines))

A proposal has no standing. It is somewhere for the fit (step 4, fit.py) to begin, not a finding. Proposals overlap
and contradict one another on purpose, and nothing here chooses between them, scores them or tidies them. Nothing here
looks for symmetry, shared centres, equal sizes, even spacing or round numbers. What each came from is written on it.

The detectors are today's (vectorise.py), read and called, never copied or changed: those that table 2.6 marks "Kept as
proposers". Where one of them has a neat habit built in, that part is switched off here or its answer undone (HABITS
lists each, and what could not be avoided). What is worked out here and not by a detector is only what the plan asks of the
format: rings and paths taken apart into edges, each measured on its own; an outline's straight pieces put together where
they bend as one arc; and pieces in line offered as one as well as apart.

They are run twice, on two maps of the same photo, because each map loses what the other keeps: today's, split on colour
("colour map"), and one split on brightness against the standing crop close by ("brightness map", second_map()), which
keeps thin crop laid away from the light. The same edge is then often offered twice, a little differently; both stay.

WHAT COMES OUT, for step 4 to read
----------------------------------
propose() returns a dict of plain numbers and strings (json.dumps takes it):

  format, version     "crop-circles proposals", 1
  coordinates         always COORDINATES: metres on the corrected ground plan, x right, y up, about the frame's centre,
                      before any "rounding" of the outer ring. frame says how to get back to the corrected image
  frame               cx, cy, s, work: corrected px = ((cx + x work + 0.5) / s - 0.5, (cy - y work + 0.5) / s - 0.5)
  proposals           the list; the order means nothing
  left_out            what the colour map shows and no outline was offered for (too small): pieces, area_m2, smallest offered
  habits              HABITS

Each proposal is ONE EDGE, where flattened crop meets standing crop:

  id                  "p0001", unique in the document
  kind                "circle"  cx, cy, r
                      "arc"     cx, cy, r, a0, a1: anticlockwise from a0 to a1 in degrees, a0 < a1 <= a0 + 360
                      "line"    x0, y0, x1, y1
                      "curve"   points [[x, y], ...], closed: a free curve, no shape claimed
  flattened_on        the side the flattened crop is on. Circles and arcs: "inside" or "outside". Lines and curves:
                      "left" or "right", going from the first point to the last, seen from above
  detector            the function that suggested it
  evidence            {"map": which map ("colour map" or "brightness map"; None if edges were given), "from": what it was
                      read from there, "points": how many of the map's edge points its numbers were fitted
                      to (0: taken from the detector as they were), "rms_m": how far those lie from it, or null}
  length_m            how long it is
  seen                the share of that length where its own map has an edge within NEAR_M, facing the right way
  unseen              the stretches where it has none: [{"from", "to", "why"}], metres along from the start (a circle's
                      start is its right-hand side, going anticlockwise). why: WHY_TRACK, WHY_OUTSIDE or WHY_NOTHING
  part_of             "ring", "path" or "standing path" when the detector found two edges together, else null
  with                the id of the other edge then, else null. Two edges, each with its own numbers: a ring's two
                      centres are two centres, and a path's width at each end is the distance between its lines there
  joins               ids of the shorter proposals this one runs through as if they were one, else []. Those are
                      offered too: one line and two are both in the list

seen and rms_m describe; they are not a score. No proposal was dropped for them, and step 5 must not read them as one.

Needs the tracing environment (README.md).
"""

import contextlib
import math
import sys
import threading
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial import cKDTree
from skimage import measure

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from geometry import trace  # noqa: E402
from geometry import vectorise as vz  # noqa: E402

FORMAT, VERSION = "crop-circles proposals", 1
COORDINATES = "metres on the corrected ground plan, x right and y up, about the frame's centre"
KINDS = ("circle", "arc", "line", "curve")
WHY_TRACK = "a wheel track runs here"
WHY_OUTSIDE = "outside the area looked at"
WHY_NOTHING = "the map shows no such edge here"

NEAR_M = 0.3               # an edge point belongs to a proposal if it is this close ...
FACING = 0.7               # ... and faces the same way (the cosine between the two, about 45 degrees)
STEP_M = 0.25              # proposals are walked along at this step
SPECK_M2 = 1.0             # a piece of the map smaller than this is not handed to the detectors, nor outlined, ...
CONTOUR_M = 2.0            # ... nor an outline shorter than this; both are counted in left_out
PIECE_M = 1.0              # an outline's straight piece is offered as a line from this long
ARC_RMS_M = 0.10           # pieces next to each other on an outline are one arc if this close (rms) to one circle ...
ARC_SAG_M = 0.10           # ... that bows this far at least from the straight line between its ends
ARC_R_M = (0.5, 80.0)
BOTH_SIDES = 0.15          # a circle whose points face both ways, this share each at least, is offered facing each way
BREAK_M = 0.4              # a path is broken where the map does not show it for this long
BRIGHT_SHARE = 0.35        # the brightness map: flattened from this share of the way from standing crop's brightness to
                           # flattened crop's. Under half, as crop laid away from the light is less bright than the rest
BRIGHT_SMOOTH_PX = 0.7
NARROW_M = 2.4             # circles are also looked for with everything narrower than this taken off the map, and with every
                           # gap narrower than this closed: paths meeting a disc leave too little of its rim (rims())
JOIN_GAPS_M = (1.0, 3.0, 6.0, 12.0)    # edges in line are also offered as one across gaps up to each of these: bridging
                           # only the small breaks, then wider ones, up to a disc's width. A gap is always listed as unseen
JOIN_DEG = 2.0             # in line: their directions within this ...
JOIN_OFF_M = 0.25          # ... and each this close to the other's line (or, for arcs, to one circle)
BAND_FLAT = 0.7            # crop between two circles found is hidden by a ring if this much of it is flattened (behind())

HABITS = [
    {"detector": "find_circles", "habit": "calls concentric_edges, which looks harder about centres already found",
     "done": "switched off while it runs"},
    {"detector": "find_circles, thin_ring_pairs", "habit": "give a thin ring one centre, the mean of its two edges'",
     "done": "each edge is fitted again to its own points, with its own centre"},
    {"detector": "thin_ring_pairs", "habit": "pairs only circles whose centres are within 0.5 m",
     "done": "not avoidable from outside; every circle is also offered alone, so nothing is lost but the pairing"},
    {"detector": "ring_arcs", "habit": "measures every piece about the ring's one centre",
     "done": "used only for where the ring shows; its edges are fitted again"},
    {"detector": "thin_paths", "habit": "calls extend_ends and join_corners: carries ends on over crop not seen, and drops a "
     "path that no other shape is near", "done": "switched off while it runs"},
    {"detector": "standing_walls", "habit": "keeps a short wall only if it meets a wall already kept",
     "done": "the function is not called: every wall thin_paths finds on the map turned over is offered"},
    {"detector": "thin_curves", "habit": "drops a curve that meets no flattened crop, and carries ends on to it, up to 4 m",
     "done": "the ends are listed as unseen where the map does not show them; the dropping is not avoidable from outside"},
    {"detector": "find_circles, small_discs, thin_paths (rims, behind)", "habit": "a rim broken by paths is not found; a disc on a "
     "ring is not found unless the ring is known", "done": "looked for again with narrow crop or gaps left out, and with the crop "
     "between two circles set aside: neither says the circles share a centre"},
    {"detector": "small_discs, large_discs", "habit": "one disc is offered for a place, the strongest first",
     "done": "not avoidable from outside; outlines there are offered as well"},
]


# ---------------------------------------------------------------- what the detectors look at

class Look:
    """What the detectors look at. look() makes one from a photo and the map; when step 2's measured edges are ready, one
    made from them (edges as given, flat filled from them) can take its place, and nothing below need change.

    flat      1 where the map says flattened, 0 standing or unknown (corrected image px)
    colour    what flat was thresholded from, higher where flattened
    bright    the photo's brightness
    inside    True where the detectors may look
    tracks    wheel tracks, [(end, end)] in px; the crop under them is unknown and is not filled in
    hidden    True on the tracks
    edges     [{"points" (n, 2) px, "normals" (n, 2) unit, pointing into flattened crop, "hidden" (n,), "closed"}]
    to_m      px (n, 2) to metres; ppm: px a metre
    name      which map this is; also: other Looks at the same photo, to be used as well
    """

    def __init__(self, flat, colour, bright, inside, tracks, frame, edges=None, left_out=None, name=None, also=()):
        self.flat, self.colour, self.bright, self.inside = flat, colour, bright, inside
        self.tracks, self.frame = tracks, frame
        self.ppm = trace.px_per_m(frame)
        self.hidden = track_mask(flat.shape, tracks, self.ppm)
        self.left_out = left_out or {}
        self.name, self.also = name, list(also)
        self.edges = map_edges(flat, self.hidden, self.ppm) if edges is None else edges
        self.P = np.concatenate([e["points"] for e in self.edges] or [np.zeros((0, 2))])
        self.N = np.concatenate([e["normals"] for e in self.edges] or [np.zeros((0, 2))])
        self.H = np.concatenate([e["hidden"] for e in self.edges] or [np.zeros(0, bool)])
        self.tree = cKDTree(self.P) if len(self.P) else None

    def to_m(self, P):
        P, f = np.asarray(P, float), self.frame
        return np.stack([((P[..., 0] + 0.5) * f["s"] - 0.5 - f["cx"]) / f["work"],
                         -((P[..., 1] + 0.5) * f["s"] - 0.5 - f["cy"]) / f["work"]], -1)

    def to_px(self, Q):
        Q, f = np.asarray(Q, float), self.frame
        return np.stack([(f["cx"] + Q[..., 0] * f["work"] + 0.5) / f["s"] - 0.5,
                         (f["cy"] - Q[..., 1] * f["work"] + 0.5) / f["s"] - 0.5], -1)


def look(bgr, f, weights_rgb, ring_m, tramlines, seed=0):
    """A Look at a corrected photo, from what vectorise() is given: its frame f, the colour mix, the marked ring (r_in,
    r_out in metres) and the tramlines.

    The map is today's: the colour mix, split in two, with thin crop put back where the brightness shows it (thin_crop).
    .also holds the brightness map (second_map), if brightness tells the two kinds of crop apart.
    What is retired (2.6) is left out: the ring is not made round, edges are not moved, crop under wheel tracks is not
    filled in and the map is not smoothed. Pieces under SPECK_M2 are taken out, and counted in left_out."""
    f = dict(f, A=None, Ainv=None)
    ppm = trace.px_per_m(f)
    C = trace.to_px(f, (0, 0))
    r_in, R = ring_m[0] * ppm, ring_m[1] * ppm
    h, w = bgr.shape[:2]
    yy, xx = np.mgrid[:h, :w]
    d = np.hypot(xx - C[0], yy - C[1])
    inside = d < R * 1.04
    c = vz.colour_image(bgr, weights_rgb)
    band, field = (d > r_in) & (d < R), (d > R * 1.06) & (d < R * 1.2)
    if band.any() and field.any() and c[band].mean() < c[field].mean():
        c = -c                                       # the marked ring is flattened crop: here that is the darker
    raw = vz.threshold(c, inside)
    bright = bgr.astype(np.float32).mean(axis=2)
    tracks, loose = [], []
    for t in tramlines:
        line = (trace.to_px(f, t["points"][0]), trace.to_px(f, t["points"][-1]))
        tr = vz.find_tracks(c, line, C, R, ppm)
        if tr is None:                               # not seen: the usual pair, either side of the marked line
            a, b = np.asarray(line[0]), np.asarray(line[1])
            u = (b - a) / np.linalg.norm(b - a)
            n = np.array([-u[1], u[0]])
            tr = [(a + n * s * 0.9 * ppm, b + n * s * 0.9 * ppm) for s in (-1, 1)]
            loose += tr
        tracks += tr
    flat, left = without_specks(raw, ppm)
    flat = vz.thin_crop(raw, flat, bright, inside, tracks, loose, ppm)[0]
    second = second_map(flat, bright, inside, ppm)
    also = [] if second is None else [Look(second, c, bright, inside, tracks, f, name="brightness map")]
    return Look(flat, c, bright, inside, tracks, f, left_out=left, name="colour map", also=also)


def second_map(flat, bright, inside, ppm):
    """The photo split on brightness against the standing crop close by (vectorise.crop_levels, which reads the first map
    for where clear crop of either kind lies), or None where brightness does not tell them apart."""
    got = vz.crop_levels(flat, bright, inside, ppm)
    if got is None:
        return None
    share = cv2.GaussianBlur(((bright - got[0]) / got[1]).astype(np.float32), (0, 0), BRIGHT_SMOOTH_PX)
    return without_specks(((share > BRIGHT_SHARE) & inside).astype(np.uint8), ppm)[0]


def rims(lk):
    """The map with what is narrower than NARROW_M taken off, and with gaps narrower than that closed, each only if it
    changes anything: where to look for circles whose rims paths break up. Nothing is measured on these; a circle found
    is fitted to the whole map's points."""
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(round(NARROW_M * lk.ppm / 2)) + 1,) * 2)
    out = []
    for op in (cv2.MORPH_OPEN, cv2.MORPH_CLOSE):
        m = cv2.morphologyEx(lk.flat, op, k) * lk.inside.astype(np.uint8)
        if m.any() and (m != lk.flat).sum() >= SPECK_M2 * lk.ppm ** 2:
            out.append(m)
    return out

def without_specks(flat, ppm, min_m2=SPECK_M2):
    """The map without its pieces, flattened or standing, under min_m2, and what was taken out."""
    out = flat.copy()
    n_out, px = 0, 0
    for val in (1, 0):
        _, lab, st, _ = cv2.connectedComponentsWithStats((out == val).astype(np.uint8), 8 if val else 4)
        small = st[:, cv2.CC_STAT_AREA] < min_m2 * ppm * ppm
        small[0] = False
        gone = small[lab]
        n_out, px = n_out + int(small.sum()), px + int(gone.sum())
        out[gone] = 1 - val
    return out, {"pieces": n_out, "area_m2": round(px / ppm ** 2, 2), "smaller_than_m2": min_m2}


def track_mask(shape, tracks, ppm):
    m = np.zeros(shape, np.uint8)
    for a, b in tracks:
        cv2.line(m, *[tuple(int(round(v * 16)) for v in q) for q in (a, b)], 1,
                 max(1, int(round(2 * vz.TRACK_HALF_M * ppm))), cv2.LINE_8, 4)
    return m > 0


def map_edges(flat, hidden, ppm):
    """The map's outlines as edges (Look): each passes between the flattened pixels and the others."""
    out = []
    h, w = flat.shape
    padded = np.pad(flat, 1).astype(float)
    for c in measure.find_contours(padded, 0.5):
        p = c[:-1, ::-1] - 1.0                                          # (x, y), without the first point again
        if len(p) < CONTOUR_M * ppm:
            continue
        ahead = np.roll(p, -3, 0) - np.roll(p, 3, 0)
        n = np.stack([-ahead[:, 1], ahead[:, 0]], 1)
        n /= np.maximum(np.hypot(*n.T), 1e-9)[:, None]
        # which side is flattened is the same all the way round
        q = np.round(p + 0.5 * n).astype(int), np.round(p - 0.5 * n).astype(int)
        on = [flat[np.clip(k[:, 1], 0, h - 1), np.clip(k[:, 0], 0, w - 1)].mean() for k in q]
        if on[0] < on[1]:
            n = -n
        i = np.round(p).astype(int)
        out.append({"points": p, "normals": n, "closed": True,
                    "hidden": hidden[np.clip(i[:, 1], 0, h - 1), np.clip(i[:, 0], 0, w - 1)]})
    return out


# ---------------------------------------------------------------- the detectors, without their habits

_LOCK = threading.Lock()


@contextlib.contextmanager
def without(**instead):
    """Run a detector with functions it calls inside vectorise.py replaced, and put them back."""
    with _LOCK:
        was = {k: getattr(vz, k) for k in instead}
        try:
            for k, v in instead.items():
                setattr(vz, k, v)
            yield
        finally:
            for k, v in was.items():
                setattr(vz, k, v)


def circles_found(lk, seed=0, flat=None):
    """(circles [(cx, cy, r, degrees)], thin rings found as candidates [(cx, cy, r_in, r_out)]), px."""
    cands = []
    rmax = 1.1 * float(np.sqrt(lk.inside.sum() / math.pi))
    with without(concentric_edges=lambda *a, **k: []):
        found = vz.find_circles(lk.flat if flat is None else flat, lk.ppm, rmax, seed, rings=cands)
    return found, cands


def paths_found(c, flat, painted, ppm, inside):
    """thin_paths' straight paths [(p, q, width)] as they were seen: no end carried on, none dropped for being alone."""
    as_seen = lambda c, paths, *a, **k: [(np.asarray(p, float), np.asarray(q, float), w) for p, q, w, _ in paths]  # noqa: E731
    with without(extend_ends=as_seen):
        return vz.thin_paths(c, flat, painted, ppm, inside)


def behind(lk, circles):
    """1 on flattened crop between two circles found, one inside the other: a ring that hides what lies across it. The
    disc and path detectors expect to be told of it (a disc sitting on a ring has only half a rim, and a thin ring is no
    set of short paths). It claims nothing about the two circles, whose centres may differ."""
    h, w = lk.flat.shape
    yy, xx = np.mgrid[:h, :w]
    m = np.zeros((h, w), np.uint8)
    cs = sorted(circles, key=lambda c: -c[2])
    for i, (ax, ay, ar, *_) in enumerate(cs):
        for bx, by, br, *_ in cs[i + 1:]:
            if math.hypot(ax - bx, ay - by) + br > ar + 1:
                continue
            band = (np.hypot(xx - ax, yy - ay) < ar) & (np.hypot(xx - bx, yy - by) >= br)
            if band.any() and lk.flat[band].mean() >= BAND_FLAT:
                m[band & (lk.flat == 1)] = 1
            break                                    # only the next circle in
    return m


# ---------------------------------------------------------------- an edge on its own points

def fit_line(P):
    """(middle, unit direction, rms) of the line nearest the points."""
    m = P.mean(0)
    _, s, vt = np.linalg.svd(P - m, full_matrices=False)
    return m, vt[0], float(s[1] / math.sqrt(len(P))) if len(s) > 1 else 0.0


def _round_rms(P, c):
    return float(np.sqrt(((np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]) - c[2]) ** 2).mean()))


def _walk(e, step):
    """(points, unit normals into the flattened crop) along an edge in px, step px apart."""
    k = e["kind"]
    if k in ("circle", "arc"):
        t0, t1 = (0.0, 2 * math.pi) if k == "circle" else (e["t0"], e["t1"])
        n = max(3, int(math.ceil((t1 - t0) * e["r"] / step)))
        t = t0 + (t1 - t0) * (np.arange(n) + 0.5) / n
        u = np.stack([np.cos(t), np.sin(t)], 1)
        return np.array([e["cx"], e["cy"]]) + e["r"] * u, -u if e["in"] else u
    if k == "line":
        p, q = e["p"], e["q"]
        L = max(float(np.hypot(*(q - p))), 1e-9)
        n = max(2, int(math.ceil(L / step)))
        t = (np.arange(n) + 0.5) / n
        return p + t[:, None] * (q - p), np.tile(e["n"], (n, 1))
    return e["pts"], e["nrm"]


def _own_points(lk, e, reach):
    """Which of the map's edge points lie within reach px of edge e and face its way, wheel tracks left out."""
    if lk.tree is None:
        return np.zeros(0, int)
    X, N = _walk(e, max(1.0, 0.1 * lk.ppm))
    d, i = cKDTree(X).query(lk.P, distance_upper_bound=reach)
    ok = np.isfinite(d) & ~lk.H
    j = np.nonzero(ok)[0]
    return j[(lk.N[j] * N[i[j]]).sum(1) >= FACING]


def refit(lk, e, reach_m=NEAR_M, share=0.5):
    """Edge e with its numbers fitted to its own points on the map, if points lie along share of it; else as it was."""
    e = dict(e, points=0, rms=None)
    for _ in range(3):
        j = _own_points(lk, e, reach_m * lk.ppm)
        if len(j) < 8:
            return e
        P = lk.P[j]
        X, _ = _walk(e, lk.ppm * STEP_M)
        if np.isfinite(cKDTree(P).query(X, distance_upper_bound=2 * reach_m * lk.ppm)[0]).mean() < share:
            return e
        if e["kind"] == "line":
            m, u, rms = fit_line(P)
            if u @ (e["q"] - e["p"]) < 0:
                u = -u
            if abs(u @ (e["q"] - e["p"])) < math.cos(math.radians(20)) * np.hypot(*(e["q"] - e["p"])):
                return e
            n = np.array([-u[1], u[0]])
            e = dict(e, p=m + ((e["p"] - m) @ u) * u, q=m + ((e["q"] - m) @ u) * u, n=n if n @ e["n"] > 0 else -n,
                     points=len(P), rms=rms)
        else:
            c = vz.fit_circle(P)
            if not 0.7 * e["r"] < c[2] < 1.4 * e["r"] and e["kind"] == "circle" or not np.isfinite(c).all():
                return e
            old = _walk(e, lk.ppm)[0]
            new = dict(e, cx=float(c[0]), cy=float(c[1]), r=float(c[2]), points=len(P), rms=_round_rms(P, c))
            if e["kind"] == "arc":
                new["t0"], new["t1"] = _angles(old, c[:2], (e["t1"] - e["t0"]) > 0)
            if np.abs(np.hypot(*(old - c[:2]).T) - c[2]).max() > 2 * reach_m * lk.ppm:
                return e                             # swung away from where it was seen
            e = new
    return e


def _angles(P, c, up=True):
    """(t0, t1), t0 < t1: the angles round c that the points, in order along the edge, run over."""
    t = np.unwrap(np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0]))
    a, b = (t[0], t[-1]) if t[-1] >= t[0] else (t[-1], t[0])
    # the walk's points are the middles of its steps: half a step more at each end
    h = 0.5 * (b - a) / max(len(t) - 1, 1)
    return float(a - h), float(min(b + h, a - h + 2 * math.pi))


def circle(cx, cy, r, inwards):
    return {"kind": "circle", "cx": float(cx), "cy": float(cy), "r": float(r), "in": bool(inwards)}


def arc(cx, cy, r, t0, t1, inwards):
    if t1 - t0 >= 2 * math.pi - 1e-6:
        return circle(cx, cy, r, inwards)
    return {"kind": "arc", "cx": float(cx), "cy": float(cy), "r": float(r), "t0": float(t0), "t1": float(t1), "in": bool(inwards)}


def line(p, q, n):
    p, q = np.asarray(p, float), np.asarray(q, float)
    u = (q - p) / max(float(np.hypot(*(q - p))), 1e-9)
    m = np.array([-u[1], u[0]])
    return {"kind": "line", "p": p, "q": q, "n": m if m @ np.asarray(n) >= 0 else -m}


# ---------------------------------------------------------------- suggestions

class _List:
    def __init__(self, lk):
        self.lk, self.items, self.first = lk, [], 0

    def turn_to(self, lk):
        """What is added from here on comes from this Look."""
        self.lk, self.first = lk, len(self.items)

    def add(self, e, detector, source, part_of=None):
        self.items.append(dict(e, look=self.lk, detector=detector, source=source, part_of=part_of, mate=None, joins=[]))
        return len(self.items) - 1

    def pair(self, a, b, detector, source, part_of):
        i, j = self.add(a, detector, source, part_of), self.add(b, detector, source, part_of)
        self.items[i]["mate"], self.items[j]["mate"] = j, i
        return i


def _whole_circles(out, found, detector, source="the map's edge points"):
    """A circle found, facing the way its points do, or both ways where they do both."""
    lk = out.lk
    for cx, cy, r, *_ in found:
        n = [len(_own_points(lk, circle(cx, cy, r, w), NEAR_M * lk.ppm)) for w in (True, False)]
        for w, k in zip((True, False), n):
            if k and k >= BOTH_SIDES * sum(n):
                out.add(refit(lk, circle(cx, cy, r, w)), detector, source)


def _thin_rings(out, found, cands):
    """Thin rings as the stretches that show, each stretch as two edges fitted apart."""
    lk = out.lk
    for ring in vz.thin_ring_pairs(lk.flat, found, [], lk.ppm, cands):
        runs = []
        for cx, cy, ri, ro, t0, t1 in vz.ring_arcs(lk.flat, ring, lk.ppm):
            if runs and abs(runs[-1][1] - t0) < 1e-6:
                runs[-1][1] = t1
                runs[-1][2].append((ri, ro))
            else:
                runs.append([t0, t1, [(ri, ro)]])
        for t0, t1, rr in runs:
            ri, ro = np.median(rr, axis=0)
            out.pair(refit(lk, arc(*ring[:2], ri, t0, t1, False)), refit(lk, arc(*ring[:2], ro, t0, t1, True)),
                     "thin_ring_pairs, ring_arcs", "the map, along two circles found in its edge points", "ring")


def _parts(lk, p, q, standing):
    """The stretches of a path from p to q (px) that the map shows, if breaks of BREAK_M or more come between them; else []."""
    L = float(np.hypot(*(q - p)))
    t = np.arange(0.0, L, 0.5)
    X = np.round(p + t[:, None] / max(L, 1e-9) * (q - p)).astype(int)
    h, w = lk.flat.shape
    x, y = np.clip(X[:, 0], 0, w - 1), np.clip(X[:, 1], 0, h - 1)
    on = np.r_[False, (lk.flat[y, x] == (0 if standing else 1)) & ~lk.hidden[y, x], False]
    a, b = np.nonzero(on[1:] & ~on[:-1])[0], np.nonzero(~on[1:] & on[:-1])[0]
    runs = []
    for i, j in zip(a, b):
        if runs and t[i] - runs[-1][1] < BREAK_M * lk.ppm:
            runs[-1][1] = t[min(j, len(t) - 1)]
        else:
            runs.append([t[i], t[min(j, len(t) - 1)]])
    runs = [r for r in runs if r[1] - r[0] >= PIECE_M * lk.ppm]
    return [(p + r[0] / L * (q - p), p + r[1] / L * (q - p)) for r in runs] if len(runs) > 1 else []


def _paths(out, paths, detector, source, standing=False):
    """Each path as its two sides, each fitted to its own points, so that its width can differ from end to end. One the
    detector carried across a break in the map is offered as its parts too."""
    lk = out.lk

    def sides(p, q, w):
        u = (q - p) / max(float(np.hypot(*(q - p))), 1e-9)
        n = np.array([-u[1], u[0]])
        reach = min(NEAR_M, 0.45 * w / lk.ppm + 0.1)
        return [refit(lk, line(p + s * n * w / 2, q + s * n * w / 2, s * n if standing else -s * n), reach) for s in (1, -1)]
    name = "standing path" if standing else "path"
    for p, q, w in paths:
        i = out.pair(*sides(p, q, w), detector, source, name)
        for a, b in _parts(lk, p, q, standing):
            j = out.pair(*sides(a, b, w), detector, source + ", up to a break in it", name)
            for k in (0, 1):
                out.items[i + k]["joins"].append(j + k)


def _curves(out, curves):
    lk = out.lk
    for cx, cy, r, t0, t1, w in curves:
        out.pair(refit(lk, arc(cx, cy, r - w / 2, t0, t1, False)), refit(lk, arc(cx, cy, r + w / 2, t0, t1, True)),
                 "thin_curves", "the colour map: a thin bright line in standing crop", "path")


def _outlines(out):
    """Every outline as a free curve, its straight pieces (outline_edges) as lines, and pieces next to each other that
    bend as one as an arc."""
    lk, ppm = out.lk, out.lk.ppm
    for e in lk.edges:
        P, N, H = e["points"], e["normals"], e["hidden"]
        out.add({"kind": "curve", "pts": P, "nrm": N, "closed": e["closed"], "points": len(P), "rms": 0.0}, "outline_edges",
                "the map's outline")
        pieces, at = [], 0
        cut = vz.outline_edges(P, ppm, [])
        start = int(np.argmin(np.hypot(*(P - cut[0]["pts"][0]).T)))
        for c in cut:
            n = len(c["pts"])
            pieces.append(np.arange(start + at, start + at + n) % len(P))
            at += n - 1
        # crop under a wheel track is unknown: the map's edge there is the track's as often as the crop's
        seen = [ix[~H[ix]] for ix in pieces]
        far = lambda ix: float(np.hypot(*(P[ix[-1]] - P[ix[0]]))) if len(ix) > 1 else 0.0  # noqa: E731
        for ix in seen:
            if len(ix) < 5 or far(ix) < PIECE_M * ppm:
                continue
            # a corner is rounded in the map: the last 0.2 m either end is left out of the fit, not of the line
            k = int(round(0.2 * ppm))
            mid = ix[k:-k] if len(ix) > 4 * k + 5 else ix
            m, u, rms = fit_line(P[mid])
            t = (P[ix] - m) @ u
            out.add(dict(line(m + t.min() * u, m + t.max() * u, N[mid].mean(0)), points=len(mid), rms=rms), "outline_edges",
                    "a straight piece of the map's outline")
        for ix in _runs(P, seen, lambda q: _straight(q, ppm), 2):   # one alone is offered above
            m, u, rms = fit_line(P[ix])
            t = (P[ix] - m) @ u
            out.add(dict(line(m + t.min() * u, m + t.max() * u, N[ix].mean(0)), points=len(ix), rms=rms), "outline_edges",
                    "pieces of the map's outline that run nearly straight as one")
        for ix in _runs(P, seen, lambda q: _round(q, ppm)):
            c = vz.fit_circle(P[ix])
            inwards = float(((np.asarray(c[:2]) - P[ix]) * N[ix]).sum(1).mean()) > 0
            t0, t1 = _angles(P[ix], c[:2])
            out.add(dict(arc(*c, t0, t1, inwards), points=len(ix), rms=_round_rms(P[ix], c)), "outline_edges",
                    "pieces of the map's outline that bend as one")


def _straight(q, ppm):
    """Whether points lie on one line, as closely as pieces must lie on one circle to be offered as an arc."""
    m, u, rms = fit_line(q)
    off = (q - m) @ np.array([-u[1], u[0]])
    return rms <= ARC_RMS_M * ppm and np.abs(off).max() <= NEAR_M * ppm and np.ptp((q - m) @ u) >= PIECE_M * ppm


def _round(q, ppm):
    c = vz.fit_circle(q)
    if not ARC_R_M[0] * ppm <= c[2] <= ARC_R_M[1] * ppm or _round_rms(q, c) > ARC_RMS_M * ppm:
        return False
    if np.abs(np.hypot(*(q - c[:2]).T) - c[2]).max() > NEAR_M * ppm:
        return False
    t0, t1 = _angles(q, c[:2])
    return c[2] * (1 - math.cos(min(math.pi, (t1 - t0) / 2))) >= ARC_SAG_M * ppm


def _runs(P, pieces, fits, least=1):
    """Runs of least or more of an outline's pieces, next to each other round it, whose points together pass fits, as long
    as each can be: [point numbers]."""
    n = len(pieces)

    def ok(ix):
        return len(ix) >= 8 and fits(P[ix[::max(1, len(ix) // 150)]])
    out, reach = [], -1
    for i in range(n):
        last = None
        k = i
        while k < i + n:
            ix = np.concatenate([pieces[j % n] for j in range(i, k + 1)])
            if ok(ix):
                last = (k, ix)
            elif len(ix) >= 8 and (last is not None or k > i + 2):
                break
            k += 1
        if last and last[0] - i + 1 < least:
            continue
        if last and last[0] > reach:                 # else it is inside the run before
            reach = last[0]
            out.append(last[1])
            if last[0] >= i + n - 1:
                break
    return out


def _joined(out):
    """Lines in line with one another, facing the same way, offered as one as well, and arcs on one circle likewise.
    The stretch between is not filled: it is measured like the rest, and listed as unseen where nothing shows."""
    lk, ppm = out.lk, out.lk.ppm
    items = list(enumerate(out.items))[out.first:]
    lines = [(i, e) for i, e in items if e["kind"] == "line" and not e["joins"]]
    length = lambda e: float(np.hypot(*(e["q"] - e["p"])))  # noqa: E731
    lines.sort(key=lambda t: -length(t[1]))
    done = set()
    for i, e in lines:
        if length(e) < 2 * PIECE_M * ppm:
            break
        u = (e["q"] - e["p"]) / length(e)
        n = np.array([-u[1], u[0]])
        group = []
        for j, g in lines:
            if g["detector"] != e["detector"] or g["part_of"] != e["part_of"] or g["n"] @ e["n"] < math.cos(math.radians(JOIN_DEG)):
                continue
            if max(abs((g["p"] - e["p"]) @ n), abs((g["q"] - e["p"]) @ n)) <= JOIN_OFF_M * ppm:
                group.append((*sorted(((g["p"] - e["p"]) @ u, (g["q"] - e["p"]) @ u)), j))
        group.sort()
        at = next(a for a, g in enumerate(group) if g[2] == i)
        for gap in JOIN_GAPS_M:
            lo = hi = at
            begin, end = group[at][:2]
            while hi + 1 < len(group) and group[hi + 1][0] - end <= gap * ppm:
                hi += 1
                end = max(end, group[hi][1])
            while lo > 0 and begin - max(g[1] for g in group[:lo]) <= gap * ppm:
                lo -= 1
                begin = min(begin, group[lo][0])
            ids = tuple(sorted(g[2] for g in group[lo:hi + 1]))
            if len(ids) < 2 or ids in done:
                continue
            done.add(ids)
            k = out.add(refit(lk, line(e["p"] + begin * u, e["p"] + end * u, e["n"]), share=0.1), e["detector"],
                        e["source"] + ", in line", e["part_of"])
            out.items[k]["joins"] = list(ids)
    arcs = sorted(((i, e) for i, e in items if e["kind"] == "arc" and e["detector"] == "outline_edges"),
                  key=lambda t: -(t[1]["t1"] - t[1]["t0"]) * t[1]["r"])
    pts = {i: _walk(e, 0.5 * ppm)[0] for i, e in arcs}
    done = set()
    for i, e in arcs:
        c, group = (e["cx"], e["cy"], e["r"]), [i]
        for _ in range(2):                           # once about its own circle, once about all of theirs
            group = [j for j, g in arcs if g["in"] == e["in"]
                     and np.abs(np.hypot(*(pts[j] - c[:2]).T) - c[2]).max() <= JOIN_OFF_M * ppm]
            if i not in group:
                break
            c = vz.fit_circle(np.concatenate([pts[j] for j in group]))
        if i not in group or len(group) < 2 or not np.isfinite(c).all():
            continue
        spans = {j: _angles(pts[j], c[:2]) for j in group}
        for gap in (*(g * ppm / c[2] for g in JOIN_GAPS_M), 2 * math.pi):
            (t0, t1), ids = spans[i], [i]
            more = True
            while more and t1 - t0 < 2 * math.pi:    # take on whatever starts within the gap of either end
                more = False
                for j in group:
                    if j in ids:
                        continue
                    a0, a1 = spans[j]
                    up, down = (a0 - t0) % (2 * math.pi), (t1 - a1) % (2 * math.pi)
                    if up <= t1 - t0 + gap:
                        t1 = max(t1, t0 + up + a1 - a0)
                    elif down <= t1 - t0 + gap:
                        t0 = min(t0, t1 - down - (a1 - a0))
                    else:
                        continue
                    ids.append(j)
                    more = True
            key = tuple(sorted(ids))
            if len(ids) < 2 or key in done:
                continue
            done.add(key)
            whole = arc(*c, t0, t1, e["in"]) if t1 - t0 < 2 * math.pi - 4 * STEP_M * ppm / c[2] else circle(*c, e["in"])
            k = out.add(refit(lk, whole, share=0.1), "outline_edges", "pieces of the map's outline on one circle")
            out.items[k]["joins"] = list(key)


def shown(lk, e):
    """(length px, share seen, [(from, to, why)] px along it): where the map has an edge along e, facing its way."""
    X, N = _walk(e, STEP_M * lk.ppm)
    if e["kind"] == "curve":
        d = np.hypot(*(np.roll(X, -1, 0) - X).T)
        ends = np.r_[0, np.cumsum(d)]
    else:
        L = float(np.hypot(*(e["q"] - e["p"]))) if e["kind"] == "line" else \
            e["r"] * (2 * math.pi if e["kind"] == "circle" else e["t1"] - e["t0"])
        ends = np.linspace(0, L, len(X) + 1)
    h, w = lk.flat.shape
    j = np.round(X).astype(int)
    ok = (j[:, 0] >= 0) & (j[:, 0] < w) & (j[:, 1] >= 0) & (j[:, 1] < h)
    jx, jy = np.clip(j[:, 0], 0, w - 1), np.clip(j[:, 1], 0, h - 1)
    outside, track = ~(ok & lk.inside[jy, jx]), lk.hidden[jy, jx]
    seen = np.zeros(len(X), bool)
    if lk.tree is not None:
        near = lk.tree.query(X, k=8, distance_upper_bound=NEAR_M * lk.ppm)
        for k in range(8):
            got = np.isfinite(near[0][:, k])
            i = np.where(got, near[1][:, k], 0)
            seen |= got & ~lk.H[i] & ((lk.N[i] * N).sum(1) >= FACING)
    # seen under a track or beyond the edge of what was looked at is not seen
    why = np.where(outside, 1, np.where(track, 2, np.where(seen, 0, 3)))
    names = {1: WHY_OUTSIDE, 2: WHY_TRACK, 3: WHY_NOTHING}
    cuts = np.r_[0, np.nonzero(np.diff(why))[0] + 1, len(why)]
    gaps = [(float(ends[a]), float(ends[b]), names[int(why[a])]) for a, b in zip(cuts, cuts[1:]) if why[a]]
    total = float(ends[-1])
    return total, 1 - sum(b - a for a, b, _ in gaps) / max(total, 1e-9), gaps


def _left(p, q, n):
    """Whether n (px frame, y down) points left of p to q as seen from above."""
    d = q - p
    return bool(-(d[0] * n[1] - d[1] * n[0]) > 0)


def _plain(e, k):
    """An edge in px as a proposal in metres."""
    lk = e["look"]
    ppm = lk.ppm
    nr = lambda v: round(float(v), 4)  # noqa: E731
    L, share, gaps = shown(lk, e)
    out = {"id": f"p{k + 1:04d}", "kind": e["kind"]}
    if e["kind"] in ("circle", "arc"):
        x, y = lk.to_m((e["cx"], e["cy"]))
        out.update(cx=nr(x), cy=nr(y), r=nr(e["r"] / ppm))
        if e["kind"] == "arc":                       # anticlockwise seen from above is clockwise in px, y down
            a0 = -math.degrees(e["t1"]) % 360
            out.update(a0=nr(a0), a1=nr(a0 + math.degrees(e["t1"] - e["t0"])))
        gaps = [(L - b, L - a, w) for a, b, w in gaps[::-1]]
        out["flattened_on"] = "inside" if e["in"] else "outside"
    elif e["kind"] == "line":
        (x0, y0), (x1, y1) = lk.to_m(e["p"]), lk.to_m(e["q"])
        out.update(x0=nr(x0), y0=nr(y0), x1=nr(x1), y1=nr(y1), flattened_on="left" if _left(e["p"], e["q"], e["n"]) else "right")
    else:
        P = e["pts"]
        keep = cv2.approxPolyDP(P.astype(np.float32).reshape(-1, 1, 2), 0.05 * ppm, bool(e["closed"]))[:, 0, :]
        out.update(points=[[nr(x), nr(y)] for x, y in lk.to_m(keep)], closed=bool(e["closed"]))
        ahead = np.roll(P, -1, 0)
        side = np.median([_left(p, q, n) for p, q, n in zip(P[::5], ahead[::5], e["nrm"][::5])])
        out["flattened_on"] = "left" if side > 0.5 else "right"
    rms = e.get("rms")
    out.update(detector=e["detector"],
               evidence={"map": lk.name, "from": e["source"], "points": int(e.get("points") or 0), "rms_m": None if rms is None else nr(rms / ppm)},
               length_m=round(L / ppm, 3), seen=round(max(0.0, share), 3),
               unseen=[{"from": round(a / ppm, 2), "to": round(b / ppm, 2), "why": w} for a, b, w in gaps],
               part_of=e["part_of"], joins=[f"p{j + 1:04d}" for j in e["joins"]])
    out["with"] = None if e["mate"] is None else f"p{e['mate'] + 1:04d}"
    return out


def propose(lk, seed=0):
    """Every suggestion the kept detectors make about a Look, in the format above."""
    out = _List(lk)
    for one in [lk, *lk.also]:
        out.turn_to(one)
        _suggest(out, seed, one is ([lk, *lk.also][-1]))
    f = lk.frame
    return {"format": FORMAT, "version": VERSION, "coordinates": COORDINATES,
            "frame": {k: float(f[k]) for k in ("cx", "cy", "s", "work")}, "seed": seed,
            "proposals": [_plain(e, k) for k, e in enumerate(out.items)],
            "left_out": lk.left_out, "habits": HABITS}


def _suggest(out, seed, look_for_rims=True):
    """Run every detector on one Look; circles with narrow crop left out (rims(), slow) only where asked."""
    lk = out.lk
    none = np.zeros_like(lk.flat)
    found, cands = circles_found(lk, seed)
    _whole_circles(out, found, "find_circles")
    _thin_rings(out, found, cands)
    for m in rims(lk) if look_for_rims else []:
        new = [c for c in circles_found(lk, seed, m)[0] if not any(math.dist(c[:3], g[:3]) < 0.02 * lk.ppm for g in found)]
        _whole_circles(out, new, "find_circles", "the map's edge points, narrow crop or narrow gaps left out")
    rings = behind(lk, found)
    # discs are looked for with nothing explained yet, and again knowing which crop a ring may hide
    for name in ("large_discs", "small_discs"):
        got = []
        for painted in [none] + ([rings] if rings.any() else []):
            more = vz.large_discs(lk.flat, painted, lk.ppm, lk.inside, seed=seed) if name == "large_discs" else \
                vz.small_discs(lk.flat, painted, lk.ppm, lk.inside, tracks=lk.tracks)
            got += [d for d in more if not any(math.dist(d, g) < 0.02 * lk.ppm for g in got)]   # the same answer twice
        for d in got:
            out.add(circle(*d, True), name, "the largest disc of flattened crop that fits, and the map's edge about it")
    inside = lk.inside.astype(np.uint8)
    _paths(out, paths_found(lk.colour, lk.flat, rings, lk.ppm, inside), "thin_paths", "the map's flattened crop, thinned to its middle")
    over = ((lk.flat == 0) & lk.inside).astype(np.uint8)
    _paths(out, paths_found(-lk.colour, over, none, lk.ppm, inside), "thin_paths, map turned over",
           "the map turned over: standing crop, thinned to its middle", standing=True)
    _curves(out, vz.thin_curves(lk.colour, lk.flat, none, lk.ppm, lk.inside, lk.tracks, seed=seed))
    _outlines(out)
    _joined(out)


def points_along(p, step=STEP_M):
    """(points (n, 2), unit normals into the flattened crop) along a proposal, in metres."""
    if p["kind"] in ("circle", "arc"):
        a0, a1 = (0.0, 360.0) if p["kind"] == "circle" else (p["a0"], p["a1"])
        n = max(3, int(math.ceil(math.radians(a1 - a0) * p["r"] / step)))
        t = np.radians(a0 + (a1 - a0) * (np.arange(n) + 0.5) / n)
        u = np.stack([np.cos(t), np.sin(t)], 1)
        return np.array([p["cx"], p["cy"]]) + p["r"] * u, -u if p["flattened_on"] == "inside" else u
    P = np.array([[p["x0"], p["y0"]], [p["x1"], p["y1"]]] if p["kind"] == "line" else p["points"], float)
    if p["kind"] == "curve" and p["closed"]:
        P = np.vstack([P, P[:1]])
    X, N = [], []
    for a, b in zip(P, P[1:]):
        L = float(np.hypot(*(b - a)))
        if L < 1e-9:
            continue
        n = max(1, int(math.ceil(L / step)))
        u = (b - a) / L
        X.append(a + ((np.arange(n) + 0.5) / n)[:, None] * (b - a))
        N.append(np.tile([-u[1], u[0]] if p["flattened_on"] == "left" else [u[1], -u[0]], (n, 1)))
    return np.concatenate(X), np.concatenate(N)


NUMBERS = {"circle": ("cx", "cy", "r"), "arc": ("cx", "cy", "r", "a0", "a1"), "line": ("x0", "y0", "x1", "y1"), "curve": ()}


def problems(doc):
    """What is wrong with a proposals document, as sentences; [] if nothing."""
    out = []
    if doc.get("format") != FORMAT or doc.get("version") != VERSION:
        out.append("not a proposals document of this version")
    ids = [p.get("id") for p in doc.get("proposals", [])]
    if len(set(ids)) != len(ids):
        out.append("two proposals share an id")
    by = dict(zip(ids, doc.get("proposals", [])))
    for i, p in by.items():
        if p.get("kind") not in KINDS:
            out.append(f"{i}: unknown kind {p.get('kind')!r}")
            continue
        bad = [k for k in NUMBERS[p["kind"]] if not isinstance(p.get(k), (int, float)) or not math.isfinite(p[k])]
        if bad:
            out.append(f"{i}: no number for {', '.join(bad)}")
        if p["kind"] == "arc" and not bad and not p["a0"] < p["a1"] <= p["a0"] + 360.001:
            out.append(f"{i}: angles out of order")
        if p["kind"] == "curve" and len(p.get("points") or []) < 2:
            out.append(f"{i}: a curve of fewer than two points")
        if p.get("flattened_on") not in (("inside", "outside") if p["kind"] in ("circle", "arc") else ("left", "right")):
            out.append(f"{i}: which side is flattened is not said")
        if not p.get("detector") or not (p.get("evidence") or {}).get("from"):
            out.append(f"{i}: does not say what suggested it")
        if p.get("with") is not None and (by.get(p["with"]) or {}).get("with") != i:
            out.append(f"{i}: its other edge does not name it back")
        out += [f"{i}: joins {j}, which is not there" for j in p.get("joins", []) if j not in by]
    return out
