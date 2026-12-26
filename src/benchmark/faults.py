"""Probes for the harder designs (designs.harder): features that the scorer's own three kinds of probe cannot see.

Those (score.py: region, radius, round) ask whether a disc of crop is flattened, what a circle's radius is, and how round
the outer ring is. None of them notices a ring drawn about the wrong centre, a thin gap filled in half way round, a ring
drawn with corners, or a false arc a hand's breadth wide. These do:

  {"kind": "band", "x", "y", "r_in", "r_out", "want"}   a band about (x, y) must come out flattened or standing: score.FOUND
                     of it, SLACK_M (or a quarter of its width, if less) left out along each side;
  {"kind": "circle", "x", "y", "r", "tol"}              a circular edge must be shown along score.FOUND of what the design
                     shows of it, and the circle through it have its centre and its radius within tol metres;
  {"kind": "curve", "x", "y", "r", "a0", "a1", "width"} a thin curve (its middle line on that circle, a0 to a1 degrees) must
                     be shown along score.FOUND of itself: a strip across it, its middle within REACH_M of the true middle,
                     no more than SWELL_M too wide;
  {"kind": "sided", "x", "y", "r", "n", "deg"}          an edge with n straight sides, a corner at deg, must have them: the
                     n-fold wave that corners give, as the trace shows it, KEPT of the design's or more, corners in the
                     right places, and no more than 1 / KEPT of it;
  {"kind": "uncornered", "x", "y", "r"}                 a round edge, however ragged, must not be drawn with straight sides:
                     no more than STRAIGHT_SHARE of the way round may lie on sides STRAIGHT_M or longer;
  {"kind": "clear"}                                     nothing may be traced where no crop is flattened: no piece of CLEAR_M2
                     or more further than score.TOL_M from flattened crop, visitors' damage counting as flattened.

All are read on the ground from what the trace draws, except the straight sides, which are read from its outlines. The
truth passes every one of them (tests/test_harder_designs.py).
"""

import math

import cv2
import numpy as np

from benchmark import passmarks, render, score

KINDS = ("band", "circle", "curve", "sided", "uncornered", "clear")
SLACK_M = 0.15
REACH_M, SWELL_M = 0.35, 0.8       # as run.THIN_REACH_M and THIN_SWELL_M
KEPT = 0.5
STRAIGHT_M, STRAIGHT_SHARE = 1.0, 0.2
CLEAR_M2 = 1.0


def _at(m, X, Y, x, y):
    """The map m at ground points (x, y); 0 beyond it."""
    ppm = 1 / float(X[0, 1] - X[0, 0])
    j = np.floor((x - float(X[0, 0])) * ppm + 0.5).astype(int)
    i = np.floor((float(Y[0, 0]) - y) * ppm + 0.5).astype(int)
    ok = (i >= 0) & (i < m.shape[0]) & (j >= 0) & (j < m.shape[1])
    return np.where(ok, m[np.clip(i, 0, m.shape[0] - 1), np.clip(j, 0, m.shape[1] - 1)] > 0, False)


def _band(p, tm, X, Y):
    cut = min(SLACK_M, (p["r_out"] - p["r_in"]) / 4)
    d = np.hypot(X - p["x"], Y - p["y"])
    share = float((tm[(d >= p["r_in"] + cut) & (d <= p["r_out"] - cut)] > 0).mean())
    return share >= score.FOUND if p["want"] == "flat" else share <= 1 - score.FOUND, f"{share:.0%} flattened", p["want"]


def _circle(p, tm, dm, X, Y):
    want = f"{p['r']:.2f} m, within {p['tol']:.2f} m"
    seen = lambda m: passmarks.shown_edge(m, X, Y, p["x"], p["y"], p["r"], band=1.0)  # noqa: E731
    see = np.abs(seen(dm) - p["r"]) <= passmarks.AT_EDGE_M
    rr = np.where(see, seen(tm), np.nan)
    share = float(np.isfinite(rr).sum() / max(see.sum(), 1))
    if share < score.FOUND:
        return False, f"{share:.0%} of its edge shown", want
    x, y, r = passmarks.fit_edge(rr, p["x"], p["y"])
    off = math.hypot(x - p["x"], y - p["y"])
    return abs(r - p["r"]) <= p["tol"] and off <= p["tol"], f"{r:.2f} m, centre off {off:.2f} m", want


def _curve(p, tm, X, Y):
    r, w = p["r"], p["width"]
    sweep = (p["a1"] - p["a0"]) % 360
    a = np.radians(p["a0"] + np.arange(0.25, r * math.radians(sweep), 0.25) / r * 180 / math.pi)[:, None]
    off = np.arange(-(w / 2 + 1.0), w / 2 + 1.0, 0.02)
    on = _at(tm, X, Y, p["x"] + (r + off) * np.cos(a), p["y"] + (r + off) * np.sin(a))
    shown = 0
    for row in on:
        d = np.diff(np.r_[0, row.astype(np.int8), 0])
        runs = [((off[i] + off[j - 1]) / 2, (j - i) * 0.02) for i, j in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0])]
        if runs:
            mid, width = min(runs, key=lambda q: abs(q[0]))
            shown += abs(mid) <= REACH_M and width <= w + SWELL_M
    share = shown / len(on)
    return share >= score.FOUND, f"{share:.0%} of its length shown", "all of it"


