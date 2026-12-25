"""The scores of phase 3's step 1: photos true to size, twins alike but for one flaw, and what a trace says of them."""

import copy
import functools
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from benchmark import designs, twins  # noqa: E402
from geometry import shapes as shp  # noqa: E402

try:
    import numpy as np
    import cv2  # noqa: F401
    from benchmark import render, score
except ImportError:
    np = render = score = None

needs = unittest.skipIf(render is None, "needs numpy and OpenCV (the tracing environment)")


class Designs(unittest.TestCase):
    def test_valid_and_named_once_and_apart_from_the_suite(self):
        new = designs.new_scores()
        for c in new:
            if not c.get("marked"):
                shp.validate(c["design"])
        names = [c["name"] for c in new + designs.library() + designs.thin_widths()]
        self.assertEqual(len(set(names)), len(names))
        self.assertEqual(len(designs.library()), 20)

    def test_twins_differ_by_one_thing(self):
        by = designs.by_name()
        for c in designs.twins():
            for t in c["twin"]:
                neat = by[t["neat"]]["design"]["shapes"]
                if not t["size"]:
                    self.assertEqual(c["name"], t["neat"])
                    continue
                mine = c["design"]["shapes"]
                if t["flaw"] == "one spoke missing":
                    self.assertEqual([s for s in neat if s not in mine], [neat[-1]])
                    self.assertEqual(len(mine), len(neat) - 1)
                else:
                    changed = [i for i, (a, b) in enumerate(zip(mine, neat)) if a != b]
                    self.assertEqual(len(mine), len(neat))
                    self.assertEqual(len(changed), 2 if t["flaw"] == "ring off centre" else 1, c["name"])   # a ring: two edges

    def test_the_flaws_are_those_of_the_plan(self):
        got = {}
        for c in designs.twins():
            for t in c["twin"]:
                got.setdefault(t["flaw"], set()).add(t["size"])
        self.assertEqual(set(got), set(twins.FLAWS))
        self.assertEqual(got["hole off centre"], {0, 0.1, 0.2, 0.3})
        self.assertEqual(got["one radius off"], {-0.2, -0.08, 0, 0.08, 0.2})          # 2 and 5% of 4 m

    def test_every_size_is_planted_with_every_number_of_waves(self):
        got = {(p["k"], p["h"]) for c in designs.planted() for p in c["planted"]}
        self.assertEqual(got, {(k, h) for k in designs.PLANTED_WAVES for h in designs.PLANTED_M})


