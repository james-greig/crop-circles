"""Fit a given list of shapes to the measured edges of one photo: step 4 of docs/phase-3-plan.md (2.1 to 2.5).

    from geometry import fit
    doc = fit.fit(edges, {"H": ..., "lens": ..., "frame": ...}, proposals)

edges      the measured edges (docs/data-model.md, "Measured edges"): points in photo pixels, each with a place by the map
           and, where the photo shows it, a place by the photo, each place with its own error
camera     the correction (H, lens) and the frame that turns corrected pixels into metres. It is taken as it is: nothing
           here can change it
proposals  the shapes to start from, in propose.py's format: metres on the corrected ground plan. The list is taken as
           given too. Whether a shape belongs in it is not judged here (step 5), and none is added, dropped or merged

The basic element is one edge: a circle, an arc, a line or a free curve, with numbers of its own. A ring is two edges
with two centres, and a path is two lines, so it has a width at each end ("pairs" in the output). No number of one shape
is ever compared with, or drawn towards, a number of another.

How
  1. Each edge point goes to the ground plan through the camera, with how far a pixel reaches there. A shape's distance
     from a point is turned back into photo pixels by it, so what is made small is the error in the photo.
  2. A point stands where the photo puts it, with the photo's error. Where the photo does not place it, it stands where
     the map puts it, with the map's error.
  3. Points belong to a shape if they are near it, face its way and lie along it. How near is settled by the shape's own
     points: a point many times further out than most of them counts less and less, then not at all (Tukey's bisquare).
     So an edge that is oval keeps its points, and a trampled patch beside a round one does not pull it.
  4. A point well off one shape and close to another is left to the other (contest()). A point close to both serves both:
     which of two shapes on one edge is right is not settled here.
With the camera fixed, step 4 is all that joins the shapes in "the joint fit".

What comes out for each shape: its numbers, the points used (by photo and by map), the share of its length seen, their
scatter, every near point's distance from the shape along its length (used or not), the 2- to 6-fold waves of a circle,
the bow of a line, and a covariance. A stretch with no points stays as it was given and is listed as unseen
(a free curve's own points are "curve", its measured points are counted in "points"). A shape with
too few points is given back as it came, "fitted": false, with the reason.

Errors are plain: neighbouring points err together, so they count as about a tenth as many (LINK_PX), and all the points
of an edge may lean one way (LEAN_PX, and more for the map's). They leave out the camera's error, the choice of shapes and
the size of a metre: those are step 6 (2.3).

Needs numpy (README.md).
"""

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

NAME, VERSION = "src/geometry/fit.py", 3
FORMAT = "crop-circles fitted shapes"
COORDINATES = "metres on the corrected ground plan, x right and y up, about the frame's centre"
KINDS = ("circle", "arc", "line", "curve")

START_M = 0.5           # a shape's points are looked for this near it ...
FACING_START = 0.7      # ... facing its way (the cosine between the two)
FACING = 0.9            # once it has settled, a point must face its way more nearly (about 25 degrees): a corner's do not
END_M = 1.0             # an end of an arc or a line may be read this far past, or short of, where it was given
BISQUARE = 4.685        # a point this many times the scatter out counts for nothing
ROUNDS = 40             # of fitting, at most ...
ROUNDS_CURVE = 300      # ... for a free curve, whose many points settle one after another along it
SETTLED_M = 1e-5        # a shape that moves less than this has settled
BESIDE = 4              # a free curve's step is small: a point is then nearest to one of the stretches this near its last
MIN_POINTS = 6          # fewer points than this ...
MIN_POINTS_LINE = 4     # ... or this for a line, which has two numbers to find and not three: the end of a band half hidden, or ...
MIN_SEEN = 0.1          # ... less than this share of its length with points, and a shape is not fitted
WALK_M = 1.0            # a shape that ends further than this from where it started is not the shape that was given
CONTEST_OUT = 2.5       # a point this many times the scatter off one shape, and ...
CONTEST_IN = 0.5        # ... at most this share of that distance off another, is left to the other
CONTESTS = 2            # times the points are shared out again
KNOT_M = 1.0            # a free curve can bend at each of its own points, and this often between them
CURVE_HOLD_M = 0.3      # a curve's knot with nothing near it stays as given, and this is how well it is known (sd)
LINK_PX = 15.0          # neighbouring points err together over this far along an edge (points 3 px apart then count as
                        # about a tenth as many: docs/phase-3-plan.md, 2.3)
LEAN_PX = 0.05          # and all of an edge's may lean this much one way (the plan's floor) ...
MAP_LEAN = 0.5          # ... those placed by the map only, by this share of their own errors as well
WAVES = (2, 3, 4, 5, 6)
DEPARTS = 3.0           # an edge departs from its shape where any one part of how it does is this many of its own errors
WAVES_SEEN = 0.6        # waves are given for a circle with this share of its length seen
WAVES_HIDDEN = 2.0      # ... unless they would be this many times larger where no edge was seen than where it was
WAVES_GAP_DEG = 60.0    # ... in a stretch at least this long. Across a shorter one a wave cannot swell enough to matter

WHY_FEW = "too few measured points lie along it"
WHY_WALKED = f"the points near it led more than {WALK_M:g} m away from where it was given"
WHY_HIDDEN = "they would lie mostly where no edge was seen"
WHY_NO_EDGE = "no measured edge here"
WHY_OFF = "the measured edge here is too far off it"


# ---------------------------------------------------------------- between the photo and the ground plan

def _hypot(v):
    return np.hypot(v[..., 0], v[..., 1])


def _unit(v):
    return v / np.maximum(_hypot(v), 1e-12)[..., None]


