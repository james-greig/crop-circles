"""The camera fit (src/geometry/camera.py): tracks drawn through a known camera, then fitted back."""

import math
import sys
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import numpy as np
    import scipy  # noqa: F401
    import cv2  # noqa: F401
    from benchmark import render
    from geometry import camera
    from benchmark import camera_bench
except ImportError:
    np = render = camera = camera_bench = None


def tracks_through(cam, offsets, gauge=1.9, angle=0.3, noise=0.4, seed=0, stray=None):
    """Straight, parallel tramlines on the ground (centred at offsets, m, across the direction angle), seen
    through cam: [(track 1 px, track 2 px)]. stray: (tramline index, track index, share) of points pushed off."""
    rng = np.random.default_rng(seed)
    u = np.array([math.cos(angle), math.sin(angle)])
    n = np.array([-u[1], u[0]])
    out = []
    for j, m in enumerate(offsets):
        pair = []
        for i, side in enumerate((-1, 1)):
            t = np.linspace(-32, 32, 260)
            g = t[:, None] * u + (m + side * gauge / 2) * n
            x, y = render.ground_to_photo(cam, g[:, 0], g[:, 1])
            p = np.column_stack([x, y]) + rng.normal(0, noise, (len(t), 2))
            if stray and stray[0] == j and stray[1] == i:
                k = int(stray[2] * len(p))
                p[:k] += 12 * np.array([-0.3, 1.0])
            pair.append(p)
        out.append(tuple(pair))
    return out


def ring_through(cam, r=30.0, k=12, seed=1):
    rng = np.random.default_rng(seed)
    th = np.linspace(0, 2 * math.pi, k, endpoint=False)
    x, y = render.ground_to_photo(cam, r * np.cos(th), r * np.sin(th))
    return np.column_stack([x, y]) + rng.normal(0, 1.0, (k, 2))


def true_across(cam, pt, angle):
    n = np.array([-math.sin(angle), math.cos(angle)])
    def g(q):
        X, Y = render.photo_to_ground(cam, np.array([q[0]]), np.array([q[1]]))
        return np.array([X[0], Y[0]])
    G = g(pt)
    gx, gy = g(pt + [1.0, 0]) - G, g(pt + [0, 1.0]) - G
    return math.hypot(gx @ n, gy @ n)


