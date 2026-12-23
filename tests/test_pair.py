"""Tests for correcting two photos of a formation together (src/geometry/pair.py).

A synthetic field: a ring around a three-fold design (so it lines up just as well turned by 120 degrees),
crossed by evenly spaced tramlines, on textured crop. Photo 2 is the same ground turned, scaled and given a
little perspective.

Needs numpy and OpenCV (the tracing environment, README.md); skipped otherwise:
    ~/research/crop-circles-env/bin/python -m unittest tests.test_pair
"""
import math
import sys
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geometry import homography as hg  # noqa: E402

try:
    import numpy as np
    import cv2
    import scipy  # noqa: F401
    from benchmark import render, repeat
    from geometry import camera, pair, rectify
except ImportError:
    np = cv2 = pair = render = repeat = camera = rectify = None

N = 900
C = (450.0, 450.0)
RING_R = 250.0
TRAM_Y = [260.0, 560.0, 860.0]          # evenly spaced, not symmetric about the centre


def ground(seed=0, trams=True):
    rnd = np.random.default_rng(seed)
    img = cv2.GaussianBlur(rnd.normal(90, 12, (N, N)).astype(np.float32), (0, 0), 1.2)
    cv2.circle(img, (450, 450), int(RING_R), 200, 14)
    cv2.circle(img, (450, 450), 40, 200, -1)
    for k in range(3):                  # three spokes, each with a blob beside it: three-fold, not more
        a = math.radians(90 + 120 * k)
        p = (450 + 60 * math.cos(a), 450 + 60 * math.sin(a))
        q = (450 + 230 * math.cos(a), 450 + 230 * math.sin(a))
        cv2.line(img, tuple(map(int, p)), tuple(map(int, q)), 200, 12)
        b = math.radians(90 + 120 * k + 25)
        cv2.circle(img, (int(450 + 160 * math.cos(b)), int(450 + 160 * math.sin(b))), 22, 200, -1)
    for y in TRAM_Y if trams else []:
        cv2.line(img, (0, int(y)), (N - 1, int(y)), 170, 5)
    return np.clip(img, 0, 255).astype(np.uint8)


def view(deg, scale, persp=(0.0, 0.0)):
    """Ground -> photo 2: turned and scaled about the centre, then a little perspective."""
    a = math.radians(deg)
    ca, sa = scale * math.cos(a), scale * math.sin(a)
    s = np.array([[ca, -sa, C[0] - ca * C[0] + sa * C[1]], [sa, ca, C[1] - sa * C[0] - ca * C[1]], [0, 0, 1.0]])
    p = np.array([[1, 0, 0], [0, 1, 0], [persp[0], persp[1], 1.0]])
    t = np.array([[1, 0, C[0]], [0, 1, C[1]], [0, 0, 1.0]]) @ p @ np.array([[1, 0, -C[0]], [0, 1, -C[1]], [0, 0, 1.0]])
    return t @ s


def record(h):
    """A rectify record for a 'photo' that is the ground seen through h, corrected as it stands (H = I)."""
    ring = [(C[0] + RING_R * math.cos(t), C[1] + RING_R * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 24,
                                                                                          endpoint=False)]
    lines = [[(0.0, y), (N - 1.0, y)] for y in TRAM_Y]
    return {"formation_id": "CC-2000-XX-0000", "photo_size": [N, N],
            "marks": {"circles": [pair.apply(h, ring).tolist()]},
            "result": {"H": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
                       "tramlines": [[pair.apply(h, ln).tolist() for ln in lines]], "tramline_even": [True],
                       "tramline_check": {"tramline_noise_px": [0.5]}}}


def bgr(g):
    return cv2.cvtColor(g, cv2.COLOR_GRAY2BGR)