class Camera:
    """The fixed correction: photo px (the top-left pixel's centre at 0, 0) to metres on the ground plan, and back."""

    def __init__(self, camera):
        self.H = np.asarray(camera["H"], float)
        self.lens = camera.get("lens") or None
        f = camera["frame"]
        self.cx, self.cy, self.s, self.work = (float(f[k]) for k in ("cx", "cy", "s", "work"))

    def to_metres(self, p):
        p = np.asarray(p, float) + 0.5                          # H counts from the pixel's corner (docs/data-model.md)
        if self.lens and self.lens.get("k"):                    # homography.undistort, on arrays
            c, R = np.asarray(self.lens["centre"], float), self.lens["R"]
            d = p - c
            p = c + d / (1 + self.lens["k"] * (d ** 2).sum(-1, keepdims=True) / R ** 2)
        H = self.H
        w = H[2, 0] * p[..., 0] + H[2, 1] * p[..., 1] + H[2, 2]
        u = (H[0, 0] * p[..., 0] + H[0, 1] * p[..., 1] + H[0, 2]) / w
        v = (H[1, 0] * p[..., 0] + H[1, 1] * p[..., 1] + H[1, 2]) / w
        return np.stack([(u * self.s - 0.5 - self.cx) / self.work, -(v * self.s - 0.5 - self.cy) / self.work], -1)

    def to_photo(self, q):
        q = np.asarray(q, float)
        u = (self.cx + q[..., 0] * self.work + 0.5) / self.s
        v = (self.cy - q[..., 1] * self.work + 0.5) / self.s
        a = np.linalg.inv(self.H)
        w = a[2, 0] * u + a[2, 1] * v + a[2, 2]
        p = np.stack([(a[0, 0] * u + a[0, 1] * v + a[0, 2]) / w, (a[1, 0] * u + a[1, 1] * v + a[1, 2]) / w], -1)
        if self.lens and self.lens.get("k"):                    # homography.distort, on arrays
            c, R, k = np.asarray(self.lens["centre"], float), self.lens["R"], self.lens["k"]
            d = (p - c) / R
            disc = 1 - 4 * k * (d ** 2).sum(-1, keepdims=True)
            p = np.where(disc >= 0, c + R * d * 2 / (1 + np.sqrt(np.maximum(disc, 0))), np.nan)
        return p - 0.5

    def jacobian(self, p, h=0.5):
        """d(metres)/d(photo px) at each point: (n, 2, 2)."""
        p = np.asarray(p, float)
        cols = [(self.to_metres(p + e) - self.to_metres(p - e)) / (2 * h) for e in (np.array([h, 0.0]), np.array([0.0, h]))]
        return np.stack(cols, -1)


# ---------------------------------------------------------------- the measured points

class Points:
    """Every point of the measured edges, at the photo's place where there is one and the map's elsewhere.

    Q metres; J metres a px; N unit normals on the ground, towards the flattened crop; sd px; photo True where the photo
    placed it; edge, at: which edge and which of its points; step: metres it stands for along its edge."""

    def __init__(self, edges, cam, photo=True):
        P, T, sd, by, edge, at, side, apart = [], [], [], [], [], [], [], []
        for k, e in enumerate(edges):
            M = np.asarray(e["map_px"], float)
            n = len(M)
            T.append(np.roll(M, -1, 0) - np.roll(M, 1, 0) if e["closed"] and n > 2 else np.gradient(M, axis=0))
            side += [1.0 if e["flattened_on"] == "left" else -1.0] * n
            for i in range(n):
                seen = e["photo_px"][i] is not None
                if seen:
                    apart.append(math.dist(e["photo_px"][i], M[i]))
                seen = seen and photo
                s = e["photo_sd_px"][i] if seen else e["map_sd_px"][i]
                P.append(e["photo_px"][i] if seen else e["map_px"][i])
                sd.append(1.0 if s is None else s)              # no error is stated: taken as a poor point
                by.append(seen)
                edge.append(k)
                at.append(i)
        P = np.array(P, float).reshape(-1, 2)
        self.sd, self.photo = np.array(sd, float), np.array(by, bool)
        self.edge, self.at = np.array(edge, int), np.array(at, int)
        self.apart_px = float(np.median(apart)) if apart else None
        T = _unit(np.concatenate(T)) if T else np.zeros((0, 2))
        self.Q, self.J = cam.to_metres(P), cam.jacobian(P)
        along = _unit(np.einsum("nij,nj->ni", self.J, T))
        left = np.array(side)[:, None] * np.stack([T[:, 1], -T[:, 0]], 1)                    # left as seen, y down
        into = np.einsum("nij,nj->ni", self.J, left)
        n = np.stack([-along[:, 1], along[:, 0]], 1)
        self.N = np.where(((n * into).sum(1) < 0)[:, None], -n, n)
        self.step = np.zeros(len(P))
        for k, e in enumerate(edges):
            i = np.nonzero(self.edge == k)[0]
            if len(i) > 1:
                M = cam.to_metres(np.asarray(e["map_px"], float))
                d = _hypot(np.diff(np.vstack([M, M[:1]]) if e["closed"] else M, axis=0))
                before = np.roll(d, 1) if e["closed"] else np.r_[d[:1], d]
                after = d if e["closed"] else np.r_[d, d[-1:]]
                self.step[i] = np.maximum(before, after)

    def px_per_m(self, i, u):
        """Photo px a metre at points i, across an edge whose unit normals there are u."""
        return 1 / np.maximum(_hypot(np.einsum("nij,ni->nj", self.J[i], u)), 1e-12)


# ---------------------------------------------------------------- the shapes

