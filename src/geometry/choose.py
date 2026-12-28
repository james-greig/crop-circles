"""Choose how many shapes there are, and of what kind, from the measured edges of one photo: step 5 of docs/phase-3-plan.md
(2.2 and 2.4).

    from geometry import choose
    doc = choose.choose(edges, {"H": ..., "lens": ..., "frame": ...}, proposals, m, field)

edges, camera, proposals   as fit.fit takes them: the measured edges, the fixed correction, and propose.py's suggestions
m                          the map the edges were found with (cropmap.crop_map): where the crop could be read at all, and the
                           wheel tracks
field                      the same three things for the open field round the formation (field_of()), or None. The price is set there

How it is scored. An edge nobody laid out could run anywhere near where a shape says it does. So a shape is worth, every OUTLINE_M of
the edge it explains, how much nearer to it the points lie than that: the log of how likely they are if the shape is there, over how likely if a free
outline could pass anywhere within fit.START_M. It pays

  - the price of each number it needs, the same for every number of every kind of shape: a circle needs 3, a line 4 (its place, its
    direction and its two ends) and an arc 5. Where an edge departs from its circle or arc in a way that can be told in numbers (a wave, a
    bend), it may be, two numbers a wave and one a bend, at the same price. So an edge built oval is not worth less for being so: it pays for
    two more numbers, and is no looser for it. It is still called a circle, and fit.py says how it departs;
  - for any stretch where it says there is an edge and the readable crop shows none. Where that goes on for SPLIT_M it is not one
    shape but two, each with numbers of its own. Crop nobody can read costs nothing, and is listed as unseen; so is a stretch flattened on both
    sides, as where a path crosses. But two pieces in line either side of more than HIDDEN_M of that are not made one: to call them so would be to
    pay them for lining up.

The list of shapes with the best total is looked for by adding, removing and exchanging. Pieces and joined shapes, lines and arcs, arcs and whole
circles stand in the list side by side, so exchanging them is splitting, merging and changing kind. Every line and gentle arc that is chosen is also
offered cut in two lines where its own points break best (cut_in_two), as nothing else suggests that where two paths meet and no gap shows. The two pay
for all their numbers. Where one arc is chosen, but the two lines follow the points about as well and lose only by needing more numbers (CUT_TIE), both readings are said.

The price. The same search is run on the open field, where nothing was laid out. The price is set so that nothing it finds there would be
accepted, and never under PRICE_LEAST. Trampled crop in the field counts: the photo cannot tell it from design. A wheel track is flattened crop of known
cause: a line along one, marked or seen in the field, is neither chance nor design. It does not set the price, and it is listed as undecided.

What is never used, because nothing here can see it: whether shapes share a centre, a radius or an axis, are evenly spaced, or have round
numbers; and how many others there are. Each shape's score is worked out from its own points and its own numbers, and two shapes meet
only where they want the same stretch of edge. How far an edge departs from the shape accepted for it is always said (fit.py), whatever it is called.

What comes out: {"accepted": [ids], "undecided": [...], "rejected": [...], "shapes": fit.fit's document for the accepted ones, "undecided_shapes": the
same for the undecided, "outlines": every stretch of measured edge that no accepted shape explains, "flattened, origin unknown", "price": ...}. An accepted
shape says how much worse the best reading without it is ("margin", in numbers at this photo's price), and which other readings come within a near tie of it ("alternatives").

"photo" says whether the photo is of the kind this chooser was found to read rightly (kind_of). It changes nothing that is chosen: whoever uses the shapes
must look at it. Where "in_range" is false they are not to be drawn as measured shapes (docs/notes/which-photos-2026-12.md).

Needs numpy; field_of() needs the tracing environment (README.md).
"""

import math
import sys
import threading
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from geometry import fit  # noqa: E402

NAME, VERSION = "src/geometry/choose.py", 3
FORMAT = "crop-circles chosen shapes"
NUMBERS = {"circle": 3, "line": 4, "arc": 5}    # what each kind of shape needs to be told: its place, its size and its ends

OUTLINE_M = 0.5         # an edge can stray, and so says something new, this often along it
STRAY_M = 2 * fit.START_M / math.sqrt(2 * math.pi * math.e)     # points anywhere within START_M are as spread as a bell curve this wide (sd)
PRICE_LEAST = 3.0       # the least a number costs (natural logs). A point 1 cm sure is worth about this much: ln(STRAY_M / 1 cm) = 3.2
PRICE_OVER = 1.05       # ... and this much over the best that the open field offers
EMPTY = 3.0             # what each OUTLINE_M of readable crop without the edge takes off
SPLIT_M = 1.0           # readable crop with no edge for this long: two shapes, not one
HIDDEN_M = 5.0          # a stretch nobody can see, longer than this: a line or an arc is not carried across it, though what lies either side may line
                        # up. That it could be one is said ("joined"), and earns nothing
STOP_M = 0.3            # ... nor across a shorter one, where this much readable crop beside it shows that the edge had stopped
CIRCLE_SEEN = 0.5       # ... and neither is a circle with less than this share of its length seen
GAP_LEAST_M = 0.4       # a gap shorter than this is only a corner or the next point, and costs nothing
BESIDE_M = 0.25         # an edge can be read only where the crop this far either side of it can
WALK_M = 0.1            # a gap is walked at this step
SAME_M = 0.01           # two shapes whose numbers all agree this nearly are the same one
TIE = 0.75              # another reading is a near tie when it costs at most this many numbers more. (An arc can always stand for a line: for one)
TIE_APART_M = 0.05      # ... and lies this far from the first one somewhere, or is of another kind: otherwise it is the same reading
CUT_TIE = 3.0           # one arc is said to be perhaps two lines where they cost at most this many numbers more: what two lines (8) need over a plain arc (5)
CUT_SWEEP_DEG = 60.0    # an arc that turns less than this may be two lines instead
PIECE_M = 1.0           # leftover edge at least this long is offered to the search as shapes of its own
BEND_M = (0.08, 0.2)    # ... cut where it leaves a straight line by this much
ROUNDS = 4              # of offering leftovers and searching again
TRACK_NEAR_M = 1.5      # a line this near a wheel track or a line across the whole field ...
TRACK_DEG = 2.0         # ... and this nearly along it (cropmap.TRACK_TURN_DEG) runs along it
TRACK_BOW_M = 0.3       # an arc that bows less than this is as good as a line there
TRACK_LEAST_M = 8.0     # in the open field a line this long, along the tramlines' way, is a wheel track, wherever it lies
RANGE_FIELD_M2 = 1000.0 # a photo is in range only where at least this much open field was read ...
RANGE_ERROR_M = 0.011   # ... and offers nothing over the least price; where half its edge, by length, is placed at least this surely (one stated error) ...
RANGE_PX_PER_M = 7.5    # ... and all but a tenth of it is shown at this many photo px a metre or more, across the edge
FIELD_REACH = 1.6       # the open field is read this many outer radii out
FIELD_FROM = 1.03       # ... from this many

