"""The faults of ten new real formations traced on 30 December 2026, as designs with known shapes (`--set trial`).

None of the ten came out fault-free (the "note" of each draft in data/geometry/drafts). The kinds of fault are taken from them; every size, count and
place here is made up. docs/notes/trial-faults-2026-12.md explains the designs one by one.

Part 1, parts outside the main ring:
  outer_discs, outer_petals, outer_points, straddling_rings, crossing_ring, disc_chain     something out there
  nothing_outside, nothing_outside_trails, nothing_outside_patchy                          controls: the same design with a bare field round it,
                                                                                           with trampled trails, and with uneven crop

Parts 2 to 5, all inside the ring (light.py draws the light, the tracks and the tufts):
  diamonds, diamonds_shadow                  blocks of small diamonds, without and with a low sun: shadow along edges and patches of shade
  light_tracks, changing_tracks              nothing_outside once more, whose tracks are dark, with light tracks and with tracks that come and go
  curved_petals, spiral_arms                 thin curved path
  diamonds_tufts                             diamonds once more, a third of the cells filled with small standing tufts

The main ring is the design's largest circle, and only it is marked for the tracer (render.photo), as a person would mark it. outside.py scores what
lies inside and outside it apart.

A case may have "field", what lies in the field besides the design, drawn in every condition by field():
  {"trails": how many trampled trails lead from a tramline to the ring, "patches": how many patches of paler or darker standing crop}
It is drawn from its own random numbers, so that the three controls have the same camera, tramlines and noise for a seed.
"""

import math

import numpy as np

from benchmark import designs, light
from benchmark.designs import arc, circle, path, polar, polygon, ring

TRAIL_M = (0.4, 0.7)          # a trail's width
TRAIL_REACH_M = (6.0, 20.0)   # how far from the ring it starts
VIEW_M = 38.0                 # nothing starts further from the centre than this: about the edge of the photo
PATCH_M = (2.0, 6.0)          # a patch's half length; its half width is 0.4 to 0.9 of it
# How far a patch goes from standing crop's colour towards flattened crop's (negative: away from it). Measured over the bare field round eight of the ten,
# smoothed over 1.5 m, the crop strays by 0.1 to 0.35 of the difference between the two crops at its 2nd and 98th percentiles, by 0.7 on the worst photo.
PATCH_SHARE = (0.10, 0.35)


# ---------------------------------------------------------------- designs

def bent(p, q, rise, width):
    """A thin path from p to q along a circle's arc, its middle rise metres to the left of the straight line."""
    if rise < 0:
        p, q, rise = q, p, -rise
    L = math.dist(p, q)
    r = (L * L / 4 + rise * rise) / (2 * rise)
    u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    c = ((p[0] + q[0]) / 2 + (r - rise) * u[1], (p[1] + q[1]) / 2 - (r - rise) * u[0])
    at = lambda a: math.degrees(math.atan2(a[1] - c[1], a[0] - c[0]))  # noqa: E731
    return arc(round(r - width / 2, 4), round(r + width / 2, 4), round(at(q), 4), round(at(p), 4), round(c[0], 4), round(c[1], 4))


def across(R, d, deg, r, width):
    """A thin ring of middle radius r about the place d from the centre at deg, as two arcs that meet where it crosses the circle R: the outer, the
    inner. (A "ring" would paint standing crop over what it crosses.)"""
    half = math.degrees(math.acos((R * R - d * d - r * r) / (2 * d * r)))
    x, y = (round(v, 4) for v in polar(d, deg))
    return [arc(r - width / 2, r + width / 2, deg - half, deg + half, x, y), arc(r - width / 2, r + width / 2, deg + half, deg - half, x, y)]