def _wave(m, X, Y, p):
    """The n-fold wave of the edge as m shows it: (its size towards the design's corners, metres), or None."""
    rr = passmarks.shown_edge(m, X, Y, p["x"], p["y"], p["r"])
    ok = np.isfinite(rr)
    if ok.mean() < score.FOUND:
        return None
    a = np.radians(passmarks.RAYS[ok])
    t = p["n"] * (a - math.radians(p["deg"]))
    # the circle and its centre taken out, and the slow waves a bad correction leaves
    M = np.stack([np.cos(t), np.sin(t), np.ones_like(a)] + [f(k * a) for k in (1, 2, 3) for f in (np.cos, np.sin)], 1)
    return float(np.linalg.lstsq(M, rr[ok], rcond=None)[0][0])


def _sided(p, tm, dm, X, Y):
    true, got = _wave(dm, X, Y, p), _wave(tm, X, Y, p)
    want = f"{p['n']} sides"
    if got is None:
        return False, "edge not shown", want
    return KEPT <= got / true <= 1 / KEPT, f"corners {got / true:.0%} of their size", want


def _sides(P, G):
    """The length on the ground of the straight side each step of a closed outline belongs to. P: the outline as traced, a
    straight side of which may be cut into many steps (shapes.outline); G: the same points on the ground."""
    D = np.roll(P, -1, 0) - P
    turn = np.angle(np.exp(1j * (np.arctan2(D[:, 1], D[:, 0]) - np.arctan2(*np.roll(D, 1, 0).T[::-1]))))
    corner = np.abs(turn) > 1e-5                             # a circle turns 1e-3 or more at each of its steps
    side = np.cumsum(corner)
    side[side == 0] = side[-1]                               # the side the outline starts part way along
    return np.bincount(side, np.hypot(*(np.roll(G, -1, 0) - G).T))[side]


def _uncornered(p, tm, shapes, to_trace, X, Y):
    rr = passmarks.shown_edge(tm, X, Y, p["x"], p["y"], p["r"])
    want = "no straight sides"
    if np.isfinite(rr).mean() < score.FOUND:
        return False, "edge not shown", want
    a = np.radians(passmarks.RAYS)
    u = np.stack([np.cos(a), np.sin(a)], 1)
    straight = np.zeros(len(a), bool)
    for P, _ in render.outlines(shapes):                    # in painting order: the last outline at an edge is the one shown
        G = score.to_ground(to_trace, P)
        A = G - [p["x"], p["y"]]
        B = np.roll(A, -1, 0)
        D = B - A
        with np.errstate(divide="ignore", invalid="ignore"):
            det = u[:, :1] * D[:, 1] - u[:, 1:] * D[:, 0]                       # rays by sides
            dist = (A[:, 0] * D[:, 1] - A[:, 1] * D[:, 0]) / det
            t = (A[:, 0] * u[:, 1:] - A[:, 1] * u[:, :1]) / det
        here = (t >= 0) & (t < 1) & (dist > 0) & (np.abs(dist - rr[:, None]) <= 0.1)
        long = _sides(P, G) >= STRAIGHT_M
        straight = np.where(here.any(1), (here & long).any(1), straight)
    share = float(straight.mean())
    return share <= STRAIGHT_SHARE, f"{share:.0%} of it on straight sides", want


def _clear(tm, om, X, Y):
    ppm = 1 / float(X[0, 1] - X[0, 0])
    away = cv2.distanceTransform((om == 0).astype(np.uint8), cv2.DIST_L2, 5) > score.TOL_M * ppm
    n, _, st, _ = cv2.connectedComponentsWithStats(((tm > 0) & away).astype(np.uint8), connectivity=8)
    big = [v for v in st[1:n, cv2.CC_STAT_AREA] / ppm ** 2 if v >= CLEAR_M2]
    return not big, f"{sum(big):.1f} m² in {len(big)} pieces", "nothing"


def probe(p, tm, dm, om, X, Y, shapes, to_trace):
    """One probe's result, as score.score gives them. tm, dm, om: the ground flattened by the trace, by the design, and
    by the design and visitors."""
    ok, measured, want = {
        "band": lambda: _band(p, tm, X, Y),
        "circle": lambda: _circle(p, tm, dm, X, Y),
        "curve": lambda: _curve(p, tm, X, Y),
        "sided": lambda: _sided(p, tm, dm, X, Y),
        "uncornered": lambda: _uncornered(p, tm, shapes, to_trace, X, Y),
        "clear": lambda: _clear(tm, om, X, Y)}[p["kind"]]()
    return {"name": p["name"], "pass": bool(ok), "measured": measured, "want": want}
