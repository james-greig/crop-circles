"""The trial set (src/benchmark/trial.py) and the scorer that reads inside and outside the main ring apart (outside.py)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from benchmark import designs  # noqa: E402
from benchmark.designs import circle, path, polar, ring  # noqa: E402
from geometry import shapes as shp  # noqa: E402

try:
    import numpy as np
    from benchmark import light, outside, render, score, trial
    from benchmark import run as bench
    from geometry import rectify
except ImportError:                                   # the tracing environment only (README.md)
    trial = None


def same(X, Y):
    return X, Y


def scene(case, ppm=20.0, half=42.0, damage=None):
    """What the scorer needs of a scene, without the picture: seen from straight above, 11 px a metre."""
    m = render.paint_design(case["design"]["shapes"], ppm, half)
    d = np.zeros_like(m) if damage is None else render.paint_design(damage, ppm, half) & (1 - m)
    tufts = render.cover(light.tuft_shapes(case), ppm, half, holes=True) if case.get("tufts") else None
    if tufts is not None:
        m = m & (tufts < 0.5)
    w, h = render.PHOTO_SIZE
    return {"case": case, "tufts": tufts, "cond": "clean", "seed": 1, "design_mask": m, "observed_mask": m | d, "damage_mask": d, "tramlines": [], "gppm": ppm,
            "half": half, "to_photo": lambda X, Y: (w / 2 + 11 * X, h / 2 - 11 * Y)}


@unittest.skipIf(trial is None, "needs the tracing environment")
class Designs(unittest.TestCase):
    def test_valid_the_same_every_time_and_only_run_when_asked_for(self):
        self.assertEqual(trial.cases(), trial.cases())
        names = {c["name"] for c in trial.cases()}
        for c in trial.cases():
            shp.validate(c["design"])
        self.assertFalse(names & {k[0] for k in bench.suite()})
        runs = bench.suite(cases="trial", seeds=(340,))
        self.assertEqual({k[0] for k in runs}, names)
        self.assertEqual({k[1:3] for k in runs}, {(c, "B") for c in ("clean", "typical", "hard", "rough")})

    def test_the_main_ring_is_the_one_marked(self):
        for c in trial.cases():
            first = c["design"]["shapes"][0]
            self.assertEqual((first["type"], render.outer_edge(c)), ("ring", (0.0, 0.0, first["r_out"])), c["name"])

    def test_the_whole_of_every_design_is_in_the_photo(self):
        for c in trial.cases():
            P = np.concatenate([P for P, _ in render.outlines(c["design"]["shapes"])])
            for cond in ("clean", "typical", "hard"):
                for seed in (340, 341, 342, 343):
                    cam = render.camera(render.settings(cond, seed), np.random.default_rng(seed))
                    u, v = render.ground_to_photo(cam, P[:, 0], P[:, 1])
                    self.assertTrue((u.min() > 5) and (v.min() > 5) and (u.max() < 1195) and (v.max() < 895), (c["name"], cond, seed))

    def test_the_extent_is_clear_of_the_design_and_a_wider_circle_on_controls(self):
        for c in trial.cases():
            E = render.extent(c)
            x, y, r = render.outer_edge(c)
            if "control" in c["tags"]:
                np.testing.assert_allclose(np.hypot(E[:, 0] - x, E[:, 1] - y), 1.4 * r, atol=0.01)
                continue
            P = np.concatenate([P for P, v in render.outlines(c["design"]["shapes"]) if v])
            near = np.array([np.hypot(*(P - e).T).min() for e in E])
            self.assertGreater(near.min(), 2.95, c["name"])
            self.assertLess(near.min(), 3.05, c["name"])

    def test_the_extent_is_marked_only_when_asked_for_and_changes_nothing_else(self):
        img = np.zeros((560, 560, 3), np.float32)
        case = bench.case_named("disc_chain")

        def shot(**more):
            sc = {"case": case, "cond": "typical", "seed": 3, "ground": img, "flat": None, "tramlines": [(np.zeros(2), np.array([1.0, 0.0]))],
                  "rng": np.random.default_rng(3), "gppm": 4.0, "half": 70.0}
            return render.photo(dict(sc, **more))
        a, b = shot(), shot(extent=True)
        self.assertNotIn("extent", a["marks"])
        self.assertTrue((a["image"] == b["image"]).all())
        got = np.array(b["marks"].pop("extent"))
        self.assertEqual(a["marks"], b["marks"])
        self.assertTrue((got >= 0).all() and (got[:, 0] < 1200).all() and (got[:, 1] < 900).all())
        rectify.clean_marks(dict(b["marks"], extent=got.tolist()), *b["size"])          # taken, whether or not this tracer knows the mark

    def test_the_controls_differ_only_in_their_field(self):
        a, b, c = (bench.case_named(n) for n in ("nothing_outside", "nothing_outside_trails", "nothing_outside_patchy"))
        self.assertEqual(a["design"], b["design"])
        self.assertEqual(a["design"], c["design"])
        self.assertLess(shp.extent(a["design"]), 20.21)
        rng = np.random.default_rng(340)
        lines = render.tramlines(rng, 45.0)
        trod, tint = trial.field(b, lines, 340, 8.0, 45.0)
        X, Y = render.ground_xy(8.0, 45.0)
        self.assertGreater(trod[np.hypot(X, Y) > 21].sum() / 64, 8)             # m2 of trail outside the ring
        self.assertEqual(float(np.abs(tint).max()), 0.0)
        trod, tint = trial.field(c, lines, 340, 8.0, 45.0)
        self.assertEqual(int(trod.sum()), 0)
        self.assertLess(tint.min(), -0.1)
        self.assertGreater(tint.max(), 0.1)
        self.assertLessEqual(float(np.abs(tint).max()), trial.PATCH_SHARE[1] + 1e-6)

    def test_a_ring_across_the_main_one_is_whole(self):
        a, b = trial.across(20.0, 20.0, 30, 4.0, 0.6)
        self.assertAlmostEqual(shp.sweep(a) + shp.sweep(b), 360.0)
        for deg in (a["a0"], a["a1"]):
            self.assertAlmostEqual(np.hypot(*polar(4.0, deg, (a["cx"], a["cy"]))), 20.0, places=2)

    def test_a_bent_path_ends_where_it_should(self):
        for rise in (1.0, -1.0):
            s = trial.bent((3.0, 1.0), (10.0, 6.0), rise, 0.6)
            r, c = (s["r_in"] + s["r_out"]) / 2, (s["cx"], s["cy"])
            ends = sorted(polar(r, s[k], c) for k in ("a0", "a1"))
            for got, want in zip(ends, [(3.0, 1.0), (10.0, 6.0)]):
                self.assertAlmostEqual(got[0], want[0], places=2)
                self.assertAlmostEqual(got[1], want[1], places=2)
            mid = np.array(polar(r, s["a0"] + shp.sweep(s) / 2, c)) - [6.5, 3.5]
            self.assertAlmostEqual(float(mid @ [-5.0, 7.0]) / 74 ** 0.5, rise, places=2)

    def test_versions_of_a_design_differ_only_in_what_is_drawn_on_it(self):
        for a, b in (("diamonds", "diamonds_shadow"), ("diamonds", "diamonds_tufts"), ("nothing_outside", "light_tracks"), ("nothing_outside", "changing_tracks")):
            self.assertEqual(bench.case_named(a)["design"], bench.case_named(b)["design"])


@unittest.skipIf(trial is None, "needs the tracing environment")
class Light(unittest.TestCase):
    """light.py: a low sun, light tracks and tufts."""
    PPM, HALF = 10.0, 30.0

    def low(self, *shapes):
        return render.paint_design(list(shapes), self.PPM, self.HALF).astype(bool)

    def test_a_shadow_falls_on_flattened_crop_on_one_side_only(self):
        low = self.low(circle(0, 0, 12.0))
        X, Y = render.ground_xy(self.PPM, self.HALF)
        for seed in (340, 341, 342):
            shaded, dark, bright = light.shadow(low, seed, self.PPM, self.HALF)
            self.assertFalse((shaded & ~low).any())
            self.assertLess(np.hypot(X, Y)[shaded].min(), 12.0)
            self.assertGreater(np.hypot(X, Y)[shaded].min(), 12.0 - 1.6 * light.SHADOW_M[1])
            a = np.arctan2(Y[shaded], X[shaded])
            mid = np.angle(np.exp(1j * a).mean())
            off = np.abs(np.angle(np.exp(1j * (a - mid))))
            self.assertLess(np.percentile(off, 99), np.pi / 2 + 0.05)                  # half the rim, but for a pixel or two at its ends
            self.assertTrue(light.SHADOW_DARK[0] <= dark <= light.SHADOW_DARK[1])
            self.assertTrue((bright > 0.4).all() and (bright < 1.35).all())

    def test_no_shadow_where_no_crop_was_flattened(self):
        shaded, _, _ = light.shadow(self.low(), 340, self.PPM, self.HALF)
        self.assertFalse(shaded.any())

    def test_shade_is_the_same_every_time(self):
        flat = self.low(circle(0, 0, 9.0)).astype(np.float32)
        a, b = (light.shade(np.full((600, 600, 3), 100.0, np.float32), flat, render.STANDING_BGR, 341, self.PPM, self.HALF) for _ in range(2))
        np.testing.assert_array_equal(a, b)

    def tracks(self, kind, seed):
        img = np.tile(render.STANDING_BGR.astype(np.float32), (600, 600, 1))
        lines = [(np.zeros(2), np.array([1.0, 0.0]))]
        light.tracks(img, np.zeros((600, 600), np.float32), lines, kind, (render.STANDING_BGR, render.FLAT_BGR), seed, self.PPM, self.HALF)
        return img.mean(2) / render.STANDING_BGR.mean(), render.track_mask(lines, self.PPM, self.HALF)

    def test_light_tracks_are_light_with_one_dark_edge(self):
        for seed in (340, 341):
            img, on = self.tracks("light", seed)
            self.assertGreater(img[on].min(), 1.3)
            self.assertAlmostEqual(float(img[~on].min()), light.LIGHT_EDGE, places=2)
            rows = np.nonzero((img < 0.9).all(1))[0]                                 # two edges, each along the whole of its track, on the same side
            self.assertEqual(int((np.diff(rows) > 1).sum()), 1)

    def test_changing_tracks_go_from_light_to_dark(self):
        img, on = self.tracks("changing", 340)
        self.assertGreater(img[on].max(), 1.2)
        self.assertLess(img[on].min(), 0.8)
        self.assertGreater((np.abs(img[on] - 1) < 0.1).mean(), 0.05)                 # and in places are hardly to be seen

    def test_tufts_stand_clear_in_their_cells(self):
        cells = [[(0, 0), (5, 0), (6, 4), (1, 4)], [(9, 0), (9, 5), (14, 5), (14, 0)]]          # one laid out each way round
        T = light.tufts(cells)
        self.assertEqual(T, light.tufts(cells))
        for x, y, r in T:
            self.assertGreater(max(light.clear(P, (x, y)) for P in cells), light.TUFT_CLEAR_M)
        Q = np.array(T)[:, :2]
        apart = np.hypot(*(Q[:, None] - Q[None]).T) + 9 * np.eye(len(Q))
        self.assertGreater(apart.min(), 0.4)
        self.assertGreater(len(T) / (20 + 25), 1.3)                                  # a m2

    def test_tufts_are_left_standing_on_the_ground_and_kept_out_of_the_parts(self):
        c = bench.case_named("diamonds_tufts")
        sc = scene(c)
        x, y, _ = c["tufts"][0]
        i, j = int((sc["half"] - y) * 20), int((x + sc["half"]) * 20)
        self.assertEqual(int(sc["design_mask"][i, j]), 0)
        m = outside.marks(sc, c["design"]["shapes"], same)                           # the cells drawn flattened whole: found, their tufts not shown
        self.assertEqual((m["inside"]["missed"], m["inside"]["false"], m["tufts"]["shown"], m["tufts"]["standing_share"]), (0, 0, 0, 0.0))
        lost = [s for k, s in enumerate(c["design"]["shapes"]) if not 8 <= k <= 14]
        m = outside.marks(sc, lost, same)                                            # the cells not drawn at all
        self.assertEqual((m["inside"]["missed"], m["tufts"]["standing_share"]), (7, 1.0))
        r = {"case": c["name"], "stage": "B", "condition": "hard", "seed": 340, "ok": True, "layers": {"measured": {"sides": m}}}
        self.assertIn(f"| {len(c['tufts'])} of {len(c['tufts'])} | 100% (100%) |", "\n".join(outside.table([r], bench.orders([r]))))
        self.assertEqual(outside.columns(m)["tuft_tufts"], len(c["tufts"]))


@unittest.skipIf(trial is None, "needs the tracing environment")
class Scorer(unittest.TestCase):
    def sides(self, name, shapes, **more):
        return outside.marks(scene(bench.case_named(name), **more), shapes, same)

    def true(self, name):
        return list(bench.case_named(name)["design"]["shapes"])

    def test_the_truth_has_no_fault(self):
        for c in trial.cases():
            for ppm in (20.0, 14.0):
                if c["name"].startswith("nothing_outside_") or c["name"] in ("light_tracks", "changing_tracks", "diamonds_shadow"):
                    continue                                                    # the same design as nothing_outside, or diamonds
                with self.subTest(c["name"], ppm=ppm):
                    m = outside.marks(scene(c, ppm), c["design"]["shapes"] + light.tuft_shapes(c), same)
                    for s in outside.SIDES:
                        self.assertEqual([m[s][k] for k in ("missed", "cut", "false", "fringe_m2")], [0, 0, 0, 0.0], m[s])
                    self.assertEqual(m["outside"]["parts"] > 0, "outside" in c["tags"] and "control" not in c["tags"])
                    self.assertEqual("tufts" in m, "tufts" in c)
                    if "tufts" in m:
                        self.assertEqual((m["tufts"]["shown"], m["tufts"]["standing_share"] < 0.02), (m["tufts"]["tufts"], True), m["tufts"])

    def test_nothing_drawn_outside(self):
        m = self.sides("outer_discs", self.true("outer_discs")[:3])
        self.assertEqual((m["inside"]["found"], m["inside"]["missed"]), (3, 0))
        self.assertEqual((m["outside"]["found"], m["outside"]["missed"], m["outside"]["iou"]), (0, 6, 0.0))
        self.assertIsNone(m["outside"]["edge_med_m"])                           # the ring's own rim is not read as an edge out there

    def test_a_ring_that_straddles_counts_on_both_sides(self):
        s = self.true("straddling_rings")
        m = self.sides("straddling_rings", s[:2] + s[3:4] + s[4:])              # the outer half of the first small ring lost
        self.assertEqual((m["inside"]["missed"], m["outside"]["missed"]), (0, 1))
        disc = [p["side"] for p in m["parts"] if p["shape"] == 10]              # the disc on the ring
        self.assertEqual(sorted(disc), ["inside", "outside"])

    def test_false_shapes_far_out_are_seen_though_the_design_ends_at_the_ring(self):
        far = [circle(*polar(33.0, 10), 1.5), path([polar(26, 100), polar(34, 130)], 0.4)]
        m = self.sides("nothing_outside", self.true("nothing_outside") + far)
        self.assertEqual((m["outside"]["parts"], m["outside"]["false"], m["outside"]["false_on_nothing"]), (0, 2, 2))
        self.assertAlmostEqual(m["outside"]["false_m2"], 3.1416 * 2.25 + 0.4 * 17.5, delta=1.0)
        self.assertEqual(m["inside"]["false"], 0)

    def test_what_lies_under_a_false_shape(self):
        trail = [path([polar(20.5, 45), polar(32, 45)], 0.6)]
        case = bench.case_named("nothing_outside")
        sc = scene(case, damage=trail)
        sc["tramlines"] = [(np.array([0.0, -28.0]), np.array([1.0, 0.0]))]
        track = path([(-15, -28 + render.GAUGE_M / 2), (15, -28 + render.GAUGE_M / 2)], 0.4)
        m = outside.marks(sc, case["design"]["shapes"] + trail + [track], same)["outside"]
        self.assertEqual([m[f"false_on_{u}"] for u in ("trampled", "track", "nothing")], [1, 1, 0])

    def test_a_ring_drawn_too_wide_is_no_false_shape(self):
        s = self.true("nothing_outside")
        m = self.sides("nothing_outside", [ring(19.2, 21.0)] + s[1:])
        self.assertEqual(m["outside"]["false"], 0)
        self.assertGreater(m["outside"]["fringe_m2"], 40)

    def test_a_part_swallowed_in_a_larger_shape_is_not_found(self):
        s = self.true("outer_petals")
        m = self.sides("outer_petals", [circle(0, 0, 30.0), circle(0, 0, 18.1, "standing")] + s[:2])
        self.assertLess(m["outside"]["found"], 3)
        self.assertGreater(m["outside"]["false_m2"], 500)

    def test_thin_petals_a_little_out_of_place_are_still_found(self):
        s = [dict(q, cx=q["cx"] + 0.12) if q["type"] == "arc" else q for q in self.true("outer_petals")]
        self.assertEqual(self.sides("outer_petals", s)["outside"]["missed"], 0)
        s = [dict(q, cx=q["cx"] + 1.2) if q["type"] == "arc" else q for q in self.true("outer_petals")]
        self.assertGreater(self.sides("outer_petals", s)["outside"]["missed"], 15)

    def test_a_part_outside_the_photo_is_not_counted(self):
        case = designs.case("far", "x", [ring(19.0, 20.0), circle(0, 41.5, 2.0), circle(30, 0, 2.0)])
        m = outside.marks(scene(case, half=48.0), case["design"]["shapes"][:1], same)["outside"]
        self.assertEqual((m["parts"], m["missed"], m["cut"]), (1, 1, 1))

    def test_the_table_and_the_columns(self):
        m = self.sides("outer_discs", self.true("outer_discs")[:4])
        r = {"case": "outer_discs", "stage": "B", "condition": "rough", "seed": 340, "ok": True, "layers": {"measured": {"sides": m}}}
        text = "\n".join(outside.table([r], bench.orders([r])))
        self.assertIn("| B | rough | measured | 1 | outside | 1 of 6 (17%) | 5 | 0 |", text)
        self.assertEqual(outside.columns(m)["out_missed"], 5)


if __name__ == "__main__":
    unittest.main()