@unittest.skipIf(camera is None, "needs numpy, SciPy and OpenCV (the tracing environment)")
class Fit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cam = render.camera(render.CONDITIONS["hard"], np.random.default_rng(4))
        cls.size = render.PHOTO_SIZE

    def solve(self, tracks, ring=None, **kw):
        w, h = self.size
        return camera.solve(tracks, ring, w, h, samples=kw.pop("samples", 6), **kw)

    def test_lens_and_scale_across_the_tracks(self):
        offs = [-24.0, -12.0, 0.0, 12.0, 24.0]
        sol = self.solve(tracks_through(self.cam, offs), even=True)
        d = camera.describe(sol)
        self.assertAlmostEqual(d["tracks_only"]["k"], self.cam["k"], delta=0.005)
        truth = true_across(self.cam, np.array(sol["at"]), 0.3)
        self.assertLess(abs(d["tracks_only"]["m_per_px_across"] / truth - 1), 0.005)
        self.assertEqual(d["notes"], [])
        self.assertTrue(all(abs(g - camera.GAUGE_M) < 0.01 for g in d["gauges_m"]))

    def test_tracks_alone_do_not_measure_the_stretch_along_them(self):
        sol = self.solve(tracks_through(self.cam, [-12.0, 0.0, 12.0]))
        self.assertEqual(sorted(sol["tracks_only"]["not_measured"]), ["a", "b"])
        self.assertIn("outer ring a circle", " ".join(self.solve(tracks_through(self.cam, [-12.0, 0.0, 12.0]),
                                                                 ring_through(self.cam))["assumptions"]))

    def test_ring_assumed_measures_the_overall_scale(self):
        sol = self.solve(tracks_through(self.cam, [-24.0, -12.0, 0.0, 12.0, 24.0]), ring_through(self.cam), even=True)
        d = camera.describe(sol)
        self.assertEqual(d["ring_assumed"]["not_measured"], [])
        self.assertEqual(d["notes"], [])                       # a round ring does not pull against the tracks
        self.assertIn("ring_pull", d)
        pt = np.array(sol["at"])
        X, Y = render.photo_to_ground(self.cam, np.array([pt[0], pt[0] + 1, pt[0]]), np.array([pt[1], pt[1], pt[1] + 1]))
        truth = math.sqrt(abs((X[1] - X[0]) * (Y[2] - Y[0]) - (Y[1] - Y[0]) * (X[2] - X[0])))
        self.assertLess(abs(d["ring_assumed"]["m_per_px"] / truth - 1), 0.02)

    def test_a_tramline_on_the_wrong_pair_is_left_out_and_said(self):
        tr = tracks_through(self.cam, [-24.0, -12.0, 0.0, 12.0, 24.0])
        wide = tracks_through(self.cam, [6.0], gauge=3.8, seed=5)
        sol = self.solve(tr[:2] + wide + tr[2:])
        self.assertEqual(sol["kept"], [0, 1, 3, 4, 5])
        self.assertIn("left out", sol["notes"][0])

    def test_a_held_lens_stays_where_it_is(self):
        tracks = tracks_through(self.cam, [-12, 0, 12])
        sol = self.solve(tracks, ring_through(self.cam), hold_k=self.cam["k"] + 0.01, samples=2)
        for name in ("tracks_only", "ring_assumed"):
            self.assertAlmostEqual(sol[name]["p"][0], self.cam["k"] + 0.01, places=3)
            self.assertTrue(sol[name]["lens_held"])
        self.assertIn("lens is held", " ".join(sol["notes"]))

    def test_missing_tramlines_are_counted_on_the_ground(self):
        # seen from the side, the gaps in the photo shrink with distance: a gap of 2 there can look like 3
        steep = render.camera(dict(render.CONDITIONS["hard"], tilt=45), np.random.default_rng(4))
        mids = [-48, 0, 24, 48, 72]
        for angle in (0.0, math.pi):              # the missing one on the far side, then on the near side
            sol = self.solve(tracks_through(steep, mids, angle=angle), ring_through(steep), even=True, samples=2)
            f = sol["ring_assumed"]
            self.assertTrue(f["even"])
            steps = np.abs(np.diff(np.sort(f["mult"])))
            self.assertEqual(sorted(steps.tolist()), [1, 1, 1, 2])
            self.assertAlmostEqual(f["p"][0], steep["k"], delta=0.01)
            g = [x["gauge_units"] for x in sol["gauges"]]
            self.assertLess(max(g) / min(g), 1.05)

    def test_uneven_tramlines_are_not_forced_even(self):
        tracks = tracks_through(self.cam, [-24, 0, 33])
        sol = self.solve(tracks, ring_through(self.cam), even=True, samples=2)
        self.assertFalse(sol["ring_assumed"]["even"])
        self.assertIn("even spacing not used", " ".join(sol["notes"]))

    def test_two_gauges_that_cannot_both_be_right_are_refused(self):
        sol = self.solve(tracks_through(self.cam, [-12, 12]), ring_through(self.cam), samples=2)
        self.assertEqual(camera.doubts(sol), [])
        sol["gauges"][0]["gauge_units"] *= 1.38          # as on CC-2020-GB-0005's second photo: 2.62 and 1.90 m
        self.assertIn("gauges disagree", " ".join(camera.doubts(sol)))

    def error(self, tracks):
        """(size error at the formation %, its stated sd %, the fit), a true ring marked and one tramline or more seen."""
        ring = ring_through(self.cam)
        sol = self.solve(tracks, ring, samples=4)
        pt = np.array(sol["at"])
        X, Y = render.photo_to_ground(self.cam, pt[0] + np.array([0, 1.0, 0]), pt[1] + np.array([0, 0, 1.0]))
        true = math.sqrt(abs((X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0])))
        return 100 * (sol["numbers"]["ring"]["overall"] / true - 1), camera.describe(sol)["ring_assumed"]["scale_sd_pct"], sol

    def test_two_tramlines_say_less_than_three(self):
        # nothing shows that one of two is measured too wide, so the stated error must allow for it
        tr = tracks_through(self.cam, [-12, 0, 12])
        two = [camera._widened(*tr[0], 0.05), tr[2]]
        err, sd, _ = self.error(two)
        self.assertGreater(abs(err), 1.5)
        self.assertLess(abs(err), 2.5 * sd)
        self.assertLess(self.error(tr)[1], 0.6)

    def test_a_true_camera_is_possible_and_a_false_pair_makes_one_that_is_not(self):
        tr = tracks_through(self.cam, [-12, 12])
        err, sd, sol = self.error(tr)
        self.assertLess(np.hypot(*camera.impossible(sol["ring_assumed"]["p"])), 0.02)
        self.assertLess(abs(sol["possible_shift_pct"]), 1)
        self.assertNotIn("no camera", " ".join(sol["notes"]))
        err, sd, sol = self.error([tr[0], camera._widened(*tr[1], -0.3)])
        self.assertGreater(abs(err), 8)
        self.assertLess(abs(err), 3 * sd)
        self.assertIn("no camera", " ".join(sol["notes"]))

    def test_impossible(self):
        s = -0.5 * math.log(math.cos(0.5))                # tilted by 0.5 along x
        self.assertAlmostEqual(np.hypot(*camera.impossible([0, s, 0, 0.5 * math.tan(0.5), 0])), 0, places=9)
        self.assertAlmostEqual(np.hypot(*camera.impossible([0, s, 0, 0, 0.2])), 0.2, places=9)      # across the tilt
        self.assertGreater(np.hypot(*camera.impossible([0, s, 0, 2 * math.tan(0.5), 0])), 0.5)      # far too strong
        self.assertAlmostEqual(np.hypot(*camera.impossible([0, 0, 0, 0.1, 0])), 0.1, places=9)      # and no tilt at all

    def test_a_lens_at_its_limit_is_refused(self):
        sol = self.solve(tracks_through(self.cam, [-12, 0, 12]), ring_through(self.cam), samples=2)
        sol["ring_assumed"]["p"][0] = -camera.BOUNDS["k"]
        self.assertIn("limit", " ".join(camera.doubts(sol)))

    def test_ring_marks_off_any_circle_are_said(self):
        ring = ring_through(self.cam)
        ring[::3] += 25
        self.assertIn("off any circle", " ".join(self.solve(tracks_through(self.cam, [-12, 0, 12]), ring,
                                                            samples=2)["notes"]))

    def test_no_majority_means_nothing_dropped(self):
        gs = [{"gauge_units": g, "se_units": 1e-4} for g in (1.0, 1.3, 1.7)]
        self.assertEqual(camera.odd_gauges(gs), [])
        gs = [{"gauge_units": g, "se_units": 1e-4} for g in (1.0, 1.01, 0.99, 1.5)]
        self.assertEqual(camera.odd_gauges(gs), [3])

    def test_stray_points_are_discounted(self):
        offs = [-24.0, -12.0, 0.0, 12.0, 24.0]
        sol = self.solve(tracks_through(self.cam, offs, stray=(2, 0, 0.2)), even=True)
        d = camera.describe(sol)
        self.assertAlmostEqual(d["tracks_only"]["k"], self.cam["k"], delta=0.01)
        self.assertGreater(d["tracks_only"]["strays"], 0.015)     # 20% of one track in ten = 2%

    def test_the_same_every_time(self):
        tr = tracks_through(self.cam, [-12.0, 0.0, 12.0])
        a, b = camera.describe(self.solve(tr, seed=3)), camera.describe(self.solve(tr, seed=3))
        self.assertEqual(a, b)