class _Round:
    """A circle or an arc: cx, cy, r."""

    names = ("cx", "cy", "r")

    def __init__(self, p):
        self.x = np.array([p["cx"], p["cy"], p["r"]], float)
        self.arc = p["kind"] == "arc"
        self.a0, self.a1 = (math.radians(p["a0"]), math.radians(p["a1"])) if self.arc else (0.0, 2 * math.pi)
        self.way = -1.0 if p["flattened_on"] == "inside" else 1.0         # the flattened crop's side, outwards +
        self.closed = not self.arc

    def length(self):
        return (self.a1 - self.a0) * self.x[2]

    def at(self, Q):
        """(metres off the shape, outwards +; unit normals, outwards; metres along it from its start; d(off)/d(numbers))."""
        d = Q - self.x[:2]
        r = np.maximum(_hypot(d), 1e-9)
        u = d / r[:, None]
        a = np.mod(np.arctan2(d[:, 1], d[:, 0]) - self.a0, 2 * math.pi)
        if self.arc:                                            # just before the start is a little below 0, not nearly 360
            sweep = self.a1 - self.a0
            a = np.where(a > sweep + (2 * math.pi - sweep) / 2, a - 2 * math.pi, a)
        return r - self.x[2], u, a * self.x[2], np.column_stack([-u, -np.ones(len(Q))])

    def moved(self, dx):
        if self.x[2] + dx[2] > 0.05:
            self.x = self.x + dx

    def walk(self, s):
        a = self.a0 + np.asarray(s, float) / self.x[2]
        return self.x[:2] + self.x[2] * np.stack([np.cos(a), np.sin(a)], -1)

    def ends(self, s0, s1):
        r = self.x[2]
        self.a0, self.a1 = self.a0 + s0 / r, self.a0 + s1 / r

    def numbers(self):
        out = {k: float(v) for k, v in zip(self.names, self.x)}
        if self.arc:
            a0 = math.degrees(self.a0) % 360
            out.update(a0=a0, a1=a0 + min(math.degrees(self.a1 - self.a0), 360.0))
        return out


class _Line:
    """A line, by its direction and how far it lies to the left of the middle it was given."""

    names = ("offset", "angle")
    closed = False

    def __init__(self, p):
        a, b = np.array([p["x0"], p["y0"]], float), np.array([p["x1"], p["y1"]], float)
        self.c = (a + b) / 2
        self.x = np.array([0.0, math.atan2(*(b - a)[::-1])])
        self.s0, self.s1 = -math.dist(a, b) / 2, math.dist(a, b) / 2
        self.way = 1.0 if p["flattened_on"] == "left" else -1.0           # the flattened crop's side, left +

    def _axes(self):
        c, s = math.cos(self.x[1]), math.sin(self.x[1])
        return np.array([c, s]), np.array([-s, c])

    def length(self):
        return self.s1 - self.s0

    def at(self, Q):
        t, n = self._axes()
        d = Q - self.c
        return d @ n - self.x[0], np.tile(n, (len(Q), 1)), d @ t - self.s0, np.column_stack([-np.ones(len(Q)), -(d @ t)])

    def moved(self, dx):
        self.x = self.x + dx

    def walk(self, s):
        t, n = self._axes()
        return self.c + self.x[0] * n + (self.s0 + np.asarray(s, float))[..., None] * t

    def ends(self, s0, s1):
        self.s0, self.s1 = self.s0 + s0, self.s0 + s1

    def numbers(self):
        (x0, y0), (x1, y1) = self.walk(0.0), self.walk(self.length())
        return {"x0": float(x0), "y0": float(y0), "x1": float(x1), "y1": float(y1)}


def _along(D, E, rights):
    """Solve a symmetric matrix with D down its middle and E beside it, for each right-hand side."""
    m, c = len(D), [0.0] * len(D)
    rights = [list(b) for b in rights]
    d = D[0]
    for k in range(m):
        if k:
            d = D[k] - E[k - 1] * c[k - 1]
        c[k] = E[k] / d if k < m - 1 else 0.0
        for b in rights:
            b[k] = (b[k] - (E[k - 1] * b[k - 1] if k else 0.0)) / d
    for b in rights:
        for k in range(m - 2, -1, -1):
            b[k] -= c[k] * b[k + 1]
    return [np.array(b) for b in rights]


class _Two:
    """d(off)/d(numbers) of a free curve: each point hangs on two knots only, so only those two are kept."""

    def __init__(self, i, j, a, b, m):
        self.i, self.j, self.a, self.b, self.m = i, j, a, b, m

    def __getitem__(self, on):
        return _Two(self.i[on], self.j[on], self.a[on], self.b[on], self.m)

    def times(self, d):
        return self.a * d[self.i] + self.b * d[self.j]

    def solve(self, w, r, hold):
        """x of (K' diag(w) K + hold I) x = K' diag(w) r. Each knot meets only the next (the last of a closed curve the first), so
        it is solved along the curve and not as a whole matrix."""
        m, sums = self.m, lambda at, v: np.bincount(at, v, self.m)
        D = sums(self.i, self.a ** 2 * w) + sums(self.j, self.b ** 2 * w) + hold
        E = sums(self.i, self.a * self.b * w)                   # knot i with the next
        b = sums(self.i, self.a * w * r) + sums(self.j, self.b * w * r)
        if m < 3:
            A = np.diag(D)
            for k in range(m):
                A[k, (k + 1) % m] += E[k]
                A[(k + 1) % m, k] += E[k]
            return np.linalg.solve(A, b)
        turn = float(E[-1])                                     # the last knot with the first: taken out, and put back after
        if not turn:
            return _along(D.tolist(), E.tolist(), [b.tolist()])[0]
        g = -float(D[0])
        D[0] -= g
        D[-1] -= turn * turn / g
        u = np.zeros(m)
        u[0], u[-1] = g, turn
        x, z = _along(D.tolist(), E.tolist(), [b.tolist(), u.tolist()])
        return x - z * (x[0] + turn / g * x[-1]) / (1 + z[0] + turn / g * z[-1])

    def whole(self):
        K, r = np.zeros((len(self.i), self.m)), np.arange(len(self.i))
        K[r, self.i] += self.a
        K[r, self.j] += self.b
        return K


