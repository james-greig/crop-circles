"""Parts the tidied (idealised) layer used to lose, each on a made-up design whose right answer is known.

- a disc painted over by a standing area whose outline had been made a circle (as in CC-2020-GB-0005);
- the gap between two thin rings, filled in by an area drawn after them (CC-2020-GB-0024);
- two triangles in the middle of a four-fold design, outvoted by the averaging (CC-2021-GB-0017);
- thin curves whose copies lie further out of place than they are wide (CC-2020-GB-0021);
- a thin ring about another centre than the rest of the design, broken up by the averaging (CC-2021-GB-0017).

Needs numpy and OpenCV (the tracing environment, README.md); skipped otherwise.
"""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geometry import trace  # noqa: E402

try:
    import numpy as np
    import cv2
    from geometry import vectorise as vz
except ImportError:
    np = cv2 = vz = None

N, K = 800, 10.0                       # photo px, px per metre
F = {"cx": 400.0 * 8 / K, "cy": 400.0 * 8 / K, "s": 8 / K, "work": 8.0, "A": None, "Ainv": None}


def disc(r, fill="flat", x=0.0, y=0.0):
    return {"type": "circle", "cx": x, "cy": y, "r": r, "fill": fill}


def open_holed(shapes):
    """The shapes drawn the way the site draws them: a ring's hole is left open, showing what is under it."""
    m = np.zeros((N, N), np.uint8)
    for s in shapes:
        if s["type"] == "ring":
            band = vz.paint([disc(s["r_out"], x=s["cx"], y=s["cy"])], F, (N, N))
            m[(band & ~vz.paint([disc(s["r_in"], x=s["cx"], y=s["cy"])], F, (N, N)) & 1) > 0] = 1
        else:
            on = vz.paint([dict(s, fill="flat")], F, (N, N)) > 0
            m[on] = 1 if s.get("fill", "flat") == "flat" else 0
    return m


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class CoveredParts(unittest.TestCase):
    def setUp(self):
        self.ppm, self.C = trace.px_per_m(F), trace.to_px(F, (0, 0))

    def test_disc_under_a_standing_circle_is_drawn_again(self):
        truth = vz.paint([disc(7), disc(4.4, "standing"), disc(3.1)], F, (N, N))
        shapes, moved = vz.repaint_covered([disc(7), disc(3.1), disc(4.4, "standing")], F, truth, self.C, 9 * self.ppm)
        self.assertEqual(moved, 1)
        self.assertEqual([s["r"] for s in shapes], [7, 4.4, 3.1])
        self.assertEqual(int((vz.paint(shapes, F, (N, N)) != truth).sum()), 0)

    def test_thin_ring_drawn_as_paths_under_a_standing_star(self):
        """Twelve short paths make a ring round a disc; the standing star about them is drawn later. A stray
        path under it that the map does not show has to stay covered (CC-2020-GB-0007)."""
        at = lambda r, k: [r * math.cos(math.pi * k / 12), r * math.sin(math.pi * k / 12)]  # noqa: E731
        ring = [{"type": "path", "points": [at(9.6, 2 * k), at(9.6, 2 * k + 2)], "width": 0.9, "fill": "flat"}
                for k in range(12)]
        star = {"type": "polygon", "fill": "standing", "points": [at(13 if k % 2 else 10.6, k) for k in range(24)]}
        truth = vz.paint([disc(28), star, disc(7.5)] + ring, F, (N, N))
        shapes, moved = vz.repaint_covered([disc(28)] + ring + [star, disc(7.5)], F, truth, self.C, 30 * self.ppm)
        self.assertEqual(moved, 12)
        self.assertEqual(int((vz.paint(shapes, F, (N, N)) != truth).sum()), 0)
        bare = vz.paint([disc(28), star, disc(7.5)], F, (N, N))
        self.assertEqual(vz.repaint_covered([disc(28)] + ring + [star, disc(7.5)], F, bare, self.C, 30 * self.ppm)[1], 0)

    def test_an_area_the_map_shows_whole_stays_whole(self):
        """The same shapes on a map with no disc in the standing area: nothing is brought back."""
        truth = vz.paint([disc(7), disc(4.4, "standing")], F, (N, N))
        _, moved = vz.repaint_covered([disc(7), disc(3.1), disc(4.4, "standing")], F, truth, self.C, 9 * self.ppm)
        self.assertEqual(moved, 0)

    def test_gap_between_two_rings_is_not_filled(self):
        """A flattened disc whose hole holds a thin ring and a disc. The standing area round the hole is drawn
        after them, and then the flattened collar round the hole, whose outline cuts inside the hole's edge."""
        blades = {"type": "polygon", "fill": "standing", "points": [
            [(24 if k % 2 else 15) * math.cos(math.pi * k / 9), (24 if k % 2 else 15) * math.sin(math.pi * k / 9)]
            for k in range(18)]}
        collar = {"type": "polygon", "fill": "flat", "points": [
            [r * math.cos(math.pi * k / 9), r * math.sin(math.pi * k / 9)] for k, r in enumerate([10.55, 11.8] * 9)]}
        inner = [disc(10.5, "standing"), disc(9.3), disc(8.4, "standing"), disc(5.3)]
        truth = vz.paint([disc(30), blades, collar] + inner, F, (N, N))
        shapes, moved = vz.repaint_covered([disc(30)] + inner + [blades, collar], F, truth, self.C, 31 * self.ppm)
        self.assertEqual(moved, 4)
        ground = lambda before, hole: not (vz.paint(before, F, (N, N)) & vz.paint([dict(hole, fill="flat")], F, (N, N))).any()  # noqa: E731
        shapes = vz._rings(shapes, ground)
        self.assertEqual(int((vz.paint(shapes, F, (N, N)) != truth).sum()), 0)
        self.assertLess(float((open_holed(shapes) != truth).mean()), 1e-4)
        self.assertTrue(any(s["type"] == "ring" and s["r_out"] == 9.3 for s in shapes))

    def test_hole_over_flattened_crop_is_not_left_open(self):
        ground = lambda before, hole: not (vz.paint(before, F, (N, N)) & vz.paint([dict(hole, fill="flat")], F, (N, N))).any()  # noqa: E731
        square = {"type": "polygon", "points": [[-9, -9], [9, -9], [9, 9], [-9, 9]], "fill": "flat"}
        two = [disc(8), disc(6, "standing")]
        self.assertEqual([s["type"] for s in vz._rings([square] + two, ground)], ["polygon", "circle", "circle"])
        self.assertEqual([s["type"] for s in vz._rings(two + [square], ground)], ["ring", "polygon"])


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class CentreOfTheTurns(unittest.TestCase):
    """The centre a symmetric design is averaged about is the design's own (it was half a pixel of the small copy off)."""

    def blades(self, x, y, n=5):
        turn = lambda q, a: [x + q[0] * math.cos(a) - q[1] * math.sin(a), y + q[0] * math.sin(a) + q[1] * math.cos(a)]  # noqa: E731
        shapes = [disc(4, x=x, y=y)]
        for i in range(n):
            a = 2 * math.pi * i / n
            shapes.append({"type": "polygon", "points": [turn(q, a) for q in ((8, -3), (30, 1), (8, 5))], "fill": "flat"})
        return vz.paint(shapes, F, (N, N))

    def test_a_design_turns_about_its_own_centre(self):
        ppm, C = trace.px_per_m(F), trace.to_px(F, (0, 0))
        for x, y in ((0.0, 0.0), (0.4, -0.3)):
            got = vz.symmetry_centre(self.blades(x, y), C, 32 * ppm, ppm)
            want = trace.to_px(F, (x, y))
            self.assertLess(math.dist(got, want) / ppm, 0.03, (x, y))

    def test_the_small_copy_turns_onto_itself(self):
        flat = self.blades(0, 0)
        copy, inside = vz._disc_map(flat, trace.to_px(F, (0, 0)), 32 * trace.px_per_m(F))
        self.assertGreater(vz._agree(copy, vz._turn(copy, 72), inside), 0.95)

    def test_the_small_copy_keeps_the_centre_in_its_middle(self):
        """At both sizes used, and for small and large designs: a disc about C comes out about the point _turn turns
        about. This is what symmetry_centre, symmetry_scores, _band_score and band_symmetries all rest on."""
        C = trace.to_px(F, (3.3, -2.1))
        for size in (128, vz.SYM_PX):
            for across in (30, 60):
                R = across / 2 * trace.px_per_m(F)
                copy, _ = vz._disc_map(vz.paint([disc(across / 4, x=3.3, y=-2.1)], F, (N, N)), C, R, size)
                yy, xx = np.mgrid[:size, :size]
                got = [float((v * copy).sum() / copy.sum()) for v in (xx, yy)]
                self.assertLess(math.dist(got, (size / 2 - 0.5,) * 2), 0.1, (size, across))

    def test_each_ring_turns_about_its_own_centre(self):
        """Six triangles in the middle about a point 0.6 m from the outer ones' centre: band_centres finds both."""
        shapes = []
        for x, tri in ((0.0, ((14, -3), (26, 1), (14, 3))), (0.6, ((3, -0.6), (8, 0.8), (3, 1)))):
            for i in range(6):
                a = math.pi * i / 3
                shapes.append({"type": "polygon", "fill": "flat", "points": [
                    [x + q[0] * math.cos(a) - q[1] * math.sin(a), q[0] * math.sin(a) + q[1] * math.cos(a)] for q in tri]})
        ppm, C = trace.px_per_m(F), tuple(trace.to_px(F, (0, 0)))
        bands = vz.band_centres(vz.paint(shapes, F, (N, N)), C, 31 * ppm, ppm, {"order": 6, "mirror": None})
        self.assertLess(math.dist(trace.to_m(F, bands[0][2]), (0.6, 0.0)), 0.03)
        self.assertEqual([b[2] for b in bands[1:]], [C, C])


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class RingOrders(unittest.TestCase):
    """A four-fold design (four discs in a ring round a large flattened disc). What stands in the large disc
    is averaged over the repeats it has itself."""
    SYM = {"order": 4, "mirror": 0.0}

    def design(self, middle, damage=()):
        big = [disc(36), disc(35, "standing"), disc(13)] + [
            disc(5, x=24 * math.cos(a), y=24 * math.sin(a)) for a in (0, math.pi / 2, math.pi, 1.5 * math.pi)]
        for a in middle:            # a triangle's three walls, standing, pointing at the centre
            t = [(3 * math.cos(a), 3 * math.sin(a))] + [(11 * math.cos(a + d), 11 * math.sin(a + d)) for d in (-0.35, 0.35)]
            big += [{"type": "path", "points": [list(t[i]), list(t[(i + 1) % 3])], "width": 0.8, "fill": "standing"}
                    for i in range(3)]
        big += [disc(r, "standing" if f else "flat", x, y) for x, y, r, f in damage]
        return vz.paint(big, F, (N, N))

    def averaged(self, flat):
        ppm, C = trace.px_per_m(F), tuple(map(float, trace.to_px(F, (0, 0))))
        bands = [(lo * ppm, hi * ppm, C) for lo, hi in ((0, 12), (12, 24), (24, 36))]
        syms = vz.band_symmetries(flat, self.SYM, bands, ppm)
        m = (vz.symmetrise_bands(flat, C, self.SYM, bands, ppm, syms) >= 0.5).astype(np.uint8)
        yy, xx = np.mgrid[:N, :N]
        return syms, m, np.hypot(xx - C[0], yy - C[1]) < 11.2 * ppm

    def test_two_triangles_survive_in_a_four_fold_design(self):
        flat = self.design((0, math.pi))
        syms, m, middle = self.averaged(flat)
        self.assertEqual([s["order"] for s in syms], [2, 4, 4])
        self.assertIsNotNone(syms[0]["mirror"])
        self.assertLess(float((m != flat)[middle].mean()), 0.01)
        # averaged as four-fold, they are lost
        whole = vz.symmetrise(flat, tuple(map(float, trace.to_px(F, (0, 0)))), self.SYM) >= 0.5
        lost = (flat == 0) & middle
        self.assertGreater(float(whole[lost].mean()), 0.8)

    def test_two_triangles_a_quarter_turn_from_the_mirror(self):
        """Turned 45 degrees they still have two mirror lines, of the design's other pair."""
        flat = self.design((math.pi / 4, 1.25 * math.pi))
        syms, m, middle = self.averaged(flat)
        self.assertEqual(syms[0]["order"], 2)
        self.assertEqual(round(syms[0]["mirror"]) % 90, 45)
        self.assertLess(float((m != flat)[middle].mean()), 0.01)

    def test_four_triangles_one_damaged_are_still_four(self):
        whole = self.design([k * math.pi / 2 for k in range(4)])
        flat = self.design([k * math.pi / 2 for k in range(4)], damage=[(8.5, 0.0, 2.5, False)])
        syms, m, middle = self.averaged(flat)
        self.assertEqual([s["order"] for s in syms], [4, 4, 4])
        self.assertLess(float((m != whole)[middle].mean()), 0.01)

    def test_a_ring_damaged_all_round_keeps_the_designs_order(self):
        """Damage can leave two of the four copies alike and the rest less so: that is no two-fold ring."""
        middle = [k * math.pi / 2 for k in range(4)]
        whole = self.design(middle)
        flat = self.design(middle, damage=[(1, 8.5, 2.6, False), (-1, -8.5, 2.6, False), (6, 6, 1.5, True)])
        syms, m, inside = self.averaged(flat)
        self.assertEqual([s["order"] for s in syms], [4, 4, 4])

    def test_specks_in_a_plain_disc_get_no_order_of_their_own(self):
        syms, m, middle = self.averaged(self.design((), damage=[(6, 2, 1.0, True), (-3, 7, 1.4, True)]))
        self.assertEqual([s["order"] for s in syms], [4, 4, 4])
        self.assertGreater(float(m[middle].mean()), 0.999)


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class CurveCopies(unittest.TestCase):
    """Six thin curves, ring to disc, each up to half a metre out of place: too far for averaging, whose copies
    then miss one another. The curves drawn are those the photo shows, whole, and no others."""

    @classmethod
    def setUpClass(cls):
        rng = np.random.default_rng(5)
        cls.ppm, cls.C = trace.px_per_m(F), np.array(trace.to_px(F, (0, 0)), float)
        yy, xx = np.mgrid[:N, :N]
        d = np.hypot(xx - cls.C[0], yy - cls.C[1])
        cls.inside = (d < 33 * cls.ppm).astype(np.uint8)
        cls.flat = ((d < 7 * cls.ppm) | ((d > 28 * cls.ppm) & (d < 32 * cls.ppm))).astype(np.uint8)
        cls.noise = cv2.GaussianBlur(rng.normal(0, 1, (N, N)).astype(np.float32), (0, 0), 0.8) * 0.12
        cls.true = [cls.curve(k, 0.5 * math.sin(2.1 * k + 1)) for k in range(6)]

    @classmethod
    def curve(cls, k, off=0.0):
        """A curve from the inner disc to the outer ring, px: its centre 20 m out, moved `off` metres."""
        a = k * math.pi / 3
        r = 18.0
        cx, cy = 18.0 + off, 9.0
        t = np.radians(np.linspace(0, 360, 3601))
        x, y = cx + r * np.cos(t), cy + r * np.sin(t)
        q = np.hypot(x, y)
        on = np.nonzero((q > 7) & (q < 28) & (x * 9 - y * 18 < 0))[0]        # the branch on one side of its centre
        run = max(np.split(on, np.nonzero(np.diff(on) > 1)[0] + 1), key=len)
        X, Y = cx * math.cos(a) - cy * math.sin(a), cx * math.sin(a) + cy * math.cos(a)
        return (cls.C[0] + X * cls.ppm, cls.C[1] + Y * cls.ppm, r * cls.ppm, t[run[0]] + a, t[run[-1]] + a, 0.3 * cls.ppm)

    def colour(self, curves):
        m = self.flat.astype(np.float32)
        for cx, cy, r, t0, t1, w in curves:
            t = np.linspace(t0, t1, 300)
            q = np.round(np.stack([cx + r * np.cos(t), cy + r * np.sin(t)], 1) * 16).astype(np.int32)
            on = np.zeros_like(self.flat)
            cv2.polylines(on, [q], False, 1, 3, cv2.LINE_8, 4)
            m = np.maximum(m, on * 0.75)
        return cv2.GaussianBlur(m, (0, 0), 0.8) + self.noise

    def copies(self, seen, drawn, more=()):
        none = np.zeros_like(self.flat)
        sym = {"order": 6, "mirror": None}
        return vz.curve_copies(seen, list(more), self.colour(drawn), self.flat, none, self.ppm, self.inside,
                               tuple(self.C), lambda r: sym)

    def far(self, q, others):
        """How far q's ends and middle lie from the nearest of others, metres."""
        three = lambda c: np.array([[c[0] + c[2] * math.cos(t), c[1] + c[2] * math.sin(t)]  # noqa: E731
                                    for t in (c[3], 0.5 * (c[3] + c[4]), c[4])])
        return min(float(np.hypot(*(three(q) - three(o)).T).max()) for o in others) / self.ppm

    def test_every_curve_whole_from_three_seen(self):
        got, copied = self.copies(self.true[:3], self.true)
        self.assertEqual((len(got), copied), (6, 3))
        for q in self.true:
            self.assertLess(self.far(q, got), 1.2)
        self.assertEqual(got[0], next(q for q in self.true[:3] if q == got[0]))         # seen ones as they were seen

    def test_a_copy_the_photo_does_not_show_is_not_drawn(self):
        got, copied = self.copies(self.true[:3], self.true[:5])
        self.assertEqual((len(got), copied), (5, 2))
        self.assertGreater(self.far(self.true[5], got), 5)

    def test_a_piece_is_not_drawn_beside_the_whole(self):
        cx, cy, r, t0, t1, w = self.true[4]
        piece = (cx, cy, r, t0 + 0.4 * (t1 - t0), t1, w)
        got, _ = self.copies(self.true[:3] + [piece], self.true, more=[(cx, cy, r, t0, t0 + 0.4 * (t1 - t0), w)])
        self.assertEqual(len(got), 6)

    def test_a_curve_with_no_copy_in_the_photo_is_a_stray(self):
        cx, cy, r, t0, t1, w = self.true[0]
        x, y = np.array([cx, cy]) - self.C
        a = math.radians(30)                            # half way between two of them
        stray = (self.C[0] + x * math.cos(a) - y * math.sin(a), self.C[1] + x * math.sin(a) + y * math.cos(a), r,
                 t0 + a, t1 + a - 0.3, w)
        got, _ = self.copies(self.true[:3] + [stray], self.true + [stray])
        self.assertEqual(len(got), 6)
        self.assertGreater(self.far(stray, got), 5)
        self.assertEqual(self.copies([self.true[0]], self.true[:1])[0], [])
        self.assertEqual(len(self.copies([self.true[0]], self.true[:2])[0]), 2)

    def beside(self, k):
        """A second line by curve k, as CC-2021-GB-0017's was read: 0.2 m from it at one end, 1.1 m by the middle."""
        cx, cy, r, t0, t1, w = self.true[k]
        three = [(cx + (r + off * self.ppm) * math.cos(t), cy + (r + off * self.ppm) * math.sin(t))
                 for t, off in ((t0, 0.2), (0.5 * (t0 + t1), 1.1), (t1, 1.3))]
        x, y, R = vz._circ3(*map(np.array, three))
        a = [math.atan2(q[1] - y, q[0] - x) for q in three]
        return (x, y, R, a[0], a[0] + (a[2] - a[0]) % (2 * math.pi), 0.8 * w)

    def test_a_line_read_twice_is_drawn_once(self):
        """CC-2021-GB-0017: a second, weaker ridge 1.1 m beside a curve in one repeat only."""
        extra = self.beside(1)
        got, _ = self.copies(self.true + [extra], self.true)
        self.assertEqual(len(got), 6)
        self.assertGreater(self.far(extra, got), 0.5)
        self.assertLess(self.far(self.true[1], got), 0.1)               # the one the photo shows is the one kept

    def test_a_true_double_line_stays_double(self):
        pairs = self.true + [self.beside(k) for k in range(6)]
        got, _ = self.copies(pairs, pairs)
        self.assertEqual(len(got), 12)

    def test_none_seen_keeps_what_the_average_gave(self):
        got, copied = self.copies([], self.true, more=self.true)
        self.assertEqual((got, copied), (self.true, 0))
        self.assertEqual(len(self.copies([], self.true, more=self.true[:4])[0]), 4)

    def test_what_the_average_gave_at_few_of_its_places_is_not_drawn(self):
        """The averaged map is the same at all six: a search that finds a curve at three of them or fewer found it by chance (bends_5,
        hard, seed 360: at one of five, an 11 m curve the photo has nothing of)."""
        for n in (1, 2, 3):
            self.assertEqual(self.copies([], self.true, more=self.true[:n]), ([], 0))

    def test_what_the_average_gave_and_the_photo_does_not_show_is_not_drawn(self):
        cx, cy, r, t0, t1, w = self.true[0]
        x, y = np.array([cx, cy]) - self.C
        a = math.radians(27)
        between = (self.C[0] + x * math.cos(a) - y * math.sin(a), self.C[1] + x * math.sin(a) + y * math.cos(a), r, t0 + a, t1 + a, w)
        self.assertEqual(self.copies([], self.true, more=[between, *self.true[1:]])[0], self.true[1:])
        # in one place only: one line in one copy is in the average too
        self.assertEqual(self.copies([], self.true[:1], more=self.true)[0], [])


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class RingsAside(unittest.TestCase):
    """A thin ring about another centre than the rest of the design."""

    def setUp(self):
        self.ppm, self.C = trace.px_per_m(F), tuple(map(float, trace.to_px(F, (0, 0))))
        self.sym = {"order": 4, "mirror": None}
        self.inside = np.ones((N, N), np.uint8)
        self.rest = [disc(5, x=22 * math.cos(a), y=22 * math.sin(a)) for a in (0, math.pi / 2, math.pi, 1.5 * math.pi)]

    def found(self, flat):
        av = vz.symmetrise(flat, self.C, self.sym) >= 0.5
        return av, vz.rings_off_centre(flat, av, self.C, 36 * self.ppm, self.inside, self.ppm)

    def test_broken_by_the_average_it_is_put_back_whole(self):
        flat = vz.paint([disc(35, x=0.9), disc(34, "standing", x=0.9)] + self.rest, F, (N, N))
        av, rings = self.found(flat)
        ring = vz.paint([disc(35, x=0.9), disc(34, "standing", x=0.9)], F, (N, N)) > 0
        self.assertLess(av[ring].mean(), 0.7)
        self.assertEqual(len(rings), 1)
        c, f, put_back = vz.lay_aside(flat.astype(np.float32), flat, rings, self.ppm)
        self.assertEqual(int(f[ring].sum()), 0)
        c, f = put_back(vz.symmetrise(c, self.C, self.sym), (vz.symmetrise(f, self.C, self.sym) >= 0.5).astype(np.uint8))
        self.assertLess(float((f != flat).mean()), 0.002)

    def test_one_the_average_keeps_is_left_with_its_discs(self):
        """0.3 m off and 1.4 m wide, with small discs on it: it lives through the averaging, and stays in it."""
        rim = [disc(1.8, x=33.6 * math.cos(a), y=33.6 * math.sin(a)) for a in (0.4, 0.4 + math.pi / 2, 0.4 + math.pi,
                                                                              0.4 + 1.5 * math.pi)]
        flat = vz.paint([disc(35, x=0.3), disc(33.6, "standing", x=0.3)] + rim + self.rest, F, (N, N))
        self.assertEqual(self.found(flat)[1], [])


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class RoundSided(unittest.TestCase):
    """A narrow flattened strip round a standing ring, twelve standing triangles beyond it (CC-2020-GB-0007).
    Found as straight paths end to end, it gave the ring's round edge corners."""

    def design(self, sides=None):
        """The standing middle is round, or has this many straight sides."""
        at = lambda r, deg: [r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))]  # noqa: E731
        middle = disc(8.9, "standing") if sides is None else {
            "type": "polygon", "fill": "standing", "points": [at(9.5, 360 * (k + 0.5) / sides) for k in range(sides)]}
        tips = [{"type": "polygon", "fill": "standing", "points": [at(10.3, 30 * k - 11), at(10.3, 30 * k + 11), at(12.6, 30 * k)]}
                for k in range(12)]
        return vz.paint([disc(20), middle, disc(7.6)] + tips, F, (N, N))

    def sorted_out(self, flat):
        ppm, C = trace.px_per_m(F), trace.to_px(F, (0, 0))
        inside = np.ones((N, N), np.uint8)
        # as in vectorise where the crop round the ring is taken for standing: only the disc is painted
        painted = vz.paint([disc(7.6)], F, (N, N))
        yy, xx = np.mgrid[:N, :N]
        near = flat * (np.hypot(xx - C[0], yy - C[1]) < 12 * ppm).astype(np.uint8)
        paths = vz.thin_paths(near.astype(np.float32), near, painted, ppm, inside)
        circles = [(C[0], C[1], 8.9 * ppm, 360.0)]
        return paths, vz.round_sided(paths, flat, circles, ppm)

    def test_strips_along_a_round_edge_are_not_straight_paths(self):
        paths, (kept, bends) = self.sorted_out(self.design())
        self.assertGreater(len(paths), 5)
        self.assertEqual((len(kept), bends), (0, len(paths)))

    def test_a_ring_with_straight_sides_keeps_its_paths(self):
        """Twelve straight sides lie within 0.3 m of a circle, but closer to straight lines."""
        paths, (kept, bends) = self.sorted_out(self.design(12))
        self.assertGreater(len(paths), 5)
        self.assertEqual((len(kept), bends), (len(paths), 0))

    def test_a_straight_path_past_a_circle_is_kept(self):
        ppm, C = trace.px_per_m(F), trace.to_px(F, (0, 0))
        path = {"type": "path", "points": [[-14, 9.6], [14, 9.6]], "width": 0.9, "fill": "flat"}
        flat = vz.paint([disc(9), disc(8, "standing"), path], F, (N, N))
        a, b = (tuple(map(float, trace.to_px(F, q))) for q in path["points"])
        given = [(a, b, 0.9 * ppm)]
        self.assertEqual(vz.round_sided(given, flat, [(C[0], C[1], 9 * ppm, 360.0)], ppm), (given, 0))