@needs
class TrueToSize(unittest.TestCase):
    """vectorise.paint fills every pixel an outline touches: 20 to 35 mm too large. The benchmark's own must not."""

    def area(self, s, ppm, build=None):
        mask, share, _ = render.draw_design([s], ppm, 40.0, build)
        return mask.sum() / ppm ** 2, float(share.sum()) / ppm ** 2

    def test_each_kind_of_shape_has_its_own_area(self):
        a = math.radians(33)
        square = [(5 * math.cos(a + k * math.pi / 2), 5 * math.sin(a + k * math.pi / 2)) for k in range(4)]
        shapes = {"circle": (designs.circle(3.1, -7.3, 4.0), math.pi * 16, 8 * math.pi),
                  "ring": (designs.ring(8.0, 9.0, 1.3, 0.4), math.pi * 17, 34 * math.pi),
                  "arc": (designs.arc(9.0, 13.0, 350, 30), math.pi * 88 / 9, 8 + 22 * math.radians(40)),
                  "path": (designs.path([(-9, -3), (8, 5)], 0.6), 0.6 * math.hypot(17, 8) + math.pi * 0.09, 40.0),
                  "polygon": (designs.polygon(square), 50.0, 4 * math.sqrt(50)),
                  "lens": ({"type": "polygon", "points": [[-4, 0], [4, 0]], "mids": [[0, -4], [0, 4]]}, 16 * math.pi, 8 * math.pi)}
        for ppm in (20.0, 14.0):
            for name, (s, true, edge) in shapes.items():
                mask, share = self.area(s, ppm)
                self.assertLess(abs(mask - true) / edge, 0.006, f"{name}: mm out along its edge")
                self.assertLess(abs(share - true) / edge, 0.001, name)

    def test_as_built_out_of_round(self):
        k = 1.05
        _, share = self.area(designs.circle(0, 0, 10.0), 14.0, [[k, 0], [0, 1 / k]])
        self.assertAlmostEqual(share, 100 * math.pi, delta=0.06)
        m = render.paint_design([designs.circle(0, 0, 10.0)], 14.0, 40.0, [[k, 0], [0, 1 / k]])
        self.assertAlmostEqual(m.any(0).sum() / 14, 2 * 10 * k, delta=0.15)

    def test_shapes_lie_one_over_another_in_order(self):
        s = [designs.circle(0, 0, 9), designs.circle(0, 0, 5, "standing"), designs.circle(0, 0, 2), designs.ring(6, 7)]
        which, flat = render.owner(s, np.array([0.0, 3.0, 5.5, 6.5, 8.0, 10.0]), np.zeros(6))
        self.assertEqual(which.tolist(), [3, 3, 3, 3, 0, -1])             # a ring paints its hole too ...
        self.assertEqual(flat.tolist(), [False, False, False, True, True, False])      # ... as standing crop, over what was there

    def test_a_round_disc_drawn_as_waves_of_no_height_is_laid_the_same(self):
        a = render.draw_design([designs.circle(5, 3, 4.0)], 14.0, 40.0)
        b = render.draw_design([designs.wavy(5, 3, 4.0, 2, 0.0)], 14.0, 40.0)
        self.assertLess(float(np.abs(a[1] - b[1]).sum()) / 14 ** 2, 0.03)
        both = np.isfinite(a[2]) & np.isfinite(b[2])
        self.assertLess(float(np.abs(np.sin(a[2][both] - b[2][both])).max()), 1e-5)

    def test_edges_in_the_photo_are_where_they_were_laid_out(self):
        for what, r, mm in twins.edges_in_photo(render, designs, "clean"):
            self.assertLess(abs(mm), 6.0, (what, r))                                    # were 7 to 23 mm out


def field(case, ppm=14.0, half=45.0):
    m = render.paint_design(case["design"]["shapes"], ppm, half, case["build"])
    return {"case": case, "gppm": ppm, "half": half, "design_mask": m, "observed_mask": m}


def turned(X, Y, k=1.07, deg=35.0):
    """A trace's metres: 7% too large, turned and shifted, as another photo's might be."""
    c, s = k * math.cos(math.radians(deg)), k * math.sin(math.radians(deg))
    return c * X - s * Y + 2.0, s * X + c * Y - 1.0


def in_trace(shapes):
    """Shapes on the ground as a perfect trace in turned()'s metres would have them."""
    out = []
    for s in shapes:
        s = dict(s)
        if "cx" in s:
            s["cx"], s["cy"] = turned(s["cx"], s["cy"])
        if "points" in s:
            s["points"] = [list(turned(*p)) for p in s["points"]]
        for k in ("r", "r_in", "r_out", "width"):
            if k in s:
                s[k] *= 1.07
        out.append(s)
    return out