class _Curve:
    """A free curve: its own points and more between them (KNOT_M), each free to move across the curve."""

    def __init__(self, p):
        V = np.asarray(p["points"], float)
        self.closed = bool(p.get("closed"))
        V = V[np.r_[True, _hypot(np.diff(V, axis=0)) > 1e-6]]
        if self.closed and len(V) > 2 and math.dist(V[0], V[-1]) < 1e-6:
            V = V[:-1]
        W = np.vstack([V, V[:1]]) if self.closed else V
        out = []
        for a, b in zip(W, W[1:]):
            n = max(1, int(math.ceil(math.dist(a, b) / KNOT_M)))
            out += [a + (b - a) * k / n for k in range(n)]
        self.V = np.array(out if self.closed else out + [W[-1]])
        self.way = 1.0 if p["flattened_on"] == "left" else -1.0
        self.names = tuple(f"k{k}" for k in range(len(self.V)))
        self._set()

    def _set(self):
        W = np.vstack([self.V, self.V[:1]]) if self.closed else self.V
        self.W, self.A, d = W, W[:-1], np.diff(W, axis=0)
        self.L = np.maximum(_hypot(d), 1e-9)
        self.t = d / self.L[:, None]
        self.n = np.stack([-self.t[:, 1], self.t[:, 0]], 1)
        self.s = np.r_[0, np.cumsum(self.L)]
        before, after = (np.roll(self.n, 1, 0), self.n) if self.closed else \
            (np.vstack([self.n[:1], self.n]), np.vstack([self.n, self.n[-1:]]))
        m = before + after
        self.k = np.where((_hypot(m) > 0.2)[:, None], _unit(m), after)     # the way each knot can move

    def length(self):
        return float(self.s[-1])

    def _nearest(self, Q, J):
        """Of the stretches J (n, k) offered to each point, the nearest: (distance, which, metres along it)."""
        x, y = Q[:, 0, None] - self.A[J, 0], Q[:, 1, None] - self.A[J, 1]
        t = np.clip(x * self.t[J, 0] + y * self.t[J, 1], 0, self.L[J])
        g = np.hypot(x - t * self.t[J, 0], y - t * self.t[J, 1])
        r, i = np.arange(len(Q)), g.argmin(1)
        return g[r, i], J[r, i], t[r, i]

    def at(self, Q, by=None):
        """by: the stretch each point was nearest to a small move ago. Only those next to it are looked at then."""
        m, k = len(self.V), len(self.A)
        if by is not None and k > 2 * BESIDE:
            J = by[:, None] + np.arange(-BESIDE, BESIDE + 1)
            best, j, f = self._nearest(Q, np.mod(J, k) if self.closed else np.clip(J, 0, k - 1))
        else:
            best, j, f = np.full(len(Q), np.inf), np.zeros(len(Q), int), np.zeros(len(Q))
            for a in range(0, k, 64):                           # a few at a time to save memory
                g, i, t = self._nearest(Q, np.tile(np.arange(a, min(a + 64, k)), (len(Q), 1)))
                on = g < best
                best, j, f = np.where(on, g, best), np.where(on, i, j), np.where(on, t, f)
        self.by = j
        n = self.n[j]
        off = ((Q - self.A[j]) * n).sum(1)
        w, j1 = f / self.L[j], (j + 1) % m
        K = _Two(j, j1, -(1 - w) * (self.k[j] * n).sum(1), -w * (self.k[j1] * n).sum(1), m)
        off = np.where(best > np.abs(off) + 0.05, np.copysign(best, off), off)          # beyond an end or round a corner
        return off, n, self.s[j] + f, K

    def moved(self, dx):
        self.V = self.V + dx[:, None] * self.k
        self._set()

    by = None                                                   # the stretch each point was last nearest to (at())

    def walk(self, s):
        s = np.asarray(s, float)
        return np.stack([np.interp(s, self.s, self.W[:, 0]), np.interp(s, self.s, self.W[:, 1])], -1)

    def numbers(self):
        return {"curve": [[float(x), float(y)] for x, y in self.V], "closed": self.closed}


def shape(p):
    """A shape in propose.py's format, as something to measure from."""
    return {"circle": _Round, "arc": _Round, "line": _Line, "curve": _Curve}[p["kind"]](p)


# ---------------------------------------------------------------- fitting

def _spread(r, sd):
    """The scatter of residuals r (px) beyond the points' own errors, from the middle of |r|, so that a few points far
    out do not swell it."""
    if not len(r):
        return 0.0
    return math.sqrt(max((1.4826 * float(np.median(np.abs(r)))) ** 2 - float(np.median(sd)) ** 2, 0.0))


