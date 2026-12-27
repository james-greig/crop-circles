"""Tests for the joint fit (src/geometry/fit.py): on edges made here, with no photo, so that only the fit is tested."""

import json
import math
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

try:
    import numpy as np
    from geometry import fit
except ImportError:                                   # the tracing environment only (README.md)
    np = None

FRAME = {"cx": 400.0, "cy": 300.0, "s": 0.8, "work": 8.0}          # 10 px a metre
CAMERA = {"H": [[1.02, 0.08, -6.0], [-0.05, 0.98, 12.0], [6e-5, 1.1e-4, 1.0]],
          "lens": {"k": -0.04, "centre": [500.0, 375.0], "R": 625.0}, "frame": FRAME}


def edge(cam, Q, flat, closed=False, noise=0.05, sd=0.08, rng=None, photo=True, name="e1"):
    """A measured edge through ground points Q in order, a point every 3 px or so; flat: a ground point beside its first
    one, on the flattened side."""
    P = cam.to_photo(np.asarray(Q, float))
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    t = np.arange(0, s[-1] - (1.5 if closed else 0), 3.0)
    P = np.stack([np.interp(t, s, P[:, k]) for k in (0, 1)], 1)
    T = np.gradient(P, axis=0)
    n = np.stack([T[:, 1], -T[:, 0]], 1) / np.hypot(*T.T)[:, None]            # to the left, as seen
    side = (cam.to_photo(np.asarray(flat, float)) - P[0]) @ n[0]
    P = P + n * rng.normal(0, noise, len(P))[:, None]
    seen = [photo] * len(P) if isinstance(photo, bool) else list(photo(len(P)))
    if not closed:
        seen[0] = seen[-1] = False
    px = [[float(v) for v in p] for p in P]
    why = [{"from": i, "to": i, "why": "test"} for i, v in enumerate(seen) if not v]
    return {"id": name, "closed": closed, "flattened_on": "left" if side > 0 else "right", "map_px": px, "map_sd_px": [2 * sd] * len(P),
            "photo_px": [p if v else None for p, v in zip(px, seen)], "photo_sd_px": [sd if v else None for v in seen], "unseen": why}


def round_points(x, y, r, a0=0.0, a1=360.0, wave=None):
    a = np.radians(np.linspace(a0, a1, 2000))
    rr = r + (wave[1] * np.cos(wave[0] * (a - math.radians(wave[2]))) if wave else 0.0)
    return np.stack([x + rr * np.cos(a), y + rr * np.sin(a)], 1)


def segment(p, q, n=400):
    return np.array(p) + np.linspace(0, 1, n)[:, None] * (np.array(q) - np.array(p))


def circle(i, x, y, r, side="inside", **more):
    return {"id": i, "kind": "circle", "cx": x, "cy": y, "r": r, "flattened_on": side, **more}


def line(i, p, q, side, **more):
    return {"id": i, "kind": "line", "x0": p[0], "y0": p[1], "x1": q[0], "y1": q[1], "flattened_on": side, **more}