@needs
class Readings(unittest.TestCase):
    def read(self, case, shapes):
        return score.readings(field(case), in_trace(shapes), turned)

    def test_the_truth_reads_as_itself(self):
        for c in designs.new_scores():
            r = self.read(c, c["design"]["shapes"])
            for f in r["flaws"]:
                self.assertTrue(f["found"], (c["name"], f))
                self.assertLess(f["error"], 0.002, (c["name"], f))
                unit = {"deg": 17 * math.tan(math.radians(f["size"]))}.get(f["unit"], f["size"])
                self.assertAlmostEqual(f["read"], unit, delta=0.002, msg=c["name"])
            for p in r["planted"]:
                self.assertEqual(p["called"], "not round")
                self.assertLess(p["error"], 0.002)
            for e in r["round"]:
                self.assertEqual((e["seen"], e["called"]), (1.0, "round"), c["name"])
                self.assertLess(e["wave"], 0.002)
            self.assertEqual(r["invented"], 0)
            self.assertEqual({n["sd"] for n in r["numbers"]} - {None}, set())
            for n in r["numbers"]:
                off = 0.07 * n["true"] if n["kind"] == "metres" else 0.0               # only the size in metres is wrong
                self.assertAlmostEqual(n["read"], n["true"] + off, delta=0.003, msg=(c["name"], n))

    def test_a_tidied_trace_reads_no_flaw(self):
        """The neat twin given as the trace of the flawed one: every flaw must be missed."""
        by = designs.by_name()
        for c in designs.twins():
            for t in c["twin"]:
                if not t["size"]:
                    continue
                f = next(f for f in self.read(c, by[t["neat"]]["design"]["shapes"])["flaws"] if f["flaw"] == t["flaw"])
                self.assertAlmostEqual(f["read"], 0.0, delta=0.002, msg=c["name"])
                self.assertAlmostEqual(f["error"], abs(f["true"]), delta=0.002, msg=c["name"])
                self.assertEqual(f["found"], t["flaw"] != "one spoke missing", c["name"])      # the shape is there, its flaw is not

    def test_a_planted_departure_drawn_round_is_not_recovered(self):
        c = designs.planted()[0]
        sh = [designs.circle(*s["swirl"], 4.0) if "swirl" in s else s for s in c["design"]["shapes"]]
        for p in self.read(c, sh)["planted"]:
            self.assertEqual(p["called"], "round")
            self.assertAlmostEqual(p["error"], p["h"], delta=0.002)

    def test_a_round_edge_drawn_as_an_outline_is_called_not_round_unless_it_says_it_is(self):
        c = designs.by_name()["twin_discs"]
        sh = copy.deepcopy(c["design"]["shapes"])
        x, y = sh[1]["cx"], sh[1]["cy"]
        sh[1] = designs.wavy(x, y, 4.0, 3, 0.06)
        got = [e for e in self.read(c, sh)["round"] if e["called"] == "not round"]
        self.assertEqual(len(got), 1)
        self.assertAlmostEqual(got[0]["wave"], 0.06, delta=0.002)
        sh[1]["round"] = True
        self.assertEqual([e for e in self.read(c, sh)["round"] if e["called"] == "not round"], [])

    def test_an_edge_traced_in_part_reads_no_wave_across_the_gap(self):
        a = np.radians(np.arange(0, 360, 2.0))
        rng = np.random.default_rng(1)
        rr = 6 + 0.03 * np.cos(2 * a) + rng.normal(0, 0.02, a.size)
        whole = score.waves(a, rr)
        self.assertEqual(sorted(whole["waves"]), list(score.WAVES))
        self.assertAlmostEqual(abs(whole["waves"][2]), 0.03, delta=0.01)
        part = score.waves(a, np.where(a < math.radians(200), rr, np.nan))       # 160 degrees not traced
        self.assertEqual(part["waves"], {})
        self.assertAlmostEqual(part["r"], 6, delta=0.05)
        part = score.waves(a, np.where(a < math.radians(300), rr, np.nan))
        self.assertEqual(sorted(part["waves"]), [2])                             # half of 3 waves would hide in the gap

    def test_a_lost_shape_is_not_found_and_an_extra_one_is_invented(self):
        c = designs.by_name()["twin_discs"]
        sh = c["design"]["shapes"]
        r = self.read(c, sh[:1] + sh[2:] + [designs.circle(0, 0, 3.0)])
        self.assertEqual([f["found"] for f in r["flaws"]], [False, False])
        self.assertEqual(r["invented"], 1)
        r = score.readings(field(designs.empty_fields()[0]), [designs.circle(0, 0, 3.0)], lambda X, Y: (X, Y))
        self.assertEqual((r["invented"], r["numbers"]), (1, []))

    def test_margins_a_trace_states_are_read_with_its_numbers(self):
        c = designs.by_name()["twin_rings"]
        sh = [dict(s, sd={"radius": 0.01, "radius_in": 0.02, "centre": 0.03}) for s in c["design"]["shapes"]]
        r = self.read(c, sh)
        self.assertEqual({(n["r"], n["sd"]) for n in r["numbers"] if n["kind"] == "radius"},
                         {(29.0, 0.02), (30.0, 0.01), (10.0, 0.01), (8.0, 0.01), (3.0, 0.01)})
        self.assertAlmostEqual(r["flaws"][0]["sd"], 0.03 * math.sqrt(2))
        self.assertIsNone(next(n for n in r["numbers"] if n["kind"] == "metres")["sd"])

    def test_margins_honest_narrow_and_padded(self):
        e = np.random.default_rng(1).normal(0, 0.02, 4000)
        m = score.margins(e, [0.02] * 4000)
        self.assertAlmostEqual(m["within"], 0.954, delta=0.015)
        self.assertAlmostEqual(m["padding"], 1.0, delta=0.08)
        self.assertLess(score.margins(e, [0.01] * 4000)["within"], 0.75)
        self.assertGreater(score.margins(e, [0.06] * 4000)["padding"], 2.5)
        self.assertEqual(score.margins([0.1, 0.2], [None, None]), {"n": 2, "stated": 0, "within": None, "padding": None})