class _Fit:
    """One shape and the points that might be its own."""

    def __init__(self, p, pts):
        self.given, self.pts, self.sh = p, pts, shape(p)
        off = self.sh.at(pts.Q)[0]
        self.near = np.nonzero(np.abs(off) < START_M + WALK_M)[0]          # it may move, but not further
        self.lost = np.zeros(len(self.near), bool)                         # points left to another shape
        self.sd, self.by = pts.sd[self.near], pts.photo[self.near]
        self.why, self.settled = None, None
        self.curve = p["kind"] == "curve"
        self.least = MIN_POINTS if p["kind"] != "line" else MIN_POINTS_LINE
        self.read()

    def read(self, stepped=False):
        """Where its points lie from it now. stepped: it has only taken a step since it was last read."""
        i, pts = self.near, self.pts
        Q = pts.Q[i]
        self.off, u, self.along, self.K = self.sh.at(Q, self.stretch) if self.curve and stepped else self.sh.at(Q)
        self.stretch = self.sh.by if self.curve else None                  # at() is asked about other points too
        self.ppm = pts.px_per_m(i, u)
        self.r = self.off * self.ppm                                       # photo px
        self.face = self.sh.way * (u * pts.N[i]).sum(1)

    def beside(self, facing, spare=END_M):
        """Which points lie along it, near it and facing its way."""
        ok = (self.face >= facing) & (np.abs(self.off) < START_M)
        if not self.sh.closed:
            ok &= (self.along >= -spare) & (self.along <= self.sh.length() + spare)
        return ok

    def weigh(self, facing):
        on = self.beside(facing) & ~self.lost
        self.v = self.sd ** 2 + _spread(self.r[on], self.sd[on]) ** 2
        z = self.r / np.sqrt(self.v)
        self.w = np.where(on & (np.abs(z) < BISQUARE), (1 - (z / BISQUARE) ** 2) ** 2, 0.0) / self.v

    def hold(self):
        """What keeps a curve's knots with no points near them where they were given."""
        n = len(self.sh.names)
        return np.eye(n) / CURVE_HOLD_M ** 2 if self.given["kind"] == "curve" else np.zeros((n, n))

    def step(self, facing):
        """One step of least squares. Returns the furthest the shape moved at its points (m), None with too few."""
        self.weigh(facing)
        on = self.w > 0
        if on.sum() < self.least:
            return None
        K, ppm, w = self.K[on], self.ppm[on], self.w[on]
        if self.curve:
            d = -K.solve(w * ppm ** 2, self.off[on], 1 / CURVE_HOLD_M ** 2)
            far = float(np.abs(K.times(d)).max())
        else:
            G = K * (w * ppm ** 2)[:, None]
            d = -np.linalg.lstsq(G.T @ K, G.T @ self.off[on], rcond=1e-13)[0]
            far = float(np.abs(K @ d).max())
        if far > START_M / 2:                                              # at most half the first look at a time
            d *= START_M / 2 / far
        self.sh.moved(d)
        self.read(stepped=True)
        return far

    def settle(self):
        """Step until it stops moving. Asked again with the same points left to others, it is where it was already."""
        if self.settled is not None and np.array_equal(self.settled, self.lost):
            return
        self.settled = self.lost.copy()
        facing = FACING_START
        for k in range(ROUNDS_CURVE if self.curve else ROUNDS):
            far = self.step(facing)
            if far is None:
                self.why = WHY_FEW
                return
            if facing == FACING and far < SETTLED_M:
                break
            if far < 0.02 or k > ROUNDS // 2:
                facing = FACING
        if self.curve:
            self.read()                                                    # every stretch looked at again, not only those near by
        self.weigh(FACING)
        if (self.w > 0).sum() < self.least or self.seen(self.w > 0)[0] < MIN_SEEN:
            self.why = WHY_FEW
        elif self.moved_by() > WALK_M:
            self.why = WHY_WALKED

    def moved_by(self):
        """The furthest it now lies from any part of what was given."""
        was = shape(self.given)
        s = np.linspace(0, was.length(), max(8, int(was.length() / 0.5)))
        return float(np.abs(self.sh.at(was.walk(s))[0]).max())

    def seen(self, on):
        """(the share of its length that the points on speak for, [[from, to]] along it): each for as far as the next."""
        L = self.sh.length()
        a, half = self.along[on], self.pts.step[self.near[on]]
        spans = np.stack([a - half, a + half], 1)
        if self.sh.closed:
            spans = np.concatenate([spans, spans + L, spans - L])
        spans = np.clip(spans, 0, L)
        spans = spans[spans[:, 1] > spans[:, 0]]
        out = []
        for s, e in spans[np.argsort(spans[:, 0])]:
            if out and s <= out[-1][1] + 1e-9:
                out[-1][1] = max(out[-1][1], float(e))
            else:
                out.append([float(s), float(e)])
        return sum(b - a for a, b in out) / max(L, 1e-9), out

    def read_ends(self):
        """An arc's or a line's ends: where its points run out, if they do so within END_M of where it was given to end,
        else as given. Returns what was done at each."""
        if self.sh.closed or self.given["kind"] == "curve":
            return None
        a, L = self.along[self.w > 0], self.sh.length()
        new, said = [0.0, L], ["as given", "as given"]
        if abs(a.min()) <= END_M:
            new[0], said[0] = float(a.min()), "where its points begin"
        if abs(a.max() - L) <= END_M:
            new[1], said[1] = float(a.max()), "where its points end"
        if self.given["kind"] == "arc":                                    # never more than once round
            new[1] = min(new[1], new[0] + 2 * math.pi * self.sh.x[2])
        self.sh.ends(*new)
        self.read()
        self.weigh(FACING)
        return said


def contest(fits):
    """Leave to another shape the points that lie well off this one and close to that one. A point close to both stays
    with both."""
    best = np.full(len(fits[0].pts.sd) if fits else 0, np.inf)
    for f in fits:
        on = f.w > 0
        best[f.near[on]] = np.minimum(best[f.near[on]], np.abs(f.r[on]))
    for f in fits:
        f.lost = (np.abs(f.r) > CONTEST_OUT * np.sqrt(f.v)) & (best[f.near] < CONTEST_IN * np.abs(f.r))


# ---------------------------------------------------------------- what is said of a shape