def _outside():
    out = []

    def add(name, shapes, *tags, **more):
        out.append(dict(designs.case(name, "outside the ring", shapes, tags=("trial", "outside") + tags), **more))

    # separate discs round it: one place of the seven empty, one disc smaller
    add("outer_discs", [ring(19.0, 20.0), ring(10.5, 11.3), circle(0, 0, 5.2)]
        + [circle(*polar(26.5, 360 * k / 7 + 12), 1.9 if k == 5 else 2.7) for k in range(7) if k != 2])
    # petals of thin curved path, standing on it
    petals = []
    for k in range(11):
        a = 360 * k / 11 + 5
        tip = polar(28.6, a)
        petals += [bent(polar(17.8, a - 13), tip, -1.1, 0.6), bent(polar(17.8, a + 13), tip, 1.1, 0.6)]
    add("outer_petals", [ring(17.2, 18.1), circle(0, 0, 6.0)] + petals)
    # flattened points standing on it, every third one longer
    add("outer_points", [ring(20.0, 21.0), ring(8.6, 9.6)]
        + [polygon([polar(20.6, 40 * k - 9), polar(29.5 if k % 3 == 0 else 26.0, 40 * k), polar(20.6, 40 * k + 9)]) for k in range(9)])
    # small rings that straddle it, unevenly placed: one with a disc in it, one with its outer half flattened
    R = 20.4
    small = [q for a in (18, 104, 231, 301) for q in across(R, R, a, 4.2, 0.7)]
    x, y = polar(R, 104)
    hx, hy = (round(v, 4) for v in polar(R, 231))
    add("straddling_rings", [ring(20.0, 20.8), circle(0, 0, 7.5)] + small + [circle(x, y, 1.8), arc(0.0, 4.2, 141, 321, hx, hy)])
    # a second ring crossing it, with a disc at its centre
    add("crossing_ring", [ring(20.4, 21.4), circle(0, 0, 4.5)] + across(20.9, 19.0, 75, 11.0, 0.9) + [circle(*polar(19.0, 75), 5.0)])
    # a chain of ever smaller discs leading away, the last by itself
    add("disc_chain", [ring(15.6, 16.5), ring(6.2, 7.2), path([polar(16.2, 205), polar(31.2, 205)], 0.6)]
        + [circle(*polar(d, 205), r) for d, r in ((20.9, 2.4), (26.6, 1.9), (31.2, 1.4), (34.4, 1.0))])
    # controls
    plain = [ring(19.2, 20.2)] + [circle(*polar(12.5, 60 * k + 20), 2.8) for k in range(6)] + [circle(0, 0, 4.0)]
    add("nothing_outside", plain, "control")
    add("nothing_outside_trails", plain, "control", field={"trails": 4})
    add("nothing_outside_patchy", plain, "control", field={"patches": 16})
    return out


def _lit():
    """Parts 2 to 5: low sun, light tracks, thin curves and fine texture."""
    out = []

    def add(name, shapes, tag, **more):
        out.append(dict(designs.case(name, "light, tracks and texture", shapes, tags=("trial", tag)), **more))

    # blocks of three diamonds, seven of them: one diamond flattened, one flattened (or filled with tufts), one left standing
    side, step = 4.4, 4.4 * math.sqrt(3) + 0.7
    plain, second, stand = [], [], []
    for x, y in [(0.0, 0.0)] + [polar(step, 60 * k + 8) for k in range(6)]:
        c = [polar(side, 60 * k + 38, (x, y)) for k in range(6)]
        for k, cells in enumerate((plain, second, stand)):
            cells.append([(x, y), c[2 * k], c[2 * k + 1], c[(2 * k + 2) % 6]])
    blocks = [ring(17.6, 19.8)] + [polygon(P) for P in plain + second] + [dict(polygon(P), fill="standing") for P in stand]
    add("diamonds", blocks, "shadow")
    add("diamonds_shadow", blocks, "shadow", shadow=True)
    add("diamonds_tufts", blocks, "tufts", tufts=light.tufts([[round(v, 4) for v in p] for p in P] for P in second))
    # light tracks across the design of the controls of part 1, whose tracks are dark
    bare = next(c for c in _outside() if c["name"] == "nothing_outside")["design"]["shapes"]
    add("light_tracks", bare, "tracks", tracks="light")
    add("changing_tracks", bare, "tracks", tracks="changing")
    # petals of thin curved path between two rings, each crossing its neighbours
    petals = []
    for k in range(9):
        a = 40 * k + 7
        tip = polar(20.2, a)
        petals += [bent(polar(8.6, a - 28), tip, -2.4, 0.6), bent(polar(8.6, a + 28), tip, 2.4, 0.6)]
    add("curved_petals", [ring(20.0, 20.9), ring(8.0, 8.9), circle(0, 0, 4.0)] + petals, "curves")
    # spiral arms of thin path, a wide one and a narrow one in turn, each a third of a turn
    arms = [path([polar(4.2 + 15.0 * (t / 24) ** 1.25, 45 * k + 125 * t / 24) for t in range(25)], 0.7 if k % 2 == 0 else 0.4) for k in range(8)]
    add("spiral_arms", [ring(19.0, 20.4), circle(0, 0, 4.6)] + arms, "curves")
    return out