@unittest.skipIf(np is None, "needs numpy and OpenCV (the tracing environment)")
class TestPair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = ground()
        cls.h2 = view(131.0, 0.85, (6e-5, -4e-5))
        cls.img2 = cv2.warpPerspective(ground(seed=1), cls.h2, (N, N))   # same design, its own crop texture
        cls.rec1, cls.rec2 = record(np.eye(3)), record(cls.h2)

    def test_tramlines_settle_the_turn(self):
        ring2 = pair.outer_ring(self.rec2)
        R, reg = pair.best_registration(bgr(self.g), pair.outer_ring(self.rec1), self.rec1,
                                        self.img2, ring2, self.rec2)
        self.assertTrue(reg["ok"], reg)
        self.assertEqual(reg["turn_by"], "tramlines")
        # R should undo the view: ground points seen in photo 2 land back where they are
        pts = [(C[0] + r * math.cos(t), C[1] + r * math.sin(t)) for r in (80, 200) for t in np.linspace(0, 6, 7)]
        back = pair.apply(R, pair.apply(self.h2, pts))
        self.assertLess(float(np.max(np.linalg.norm(back - np.array(pts), axis=1))), 1.5)
        self.assertLess(reg["tramlines"]["lattice_px"], 3.0)

    def test_many_tramlines_are_judged_where_the_photos_were_lined_up(self):
        # two hard synthetic photos (seed 2), rightly lined up: tramline offsets from the ring's centre, m.
        # The outermost gap is 1.3 m short, which repeated from the far edge was a miss of 5 m
        rows = lambda o: [[(0.0, 7 * y), (900.0, 7 * y)] for y in o]
        one = [-66.1, -41.61, -17.07, 7.27, 31.74, 56.37, 79.91, 103.27]
        two = [-112.88, -89.3, -65.69, -41.89, -17.25, 7.3, 31.93, 56.2, 79.41]
        ring = (450.0, 0.0, 7 * 25.0)
        got = pair.lattice_check(rows(one), rows(two), np.eye(3), ring)
        self.assertLess(got["lattice_px"], pair.LATTICE * got["gap_px"] / 5)
        # turned the other way round, the same tramlines still do not fit
        got = pair.lattice_check(rows(one), rows([-y for y in two]), np.eye(3), ring)
        self.assertGreater(got["lattice_px"], pair.LATTICE * got["gap_px"])

    def test_disagreement_is_the_perspective_left(self):
        # photo 2's "own correction" left the perspective in: the pair shows how far that is from a similarity
        R, reg = pair.best_registration(bgr(self.g), pair.outer_ring(self.rec1), self.rec1,
                                        self.img2, pair.outer_ring(self.rec2), self.rec2)
        got = pair.disagreement_pct(R, pair.outer_ring(self.rec2))
        ring = pair.outer_ring(self.rec2)
        pts = [(ring[0] + ring[2] * u, ring[1] + ring[2] * v) for u in np.linspace(-0.95, 0.95, 9)
               for v in np.linspace(-0.95, 0.95, 9) if u * u + v * v <= 0.95 ** 2]
        want = 100 * hg.distortion([[1, 0, 0], [0, 1, 0], [0, 0, 1]], pair.to_list(np.linalg.inv(self.h2)), pts)
        self.assertGreater(want, 1.0)
        self.assertAlmostEqual(got, want, delta=0.15 * want)

    def test_a_symmetric_design_alone_is_refused(self):
        rec1, rec2 = dict(self.rec1), dict(self.rec2)
        rec1["result"] = dict(rec1["result"], tramlines=[], tramline_even=[])
        rec2["result"] = dict(rec2["result"], tramlines=[], tramline_even=[])
        g, g2 = ground(trams=False), ground(seed=1, trams=False)     # without tramlines in the images either
        img2 = cv2.warpPerspective(g2, self.h2, (N, N))
        _, reg = pair.best_registration(bgr(g), pair.outer_ring(rec1), rec1, bgr(img2), pair.outer_ring(rec2), rec2)
        self.assertEqual(reg["turn_by"], "design")
        self.assertFalse(reg["ok"])

    def test_merge_counts_each_ring_and_tramline_once(self):
        own = pair.carried_marks(self.rec1, np.eye(3))
        carried = pair.carried_marks(self.rec2, np.linalg.inv(self.h2))   # back in photo 1's pixels
        carried[1][0].append([(0.0, TRAM_Y[0] - 300.0), (N - 1.0, TRAM_Y[0] - 300.0)])   # one photo 1 misses
        circles, sets, even, tram_px, merged = pair.merge_marks(self.rec1["result"]["H"], own, carried)
        self.assertEqual(len(circles), 1)
        self.assertEqual(len(circles[0]), 48)
        self.assertEqual(len(sets), 1)
        self.assertEqual(len(sets[0]), 4)
        self.assertEqual(merged["tramlines"]["added"], 1)
        self.assertEqual(len(merged["tramlines"]["same"]), 3)
        self.assertTrue(all(abs(m["offset_px"]) < 0.5 for m in merged["tramlines"]["same"]))

    def test_correct_pair_shares_one_frame(self):
        rep = pair.correct_pair(self.rec1, bgr(self.g), self.rec2, self.img2)
        self.assertTrue(rep["joint"], rep["registration"])
        self.assertEqual(rep["projective"], "full")
        # one ground point lands in the same place from either photo
        pts = [(450.0, 300.0), (600.0, 520.0), (330.0, 610.0)]
        a = pair.apply(rep["h_out1"], pts)
        b = pair.apply(rep["h_out2"], pair.apply(self.h2, pts))
        self.assertLess(float(np.max(np.linalg.norm(a - b, axis=1))), 1.5)
        self.assertLess(rep["after"]["roundness_pct"][0], 0.2)