def covariance(f, K=None, v=None):
    """The covariance of least-squares numbers whose points move by K (px a unit): f's own by default. The scatter, with
    neighbours linked, and a lean of all the points one way, larger for those the map placed.

    An edge built off its circle or line is not a scattered edge: how it departs is measured (departing()), and is taken off
    before the scatter is read. What it leaves open is counted instead: which circle or line is nearest to such an edge
    depends a little on how its points are weighed, so the shift to the one nearest to every metre of it alike is an error too."""
    on = f.w > 0
    shift = None
    if K is None and v is None:
        v, shift = departing(f)
    hold = f.hold() if K is None else 0.0
    if K is None:
        K = (f.K[on].whole() if f.curve else f.K[on]) * f.ppm[on][:, None]
    sd = np.sqrt((f.v if v is None else v)[on])
    G = K * f.w[on][:, None]
    Ai = np.linalg.pinv(G.T @ K + hold, rcond=1e-15)
    scale = float(np.median(f.ppm[on]))
    d = np.abs(f.along[on][:, None] - f.along[on][None]) * scale
    if f.sh.closed:
        d = np.minimum(d, np.maximum(f.sh.length() * scale - d, 0))
    E = G * sd[:, None]
    B = E.T @ np.exp(-d / LINK_PX) @ E + hold
    for lean in (np.full(on.sum(), LEAN_PX), np.where(f.by[on], 0.0, MAP_LEAN * f.sd[on])):
        b = G.T @ lean
        B += np.outer(b, b)
    C = Ai @ B @ Ai
    n, k = len(sd), K.shape[1]
    if not f.curve and n > k:
        C *= n / (n - k)                                        # few points lie nearer to a line of their own choosing
    return C if shift is None else C + np.outer(shift, shift)


def _extra(f, columns):
    """The points' distances from the shape (m) explained by columns (n, k; the first few being its own numbers):
    (numbers, covariance), or None if they cannot be told apart."""
    on = f.w > 0
    K, w = columns[on] * f.ppm[on][:, None], f.w[on]
    A = (K * w[:, None]).T @ K
    size = np.sqrt(np.diag(A))
    if len(K) < 2 * K.shape[1] or not (size > 0).all() or np.linalg.cond(A / np.outer(size, size)) > 1e6:
        return None
    c = np.linalg.solve(A, K.T @ (w * f.r[on]))
    v = f.sd ** 2 + _spread(f.r[on] - K @ c, f.sd[on]) ** 2
    return c, covariance(f, K, v)


def _bends(f):
    """The ways an edge can depart from its shape, beside the shape's own numbers (which come first): a circle's waves, or
    for a line or an arc the next three powers along it."""
    if f.sh.closed:
        a = f.along / f.sh.x[2]
        return np.stack([np.ones_like(a), np.cos(a), np.sin(a)] + [g(k * a) for k in WAVES for g in (np.cos, np.sin)], 1), 3
    t = 2 * f.along / max(f.sh.length(), 1e-9) - 1
    n = 2 if f.given["kind"] == "line" else 3
    return np.polynomial.legendre.legvander(t, n + 2), n


def departing(f):
    """(the variance of f's points about its shape, and None), or where the edge departs from it by more than chance (as WAVES'
    marks count it: any part over DEPARTS errors), (their variance about the edge as it departs, the shift covariance() counts)."""
    if f.curve:
        return f.v, None
    X, n = _bends(f)
    got = _extra(f, X)
    if got is None:
        return f.v, None
    c, C = got
    if (np.abs(c[n:]) / np.sqrt(np.diag(C)[n:])).max() < DEPARTS:
        return f.v, None
    if f.sh.closed and _mostly_hidden(f, lambda a: sum(c[n + 2 * i] * np.cos(k * a) + c[n + 2 * i + 1] * np.sin(k * a) for i, k in enumerate(WAVES))):
        return f.v, None
    on = f.w > 0
    d, K = X[on, n:] @ c[n:], f.K[on]
    v = f.sd ** 2 + _spread(f.r[on] - X[on] @ c * f.ppm[on], f.sd[on]) ** 2
    near = []
    for w in (f.w[on] * f.ppm[on] ** 2, f.pts.step[f.near[on]]):
        near.append(np.linalg.lstsq((K * w[:, None]).T @ K, K.T @ (w * d), rcond=1e-13)[0])
    return v, near[0] - near[1]


def waves(f):
    """A circle's 2- to 6-fold waves: how its edge departs from it, amp cos(fold (a - deg)), a anticlockwise from the
    right, outwards +. sd_m is the error of each part, cos_m and sin_m."""
    a = f.along / f.sh.x[2]
    got = _extra(f, np.stack([np.ones_like(a), np.cos(a), np.sin(a)] + [g(k * a) for k in WAVES for g in (np.cos, np.sin)], 1))
    if got is None:
        return None
    c, C = got
    out = []
    for i, k in zip(range(3, 3 + 2 * len(WAVES), 2), WAVES):
        x, y = float(c[i]), float(c[i + 1])
        out.append({"fold": k, "amp_m": math.hypot(x, y), "deg": math.degrees(math.atan2(y, x)) / k % (360 / k), "cos_m": x, "sin_m": y,
                    "sd_m": math.sqrt((C[i, i] + C[i + 1, i + 1]) / 2), "mixed_with_camera": k == 2})
    return out


def bow(f):
    """How far a line's middle lies to the left of the straight line between its ends, if it bends evenly."""
    t = f.along / max(f.sh.length(), 1e-9)
    got = _extra(f, np.stack([np.ones_like(t), t, 4 * t * (1 - t)], 1))
    return None if got is None else {"m": float(got[0][2]), "sd_m": math.sqrt(got[1][2, 2])}


def _unseen(f, spans):
    """What lies between spans: [{"from", "to", "why"}], metres along."""
    out, at, L = [], 0.0, f.sh.length()
    near = f.along[f.beside(FACING_START, 0.0)]
    for a, b in spans + [[L, L]]:
        if a - at > 1e-6:
            out.append({"from": at, "to": a, "why": WHY_OFF if ((near > at) & (near < a)).any() else WHY_NO_EDGE})
        at = b
    return out


def _mostly_hidden(f, off_at):
    """Whether a circle's departure off_at (angle -> m) would be over WAVES_HIDDEN times larger, root mean square, where no edge was seen than
    where one was, and WAVES_GAP_DEG or more lies unseen in one stretch. An edge really built off round is as much so in the one as in the
    other, or nearly. Points that merely wander let a wave swell where nothing holds it."""
    a = 2 * math.pi * (np.arange(720) + 0.5) / 720
    s, seen = a * f.sh.x[2], np.zeros(720, bool)
    for p, q in f.seen(f.w > 0)[1]:
        seen |= (s >= p) & (s <= q)
    if seen.all() or not seen.any():
        return False
    on = np.nonzero(seen)[0]
    if (np.diff(np.r_[on, on[0] + 720]).max() - 1) / 2 < WAVES_GAP_DEG:         # the longest stretch not seen, in degrees
        return False
    d = off_at(a) ** 2
    return bool(d[~seen].mean() > WAVES_HIDDEN ** 2 * d[seen].mean())


