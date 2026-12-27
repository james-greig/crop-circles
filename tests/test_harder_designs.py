"""The harder designs (designs.harder) and their probes (faults.py): the truth scores without error, and a hand-made trace
with a design's fault fails the probe that is there to see it, and only the probes that the fault touches."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from benchmark import designs  # noqa: E402
from benchmark.designs import arc, circle, polar, polygon, ring  # noqa: E402
from geometry import shapes as shp  # noqa: E402

try:
    import numpy as np
    import cv2  # noqa: F401
    from benchmark import faults, render, run, score
except ImportError:
    np = faults = render = run = score = None

CASES = {c["name"]: c for c in designs.harder()}
SUITE = ["ring_5_discs", "ring_6_discs", "ring_8_discs", "extra_disc", "missing_disc", "small_disc", "moved_disc", "bit_ring",
         "hand_built_discs", "out_of_round", "concentric_rings", "close_rings", "thin_outer_ring", "spokes", "spokes_one_missing",
         "pinwheel", "star", "standing_islands", "flower", "pictogram"]


CLEAR = designs.CLEAR["name"]             # fails too whenever standing crop is filled in


def identity(X, Y):
    return X, Y


def scene(case, ppm=20.0, half=34.0):
    """What the scorer needs of a scene, without the picture."""
    m = render.paint_design(case["design"]["shapes"], ppm, half)
    return {"case": case, "cond": "clean", "seed": 1, "design_mask": m, "observed_mask": m, "damage_mask": np.zeros_like(m),
            "tramlines": [], "gppm": ppm, "half": half}


class TheSet(unittest.TestCase):
    def test_valid_and_the_same_every_time(self):
        self.assertEqual(designs.harder(), designs.harder())
        for c in CASES.values():
            shp.validate(c["design"])
            self.assertIn("harder", c["tags"])

    def test_the_suite_is_untouched(self):
        self.assertEqual([c["name"] for c in designs.library()], SUITE)
        self.assertFalse(set(SUITE) & set(CASES))

    @unittest.skipIf(run is None, "needs numpy and OpenCV (the tracing environment)")
    def test_run_only_when_asked_for(self):
        self.assertEqual({n for n, *_ in run.suite()}, set(SUITE))
        self.assertEqual({n for n, *_ in run.suite(cases="harder")}, set(CASES))


@unittest.skipIf(np is None, "needs numpy and OpenCV (the tracing environment)")
class Truth(unittest.TestCase):
    def test_every_truth_scores_without_error(self):
        for ppm in (20.0, 14.0):                         # the ground of clean and typical photos, and of hard ones
            for c in CASES.values():
                with self.subTest(c["name"], ppm=ppm):
                    r = score.score(scene(c, ppm), c["design"]["shapes"], identity)
                    self.assertEqual((r["recall"], r["precision"], r["iou"]), (1.0, 1.0, 1.0))
                    self.assertEqual((r["missed_m2"], r["invented_m2"], r["area_err_pct"], r["edge_p90_m"]), (0, 0, 0, 0))
                    self.assertEqual(r["radius_err_max_pct"], 0.0)
                    self.assertEqual([p for p in r["probes"] if not p["pass"]], [])

    def test_in_the_traces_own_metres_too(self):
        """Turned, shifted and 5% out in scale, the truth is still the truth."""
        c, s = 1.05 * math.cos(0.3), 1.05 * math.sin(0.3)
        for name in ("strip_ring", "ragged_and_9_sides", "ring_aside"):
            to_trace = lambda X, Y: (c * X - s * Y + 2, s * X + c * Y - 1)  # noqa: E731
            shapes = []
            for q in CASES[name]["design"]["shapes"]:
                q = dict(q)
                if "points" in q:
                    q["points"] = [list(to_trace(*p)) for p in q["points"]]
                else:
                    q["cx"], q["cy"] = to_trace(q["cx"], q["cy"])
                    q.update({k: 1.05 * q[k] for k in ("r", "r_in", "r_out") if k in q})
                shapes.append(q)
            r = score.score(scene(CASES[name]), shapes, to_trace)
            self.assertEqual([p for p in r["probes"] if not p["pass"]], [], name)


@unittest.skipIf(np is None, "needs numpy and OpenCV (the tracing environment)")
class Faults(unittest.TestCase):
    def fails(self, name, shapes, *want):
        r = score.score(scene(CASES[name]), shapes, identity)
        got = {p["name"] for p in r["probes"] if not p["pass"]}
        self.assertEqual(got, set(want), [(p["name"], p["measured"]) for p in r["probes"]])

    def shapes(self, name):
        return [dict(s) for s in CASES[name]["design"]["shapes"]]

    def test_a_standing_area_drawn_over_the_centre_disc(self):
        s = self.shapes("covered_disc")
        self.fails("covered_disc", s[:-2] + [s[-1], circle(0, 0, 5.2, "standing")], "centre disc", "centre disc's edge")

    def test_a_flattened_area_drawn_over_the_gap(self):
        self.fails("covered_disc", self.shapes("covered_disc") + [circle(0, 0, 8.2)], "standing gap round it", "centre disc's edge", CLEAR)

    def test_gaps_between_rings_filled(self):
        s = self.shapes("gapped_rings")
        self.fails("gapped_rings", s + [circle(0, 0, 9.9), circle(0, 0, 6.1, "standing"), circle(0, 0, 3.7)],
                   "gap between the inner rings", CLEAR)
        collar = s[3]
        self.fails("gapped_rings", s[:3] + s[4:] + [collar], "gap between the inner rings", "gap beyond the second ring",
                   "gap round the centre disc", CLEAR)

    def test_rings_painted_out(self):
        s = self.shapes("gapped_rings")
        self.fails("gapped_rings", s[:-3] + s[-1:], "inner ring", "second ring")
        self.fails("gapped_rings", s[:-1], "centre disc")

    def test_the_whole_designs_symmetry_forced_on_the_middle(self):
        for name, n in (("two_in_six", 2), ("three_in_six", 3), ("two_in_eight", 2)):
            s = self.shapes(name)
            fold, gone, copied = (6, [CLEAR], []) if name == "two_in_six" else (8 if "eight" in name else 6, [], [CLEAR])
            here = [p["name"] for p in CASES[name]["probes"] if p["name"].startswith("triangle")]
            none = [p["name"] for p in CASES[name]["probes"] if p["name"].startswith("no triangle")]
            self.fails(name, s[:-n], *here, *gone)      # outvoted: gone
            turned = [polygon([polar(math.hypot(*p), math.degrees(math.atan2(p[1], p[0])) + 360 / fold * k) for p in t["points"]],
                              t["fill"]) for t in s[-n:] for k in range(fold)]
            self.fails(name, s[:-n] + turned, *none, *copied)                    # copied into every place

    def test_curves_lost_or_put_where_the_symmetry_has_them(self):
        s = self.shapes("loose_curves")
        for k in range(6):
            self.fails("loose_curves", s[:2 + k] + s[3 + k:], f"curve {k}")
        turned = [dict(s[2], cx=round(math.hypot(s[2]["cx"], s[2]["cy"]) * math.cos(math.radians(60 * k + 1.4)), 4),
                       cy=round(math.hypot(s[2]["cx"], s[2]["cy"]) * math.sin(math.radians(60 * k + 1.4)), 4),
                       a0=(s[2]["a0"] + 60 * k) % 360, a1=(s[2]["a1"] + 60 * k) % 360) for k in range(6)]
        r = score.score(scene(CASES["loose_curves"]), s[:2] + turned + s[8:], identity)
        failed = {p["name"] for p in r["probes"] if not p["pass"]}
        self.assertTrue({"curve 1", "curve 3", "curve 5"} <= failed, failed)   # those furthest from the first one's copies
        self.assertNotIn("curve 0", failed)

    def test_half_a_curve_is_not_the_curve(self):
        s = self.shapes("loose_curves")
        s[2]["a1"] = s[2]["a0"] + ((s[2]["a1"] - s[2]["a0"]) % 360) / 2
        self.fails("loose_curves", s, "curve 0")

    def test_the_ring_moved_to_the_designs_centre_or_broken(self):
        s = self.shapes("ring_aside")
        r = score.score(scene(CASES["ring_aside"]), s[:1] + [ring(24.1, 25.0)] + s[2:], identity)
        failed = {p["name"] for p in r["probes"] if not p["pass"]}
        self.assertTrue({"its outer edge", "its inner edge"} <= failed, failed)
        x, y = s[1]["cx"], s[1]["cy"]
        pieces = [arc(24.1, 25.0, 60 * k, 60 * k + 40, x, y) for k in range(6)]
        self.fails("ring_aside", s[:1] + pieces + s[2:], "the ring", "its outer edge", "its inner edge")

    def test_the_strip_lost(self):
        s = self.shapes("strip_ring")
        self.fails("strip_ring", s[:-2] + [circle(0, 0, 11.4, "standing"), s[-1]], "the thin ring", "the round standing edge")

    def test_a_round_edge_drawn_with_corners(self):
        """Twelve sides whose radius is right on average: only the corners tell."""
        s = self.shapes("strip_ring")
        side = lambda n, r: designs.sided(n, r / (0.5 * (1 + math.cos(math.pi / n))), 3.0, "standing")  # noqa: E731
        self.fails("strip_ring", s[:-2] + [side(12, 10.6), s[-1]], "that edge has no corners")
        for n in (9, 12, 16):
            name = f"ragged_and_{n}_sides"
            s = self.shapes(name)
            self.fails(name, s[:2] + [side(18, 15.8)] + s[3:], "ragged edge has no corners")

    def test_the_ring_beside_a_narrow_gap(self):
        s = self.shapes("ragged_gap")
        side = designs.sided(18, 12.0 / (0.5 * (1 + math.cos(math.pi / 18))), 3.0)
        self.fails("ragged_gap", s[:3] + [side] + s[4:], "ragged edge has no corners")
        self.fails("ragged_gap", s[:3] + [circle(0, 0, 11.7)] + s[4:], "ragged edge's radius")
        self.fails("ragged_gap", s[:3] + s[4:], "ragged ring", "ragged edge's radius", "ragged edge has no corners")
        self.fails("ragged_gap", s[:2] + s[3:], "star tip 0", "ragged edge's radius", "ragged edge has no corners", CLEAR)

    def test_corners_found_on_an_outline_with_curved_edges_too(self):
        """One curved edge among straight ones: the painter then cuts every edge into short steps."""
        s = self.shapes("ragged_and_9_sides")
        p = designs.sided(18, 15.9, 0.0, "standing")
        p["mids"] = [list(polar(15.9, 10.0))] + [None] * 17
        self.fails("ragged_and_9_sides", s[:2] + [p] + s[3:], "ragged edge has no corners")

    def test_a_round_edge_hidden_under_a_cornered_one_does_not_count(self):
        s = self.shapes("strip_ring")
        under = designs.sided(12, 10.6, 0.0, "standing")
        self.fails("strip_ring", s[:-2] + [under] + s[-2:])

    def test_a_many_sided_ring_made_round(self):
        for n in (9, 12, 16):
            name = f"ragged_and_{n}_sides"
            s = self.shapes(name)
            r = 10.7 * (1 + math.cos(math.pi / n)) / 2
            self.fails(name, s[:4] + [circle(0, 0, r, "standing")] + s[5:], f"the {n} sides")
            turned = designs.sided(n, 10.7, CASES[name]["probes"][3]["deg"] + 180 / n, "standing")
            self.fails(name, s[:4] + [turned] + s[5:], f"the {n} sides")       # corners where the sides should be

    def test_linking_arcs_lost(self):
        s = self.shapes("linking_arcs")
        for k in range(5):
            self.fails("linking_arcs", s[:1 + k] + s[2 + k:], f"arc {k}")
        self.fails("linking_arcs", self.shapes("no_linking_arcs"), *[f"arc {k}" for k in range(5)])

    def test_a_false_arc_shows(self):
        """0.45 m wide, so that score.py's own invented area cannot see it."""
        s = self.shapes("linking_arcs")
        plain = self.shapes("no_linking_arcs")
        self.fails("no_linking_arcs", plain + [s[1]], CLEAR)
        r = score.score(scene(CASES["no_linking_arcs"]), plain + [s[1]], identity)
        self.assertEqual((r["invented_m2"], r["precision"]), (0.0, 1.0))

    def test_a_false_arc_shows_in_every_design(self):
        """Between the outer ring and what lies inside it, or for the designs with something there, near the middle."""
        at = {"loose_curves": (13.0, 100, 135), "ring_aside": (10.0, 0, 200), "linking_arcs": (9.0, 0, 200)}
        for name in CASES:
            r, a0, a1 = at.get(name, (26.5, 0, 90))
            self.fails(name, self.shapes(name) + [arc(r, r + 0.45, a0, a1)], CLEAR)

    def test_discs_lost(self):
        s = self.shapes("no_linking_arcs")
        self.fails("no_linking_arcs", s[:1] + s[2:-1], "disc 0", "centre disc")

    def test_ragged_ring_lost_or_the_wrong_size(self):
        for name in ("ragged_and_9_sides", "ragged_and_12_sides", "ragged_and_16_sides"):
            s = self.shapes(name)
            self.fails(name, s[:2] + s[3:], "ragged ring", "ragged edge's radius", "ragged edge has no corners", CLEAR)
            self.fails(name, s[:2] + [circle(0, 0, 16.1, "standing")] + s[3:], "ragged edge's radius")

    def test_a_triangle_lost_beside_the_strip(self):
        s = self.shapes("strip_ring")
        self.fails("strip_ring", s[:2] + s[3:], "triangle 0", CLEAR)


if __name__ == "__main__":
    unittest.main()