ANGLE = 0.3
TRAMS = [-24.0, 0.0, 24.0]


def tracks_through(cam, mids, seed, shift=None):
    """Wheel tracks (1.9 m apart) on the ground at the midlines mids (m), seen through cam. shift: {index: m}
    moves a tramline sideways, as when its finder settled on the wrong pair of lines."""
    rng = np.random.default_rng(seed)
    u = np.array([math.cos(ANGLE), math.sin(ANGLE)])
    n = np.array([-u[1], u[0]])
    out = []
    for j, m in enumerate(mids):
        m = m + (shift or {}).get(j, 0.0)
        two = []
        for side in (-0.95, 0.95):
            g = np.linspace(-32, 32, 200)[:, None] * u + (m + side) * n
            p = np.column_stack(render.ground_to_photo(cam, g[:, 0], g[:, 1]))
            two.append(p + rng.normal(0, 0.3, p.shape))
        out.append(tuple(two))
    return out


@unittest.skipIf(np is None, "needs numpy, SciPy and OpenCV (the tracing environment)")
class LensPair(unittest.TestCase):
    """Two photos through cameras with different lenses, and the true map between them (no images needed)."""

    @classmethod
    def setUpClass(cls):
        hard = render.CONDITIONS["hard"]
        cls.cams = [render.camera(dict(hard, lens=k), np.random.default_rng(s)) for k, s in ((-0.06, 4), (-0.02, 9))]
        g = cls.cams[0]["H"] @ np.linalg.inv(cls.cams[1]["H"])      # lens-free photo 2 px -> lens-free photo 1 px
        cls.G = g / g[2, 2]
        cls.tracks = [tracks_through(c, TRAMS, i) for i, c in enumerate(cls.cams)]
        cls.recs = [cls.record(c, t, i) for i, (c, t) in enumerate(zip(cls.cams, cls.tracks))]

    @staticmethod
    def record(cam, tracks, seed):
        """A rectify record as solve_photo leaves it, from the tracks and a clicked 30 m ring."""
        th = np.linspace(0, 2 * math.pi, 12, endpoint=False)
        ring = np.column_stack(render.ground_to_photo(cam, 30 * np.cos(th), 30 * np.sin(th)))
        ring = (ring + np.random.default_rng(seed).normal(0, 1.0, ring.shape)).tolist()
        w, h = cam["size"]
        snapped = [[{"ok": True, "tracks_px": t} for t in tracks]]
        got, why = rectify.camera_correction([ring], snapped, [True], w, h)
        assert got, why
        t, _, _ = rectify.output_frame(got["H_m"], w, h, [ring], got["lens"])
        lines = [[tuple((a[i] + b[i]) / 2) for i in (0, -1)] for a, b in tracks]
        return {"formation_id": "CC-2000-XX-0000", "photo_size": [w, h], "marks": {"circles": [ring]},
                "result": {"H": hg.mat_mul(t, got["H_m"]), "lens": got["lens"], "tramlines": [lines],
                           "tramline_even": [True], "camera": dict(got["record"], px_per_m=t[0][0])}}

    def ground_error(self, rep, i):
        """Metres left between the joint correction of photo i and the ground, turn and shift aside."""
        X, Y = [v.ravel() for v in np.meshgrid(np.linspace(-25, 25, 7), np.linspace(-25, 25, 7))]
        px = np.column_stack(render.ground_to_photo(self.cams[i], X, Y))
        q = pair.apply(rep[f"h_out{i + 1}"], pair.lens_free(rep[f"lens{i + 1}"], px)) / rep["camera"]["px_per_m"]
        a, b = q - q.mean(0), np.column_stack([X, -Y])
        b = b - b.mean(0)
        best = np.inf
        for m in (b, b * [1, -1]):
            u, _, vt = np.linalg.svd(a.T @ m)
            best = min(best, float(np.sqrt(((a @ u @ vt - m) ** 2).sum(1).mean())))
        return best

    def test_points_go_from_photo_to_photo_through_both_lenses(self):
        X, Y = np.array([-20.0, 5.0, 75.0]), np.array([10.0, -25.0, 50.0])     # the last near the photo's edge
        one = np.column_stack(render.ground_to_photo(self.cams[0], X, Y))
        two = np.column_stack(render.ground_to_photo(self.cams[1], X, Y))
        lens = [{"k": c["k"], "centre": c["centre"].tolist(), "R": c["diag"]} for c in self.cams]
        got = np.array(pair.carry_points(lens[1], self.G, lens[0], two))
        self.assertLess(float(np.abs(got - one).max()), 0.02)
        self.assertGreater(float(np.abs(pair.apply(self.G, two) - one).max()), 2.0)   # the lens matters there

    def test_the_joint_camera_fits_both_photos(self):
        rep = pair.solve_pair_camera(self.recs[0], self.tracks[0], self.recs[1], self.tracks[1], self.G)
        self.assertEqual((len(rep["merged"]["same"]), rep["merged"]["added"], rep["merged"]["disputed"]), (3, 0, []))
        self.assertEqual(rep["merged"]["ring"], "both photos' marks")
        self.assertEqual(rep["lens1"], self.recs[0]["result"]["lens"])
        self.assertEqual(rep["lens2"], self.recs[1]["result"]["lens"])
        for i in (0, 1):
            self.assertLess(self.ground_error(rep, i), 0.25)
        self.assertIn("lens is held", " ".join(rep["camera"]["notes"]))

    def test_a_tramline_the_photos_disagree_on_is_left_out_and_said(self):
        moved = tracks_through(self.cams[1], TRAMS, 1, shift={2: 0.95})
        rep = pair.solve_pair_camera(self.recs[0], self.tracks[0], self.recs[1], moved, self.G)
        self.assertEqual(len(rep["merged"]["disputed"]), 1)
        self.assertAlmostEqual(abs(rep["merged"]["disputed"][0]), 0.95, delta=0.15)
        self.assertEqual(len(rep["camera"]["kept"]), 2)
        self.assertIn("left out", " ".join(rep["camera"]["notes"]))
        for i in (0, 1):
            self.assertLess(self.ground_error(rep, i), 0.4)

    def test_a_tramline_only_photo_2_shows_is_added(self):
        rep = pair.solve_pair_camera(self.recs[0], self.tracks[0][:2], self.recs[1], self.tracks[1], self.G)
        self.assertEqual((len(rep["merged"]["same"]), rep["merged"]["added"]), (2, 1))
        for i in (0, 1):
            self.assertLess(self.ground_error(rep, i), 0.25)

    def test_a_lens_without_its_tracks_is_refused(self):
        with self.assertRaises(ValueError):
            pair.correct_pair(self.recs[0], None, self.recs[1], None)

    def test_repeat_carries_a_trace_between_the_photos(self):
        # traces in metres of each photo's own correction: a ground point must land on itself
        X, Y = np.array([-20.0, 5.0, 25.0]), np.array([10.0, -25.0, 3.0])
        lens = [{"k": c["k"], "centre": c["centre"].tolist(), "R": c["diag"]} for c in self.cams]
        runs = [{"H": np.linalg.inv(c["H"]).tolist(), "lens": ln, "A": None, "frame": {"cx": 0.0, "cy": 0.0,
                 "ppm": 1.0}} for c, ln in zip(self.cams, lens)]
        runs[1].update(G=self.G.tolist(), G_lenses=lens)
        two = repeat.carry(runs[0], runs[1])
        with unittest.mock.patch.object(repeat.trace, "to_px", lambda f, p: p), \
                unittest.mock.patch.object(repeat.render, "frame_to_ground", lambda f, u, v: (u, v)):
            x, y = two(X, Y)
        self.assertLess(float(np.abs(np.r_[x - X, y - Y]).max()), 0.005)


if __name__ == "__main__":
    unittest.main()