def _wave_sum(ws):
    return lambda a: sum(w["cos_m"] * np.cos(w["fold"] * a) + w["sin_m"] * np.sin(w["fold"] * a) for w in ws)


def _tell(f):
    """Everything said of one shape."""
    p, kind = f.given, f.given["kind"]
    out = {"id": p["id"], "kind": kind, "flattened_on": p["flattened_on"], "fitted": f.why is None, "why_not": f.why}
    if f.why is not None:                                       # as it was given, and nothing claimed of it
        keys = {"line": ("x0", "y0", "x1", "y1"), "curve": ("points", "closed")}.get(kind, ("cx", "cy", "r", "a0", "a1"))
        out.update({"curve" if k == "points" else k: p[k] for k in keys if k in p}, length_m=shape(p).length(), seen=0.0, seen_photo=0.0,
                   points_near=int((f.beside(FACING_START, 0.0) & ~f.lost).sum()), points={"photo": 0, "map": 0, "left_out": 0})
        return out
    ends = f.read_ends()
    sh, on = f.sh, f.w > 0
    share, spans = f.seen(on)
    C = covariance(f)
    out.update(sh.numbers())
    if kind == "line":
        out["angle_deg"] = math.degrees(sh.x[1])
        T = np.array([[1.0, (sh.s0 + sh.s1) / 2], [0.0, 1.0]])  # about its middle now, not where it was given
        C = T @ C @ T.T
        out["sd"] = {"offset_m": math.sqrt(C[0, 0]), "angle_deg": math.degrees(math.sqrt(C[1, 1]))}
        out.update(numbers=["offset at its middle, to the left (m)", "angle (radians)"], covariance=C.tolist())
    elif kind == "curve":
        out["sd"] = {"points_m": np.sqrt(np.maximum(np.diag(C), 0)).tolist()}
    else:
        out["sd"] = {k: math.sqrt(v) for k, v in zip(sh.names, np.diag(C))}
        out.update(numbers=list(sh.names), covariance=C.tolist())
    b = f.w[on] * f.v[on]
    rms = math.sqrt(float((b * f.r[on] ** 2).sum() / b.sum()))
    here = f.beside(FACING_START, 0.0) | on
    out.update(ends=ends, length_m=sh.length(), seen=share, seen_photo=f.seen(on & f.by)[0], unseen=_unseen(f, spans),
               points={"photo": int((on & f.by).sum()), "map": int((on & ~f.by).sum()), "left_out": int((here & ~on).sum())},
               scatter_px=rms, scatter_m=rms / float(np.median(f.ppm[on])), moved_m=f.moved_by())
    i = np.nonzero(here)[0]
    i = i[np.argsort(f.along[i])]
    out["departure"] = {"along_m": f.along[i].tolist(), "off_m": f.off[i].tolist(), "sd_m": (f.sd[i] / f.ppm[i]).tolist(),
                        "photo": f.by[i].tolist(), "used": on[i].tolist()}
    if kind == "circle":
        out["waves"] = waves(f) if share >= WAVES_SEEN else None
        if out["waves"] and _mostly_hidden(f, _wave_sum(out["waves"])):
            out.update(waves=None, waves_not_told={"why": WHY_HIDDEN, "waves": out["waves"]})
    elif kind == "line":
        out["bow"] = bow(f)
    return out


def _path_widths(a, b):
    """The distance between two lines at each end of the length they share, and its error; None if they share none."""
    P, Q = (np.array([[s["x0"], s["y0"]], [s["x1"], s["y1"]]]) for s in (a, b))
    u, v = _unit(P[1] - P[0]), _unit(Q[1] - Q[0])
    t = _unit(u + (v if u @ v > 0 else -v))
    n = np.array([-t[1], t[0]])
    lo, hi = max((P @ t).min(), (Q @ t).min()), min((P @ t).max(), (Q @ t).max())
    if hi <= lo:
        return None
    w, sd = [], []
    for s in (lo, hi):
        at, var = [], 0.0
        for X, e, way in ((P, a, u @ t), (Q, b, v @ t)):
            d = s - float(X.mean(0) @ t)
            at.append(float(X.mean(0) @ n) + d * float((X[1] - X[0]) @ n) / float((X[1] - X[0]) @ t))
            C, d = np.array(e["covariance"]), d * (1 if way > 0 else -1)
            var += C[0, 0] + 2 * d * C[0, 1] + d * d * C[1, 1]
        w.append(abs(at[0] - at[1]))
        sd.append(math.sqrt(max(var, 0.0)))
    return {"width_m": w, "width_sd_m": sd}


def _reach(s, m, U):
    """How far a circle's or an arc's edge lies from m along each direction U, and what that changes by with (cx, cy, r)."""
    d = np.array([s["cx"], s["cy"]]) - m
    b = U @ d
    t = b + np.sqrt(np.maximum(s["r"] ** 2 - d @ d + b ** 2, 0))
    n = (t[:, None] * U - d) / s["r"]                           # the edge's own direction outwards there
    return t, np.column_stack([n, np.ones(len(U))]) / (n * U).sum(1)[:, None]