@unittest.skipIf(np is None, "needs the tracing environment")
class Fit(unittest.TestCase):
    def setUp(self):
        self.cam, self.rng = fit.Camera(CAMERA), np.random.default_rng(5)

    def disc(self, x, y, r, inside=True, **k):
        wave = k.pop("wave", None)
        return edge(self.cam, round_points(x, y, r, wave=wave), (x + r + (-0.3 if inside else 0.3), y), closed=True, rng=self.rng, **k)

    def gapped(self, gap, wave=None, wander=0.0):
        """A disc of 4 m with a stretch of gap degrees not seen, its points wandering together (px)."""
        e = edge(self.cam, round_points(3, -2, 4, 100, 460 - gap, wave=wave), (3 + 3.7 * math.cos(math.radians(100)), -2 + 3.7 * math.sin(math.radians(100))), rng=self.rng)
        P = np.array(e["map_px"])
        T = np.gradient(P, axis=0)
        n = np.stack([-T[:, 1], T[:, 0]], 1) / np.hypot(*T.T)[:, None]
        z = np.convolve(self.rng.normal(0, 1, len(P) + 10), np.ones(6) / math.sqrt(6), "same")[5:5 + len(P)] * wander
        e["map_px"] = (P + n * z[:, None]).tolist()
        e["photo_px"] = [p if q else None for p, q in zip(e["map_px"], e["photo_px"])]
        return fit.fit([e], CAMERA, [circle("a", 3, -2, 4)])["shapes"][0]

    def test_waves_that_lie_mostly_in_a_long_gap_are_not_told(self):
        called = lambda ws: any(math.hypot(w["cos_m"], w["sin_m"]) > 3.03 * w["sd_m"] for w in ws)  # noqa: E731
        got = [self.gapped(70, wander=0.12) for _ in range(40)]
        held = [s for s in got if s["waves"] is None]
        self.assertGreater(sum(called(s["waves_not_told"]["waves"]) for s in held), 2)      # false ones there would have been
        self.assertLessEqual(sum(called(s["waves"]) for s in got if s["waves"]), 1)
        for s in held:
            self.assertEqual(s["waves_not_told"]["why"], fit.WHY_HIDDEN)

    def test_a_true_wave_is_kept_across_a_long_gap(self):
        for _ in range(10):
            s = self.gapped(80, wave=(2, 0.10, 30.0))
            self.assertIsNotNone(s["waves"])
            w = s["waves"][0]
            self.assertLess(math.hypot(w["cos_m"] - 0.10 * math.cos(math.radians(60)), w["sin_m"] - 0.10 * math.sin(math.radians(60))), 0.03)

    def test_waves_are_always_told_across_a_short_gap(self):
        for _ in range(30):                                     # even where a wave happens to peak in it
            self.assertIsNotNone(self.gapped(47, wander=0.12)["waves"])
            self.assertIsNotNone(self.gapped(10, wander=0.12)["waves"])

    def test_the_camera_there_and_back(self):
        Q = self.rng.uniform(-30, 30, (50, 2))
        self.assertLess(np.abs(self.cam.to_metres(self.cam.to_photo(Q)) - Q).max(), 1e-9)

    def test_it_uses_the_correction_the_edges_were_found_with(self):
        try:
            from geometry import boundaries
        except ImportError:
            self.skipTest("boundaries.py is not here")
        p = self.rng.uniform(100, 700, (20, 2))
        q = boundaries.to_corrected(CAMERA["H"], CAMERA["lens"], p)                    # corrected px, then the frame's metres
        m = np.stack([((q[:, 0] + 0.5) * 0.8 - 0.5 - 400) / 8, -((q[:, 1] + 0.5) * 0.8 - 0.5 - 300) / 8], 1)
        self.assertLess(np.abs(self.cam.to_metres(p) - m).max(), 1e-9)

    def test_a_circle_from_a_rough_start(self):
        doc = fit.fit([self.disc(5, -3, 4)], CAMERA, [circle("c", 5.15, -3.2, 4.2)])
        s = doc["shapes"][0]
        self.assertTrue(s["fitted"])
        for k, v in (("cx", 5), ("cy", -3), ("r", 4)):
            self.assertLess(abs(s[k] - v), 0.005)
            self.assertLess(abs(s[k] - v), 3 * s["sd"][k])
        self.assertGreater(s["seen"], 0.99)
        self.assertEqual((s["points"]["map"], doc["unexplained"], s["unseen"]), (0, [], []))

    def test_a_ring_keeps_its_two_centres(self):
        es = [self.disc(0, 0, 10), self.disc(0.25, 0, 8, inside=False, name="e2")]
        doc = fit.fit(es, CAMERA, [circle("a", 0, 0, 10, **{"with": "b"}), circle("b", 0, 0, 8, "outside", **{"with": "a"})])
        q = doc["pairs"][0]
        self.assertLess(math.dist(q["centres_apart_m"], (0.25, 0)), 0.006)
        self.assertLess(abs(q["width_m"] - 2), 0.006)

    def test_a_band_of_arcs_is_measured_across(self):
        """A 40 degree arc does not fix its radius, but its band's width is known to a centimetre all the same."""
        off = []
        for k in range(12):
            es = [edge(self.cam, round_points(0, 0, 13, 10, 50), (11, 4), rng=self.rng, noise=0.15, sd=0.15),
                  edge(self.cam, round_points(0, 0, 9, 10, 50), (11, 4), rng=self.rng, noise=0.15, sd=0.15, name="e2")]
            more = {"a0": 10, "a1": 50, "kind": "arc"}
            doc = fit.fit(es, CAMERA, [circle("a", 0, 0, 13, **{"with": "b"}, **more), circle("b", 0, 0, 9, "outside", **{"with": "a"}, **more)])
            q, (a, b) = doc["pairs"][0], doc["shapes"]
            off.append((q["width_m"] - 4, abs(a["r"] - b["r"]) - 4))
            self.assertLess(abs(q["width_m"] - 4), 0.015)
            self.assertLess(abs(q["width_m"] - 4), 3 * q["width_sd_m"])
            self.assertLess(q["width_sd_m"], 0.02)
            for w, sd in zip(q["width_ends_m"], q["width_ends_sd_m"]):
                self.assertLess(abs(w - 4), 3 * sd)
        self.assertLess(np.std([v for v, _ in off]), 0.25 * np.std([v for _, v in off]))

    def test_a_band_that_narrows_says_so(self):
        """Its two arcs are about different centres: the width at each end is its own."""
        es = [edge(self.cam, round_points(0, 0, 13, 10, 60), (11, 6), rng=self.rng), edge(self.cam, round_points(0.4, -0.3, 9, 10, 60), (11, 6), rng=self.rng, name="e2")]
        more = {"a0": 10, "a1": 60, "kind": "arc"}
        q = fit.fit(es, CAMERA, [circle("a", 0, 0, 13, **{"with": "b"}, **more), circle("b", 0.4, -0.3, 9, "outside", **{"with": "a"}, **more)])["pairs"][0]
        across = lambda deg: 4 - (0.4 * math.cos(math.radians(deg)) - 0.3 * math.sin(math.radians(deg)))  # noqa: E731
        for w, deg in zip(q["width_ends_m"], (10, 60)):
            self.assertAlmostEqual(w, across(deg), delta=0.04)

    def test_a_short_end_with_few_points_is_fitted_or_listed(self):
        ppm = math.dist(*self.cam.to_photo([[0, 0], [0, 1]]))
        few = lambda n: edge(self.cam, segment((0, 0), (0, (3 * n - 1.5) / ppm)), (0.5, 0), rng=self.rng)  # noqa: E731
        for n, ok in ((5, True), (4, True), (3, False)):
            doc = fit.fit([few(n)], CAMERA, [line("a", (0.05, -0.2), (0.05, 1.8), "right")])
            s = doc["shapes"][0]
            self.assertEqual((len(few(n)["map_px"]), s["fitted"]), (n, ok))
            if ok:
                self.assertLess(abs(s["x0"]), 3 * s["sd"]["offset_m"] + math.radians(3 * s["sd"]["angle_deg"]) + 0.02)
                self.assertEqual(doc["not_fitted"], [])
            else:
                self.assertEqual([(q["id"], q["why"], q["points_near"]) for q in doc["not_fitted"]], [("a", fit.WHY_FEW, n)])

    def test_an_edge_off_round_has_the_error_of_its_points_not_of_its_waves(self):
        """The same edge round and built 20 cm oval: the oval's radius is nearly as well known."""
        z = []
        for k in range(12):
            a, b = (fit.fit([self.disc(0, 0, 4, wave=w)], CAMERA, [circle("c", 0.03, 0, 4)])["shapes"][0] for w in (None, (2, 0.2, 25.0 + 9 * k)))
            self.assertLess(b["sd"]["r"], 2.5 * a["sd"]["r"])
            z.append((b["r"] - 4) / b["sd"]["r"])
        self.assertLess(np.abs(z).max(), 3)

    def test_a_path_has_a_width_at_each_end(self):
        es = [edge(self.cam, segment((-10, 0.3), (10, 0.5)), (-10, 0.0), rng=self.rng),
              edge(self.cam, segment((-10, -0.3), (10, -0.5)), (-10, 0.0), rng=self.rng, name="e2")]
        doc = fit.fit(es, CAMERA, [line("a", (-10, 0.4), (10, 0.4), "right", **{"with": "b"}), line("b", (10, -0.4), (-10, -0.4), "right", **{"with": "a"})])
        w = doc["pairs"][0]["width_m"]
        self.assertAlmostEqual(w[0], 0.6, delta=0.01)
        self.assertAlmostEqual(w[1], 1.0, delta=0.01)
        a = doc["shapes"][0]
        self.assertEqual(a["ends"], ["where its points begin", "where its points end"])
        self.assertAlmostEqual(a["length_m"], 20, delta=0.5)

    def test_an_oval_edge_is_told_and_not_rounded(self):
        for fold, amp in ((2, 0.2), (3, 0.05), (5, 0.1)):
            s = fit.fit([self.disc(0, 0, 4, wave=(fold, amp, 25))], CAMERA, [circle("c", 0.05, 0, 4)])["shapes"][0]
            w = next(w for w in s["waves"] if w["fold"] == fold)
            self.assertAlmostEqual(w["amp_m"], amp, delta=0.006)
            self.assertAlmostEqual((w["deg"] - 25 + 180 / fold) % (360 / fold), 180 / fold, delta=3)
            self.assertAlmostEqual(max(map(abs, s["departure"]["off_m"])), amp, delta=0.02)
            self.assertTrue(all(s["departure"]["used"]))
            self.assertEqual([w["mixed_with_camera"] for w in s["waves"]], [True, False, False, False, False])

    def test_a_bowed_path_is_told(self):
        t = np.linspace(0, 1, 400)
        Q = np.stack([20 * t - 10, 0.1 * 4 * t * (1 - t)], 1)
        s = fit.fit([edge(self.cam, Q, (-10, -0.5), rng=self.rng)], CAMERA, [line("a", (-10, 0), (10, 0), "right")])["shapes"][0]
        self.assertAlmostEqual(s["bow"]["m"], 0.1, delta=0.01)

    def test_damage_does_not_pull_a_circle(self):
        good = round_points(0, 0, 4, 40, 360)
        patch = np.array([[4 * math.cos(math.radians(a)), 4 * math.sin(math.radians(a))] for a in np.linspace(0, 40, 50)])
        patch *= 1 + 0.09 * np.sin(np.linspace(0, math.pi, 50))[:, None]                 # trampled out by up to 36 cm
        s = fit.fit([edge(self.cam, np.vstack([good, patch]), (3, 2.5), closed=True, rng=self.rng)], CAMERA, [circle("c", 0, 0, 4)])
        c = s["shapes"][0]
        self.assertLess(abs(c["r"] - 4), 0.012)
        self.assertLess(math.hypot(c["cx"], c["cy"]), 0.012)
        self.assertGreater(c["points"]["left_out"], 3)
        self.assertGreater(max(c["departure"]["off_m"]), 0.25)                           # and the patch is still on record

    def test_an_edge_facing_the_other_way_is_not_its_own(self):
        es = [self.disc(0, 0, 10), self.disc(0, 0, 9.7, inside=False, name="e2")]
        doc = fit.fit(es, CAMERA, [circle("a", 0, 0, 9.9)])
        self.assertLess(abs(doc["shapes"][0]["r"] - 10), 0.005)
        self.assertEqual({s["edge"] for s in doc["unexplained"]}, {"e2"})

    def test_a_wrong_or_repeated_shape_spoils_nothing(self):
        es = [self.disc(0, 0, 4), self.disc(12, 0, 3, name="e2")]
        good = [circle("a", 0.05, 0, 4), circle("b", 12, 0.05, 3)]
        bad = [circle("again", -0.1, 0, 4.1), circle("nowhere", 0, 15, 5), circle("across", 3, 0, 4), line("l", (3.9, -3), (3.9, 3), "left")]
        alone, crowd = fit.fit(es, CAMERA, good), fit.fit(es, CAMERA, good + bad)
        for s, t in zip(alone["shapes"], crowd["shapes"]):
            for k in ("cx", "cy", "r"):
                self.assertAlmostEqual(s[k], t[k], delta=0.002)
        none = crowd["shapes"][3]
        self.assertEqual((none["fitted"], none["why_not"], none["cx"], none["cy"], none["r"]), (False, fit.WHY_FEW, 0, 15, 5))

    def test_what_is_not_seen_is_said_and_not_filled(self):
        s = fit.fit([edge(self.cam, round_points(0, 0, 6, 90, 360), (0, 5), rng=self.rng)], CAMERA, [circle("c", 0, 0, 6)])["shapes"][0]
        self.assertAlmostEqual(s["seen"], 0.75, delta=0.03)
        self.assertEqual(len(s["unseen"]), 1)
        self.assertAlmostEqual(s["unseen"][0]["to"] - s["unseen"][0]["from"], 6 * math.pi / 2, delta=0.6)
        self.assertEqual(s["unseen"][0]["why"], fit.WHY_NO_EDGE)

    def test_the_maps_place_serves_where_the_photo_has_none(self):
        half = lambda n: [i < n // 2 for i in range(n)]  # noqa: E731
        s = fit.fit([self.disc(0, 0, 5, photo=half)], CAMERA, [circle("c", 0, 0, 5)])["shapes"][0]
        self.assertGreater(min(s["points"]["photo"], s["points"]["map"]), 20)
        none = fit.fit([self.disc(0, 0, 5, photo=False)], CAMERA, [circle("c", 0, 0, 5)])["shapes"][0]
        self.assertEqual((none["fitted"], none["points"]["photo"], none["seen_photo"]), (True, 0, 0))
        both = fit.fit([self.disc(0, 0, 5)], CAMERA, [circle("c", 0, 0, 5)])["shapes"][0]
        self.assertGreater(none["sd"]["r"], both["sd"]["r"])

    def test_a_free_curve_follows_its_edge_and_stays_put_elsewhere(self):
        Q = np.vstack([segment((-8, 0), (0, 3), 200), segment((0, 3), (8, 0), 200)[1:]])
        given = {"id": "f", "kind": "curve", "points": [[-8, 0.15], [0, 3.2], [8, 0.15], [14, 0.15]], "closed": False, "flattened_on": "right"}
        s = fit.fit([edge(self.cam, Q, (-8, -1), rng=self.rng)], CAMERA, [given])["shapes"][0]
        c = fit.shape(dict(given, points=s["curve"]))
        off = np.abs(c.at(Q[20:-20])[0])
        self.assertLess(np.median(off), 0.01)
        self.assertEqual(s["curve"][-1], [14, 0.15])

    def test_the_stated_errors_hold(self):
        """Noise linked along the edge, as LINK_PX says it is: the truth lies within two errors about 95% of the time."""
        z = []
        base = self.disc(0, 0, 5, noise=0.0)
        P = np.array(base["photo_px"])
        n = np.roll(P, -1, 0) - np.roll(P, 1, 0)
        n = np.stack([-n[:, 1], n[:, 0]], 1) / np.hypot(*n.T)[:, None]
        d = np.abs(np.arange(len(P))[:, None] - np.arange(len(P))[None]) * 3.0
        root = np.linalg.cholesky(np.exp(-np.minimum(d, d.max() - d) / fit.LINK_PX) + 1e-6 * np.eye(len(P)))
        for _ in range(60):
            Q = P + n * (0.15 * root @ self.rng.normal(size=len(P)) + self.rng.normal(0, fit.LEAN_PX))[:, None]
            e = dict(base, photo_px=Q.tolist(), photo_sd_px=[0.15] * len(P))
            s = fit.fit([e], CAMERA, [circle("c", 0, 0, 5)])["shapes"][0]
            z += [(s["cx"]) / s["sd"]["cx"], s["cy"] / s["sd"]["cy"], (s["r"] - 5) / s["sd"]["r"]]
        self.assertGreater(np.mean(np.abs(z) < 2), 0.9)
        self.assertGreater(np.std(z), 0.7)

    def test_the_same_answer_twice_in_any_order_as_plain_numbers(self):
        es = [self.disc(0, 0, 4), self.disc(12, 0, 3, name="e2")]
        st = [circle("a", 0.05, 0, 4), circle("b", 12, 0.05, 3)]
        one, two = fit.fit(es, CAMERA, st), fit.fit(es, CAMERA, st[::-1])
        self.assertEqual(one["shapes"], two["shapes"][::-1])
        self.assertEqual(json.loads(json.dumps(one)), one)
        self.assertIn("LINK_PX", one["method"]["settings"])
        with self.assertRaises(ValueError):
            fit.fit(es, CAMERA, st + st)

    def test_nothing_to_go_on(self):
        doc = fit.fit([], CAMERA, [circle("a", 0, 0, 4)])
        self.assertEqual((doc["shapes"][0]["fitted"], doc["points"]["used"]), (False, 0))
        self.assertEqual(fit.fit([self.disc(0, 0, 4)], CAMERA, [])["shapes"], [])


if __name__ == "__main__":
    unittest.main()
