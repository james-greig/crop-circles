"""Thin curved paths are drawn as curves, and straight ones stay straight (docs/notes/keep-curves-2026-12.md).

Each on a made-up crop map whose right answer is known. Needs numpy, scipy and OpenCV (the tracing environment, README.md);
skipped otherwise.
"""

import math
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import numpy as np
    import cv2
    import scipy  # noqa: F401
    from geometry import vectorise as vz
except ImportError:
    np = cv2 = vz = None

PPM, N = 12.0, 760                     # px a metre, map's side


def arc(a, b, bow, n=120):
    """Points (m, from the map's middle) of the arc from a to b whose middle lies bow metres off the straight line."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if not bow:
        return a + np.linspace(0, 1, n)[:, None] * (b - a)
    L = np.hypot(*(b - a))
    u = (b - a) / L
    v = np.array([-u[1], u[0]]) * math.copysign(1, bow)
    r = (L * L / 4 + bow * bow) / (2 * abs(bow))
    t = np.linspace(-1, 1, n) * 2 * math.atan2(2 * abs(bow), L)
    return (a + b) / 2 + v * (abs(bow) - r) + r * (np.sin(t)[:, None] * u + np.cos(t)[:, None] * v)


def field(lines, width=0.9, seed=0, ragged=0.05):
    """curved_paths' arguments: a map in which these paths (points, m) are flattened, their middle lines straying by ragged (m):
    about what they do on real photos."""
    m = np.zeros((N, N), np.uint8)
    for P in lines:
        cv2.polylines(m, [np.round((np.asarray(P) * PPM + N / 2) * 16).astype(np.int32)], False, 1, int(width * PPM), cv2.LINE_8, 4)
    rng = np.random.default_rng(seed)
    dx, dy = (cv2.GaussianBlur(rng.normal(0, 1, (N, N)).astype(np.float32), (0, 0), 0.3 * PPM) for _ in range(2))
    dx, dy = (d * ragged * PPM / d.std() for d in (dx, dy))
    y, x = np.mgrid[:N, :N].astype(np.float32)
    m = cv2.remap(m, x + dx, y + dy, cv2.INTER_NEAREST)
    c = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5) * 2 - 1
    return c, m, np.zeros_like(m), PPM, np.ones_like(m)


def off(chains, P):
    """How far (m) the drawn middle lines lie from the points P, at the most, and how much of P has one within 0.3 m."""
    at = []
    for cx, cy, r0, r1, t0, t1 in (a for chain in chains for a in chain):
        t = np.linspace(t0, t1, 200)
        at.append((np.array([cx, cy]) - N / 2 + (r0 + r1) / 2 * np.stack([np.cos(t), np.sin(t)], 1)) / PPM)
    d = np.hypot(*(np.concatenate(at)[:, None] - np.asarray(P)[None]).transpose(2, 0, 1))
    return d.min(1).max(), (d.min(0) < 0.3).mean()


@unittest.skipIf(vz is None, "needs numpy, scipy and OpenCV")
class CurvedPaths(unittest.TestCase):
    def test_an_arc_is_drawn_as_one_curve(self):
        for seed in range(4):
            P = arc((-9, -3), (8, 5), 3.0)
            got = vz.curved_paths(*field([P], seed=seed))
            self.assertEqual(len(got), 1)
            far, share = off(got, P)
            self.assertLess(far, 0.5)
            self.assertGreater(share, 0.95)
            a = got[0][0]
            self.assertAlmostEqual((a[3] - a[2]) / PPM, 0.9, delta=0.2)

    def test_two_curves_that_cross_are_two_curves(self):
        two = [arc((-10, -6), (10, 6), 3.0), arc((-10, 6), (10, -6), 3.0)]
        for seed in range(3):
            got = vz.curved_paths(*field(two, seed=seed))
            self.assertEqual(len(got), 2)
            for P in two:
                self.assertGreater(off(got, P)[1], 0.9)

    def test_a_curve_of_changing_curvature_is_a_chain_that_runs_smoothly(self):
        t = np.linspace(0, 1, 300)
        r, a = 4 + 21 * t ** 1.4, math.radians(170) * t
        P = np.stack([r * np.cos(a), r * np.sin(a)], 1)
        got = vz.curved_paths(*field([P]))
        self.assertEqual(len(got), 1)
        self.assertGreater(len(got[0]), 1)
        self.assertGreater(off(got, P)[1], 0.95)
        for one, two in zip(got[0], got[0][1:]):
            ends = [[(q[0] + (q[2] + q[3]) / 2 * math.cos(t), q[1] + (q[2] + q[3]) / 2 * math.sin(t)) for t in q[4:]] for q in (one, two)]
            self.assertLess(min(math.dist(p, q) for p in ends[0] for q in ends[1]), 0.05 * PPM)

    def test_straight_paths_do_not_bend(self):
        for seed in range(6):
            lines = [arc((-20, -8), (20, 9), 0), arc((-15, 12), (12, -14), 0)]
            for ragged in (0.05, 0.12):
                self.assertEqual(vz.curved_paths(*field(lines, seed=seed, ragged=ragged)), [])

    def test_a_path_with_corners_does_not_bend(self):
        C = [(-18, -6), (-12, -2.5), (-5.5, -1), (1, -1.8), (7, -4.6)]       # 6 to 7 m a piece, corners of 16 to 20 degrees
        P = np.concatenate([arc(p, q, 0) for p, q in zip(C, C[1:])])
        for seed in range(6):
            for ragged in (0.05, 0.12):
                self.assertEqual(vz.curved_paths(*field([P], seed=seed, ragged=ragged)), [])

    def test_a_curve_along_a_ring_already_drawn_is_left(self):
        c, m, _, ppm, inside = field([arc((-9, -3), (8, 5), 3.0)])
        self.assertEqual(vz.curved_paths(c, m, cv2.dilate(m, np.ones((3, 3), np.uint8)), ppm, inside), [])

    def test_a_whole_ring_is_left_to_the_ring_search(self):
        a = np.linspace(0, 2 * math.pi, 300)
        P = 10 * np.stack([np.cos(a), np.sin(a)], 1)
        self.assertEqual(vz.curved_paths(*field([P])), [])
        self.assertEqual(len(vz.curved_paths(*field([P[:200]]))), 1)            # two thirds of one is a curve

    def test_a_rim_between_two_wide_areas_is_left_to_their_outline(self):
        P = arc((-9, -3), (8, 5), 3.0)
        for both in (True, False):
            c, m, painted, ppm, inside = field([P])
            for q in (P[0], P[-1])[:2 if both else 1]:
                cv2.circle(m, tuple(int(v) for v in q * PPM + N / 2), int(3 * PPM), 1, -1)
            c = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5) * 2 - 1
            self.assertEqual(len(vz.curved_paths(c, m, painted, ppm, inside)), 0 if both else 1)      # an arm out of one area stays a curve

    def test_on_an_averaged_map_the_repeats_decide_together(self):
        """One place of a tidied design came out as a curve where its repeats were plainly straight (cornered_arms, rough, seed 361)."""
        at = [np.array([0.0, y]) for y in (-24, -12, 0, 12, 24)]

        def copies(X):
            """X moved to every other line's place."""
            here = min(at, key=lambda d: abs((X[:, 1].mean() - N / 2) / PPM - d[1]))
            return [X + (d - here) * PPM for d in at if d is not here]
        bent, line = arc((-8, 0), (8, 0), 0.7), arc((-8, 0.35), (8, 0.35), 0)
        for curves, kept in ((1, 0), (2, 0), (3, 3), (5, 5)):
            lines = [(bent if k < curves else line) + d for k, d in enumerate(at)]
            with self.subTest(curves=curves):
                self.assertEqual(len(vz.curved_paths(*field(lines, ragged=0.03))), curves)            # as measured: each by itself
                self.assertEqual(len(vz.curved_paths(*field(lines, ragged=0.03), copies)), kept)

    def test_a_repeat_as_good_as_a_tie_does_not_count_as_straight(self):
        """bends_5, hard, seed 386: two repeats of a true curve came out better straight by 0.4 and 0.8, and it was left out."""
        at = [np.array([0.0, y]) for y in (-20, 0, 20)]
        args = field([arc((-8, 0), (8, 0), 0.7) + d for d in at], ragged=0.03)
        copies = lambda X: [X + (d - e) * PPM for e in at if abs((X[:, 1].mean() - N / 2) / PPM - e[1]) < 5 for d in at if d is not e]  # noqa: E731
        real = vz._curve_of
        for worse, kept in ((-0.8, 1), (-5.0, 1), (-20.0, 0)):
            said = []

            def read(P, s, ppm):
                said.append(real(P, s, ppm))
                return said[0] if len(said) == 1 else (worse, None)
            with self.subTest(worse=worse), mock.patch.object(vz, "_curve_of", read):
                self.assertEqual(len(vz.curved_paths(*args, copies)), kept)

    def test_repeats_that_say_nothing_do_not_count(self):
        X = arc((-8, 0), (8, 0), 0.7) * PPM
        up = lambda k: X + np.array([0, 100.0 * k])  # noqa: E731
        copies = lambda P: [up(k) for k in (1, 2, 3, 4)]  # noqa: E731
        self.assertFalse(vz._denied(X, [], [X], copies, PPM))                               # none was read
        self.assertFalse(vz._denied(X, [up(1)], [X], copies, PPM))                          # one against one
        self.assertTrue(vz._denied(X, [up(1), up(2)], [X], copies, PPM))
        self.assertFalse(vz._denied(X, [up(1), up(2)], [X, up(3)], copies, PPM))
        self.assertFalse(vz._denied(X, [up(1)[:60], up(2)[:60], up(3)[60:]], [X], copies, PPM))       # half of each only

    def test_repeats_are_where_the_averaged_map_has_them(self):
        """The points' copies lie on the same crop: a map averaged as the tidied layer's is, every ring about its own centre."""
        P, away = (380.0, 380.0), (386.0, 377.0)
        sym = {"order": 5, "mirror": 20.0}
        bands, syms = [(0.0, 150.0, P), (150.0, 760.0, away)], [sym, dict(sym, order=3)]
        rng = np.random.default_rng(1)
        m = cv2.GaussianBlur(rng.normal(0, 1, (N, N)).astype(np.float32), (0, 0), 6)
        av = vz.symmetrise_bands(m, P, sym, bands, PPM, syms)
        read = lambda X: cv2.remap(av, *(X[:, None, k].astype(np.float32) for k in (0, 1)), cv2.INTER_LINEAR)[:, 0]  # noqa: E731
        for r, n in ((90, 5), (250, 3)):
            t = np.linspace(0.3, 0.9, 50)
            X = np.stack([P[0] + r * np.cos(t), P[1] + r * np.sin(t)], 1)
            got = vz.repeats(X, P, sym, bands, syms)
            self.assertEqual(len(got), 2 * n - 1)
            for Y in got:
                self.assertLess(np.abs(read(Y) - read(X)).max(), 0.1 * av.std())

    def test_a_path_is_told_once(self):
        chain = [(400.0, 400.0, 195.0, 205.0, 0.0, 1.2), (400.0, 400.0, 195.0, 205.0, 1.2, 2.0)]
        half, elsewhere = (400.0, 400.0, 195.0, 206.0, 0.05, 0.9), (400.0, 400.0, 100.0, 110.0, 0.0, 2.0)
        self.assertEqual(vz.longer_told([chain], [half, elsewhere], PPM), ([chain], [elsewhere]))
        # a ring told by its pieces already is left to them
        pieces = [(400.0, 400.0, 195.0, 206.0, a, a + 0.5) for a in (0.0, 0.5, 1.0, 1.5)]
        self.assertEqual(vz.longer_told([chain], pieces, PPM), ([], pieces))

    def test_empty_map(self):
        self.assertEqual(vz.curved_paths(*field([])), [])


if __name__ == "__main__":
    unittest.main()