@unittest.skipIf(camera is None, "needs numpy, SciPy and OpenCV (the tracing environment)")
class Model(unittest.TestCase):
    def test_no_lens_no_tilt_is_a_plain_scaling(self):
        centre, R = camera.frame(1000, 800)
        pts = np.array([[500.0, 400.0], [900.0, 100.0], [10.0, 790.0]])
        g = camera.to_ground(np.zeros(5), centre, R, pts)
        self.assertLess(float(np.max(np.abs(g - (pts - centre) / R))), 1e-12)

    def test_stretch_keeps_area(self):
        H = camera.homography([0.0, 0.4, -0.2, 0.0, 0.0])
        self.assertAlmostEqual(float(np.linalg.det(H[:2, :2])), 1.0, places=9)


@unittest.skipIf(camera is None, "needs numpy, SciPy and OpenCV (the tracing environment)")
class Wired(unittest.TestCase):
    """The camera inside the correction (rectify.solve_photo), on a synthetic photo."""

    @classmethod
    def setUpClass(cls):
        import tempfile
        from benchmark import designs
        from geometry import rectify
        cls.rectify = rectify
        cls.tmp = tempfile.TemporaryDirectory()
        work = Path(cls.tmp.name)
        cls.saved = rectify.OUT_DIR, rectify.IMAGES
        rectify.OUT_DIR, rectify.IMAGES = work, work
        sc = render.scene(designs.by_name()["ring_6_discs"], "hard", 2)
        ph = render.photo(sc)
        cls.cam, (w, h) = ph["camera"], ph["size"]
        path = work / "photo.jpg"
        cv2.imwrite(str(path), ph["image"], [cv2.IMWRITE_JPEG_QUALITY, 100])
        cls.rec = rectify.solve_photo("CC-0000-BM-0001", "synthetic", "", path, w, h, ph["marks"])
        cls.path, cls.size, cls.marks = path, (w, h), ph["marks"]

    @classmethod
    def tearDownClass(cls):
        cls.rectify.OUT_DIR, cls.rectify.IMAGES = cls.saved
        cls.tmp.cleanup()

    def test_the_correction_carries_the_camera_and_its_lens(self):
        res = self.rec["result"]
        self.assertTrue(res["camera"]["used"])
        self.assertAlmostEqual(res["lens"]["k"], self.cam["k"], delta=0.01)
        self.assertIn("outer ring a circle", " ".join(res["camera"]["assumptions"]))
        self.assertIsNotNone(res["lens_free_solve"])

    def test_corrected_pixels_per_metre(self):
        res = self.rec["result"]
        th = np.linspace(0, 2 * math.pi, 24, endpoint=False)
        u, v = render.ground_to_photo(self.cam, 20 * np.cos(th), 20 * np.sin(th))
        q = np.array([self.rectify.to_corrected(self.rec, p) for p in zip(u, v)])
        r = np.hypot(*(q - q.mean(0)).T)
        self.assertLess(abs(r.mean() / 20 / res["camera"]["px_per_m"] - 1), 0.02)
        self.assertLess(r.std() / r.mean(), 0.01)                # the ground ring comes out round

    def test_without_the_camera_the_old_correction(self):
        self.rectify.USE_CAMERA = False
        try:
            w, h = self.size
            rec = self.rectify.solve_photo("CC-0000-BM-0002", "synthetic", "", self.path, w, h, self.marks)
        finally:
            self.rectify.USE_CAMERA = True
        self.assertFalse(rec["result"]["camera"]["used"])
        self.assertIsNone(rec["result"]["lens"])

    def test_no_tramline_marked_uses_automatic_seeds_and_says_so(self):
        w, h = self.size
        marks = dict(self.marks, tramlines=[], even=[])
        rec = self.rectify.solve_photo("CC-0000-BM-0003", "synthetic", "", self.path, w, h, marks)
        res = rec["result"]
        self.assertTrue(res["auto_tramlines"]["found"])
        self.assertEqual(rec["marks"]["tramlines"], [])            # the marks stay as clicked
        sources = {e["source"] for g in res["snapped"] for e in g}
        self.assertNotIn("marked", sources)
        self.assertIn("automark", sources)
        self.assertTrue(res["camera"]["used"])

    def test_a_refused_camera_falls_back_and_says_why(self):
        w, h = self.size
        with unittest.mock.patch.object(camera, "doubts", lambda sol: ["the gauges disagree"]):
            rec = self.rectify.solve_photo("CC-0000-BM-0004", "synthetic", "", self.path, w, h, self.marks)
        cam = rec["result"]["camera"]
        self.assertFalse(cam["used"])
        self.assertIn("the gauges disagree", cam["why"])
        self.assertIsNone(rec["result"]["lens"])
        self.assertEqual(len(self.rectify.camera_tracks(rec, self.path)), len(cam["kept"]))

    def test_where_the_gauges_disagree_the_marked_tramlines_are_used(self):
        good = tracks_through(self.cam, (-16.0, 14.0, 24.0))
        bad = tracks_through(self.cam, (-28.0,), gauge=2.9) + tracks_through(self.cam, (3.0,), gauge=1.2)
        w, h = self.size

        def entries(source):
            return [{"ok": True, "source": "found", "tracks_px": t} for t in bad] + \
                [{"ok": True, "source": source, "tracks_px": t} for t in good]
        cam, why = self.rectify.camera_correction([ring_through(self.cam)], [entries("marked")], [False], w, h, draws=2)
        self.assertIsNone(why)
        self.assertEqual(cam["record"]["kept"], [3, 4, 5])           # numbered among all that were found
        self.assertIn("only the tramlines a person marked", " ".join(cam["record"]["notes"]))
        cam, why = self.rectify.camera_correction([ring_through(self.cam)], [entries("found")], [False], w, h, draws=2)
        self.assertIn("gauges disagree", why)

    def test_a_fit_with_no_size_is_refused_not_a_crash(self):
        w, h = self.size
        snapped = [[{"ok": True, "source": "found", "tracks_px": t} for t in tracks_through(self.cam, (-16.0, 14.0))]]
        was = camera.fit
        with unittest.mock.patch.object(camera, "fit", lambda *a, **k: dict(was(*a, **k), gauge_units=0.0)):
            cam, why = self.rectify.camera_correction([ring_through(self.cam)], snapped, [False], w, h, draws=2)
        self.assertIsNone(cam)
        self.assertIn("fit no camera", why)

    def test_the_wheel_tracks_are_found_again_from_the_record(self):
        # the record keeps no points; the same photo and marks must give the camera's own tracks back
        tracks = self.rectify.camera_tracks(self.rec, self.path)
        kept = self.rec["result"]["camera"]["kept"]
        self.assertEqual(len(tracks), len(kept))
        w, h = self.size
        sol = camera.solve(tracks, self.marks["circles"][0], w, h, even=self.rec["result"]["camera"]["even"], samples=2)
        self.assertAlmostEqual(sol["ring_assumed"]["p"][0], self.rec["result"]["lens"]["k"], places=6)