WHY_TRACK = "it runs along a wheel track"
WHY_JOINED = "it would run through more than can be seen, or where the crop shows no edge"
WHY_PRICE = "it explains too little for its numbers at this photo's price, though enough for the least price"
WHY_BEATEN = "other shapes explain its edge better or for less"
WHY_CUT = "two lines follow these points about as well as the one arc, and lose only by needing more numbers: the photo can hardly tell which it is"
WHY_WORTH = "it explains less than its own numbers cost"


# ---------------------------------------------------------------- what there is to explain

class _Seen:
    """The measured points of a photo and where its crop can be read."""

    def __init__(self, edges, camera, m, field=False, tracks=()):
        self.field = field                                      # the open field: a line the tramlines' way is a track wherever it lies
        self.edges, self.cam = edges, fit.Camera(camera)
        self.pts = fit.Points(edges, self.cam)
        self.ppm = 1 / np.maximum(np.sqrt(np.abs(np.linalg.det(self.pts.J))), 1e-9)       # photo px a metre at each point
        p = np.asarray(m["p_flat"], float)
        self.crop = np.where(np.isfinite(p), p > 0.5, np.nan)
        n = len(self.pts.sd)
        self.metres = np.zeros(n)                               # the length of edge each point stands for
        for k, e in enumerate(edges):
            i = np.nonzero(self.pts.edge == k)[0]
            if len(i) > 1:
                d = fit._hypot(np.diff(np.vstack([self.pts.Q[i], self.pts.Q[i[:1]]]) if e["closed"] else self.pts.Q[i], axis=0))
                self.metres[i] = (d + np.roll(d, 1)) / 2 if e["closed"] else (np.r_[d, 0] + np.r_[0, d]) / 2
        lines = list(m.get("tracks") or []) + list((m.get("info") or {}).get("field_lines") or [])
        self.tracks = [self._metres(np.array([ln[0], ln[-1]], float)) for ln in lines] + list(tracks)

    def _metres(self, px):
        """Corrected image px to the frame's metres."""
        c = self.cam
        return np.stack([((px[:, 0] + 0.5) * c.s - 0.5 - c.cx) / c.work, -((px[:, 1] + 0.5) * c.s - 0.5 - c.cy) / c.work], 1)

    def readable(self, Q):
        return np.isfinite(self.flat(Q))

    def flat(self, Q):
        """1 where the crop at Q (metres) lies flat, 0 where it stands, nan where it cannot be read."""
        c = self.cam
        j = np.round((c.cx + Q[:, 0] * c.work + 0.5) / c.s - 0.5).astype(int)
        i = np.round((c.cy - Q[:, 1] * c.work + 0.5) / c.s - 0.5).astype(int)
        h, w = self.crop.shape
        ok = (i >= 0) & (i < h) & (j >= 0) & (j < w)
        out = np.full(len(Q), np.nan)
        out[ok] = self.crop[i[ok], j[ok]]
        return out

    def along_a_track(self, sh, near_m=TRACK_NEAR_M):
        """Whether a line, or an arc as good as straight, runs along a wheel track. near_m: this near it, or None for anywhere."""
        if sh.closed:
            return False
        P = sh.walk(np.linspace(0, sh.length(), 9))
        u = P[-1] - P[0]
        n = np.array([-u[1], u[0]]) / max(math.hypot(*u), 1e-9)
        if np.abs((P - P[0]) @ n).max() > TRACK_BOW_M:
            return False
        for a, b in self.tracks:
            v = (b - a) / max(math.dist(a, b), 1e-9)
            turn = math.degrees(math.asin(min(1.0, abs(u[0] * v[1] - u[1] * v[0]) / max(math.hypot(*u), 1e-9))))
            off = np.abs((P - a) @ np.array([-v[1], v[0]]))
            if turn <= TRACK_DEG and (near_m is None or np.median(off) <= near_m):
                return True
        return False