def cases():
    return _outside() + _lit()


# ---------------------------------------------------------------- the field round them

def _trail(rng, lines, R):
    """Points of a trail: from a place on a tramline, on foot, to the ring, never quite straight."""
    starts = []
    for p, u in lines:
        for t in np.arange(-60.0, 60.0, 1.0):
            q = p - (p @ u) * u + t * u
            if R + TRAIL_REACH_M[0] <= np.hypot(*q) <= min(R + TRAIL_REACH_M[1], VIEW_M):
                starts.append(q)
    if not starts:
        a = rng.uniform(0, 2 * math.pi)
        starts = [VIEW_M * np.array([math.cos(a), math.sin(a)])]
    p = starts[rng.integers(len(starts))]
    a = math.atan2(p[1], p[0]) + rng.uniform(-0.6, 0.6)                 # the ring is reached somewhere near, not at its nearest point
    q = R * np.array([math.cos(a), math.sin(a)])
    n = max(8, int(np.hypot(*(q - p)) / 0.5))
    t = np.linspace(0, 1, n)[:, None]
    side = np.array([-(q - p)[1], (q - p)[0]]) / np.hypot(*(q - p))
    sway = sum(rng.normal(0, 0.8 / k) * np.sin(math.pi * k * t) for k in (1, 2, 3, 4))
    return p + t * (q - p) + sway * side


def field(case, lines, seed, ppm, half):
    """(trampled crop (n, n) uint8, how far each ground pixel's standing crop goes towards flattened crop's colour (n, n)) for case["field"]."""
    import cv2
    want, R = case["field"], max(s.get("r_out", 0) for s in case["design"]["shapes"])
    n = int(round(2 * half * ppm))
    px = lambda P: np.stack([(P[:, 0] + half) * ppm - 0.5, (half - P[:, 1]) * ppm - 0.5], 1)  # noqa: E731
    trod, tint = np.zeros((n, n), np.uint8), np.zeros((n, n), np.float32)
    rng = np.random.default_rng([seed, 3012])
    for _ in range(want.get("trails", 0)):
        P = _trail(rng, lines, R)
        cv2.polylines(trod, [np.round(px(P) * 16).astype(np.int32)], False, 1, max(1, int(round(rng.uniform(*TRAIL_M) * ppm))), cv2.LINE_8, 4)
    for k in range(want.get("patches", 0)):
        a, d = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform((R + 1) ** 2, VIEW_M ** 2))
        long, wide = rng.uniform(*PATCH_M), rng.uniform(0.4, 0.9)
        t = np.arange(72) * math.pi / 36
        r = 1 + sum(rng.normal(0, 0.12) * np.cos(j * t + rng.uniform(0, 6.3)) for j in (2, 3, 4, 5))
        turn = rng.uniform(0, math.pi)
        x, y = long * r * np.cos(t), long * wide * r * np.sin(t)
        P = np.stack([d * math.cos(a) + x * math.cos(turn) - y * math.sin(turn), d * math.sin(a) + x * math.sin(turn) + y * math.cos(turn)], 1)
        one = np.zeros((n, n), np.float32)
        cv2.fillPoly(one, [np.round(px(P) * 16).astype(np.int32)], 1.0, cv2.LINE_8, 4)
        tint += cv2.GaussianBlur(one, (0, 0), 0.5 * ppm) * rng.uniform(*PATCH_SHARE) * (1 if k % 2 else -1)      # paler and darker in turn
    return trod, np.clip(tint, -PATCH_SHARE[1], PATCH_SHARE[1])