@unittest.skipIf(camera is None, "needs numpy, SciPy and OpenCV (the tracing environment)")
class CameraBench(unittest.TestCase):
    def test_compare_finds_size_and_ignores_turn_shift_and_mirror(self):
        t = camera_bench._truth_points()
        th = 0.7
        R = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]])
        est = (t * [1, -1]) @ R.T * 1.03 + [5.0, -2.0]
        c = camera_bench.compare(t, est)
        self.assertAlmostEqual(c["scale_err_pct"], 3.0, places=6)
        self.assertLess(c["shape_rms_m"], 1e-9)

    def test_compare_sees_a_stretch_as_shape(self):
        t = camera_bench._truth_points()
        self.assertGreater(camera_bench.compare(t, t * [1.02, 0.98])["shape_rms_m"], 0.2)

    def test_true_scale_of_a_plain_camera(self):
        cam = render.camera(render.CONDITIONS["clean"], np.random.default_rng(0))
        u0, v0 = render.ground_to_photo(cam, np.array([0.0]), np.array([0.0]))
        s = camera_bench.true_scale(cam, np.array([u0[0], v0[0]]), np.array([0.0, 1.0]))
        self.assertAlmostEqual(s["overall"], 1 / render.CONDITIONS["clean"]["ppm"], delta=1e-3 / render.CONDITIONS["clean"]["ppm"])


if __name__ == "__main__":
    unittest.main()