@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class RoundOutline(unittest.TestCase):
    """The outline of an area on a circle the search found and choose_circles dropped (CC-2020-GB-0024's second
    ring, flattened crop beyond it): a circle only if that explains it better than straight sides do."""
    PPM, R = 11.5, 11.3

    def outline(self, sides=None, rough=0.1, seed=0):
        """Points (px) along a closed edge, wandering by rough metres (rms): round, or with straight sides."""
        n = 800
        a = np.arange(n) / n * 2 * math.pi
        r = np.full(n, self.R)
        if sides:
            half = math.pi / sides
            r = self.R * math.cos(half) * (1 + half ** 2 / 6) / np.cos(a % (2 * half) - half)
        z = np.fft.irfft(np.fft.rfft(np.random.default_rng(seed).normal(size=n)) * np.exp(-(np.arange(n // 2 + 1) / 60) ** 2), n)
        r = (r + z / z.std() * rough) * self.PPM
        return np.c_[300 + r * np.cos(a), 300 + r * np.sin(a)]

    def judged(self, *a, **k):
        P = self.outline(*a, **k)
        return vz.round_outline(P, [vz.fit_circle(P), (300.0, 300.0, 5 * self.PPM)], self.PPM)

    def test_a_ragged_round_edge_is_its_circle(self):
        for seed in range(6):
            c = self.judged(seed=seed)
            self.assertIsNotNone(c)
            self.assertAlmostEqual(c[2] / self.PPM, self.R, delta=0.05)

    def test_straight_sides_are_kept(self):
        """All of a 12-sided outline lies within SNAP_M of a circle, so that alone would round it off."""
        for sides in (6, 9, 12):
            for seed in range(6):
                self.assertIsNone(self.judged(sides, seed=seed), (sides, seed))

    def test_an_outline_part_way_round_is_not_a_circle(self):
        P = self.outline(rough=0.03)
        cut = np.r_[P[:560], np.linspace(P[559], P[0], 200)]
        self.assertIsNone(vz.round_outline(cut, [(300.0, 300.0, self.R * self.PPM)], self.PPM))

    def test_smooth_gives_the_circle_only_with_one_found(self):
        P = self.outline()
        c = tuple(vz.fit_circle(P))
        loop = vz.outline_edges(P, self.PPM, [])
        self.assertEqual(vz.smooth([loop], self.PPM)[0][0][0], "polygon")
        near = (c[0] + 1, c[1], c[2] - 1)              # the search's circle, a pixel out: the outline places it
        (kind, geo, rms), = vz.smooth([loop], self.PPM, unused=[near])[0]
        self.assertEqual(kind, "circle")
        self.assertAlmostEqual(geo[2] / self.PPM, self.R, delta=0.03)
        self.assertAlmostEqual(rms / self.PPM, 0.1, delta=0.02)
        twelve = vz.outline_edges(self.outline(12, rough=0.05), self.PPM, [])
        self.assertEqual(vz.smooth([twelve], self.PPM, unused=[c])[0][0][0], "polygon")

    def test_an_outline_already_a_circle_is_left_as_it_was(self):
        P = self.outline(rough=0.05)
        c = tuple(vz.fit_circle(P))
        loop = [dict(e, circle=c) for e in vz.outline_edges(P, self.PPM, [])]
        self.assertEqual(vz.smooth([loop], self.PPM)[0], vz.smooth([loop], self.PPM, unused=[(c[0] + 1, c[1], c[2])])[0])

if __name__ == "__main__":
    unittest.main()