def _band_width(a, b):
    """The distance across a band between two circles or arcs: the mean over the stretch where it has both edges, and at that
    stretch's two ends, each with its error; None if they share none. It is measured from edge to edge. One radius less the
    other is no width: an arc's radius and centre err together, by far more than its edge does."""
    m = np.array([a["cx"] + b["cx"], a["cy"] + b["cy"]]) / 2
    spans = []
    for s in (a, b):
        if s["kind"] == "circle":
            spans.append(None)
            continue
        t = np.radians([s["a0"], s["a1"]])
        P = np.array([s["cx"], s["cy"]]) + s["r"] * np.stack([np.cos(t), np.sin(t)], 1) - m
        q = np.degrees(np.arctan2(P[:, 1], P[:, 0]))
        spans.append((q[0], q[0] + (min(s["a1"] - s["a0"], 360.0) if s["a1"] - s["a0"] > 359 else (q[1] - q[0]) % 360)))
    if None in spans:
        lo, hi = next((s for s in spans if s), (0.0, 360.0))
    else:
        (p0, p1), (q0, q1) = spans
        shared = [(max(p0, q0 + k), min(p1, q1 + k)) for k in (-720, -360, 0, 360, 720)]
        lo, hi = max(shared, key=lambda s: s[1] - s[0])
    if hi <= lo:
        return None
    t = np.radians(np.linspace(lo, hi, 181))
    U = np.stack([np.cos(t), np.sin(t)], 1)
    (ta, Ja), (tb, Jb) = _reach(a, m, U), _reach(b, m, U)
    side = 1.0 if (ta - tb).mean() > 0 else -1.0
    error = lambda W: math.sqrt(max(sum(float(W @ J @ np.array(s["covariance"]) @ J.T @ W) for J, s in ((Ja, a), (Jb, b))), 0.0))  # noqa: E731
    n = len(U)
    out = {"width_m": float((ta - tb).mean() * side), "width_sd_m": error(np.full(n, 1 / n))}
    if spans != [None, None]:
        at = [np.eye(n)[0], np.eye(n)[-1]]
        out.update(width_ends_m=[float((ta - tb) @ e * side) for e in at], width_ends_sd_m=[error(e) for e in at])
    return out


def pairs(shapes, starts):
    """What two edges that were suggested together say of each other, each with its own numbers: a ring's or a band's
    width, measured across it, and how far apart its two centres lie, a path's width at each end. Read off the fitted edges; nothing is changed by it."""
    by, out = {s["id"]: s for s in shapes}, []
    for p in starts:
        a, b = by.get(p["id"]), by.get(p.get("with"))
        if not a or not b or a["id"] >= b["id"] or not (a["fitted"] and b["fitted"]):
            continue
        got = None
        if a["kind"] == b["kind"] == "line":
            got = _path_widths(a, b)
        elif "r" in a and "r" in b:
            C = np.array(a["covariance"]) + np.array(b["covariance"])
            across = _band_width(a, b)
            got = across and {**across, "centres_apart_m": [b["cx"] - a["cx"], b["cy"] - a["cy"]],
                              "centres_apart_sd_m": np.sqrt(np.diag(C)[:2]).tolist()}
        if got:
            out.append({"ids": [a["id"], b["id"]], "of": p.get("part_of"), **got})
    return out


def _unexplained(pts, used, edges):
    """The stretches of measured edge that no fitted shape uses."""
    out = []
    for i in np.nonzero(used == 0)[0]:
        k, n = int(pts.edge[i]), int(pts.at[i])
        if out and out[-1]["edge"] == edges[k]["id"] and out[-1]["to"] == n - 1:
            out[-1]["to"] = n
            out[-1]["length_m"] += float(pts.step[i])
        else:
            out.append({"edge": edges[k]["id"], "from": n, "to": n, "length_m": float(pts.step[i])})
    return out


def _rounded(v, n=5):
    if isinstance(v, dict):
        return {k: _rounded(x, 12 if k in ("covariance", "H", "lens") else n) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_rounded(x, n) for x in v]
    return round(float(v), n) if isinstance(v, (float, np.floating)) else v


def settings():
    """Every setting a fit rests on, for its file."""
    from geometry import evidence
    return evidence.settings_of(sys.modules[__name__])


def fit(edges, camera, starts, photo=True, contested=True):
    """The shapes of starts (propose.py's document, or its list) with their numbers fitted to the measured edges.

    photo=False uses the map's places only, contested=False lets every shape use any point near it: both for testing."""
    if isinstance(starts, dict):
        camera = dict(camera, frame=camera.get("frame") or starts["frame"])
        starts = starts["proposals"]
    if len({p["id"] for p in starts}) != len(starts):
        raise ValueError("two shapes share an id")
    cam = Camera(camera)
    pts = Points(edges, cam, photo)
    fits = [_Fit(p, pts) for p in starts]
    for f in fits:
        f.settle()
    for _ in range(CONTESTS if contested else 0):
        good = [f for f in fits if f.why is None]
        contest(good)
        for f in good:
            f.settle()
    shapes = [_tell(f) for f in fits]
    used = np.zeros(len(pts.sd), int)
    for f in fits:
        if f.why is None:
            used[f.near[f.w > 0]] += 1
    return _rounded({
        "format": FORMAT, "version": VERSION, "coordinates": COORDINATES,
        "camera": {"H": np.asarray(camera["H"], float).tolist(), "lens": camera.get("lens"),
                   "frame": {k: float(camera["frame"][k]) for k in ("cx", "cy", "s", "work")}},
        "method": {"name": NAME, "version": VERSION, "settings": settings()},
        "points": {"photo": int(pts.photo.sum()), "map": int((~pts.photo).sum()), "used": int((used > 0).sum()),
                   "shared": int((used > 1).sum()), "map_photo_apart_px": pts.apart_px},
        "shapes": shapes, "pairs": pairs(shapes, starts), "unexplained": _unexplained(pts, used, edges),
        "not_fitted": [{"id": s["id"], "kind": s["kind"], "length_m": s["length_m"], "why": s["why_not"], "points_near": s["points_near"]}
                       for s in shapes if not s["fitted"]]})