def _tellings(f):
    """The ways a shape can be told, cheapest first: [(more numbers than its kind needs, how far each of its points then lies off (px), their variance)].
    Beside the plain shape, the waves of a circle or the bends of an arc are taken in one at a time, the one that helps most first."""
    on = f.w > 0
    r, w, ppm, sd = f.r[on], f.w[on], f.ppm[on], f.sd[on]
    out = [(0, r, f.v[on])]
    if f.given["kind"] == "line" or f.sh.closed and f.seen(on)[0] < fit.WAVES_SEEN:
        return out                                              # a bent line is an arc: that kind is on offer already
    X, n = fit._bends(f)
    X = X[on] * ppm[:, None]
    groups = [[n + 2 * k, n + 2 * k + 1] for k in range((X.shape[1] - n) // 2)] if f.sh.closed else [[k] for k in range(n, X.shape[1])]
    has = list(range(n))
    while groups:
        tries = []
        for g in groups:
            K = X[:, has + g]
            if len(K) < 2 * K.shape[1]:
                continue
            c = np.linalg.lstsq(K * np.sqrt(w)[:, None], r * np.sqrt(w), rcond=1e-6)[0]
            left = r - K @ c
            tries.append((float((w * left ** 2).sum()), g, left))
        if not tries:
            break
        _, g, left = min(tries, key=lambda t: t[0])
        groups.remove(g)
        has += g
        out.append((len(has) - n, left, sd ** 2 + fit._spread(left, sd) ** 2))
    return out


class _Shape:
    """One shape that might be accepted, fitted to its own points: what it saves at each of them, and what it pays."""

    def __init__(self, seen, f, source):
        self.f, self.kind, self.source = f, f.given["kind"], source
        on = f.w > 0
        self.at = f.near[on]
        m, stray = seen.metres[self.at] / OUTLINE_M, STRAY_M * f.ppm[on]
        self.told = [(NUMBERS[self.kind] + more, np.maximum(m * (np.log(stray / np.sqrt(v)) - (r ** 2 / v - 1) / 2), 0.0)) for more, r, v in _tellings(f)]
        self.empty_m = 0.0                                      # readable crop along it that shows no edge
        self.joined = False                                     # it runs through more than can be seen: said, and never accepted
        self.track = seen.along_a_track(f.sh, None if seen.field else TRACK_NEAR_M)
        self.set(PRICE_LEAST)

    @property
    def aside(self):
        """Never accepted, whatever it is worth."""
        return self.track or self.joined

    def set(self, price):
        """Tell it in the way that is worth most at this price."""
        self.numbers, self.saves = max(self.told, key=lambda t: t[1].sum() - price * t[0])
        self.worth = float(self.saves.sum())

    def pays(self, price):
        return price * self.numbers + self.empty_m / OUTLINE_M * EMPTY

    def bears(self):
        """The highest price at which it is still worth its numbers, alone."""
        return max((float(v.sum()) - self.empty_m / OUTLINE_M * EMPTY) / n for n, v in self.told)

    def start(self, name):
        return dict(_numbers(self.f.sh, self.kind), id=name, kind=self.kind, flattened_on=self.f.given["flattened_on"])


def _numbers(sh, kind):
    n = sh.numbers()
    return {k: n[k] for k in {"circle": ("cx", "cy", "r"), "arc": ("cx", "cy", "r", "a0", "a1"), "line": ("x0", "y0", "x1", "y1")}[kind]}


# ---------------------------------------------------------------- from a suggestion to shapes that say only what is seen

def _between(seen, f, a, b):
    """What the crop shows between a and b along a shape, where no edge was measured: (metres that show there is none, metres that hide it).
    None: it stands on both sides, or the wrong one. Hidden: it cannot be read, or lies flat on both sides, as where a path crosses. What is
    left shows the edge, though no point was measured on it."""
    if b - a < GAP_LEAST_M:
        return 0.0, 0.0
    s = np.arange(a + WALK_M / 2, b, WALK_M)
    P = f.sh.walk(s)
    d = f.sh.walk(s + 0.01) - f.sh.walk(s - 0.01)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(fit._hypot(d), 1e-12)[:, None]
    n *= 1.0 if f.given["flattened_on"] in ("left", "inside") else -1.0             # into its flattened crop; an arc is walked anticlockwise
    own, other = seen.flat(P + BESIDE_M * n), seen.flat(P - BESIDE_M * n)
    hidden = np.isnan(own) | np.isnan(other) | np.isnan(seen.flat(P)) | (own == 1) & (other == 1)
    return float((~hidden & (own == 0)).sum()) * WALK_M, float(hidden.sum()) * WALK_M


def _runs(seen, f):
    """The stretches of a fitted shape that stand as one: ([(from, to, metres of empty crop inside)], whether it is whole, whether it might
    still be one). Cut wherever readable crop shows no edge for SPLIT_M, or HIDDEN_M cannot be seen. A closed shape with no
    such stretch is one run, (0, its length)."""
    share, spans = f.seen(f.w > 0)
    L = f.sh.length()
    if not spans:
        return [], False, False
    gaps = [(a[1], b[0]) for a, b in zip(spans, spans[1:])]
    if f.sh.closed:
        gaps.append((spans[-1][1], spans[0][0] + L))
    between = [_between(seen, f, a, b) for a, b in gaps]
    empty = [e for e, _ in between]
    far = HIDDEN_M if not f.sh.closed or share < CIRCLE_SEEN else math.inf
    cuts = [e >= SPLIT_M or h > far or (not f.sh.closed and h >= SPLIT_M and e >= STOP_M) for e, h in between]
    # said as one all the same: what only a hidden stretch parts, and a circle that is mostly there
    one = any(cuts) and (share >= CIRCLE_SEEN if f.sh.closed else all(h > far for c, (_, h) in zip(cuts, between) if c))
    if f.sh.closed:
        if not any(cuts):
            return [(0.0, L, sum(empty))], True, False
        k0 = cuts.index(True) + 1                               # start after a cut, and go round once
        n = len(spans)
        order = [(k0 + k) % n for k in range(n)]
        spans = [(spans[k][0] + (L if k < k0 else 0), spans[k][1] + (L if k < k0 else 0)) for k in order]
        empty, cuts = [empty[k] for k in order], [cuts[k] for k in order]
    out, a, inside = [], spans[0][0], 0.0
    for k, (_, b) in enumerate(spans):
        last = k == len(spans) - 1
        if last or cuts[k]:
            out.append((a, b, inside))
            if not last:
                a, inside = spans[k + 1][0], 0.0
        else:
            inside += empty[k]
    return out, False, one


def _settled(p, seen):
    f = fit._Fit(p, seen.pts)
    f.settle()
    return f if f.why is None else None


def shapes_from(p, seen, least_m, source, deep=0):
    """The shapes a suggestion stands for once it is fitted: itself, or the pieces of it that the crop shows, each fitted again by itself.
    Its ends go where its points do. Pieces shorter than least_m(kind) could never pay for themselves and are not fitted."""
    f = _settled(p, seen)
    if f is None:
        return []
    kind = p["kind"]
    runs, whole, one = _runs(seen, f)
    if whole:
        s = _Shape(seen, f, source)
        s.empty_m = runs[0][2]
        return [s]
    out = []
    if one and deep == 0:
        s = _Shape(seen, f, source)
        s.joined, s.empty_m = True, sum(e for _, _, e in runs)
        out.append(s)
        f = _settled(p, seen)                                   # the pieces are cut from a fit of their own
    to = "arc" if kind == "circle" else kind
    for a, b, empty in runs:
        if b - a < least_m[to]:
            continue
        if kind != "circle" and len(runs) == 1:
            f.sh.ends(a, b)                                     # nothing to split: only its ends are moved to its points
            f.read()
            f.weigh(fit.FACING)
            if (f.w > 0).sum() >= f.least:
                s = _Shape(seen, f, source)
                s.empty_m = empty
                out.append(s)
            continue
        if deep >= 3:
            continue
        if to == "arc":
            r = f.sh.x[2]
            a0 = math.degrees(f.sh.a0 + a / r)
            q = {"cx": f.sh.x[0], "cy": f.sh.x[1], "r": r, "a0": a0, "a1": min(a0 + math.degrees((b - a) / r), a0 + 360)}
        else:
            (x0, y0), (x1, y1) = f.sh.walk(np.array([a, b]))
            q = {"x0": x0, "y0": y0, "x1": x1, "y1": y1}
        out += shapes_from(dict(q, id=p["id"], kind=to, flattened_on=p["flattened_on"]), seen, least_m, source, deep + 1)
    return out


def _other_kinds(s):
    """The same stretch of edge as another kind of shape: a line as the arc its points bend along, a short arc as a line, an arc that goes
    nearly round as a circle."""
    sh, side = s.f.sh, s.f.given["flattened_on"]
    if s.kind == "line":
        q = _bent_line(s)
        return [q] if q else []
    if s.kind != "arc":
        return []
    out, sweep = [], math.degrees(sh.a1 - sh.a0)
    if sweep < CUT_SWEEP_DEG:
        (x0, y0), (x1, y1) = sh.walk(np.array([0.0, sh.length()]))      # anticlockwise: the centre is on the left
        out.append({"kind": "line", "x0": x0, "y0": y0, "x1": x1, "y1": y1, "flattened_on": "left" if side == "inside" else "right"})
    if sweep > 200:
        out.append({"kind": "circle", "cx": sh.x[0], "cy": sh.x[1], "r": sh.x[2], "flattened_on": side})
    return out


def _bent_line(s):
    """The arc that fits a line's own points best, to start from: a line bent by as much as its points are."""
    f = s.f
    on = f.w > 0
    t, L = f.along[on] / f.sh.length(), f.sh.length()
    X = np.stack([np.ones_like(t), t, 4 * t * (1 - t)], 1)
    c = np.linalg.lstsq(X * np.sqrt(f.w[on])[:, None], f.off[on] * np.sqrt(f.w[on]), rcond=None)[0]
    sag = float(c[2])                                           # its middle lies this far to the left of the line between its ends
    if abs(sag) < 1e-4 or L < 1e-6:
        return None
    r = (L ** 2 / 4 + sag ** 2) / (2 * abs(sag))
    if r > 5000 or r < 0.3:
        return None
    _, n = f.sh._axes()
    P = f.sh.walk(np.array([0.0, L]))
    way = -1.0 if sag > 0 else 1.0                              # bowed to the left: its centre is on the right
    c0 = P.mean(0) + n * (sag + way * r)
    a = [math.atan2(*(q - c0)[::-1]) for q in P]
    a0, a1 = (a[0], a[1]) if way > 0 else (a[1], a[0])          # anticlockwise from a0
    a1 = a0 + (a1 - a0) % (2 * math.pi)
    left = f.given["flattened_on"] == "left"
    return {"kind": "arc", "cx": c0[0], "cy": c0[1], "r": r, "a0": math.degrees(a0), "a1": math.degrees(a1),
            "flattened_on": "inside" if left == (way > 0) else "outside"}


def cut_in_two(s, least_m):
    """The two lines, either side of the one place where a line's or a gentle arc's own points break best, to start from: [] where neither part would be
    least_m long. Whether they are worth their numbers is for the search to say."""
    f = s.f
    if s.kind == "circle" or s.kind == "arc" and math.degrees(f.sh.a1 - f.sh.a0) >= CUT_SWEEP_DEG:
        return []
    on = np.nonzero(f.w > 0)[0]
    P0, P1 = f.sh.walk(np.array([0.0, f.sh.length()]))
    L = math.dist(P0, P1)
    if L < 2 * least_m or len(on) < 2 * fit.MIN_POINTS_LINE:
        return []
    u = (P1 - P0) / L
    n = np.array([-u[1], u[0]])
    Q = f.pts.Q[f.near[on]] - P0
    x, y = Q @ u, Q @ n
    i = np.argsort(x, kind="stable")
    x, y, w = x[i], y[i], (f.ppm[on] ** 2 / f.v[on])[i]
    T = np.cumsum(np.stack([w, w * x, w * y, w * x * x, w * x * y, w * y * y], 1), 0)

    def left(A):
        """What straight lines leave unexplained, and the lines (place at x = 0, slope), from these sums."""
        W, X, Y, XX, XY, YY = A.T
        d = np.maximum(W * XX - X * X, 1e-12)
        b = (W * XY - X * Y) / d
        a = (Y - b * X) / W
        return YY - a * Y - b * XY, a, b
    k = np.arange(fit.MIN_POINTS_LINE - 1, len(x) - fit.MIN_POINTS_LINE)       # the last point of the first part
    k = k[(x[k] - x[0] >= least_m) & (x[-1] - x[k + 1] >= least_m)]
    if not len(k):
        return []
    (ra, a, b), (rb, c, d) = left(T[k]), left(T[-1] - T[k])
    q = int((ra + rb).argmin())
    at = lambda xx, p, m: P0 + xx * u + (p + m * xx) * n  # noqa: E731
    out = []
    side = f.given["flattened_on"]
    side = ("left" if side == "inside" else "right") if s.kind == "arc" else side        # an arc is walked anticlockwise
    for xa, xb, p, m in ((x[0], x[k[q]], a[q], b[q]), (x[k[q] + 1], x[-1], c[q], d[q])):
        A, B = at(float(xa), p, m), at(float(xb), p, m)
        out.append({"kind": "line", "x0": A[0], "y0": A[1], "x1": B[0], "y1": B[1], "flattened_on": side})
    return out


def _key(s):
    n = _numbers(s.f.sh, s.kind)
    if s.kind == "arc":                                         # by where it lies, as its centre and radius are loose
        P = s.f.sh.walk(np.array([0.0, 0.5, 1.0]) * s.f.sh.length()).ravel()
    elif s.kind == "line":
        P = [n["x0"], n["y0"], n["x1"], n["y1"]] if s.f.given["flattened_on"] == "left" else [n["x1"], n["y1"], n["x0"], n["y0"]]
    else:
        P = [n["cx"], n["cy"], n["r"]]
    side = s.f.given["flattened_on"] if s.kind != "line" else "-"
    return (s.kind, side) + tuple(int(round(float(v) / SAME_M)) for v in P)


class _Pool:
    """Every shape on offer, each once."""

    def __init__(self, seen):
        self.seen, self.all, self.keys, self.tried = seen, [], {}, 0
        self.cuts = {}                                          # row -> the rows of the two lines it was cut in
        # nothing shorter can save its own numbers at the least price, with points as sure as any are
        best = math.log(STRAY_M * float(np.median(seen.ppm)) / fit.LEAN_PX) if len(seen.pts.sd) else 1.0
        self.least_m = {k: n * PRICE_LEAST * OUTLINE_M / best for k, n in NUMBERS.items()}

    def add(self, p, source, kinds=True):
        self.tried += 1
        new = []
        for s in shapes_from(dict(p, id="c"), self.seen, self.least_m, source):
            k = _key(s) + (s.joined,)
            if s.worth <= 0 or k in self.keys:
                continue
            self.keys[k] = s
            self.all.append(s)
            new.append(s)
        if kinds:
            for s in (s for s in new if not s.joined):
                for q in _other_kinds(s):
                    self.add(q, source, kinds=False)

    def cut(self, k):
        """Offer row k cut in two, once."""
        if k in self.cuts or self.all[k].aside:
            return
        rows = []
        for p in cut_in_two(self.all[k], self.least_m["line"]):
            self.tried += 1
            for s in shapes_from(dict(p, id="c"), self.seen, self.least_m, "cut in two"):
                key = _key(s) + (s.joined,)
                if s.worth <= 0 or s.joined:
                    continue
                if key not in self.keys:
                    self.keys[key] = s
                    self.all.append(s)
                rows.append(next(j for j, q in enumerate(self.all) if q is self.keys[key]))
        self.cuts[k] = rows

    def matrix(self, price):
        S = np.zeros((len(self.all), len(self.seen.pts.sd)))
        for k, s in enumerate(self.all):
            s.set(price)
            S[k, s.at] = s.saves
        return S


# ---------------------------------------------------------------- the search

def _total(S, pays, chosen):
    return float(S[chosen].max(0).sum() - pays[chosen].sum()) if chosen else 0.0


def search(S, pays, start=(), banned=()):
    """The list of rows of S with the most saved after paying: each point is explained once, by the row that saves most there. Adds,
    removes and exchanges until nothing helps. No random numbers; ties go to the first."""
    n = len(S)
    ok = np.ones(n, bool)
    ok[list(banned)] = False
    chosen = [k for k in start if ok[k]]

    def grow(chosen):
        best = S[chosen].max(0) if chosen else np.zeros(S.shape[1])
        while True:
            gain = np.where(ok, np.maximum(S - best, 0).sum(1) - pays, -np.inf)
            k = int(gain.argmax()) if n else 0
            if not n or gain[k] <= 1e-9:
                return chosen
            chosen = chosen + [k]
            best = np.maximum(best, S[k])
            chosen, best = prune(chosen, best)

    def prune(chosen, best):
        while chosen:
            C = S[chosen]
            top = np.sort(C, 0)
            second = top[-2] if len(chosen) > 1 else np.zeros(S.shape[1])
            alone = np.where(C >= top[-1], C - second, 0).sum(1) - pays[chosen]
            k = int(alone.argmin())
            if alone[k] > 1e-9:
                break
            chosen = chosen[:k] + chosen[k + 1:]
            best = S[chosen].max(0) if chosen else np.zeros(S.shape[1])
        return chosen, best
    chosen = grow(chosen)
    total = _total(S, pays, chosen)
    for _ in range(20):
        better = False
        # put one in, and take out whatever it makes useless
        if chosen:
            C = S[chosen]
            best = C.max(0)
            near = np.nonzero(ok & (np.maximum(S - best, 0).sum(1) > 1e-9))[0]
            near = near[np.argsort(-(np.maximum(S[near] - best, 0).sum(1) - pays[near]), kind="stable")]
            for k in near:
                if k in chosen:
                    continue
                touched = [j for j, c in enumerate(chosen) if (np.minimum(S[c], S[k]) > 0).any()]
                if not touched:
                    continue
                trial, _ = prune(chosen + [int(k)], np.maximum(best, S[k]))
                t = _total(S, pays, trial)
                if t > total + 1e-6:
                    chosen, total, better = grow(trial), t, True
                    total = _total(S, pays, chosen)
                    break
        if better:
            continue
        # take one out, and see what comes in its place
        for k in list(chosen):
            hold = ok[k]
            ok[k] = False
            trial = grow([c for c in chosen if c != k])
            ok[k] = hold
            t = _total(S, pays, trial)
            if t > total + 1e-6:
                chosen, total, better = trial, t, True
                break
        if not better:
            break
    return sorted(chosen)


def _leftovers(seen, explained):
    """The runs of measured edge that nothing explains: [indices of points, in order], those at least PIECE_M long."""
    out, pts = [], seen.pts
    for k, e in enumerate(seen.edges):
        i = np.nonzero(pts.edge == k)[0]
        free = ~explained[i]
        if not free.any():
            continue
        if e["closed"] and not free.all():
            r = int(np.nonzero(~free)[0][0])
            i, free = np.roll(i, -r), np.roll(free, -r)
        cut = np.nonzero(np.diff(np.r_[0, free.astype(int), 0]))[0]
        for a, b in zip(cut[::2], cut[1::2]):
            if seen.metres[i[a:b]].sum() >= PIECE_M and b - a >= fit.MIN_POINTS_LINE:
                out.append(i[a:b])
    return out


def _corners(Q, tol):
    """Where to cut a run of points so that each piece keeps within tol of the straight line between its ends."""
    cuts, todo = {0, len(Q) - 1}, [(0, len(Q) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d = Q[b] - Q[a]
        L = math.hypot(*d)
        off = np.abs((Q[a:b + 1] - Q[a]) @ np.array([-d[1], d[0]])) / L if L > 1e-9 else fit._hypot(Q[a:b + 1] - Q[a])
        k = a + int(off.argmax())
        if off[k - a] > tol and a < k < b:
            cuts.add(k)
            todo += [(a, k), (k, b)]
    return sorted(cuts)


def _offers(seen, run):
    """Shapes to start from for a run of leftover points: its straight pieces, the circle or arc through each stretch of up to four of them, and
    through all of it."""
    pts, out = seen.pts, []
    Q, N = pts.Q[run], pts.N[run]

    def straight(a, b):
        d = Q[b] - Q[a]
        n = np.median(N[a:b + 1], 0)
        if math.hypot(*d) > 0.3:
            out.append({"kind": "line", "x0": Q[a][0], "y0": Q[a][1], "x1": Q[b][0], "y1": Q[b][1],
                        "flattened_on": "left" if d[0] * n[1] - d[1] * n[0] > 0 else "right"})

    def round_(a, b):
        P = Q[a:b + 1]
        if len(P) < fit.MIN_POINTS:
            return
        o = P.mean(0)
        A = np.column_stack([2 * (P - o), np.ones(len(P))])
        x, *_ = np.linalg.lstsq(A, ((P - o) ** 2).sum(1), rcond=None)
        r2 = x[2] + x[0] ** 2 + x[1] ** 2
        if r2 <= 0.04 or r2 > 1e6:
            return
        c, r = o + x[:2], math.sqrt(r2)
        side = "outside" if np.median(((P - c) * N[a:b + 1]).sum(1)) > 0 else "inside"
        t = np.unwrap(np.arctan2(*(P - c).T[::-1]))
        a0, a1 = sorted((t[0], t[-1]))
        q = {"cx": c[0], "cy": c[1], "r": r, "flattened_on": side}
        if a1 - a0 < 2 * math.pi - 0.05:
            out.append(dict(q, kind="arc", a0=math.degrees(a0), a1=math.degrees(a1)))
        if a1 - a0 > math.pi:
            out.append(dict(q, kind="circle"))
    n = len(Q) - 1
    for tol in BEND_M:
        cuts = _corners(Q, tol)
        for a, b in zip(cuts, cuts[1:]):
            straight(a, b)
        for k in range(1, 5):
            for a, b in zip(cuts, cuts[k:]):
                round_(a, b)
    straight(0, n)
    round_(0, n)
    return out


def _swapped(pool, S, pays, chosen):
    """chosen, with a shape changed for the two lines it was cut in wherever that is the better list. search() puts one in or takes one out at a time, and
    can stop at a shape where only the two together are better."""
    chosen, total = list(chosen), _total(S, pays, chosen)
    for k in list(chosen):
        two = [j for j in pool.cuts.get(k, []) if not pool.all[j].aside]
        trial = [c for c in chosen if c != k] + [j for j in two if j not in chosen]
        t = _total(S, pays, trial) if two else -math.inf
        if t > total + 1e-6:
            chosen, total = trial, t
    return sorted(chosen)


def _find(seen, proposals, price):
    """The whole search on one set of edges: (pool, matrix, chosen rows). proposals, then whatever nothing explains, offered as well."""
    pool = _Pool(seen)
    for p in proposals:
        if p["kind"] in NUMBERS:
            pool.add(p, p.get("detector") or p["id"])
    chosen, S = [], pool.matrix(price)
    for _ in range(ROUNDS):
        pays = np.array([s.pays(price) for s in pool.all])
        chosen = _swapped(pool, S, pays, search(S, pays, chosen, [k for k, s in enumerate(pool.all) if s.aside]))
        explained = (S[chosen] > 0).any(0) if chosen else np.zeros(S.shape[1], bool)
        n = len(pool.all)
        for run in _leftovers(seen, explained):
            for q in _offers(seen, run):
                pool.add(q, "leftover edge")
        for k in chosen:
            pool.cut(k)
        if len(pool.all) == n:
            break
        S = pool.matrix(price)
    chosen = _swapped(pool, S, np.array([s.pays(price) for s in pool.all]), chosen)         # what the last round offered
    return pool, S, chosen


# ---------------------------------------------------------------- the price

_WIDE = threading.Lock()


def field_of(bgr, corrected, camera, map_inputs, seen_mask=None):
    """The open field round a formation, looked at just as the formation is: {"edges", "proposals", "map"}, or None where too little of it can
    be read. bgr: the photo as taken; corrected: its corrected image; map_inputs: the rest of what cropmap.crop_map was given (weights_rgb,
    ring_m, tramlines, light, centre_m).

    The map is the formation's own, drawn FIELD_REACH outer radii out instead of cropmap.ROI_R: cropmap.py has no argument for it, so its
    setting is changed while it runs, as propose.py does with its detectors'."""
    from geometry import boundaries, cropmap, propose, trace
    f = camera["frame"]
    with _WIDE:
        was, cropmap.ROI_R = cropmap.ROI_R, FIELD_REACH
        try:
            m = cropmap.crop_map(corrected, f=f, seen_mask=seen_mask, **map_inputs)
        finally:
            cropmap.ROI_R = was
    ppm = trace.px_per_m(f)
    C = trace.to_px(f, map_inputs.get("centre_m") or (0.0, 0.0))
    h, w = corrected.shape[:2]
    yy, xx = np.mgrid[:h, :w]
    out = np.hypot(xx - C[0], yy - C[1]) > FIELD_FROM * map_inputs["ring_m"][1] * ppm
    m = dict(m, p_flat=np.where(out, m["p_flat"], np.nan))
    known = np.isfinite(m["p_flat"])
    if known.sum() < 100 * ppm ** 2:
        return None
    edges, _ = boundaries.measure(bgr, m, camera["H"], camera.get("lens"))
    flat = (np.where(known, m["p_flat"], 0) > 0.5).astype(np.uint8)
    lk = propose.Look(propose.without_specks(flat, ppm)[0], np.where(known, m["p_flat"], 0).astype(np.float32), corrected.astype(np.float32).mean(axis=2),
                      known, m["tracks"], dict(f, A=None, Ainv=None), name="the map of the open field")
    props = propose.propose(lk)["proposals"] if lk.flat.any() else []
    return {"edges": edges, "proposals": props, "map": m, "area_m2": float(known.sum() / ppm ** 2)}


def price_from(field, camera):
    """(the price of a number, what in the open field set it, the wheel tracks seen there as [(end, end)] in metres)."""
    said = {"least": PRICE_LEAST, "field_m2": None, "field_edge_m": None, "field_best": [], "set_by": "the least price: no open field was given"}
    if field is None:
        return PRICE_LEAST, said, []
    seen = _Seen(field["edges"], camera, field["map"], field=True)
    pool, _, _ = _find(seen, field["proposals"], PRICE_LEAST)
    on = sorted((s for s in pool.all if not s.aside), key=lambda s: -s.bears())
    best = [{"kind": s.kind, "length_m": s.f.sh.length(), "bears": s.bears(), "scatter_px": fit._spread(s.f.r[s.f.w > 0], s.f.sd[s.f.w > 0]),
             "at": s.f.sh.walk(s.f.sh.length() / 2).tolist()} for s in on[:5]]
    price = max(PRICE_LEAST, PRICE_OVER * best[0]["bears"] if best else 0.0)
    tracks = [s.f.sh.walk(np.array([0.0, s.f.sh.length()])) for s in pool.all if s.track and s.f.sh.length() >= TRACK_LEAST_M]
    said.update(field_m2=field.get("area_m2"), field_edge_m=float(seen.metres.sum()), field_best=best, along_tracks=sum(s.track for s in pool.all),
                set_by="the open field" if price > PRICE_LEAST else "the least price: the open field offered less")
    return price, said, tracks


def kind_of(seen, said, price):
    """Whether the photo is of the kind the chooser reads rightly, from what can be told of a real one: {"in_range", "why_not": [...], and the measures}."""
    pts, w = seen.pts, seen.pts.step
    out = {"field_m2": said.get("field_m2"), "price": price, "edge_error_m": None, "px_per_m": None}
    why = []
    if out["field_m2"] is None or out["field_m2"] < RANGE_FIELD_M2:
        why.append("too little open field was read to tell what chance offers")
    elif price > PRICE_LEAST:
        why.append("the open field offers shapes of its own, over the least price")
    if not w.sum() > 0:
        return dict(out, in_range=False, why_not=why + ["no edge was measured"])
    ppm = pts.px_per_m(np.arange(len(pts.sd)), pts.N)

    def reach(v, share):
        """The value that this share of the edge, by length, is at or under."""
        i = np.argsort(v, kind="stable")
        return float(v[i][np.searchsorted(np.cumsum(w[i]), share * w.sum())])
    out.update(edge_error_m=reach(pts.sd / ppm, 0.5), px_per_m=reach(ppm, 0.1))
    if out["edge_error_m"] > RANGE_ERROR_M:
        why.append("its edges are not sharp enough")
    if out["px_per_m"] < RANGE_PX_PER_M:
        why.append("it shows the crop too small")
    return dict(out, in_range=not why, why_not=why)


# ---------------------------------------------------------------- the choice

def _apart(a, b):
    """The furthest shape a lies from shape b, along a."""
    L = a.f.sh.length()
    s = np.linspace(0, L, max(8, int(L / 0.5)))
    return float(np.abs(b.f.sh.at(a.f.sh.walk(s))[0]).max())


def _alternatives(pool, S, pays, chosen):
    """For each chosen row: (how much worse the best list without it is, [(cost, rows that would stand in its place)] within a near tie)."""
    total, out = _total(S, pays, chosen), {}
    for k in chosen:
        same = [j for j in range(len(S)) if j != k and pool.all[j].kind == pool.all[k].kind and (np.minimum(S[j], S[k]) > 0).any()
                and _apart(pool.all[k], pool.all[j]) < TIE_APART_M]
        banned = [k, *same] + [j for j, s in enumerate(pool.all) if s.aside]
        ok = np.ones(len(S), bool)
        ok[banned] = False
        ok &= (np.minimum(S, S[k]) > 0).any(1) | np.isin(np.arange(len(S)), chosen)
        rows = np.nonzero(ok)[0]
        back = {int(r): q for q, r in enumerate(rows)}
        got = [int(rows[q]) for q in search(S[rows], pays[rows], [back[c] for c in chosen if c != k and c in back])]
        out[k] = (total - _total(S, pays, got), [j for j in got if j not in chosen], got)
    return out


def _as_well_cut(pool, S, pays, chosen, price):
    """{chosen arc: (how much worse the list is with it cut in two, the rows of the two lines)}, where they cost at most CUT_TIE numbers more: what
    two lines need over a plain arc, so that but for being two they would do about as well."""
    total, out = _total(S, pays, chosen), {}
    for k in chosen:
        two = pool.cuts.get(k, [])
        if pool.all[k].kind != "arc" or len(two) != 2 or set(two) & set(chosen) or any(pool.all[j].aside for j in two):
            continue
        worse = total - _total(S, pays, [c for c in chosen if c != k] + two)
        if worse <= CUT_TIE * price:
            out[k] = (worse, two)
    return out


def _joined(pool, S, chosen):
    """[(row, the chosen rows it would be made of)]: the shapes that run through a stretch that shows no edge, or hides it, and take in nearly all the points of
    two or more accepted ones of their kind. Of those made of the same ones, the one worth most."""
    best = {}
    for j, s in enumerate(pool.all):
        if s.joined and not s.track:
            to = ("arc", "circle") if s.kind == "circle" else (s.kind,)
            of = tuple(c for c in chosen if pool.all[c].kind in to and ((S[c] > 0) & (S[j] > 0)).sum() >= 0.8 * max((S[c] > 0).sum(), 1))
            if len(of) > 1 and (of not in best or s.worth > pool.all[best[of]].worth):
                best[of] = j
    return [(j, of) for of, j in best.items()]


def choose(edges, camera, proposals, m, field=None, price=None):
    """The shapes of a photo: see the top of this file. price: set by hand, for tests; otherwise from field."""
    if isinstance(proposals, dict):
        camera = dict(camera, frame=camera.get("frame") or proposals["frame"])
        proposals = proposals["proposals"]
    said, tracks = {"set_by": "given"}, []
    if price is None:
        price, said, tracks = price_from(field, camera)
    seen = _Seen(edges, camera, m, tracks=tracks)
    pool, S, chosen = _find(seen, proposals, price)
    pays = np.array([s.pays(price) for s in pool.all])
    for _ in range(ROUNDS):
        ties = _alternatives(pool, S, pays, chosen)
        worst = min(ties.values(), key=lambda t: t[0], default=(0.0,))
        if worst[0] >= -1e-6:
            break
        chosen = _swapped(pool, S, pays, worst[2])              # looking for the second best list found a better one
    else:
        ties = _alternatives(pool, S, pays, chosen)             # the last look changed the list: its margins are worked out for the list as it is
    cut = _as_well_cut(pool, S, pays, chosen, price)
    explained = (S[chosen] > 0).any(0) if chosen else np.zeros(S.shape[1], bool)
    # what is left, looked at again at the least price, and lines along wheel tracks: undecided
    rest = pool.matrix(PRICE_LEAST) * ~explained
    pays0 = np.array([s.pays(PRICE_LEAST) for s in pool.all])
    open_ = [k for k in search(rest, pays0, [], chosen)] if len(pool.all) else []
    names = {k: f"s{n + 1:03d}" for n, k in enumerate(chosen)}
    names.update({k: f"u{n + 1:03d}" for n, k in enumerate(open_)})
    pool.matrix(price)                                          # each told again as this price has it
    aside = lambda s: WHY_TRACK if s.track else WHY_JOINED if s.joined else WHY_PRICE  # noqa: E731
    undecided = [_say(pool.all[k], names[k], price, why=aside(pool.all[k])) for k in open_]
    for k, made_of in _joined(pool, S, chosen):                 # what lies either side of a stretch nobody can see may be one shape
        if k not in names:
            names[k] = f"u{sum(v[0] == 'u' for v in names.values()) + 1:03d}"
            undecided.append(dict(_say(pool.all[k], names[k], price, why=WHY_JOINED), joins=[names[c] for c in made_of]))
    accepted = []
    for k in chosen:
        margin, others = ties[k][:2]
        near = margin <= TIE * price
        for j in others if near else []:
            if j not in names:
                names[j] = f"u{sum(v[0] == 'u' for v in names.values()) + 1:03d}"
                undecided.append(_say(pool.all[j], names[j], price, why=f"a near tie with {names[k]}"))
        said_so = dict(_say(pool.all[k], names[k], price), margin=margin / price, near_tie=near, alternatives=[names[j] for j in others] if near else [])
        if k in cut:
            for j in cut[k][1]:
                if j not in names:
                    names[j] = f"u{sum(v[0] == 'u' for v in names.values()) + 1:03d}"
                    undecided.append(_say(pool.all[j], names[j], price, why=WHY_CUT))
            said_so["or_two_lines"] = {"ids": [names[j] for j in cut[k][1]], "costs_more": cut[k][0] / price}
        accepted.append(said_so)
    starts = [pool.all[k].start(names[k]) for k in chosen]
    late = [pool.all[k].start(v) for k, v in names.items() if v[0] == "u"]
    doc = fit.fit(edges, camera, starts)
    rejected = [_say(s, None, price, why=WHY_WORTH if s.bears() < price else WHY_BEATEN) for k, s in enumerate(pool.all) if k not in names]
    return fit._rounded({
        "format": FORMAT, "version": VERSION, "coordinates": fit.COORDINATES,
        "method": {"name": NAME, "version": VERSION, "settings": settings()},
        "price": dict(said, price=price, unit="natural logs of likelihood, for one number"),
        "photo": kind_of(seen, said, price),
        "accepted": accepted, "undecided": undecided, "rejected": sorted(rejected, key=lambda s: -s["bears"]),
        "tried": pool.tried, "score": _total(S, pays, chosen) / price,
        "shapes": doc, "undecided_shapes": fit.fit(edges, camera, late)["shapes"] if late else [],
        "outlines": _outlines(seen, explained)})


def _say(s, name, price, why=None):
    """A candidate's account: bears is the price at which it would stop being worth its numbers."""
    out = {"id": name, "kind": s.kind, **_numbers(s.f.sh, s.kind), "flattened_on": s.f.given["flattened_on"], "length_m": s.f.sh.length(), "from": s.source,
           "numbers": s.numbers, "score": (s.worth - s.pays(price)) / price, "bears": s.bears(), "empty_m": s.empty_m}
    return dict(out, why=why) if why else out


def _outlines(seen, explained):
    """Every stretch of measured edge no accepted shape explains, as it was measured."""
    out, pts = [], seen.pts
    for k, e in enumerate(seen.edges):
        i = np.nonzero(pts.edge == k)[0]
        free = ~explained[i]
        for a, b in zip(*[iter(np.nonzero(np.diff(np.r_[0, free.astype(int), 0]))[0])] * 2):
            out.append({"edge": e["id"], "from": int(a), "to": int(b - 1), "length_m": float(seen.metres[i[a:b]].sum()), "closed": bool(e["closed"] and free.all()),
                        "points": pts.Q[i[a:b]].tolist(), "is": "flattened, origin unknown"})
    return out


def settings():
    from geometry import evidence
    return evidence.settings_of(sys.modules[__name__])