@needs
class Report(unittest.TestCase):
    @staticmethod
    @functools.lru_cache
    def runs(tidy):
        """Runs as run.py keeps them: the truth itself traced, or the neat twin whatever was built."""
        by, out = designs.by_name(), []
        for c in designs.new_scores():
            trace = c["design"]["shapes"]
            if tidy and c.get("twin"):
                trace = by[c["twin"][0]["neat"]]["design"]["shapes"]
            lay = {"readings": score.readings(field(c), trace, lambda X, Y: (X, Y)), "recall": 1.0, "damage_traced_m2": 0.0,
                   "elements": max(len(trace), 1), "stray_m2": 0.0, "invented_m2": 0.0, "radius_err_med_pct": 0.0,
                   "scale_err_pct": 0.0}
            out.append({"case": c["name"], "condition": "typical", "stage": "B", "seed": 1, "tags": c["tags"], "ok": True,
                        "layers": {"measured": lay}})
        return out

    def test_a_perfect_tracer_passes_and_a_tidying_one_does_not(self):
        got = {tidy: {name: cells["typical"] for name, cells in twins.marks(self.runs(tidy))} for tidy in (False, True)}
        for name in ("Neutral: twins found equally often", "Planted departures of 5–20 cm recovered",
                     "Truly round edges called not round", "Radii within tolerance"):
            self.assertTrue(got[False][name][1], (name, got[False][name]))
        self.assertFalse(got[True]["Neutral: twins found equally often"][1])            # the missing spoke was put back
        for tidy in (False, True):
            self.assertEqual(got[tidy]["Truth within the two-sigma margin"], ("none given", False))
        rows = {k: twins.neutrality(self.runs(True), "typical", k) for k in twins.FLAWS}
        self.assertEqual([q["recovered"] for q in rows.values()], [0] * len(twins.FLAWS))

    def test_the_report_is_written_and_a_failed_run_counts_against(self):
        rs = list(self.runs(False))
        i = next(i for i, r in enumerate(rs) if r["case"] == "twin_oval_5cm")
        rs[i] = {k: v for k, v in rs[i].items() if k != "layers"} | {"ok": False, "error": "ValueError: no"}
        q = twins.neutrality(rs, "typical", "one edge oval")
        self.assertEqual((q["pairs"], q["neat_found"], q["flawed_found"], q["recovered"]), (3, 3, 2, 2))
        self.assertFalse(q["equally_often"])
        md = twins.summary_md(rs)
        self.assertIn("none given", md)
        self.assertIn("twin_oval_5cm typical seed 1", md)
        self.assertEqual(len([r for r in twins.rows(rs) if r["score"] == "failed"]), 1)


class Reserved(unittest.TestCase):
    def test_the_final_seeds_are_refused(self):
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "x.json").write_text(json.dumps({"seed": 104, "stage": "B", "tags": []}))
            with self.assertRaises(SystemExit):
                twins.load([d])


if __name__ == "__main__":
    unittest.main()
