"""The scores behind phase 3's pass marks (src/benchmark/passmarks.py, twins.py), on hand-made traces whose right
answer is known."""

import copy
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from benchmark import designs  # noqa: E402
from benchmark.designs import circle, path, polar, ring  # noqa: E402

try:
    import numpy as np
    import cv2  # noqa: F401
    from benchmark import passmarks, render, run, score, twins
except ImportError:
    np = passmarks = render = run = score = twins = None

NOT_GIVEN = "not given"


def identity(X, Y):
    return X, Y


def scene(case, damage=None, ppm=20.0, half=36.0):
    """A scene as the scorer needs it, without the picture (which takes seconds to draw)."""
    design = render.paint_design(case["design"]["shapes"], ppm, half, case["build"])
    dmg = np.zeros_like(design) if damage is None else render.paint_design(damage, ppm, half) & (1 - design)
    return {"case": case, "cond": "clean", "seed": 1, "design_mask": design, "observed_mask": design | dmg,
            "damage_mask": dmg, "tramlines": [(np.array([0.0, 12.0]), np.array([1.0, 0.0]))], "gppm": ppm, "half": half}


def plain_case(shapes, **more):
    return dict(designs.case("t", "t", shapes, tags=["t"]), **more)


@unittest.skipIf(np is None, "needs numpy and OpenCV (the tracing environment)")
class Reading(unittest.TestCase):
    """What the trace draws, read on the ground."""

    def test_the_trace_is_carried_to_the_ground_exactly(self):
        to_trace = lambda X, Y: ((1.02 * X - 0.1 * Y + 3) / (1 + 0.001 * X), (0.1 * X + 0.99 * Y - 1) / (1 + 0.001 * X))  # noqa: E731
        G = np.array([[0.0, 0.0], [28.0, -11.0], [-30.0, 30.0]])
        P = np.stack(to_trace(G[:, 0], G[:, 1]), 1)
        np.testing.assert_allclose(score.to_ground(to_trace, P), G, atol=1e-6)

    def test_an_edges_waves_are_read(self):
        X, Y = render.ground_xy(20.0, 8.0)
        for fold, amp, deg in ((2, 0.05, 20.0), (3, 0.20, 50.0), (6, 0.10, 11.0)):
            m = render.paint_design([designs.wavy(1.0, -2.0, 4.0, fold, amp, deg)], 20.0, 8.0)
            got = passmarks.waves(passmarks.shown_edge(m, X, Y, 1.0, -2.0, 4.0))
            self.assertAlmostEqual(got[fold][0], amp, delta=0.005)
            self.assertAlmostEqual(got[fold][1] % (360 / fold), deg, delta=2.0)
            self.assertLess(max(a for k, (a, _) in got.items() if k != fold), 0.006)

    def test_a_strips_bow_and_turn_are_read(self):
        X, Y = render.ground_xy(20.0, 14.0)
        p, q = polar(3.0, 40), polar(13.0, 40)
        got = passmarks.read_strip(render.paint_design([designs.bowed(p, q, 0.6, 0.12)], 20.0, 14.0), X, Y, p, q)
        self.assertAlmostEqual(got["bow"], 0.12, delta=0.008)            # to the left of p to q
        self.assertAlmostEqual(got["turn"], 0.0, delta=0.06)
        got = passmarks.read_strip(render.paint_design([path([polar(3.0, 42), polar(13.0, 42)], 0.6)], 20.0, 14.0), X, Y, p, q)
        self.assertAlmostEqual(got["turn"], 2.0, delta=0.06)
        got = passmarks.read_strip(np.zeros(X.shape, np.uint8), X, Y, p, q)
        self.assertEqual(got, {"seen": 0.0})


SHAPES = [ring(29.0, 30.0), circle(18.0, 0.0, 4.0), circle(0.0, 18.0, 2.0), path([(3.0, -3.0), (17.0, -17.0)], 0.8),
          designs.arc(9.0, 11.0, 100, 160)]


@unittest.skipIf(np is None, "needs numpy and OpenCV (the tracing environment)")
class PassMarks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = plain_case(SHAPES)
        cls.sc = scene(cls.case)

    def marks(self, shapes, said=None, to_trace=identity):
        return passmarks.marks(self.sc, shapes, to_trace, said=said)

    def test_the_truth_is_right_everywhere_and_gives_no_margins(self):
        m = self.marks(SHAPES)
        self.assertEqual(len(m["radii"]), 4)                             # an arc has no whole edge
        self.assertTrue(all(passmarks.within(q, passmarks.TIGHT) for q in m["radii"]))
        self.assertLess(max(abs(q["err"]) for q in m["radii"]), 0.006)
        self.assertLess(abs(m["size_err_m"]), 0.012)
        for kind in ("radii", "centres", "angles", "ratios", "metres"):
            q = m["margins"][kind]
            self.assertEqual((q["given"], q["within"], q["width"]), (0, NOT_GIVEN, NOT_GIVEN), kind)
            self.assertGreater(q["n"], 0, kind)
            self.assertLess(q["err_med"], 1e-6, kind)

    def test_radii_within_both_rules(self):
        """7 cm on 4 m is outside 5 cm or 0.5%, inside 10 cm or 1%; on 30 m it is inside both; a lost disc is in neither."""
        sh = copy.deepcopy(SHAPES)
        sh[0]["r_out"] = 30.07
        sh[1]["r"] = 4.07
        del sh[2]
        rad = {q["r"]: q for q in self.marks(sh)["radii"]}
        self.assertAlmostEqual(rad[4.0]["err"], 0.07, delta=0.006)
        self.assertEqual([passmarks.within(rad[4.0], r) for r in (passmarks.TIGHT, passmarks.LOOSE)], [False, True])
        self.assertEqual([passmarks.within(rad[30.0], r) for r in (passmarks.TIGHT, passmarks.LOOSE)], [True, True])
        self.assertIsNone(rad[2.0]["err"])
        self.assertEqual([passmarks.within(rad[2.0], r) for r in (passmarks.TIGHT, passmarks.LOOSE)], [False, False])

    def test_missed_shapes_are_not_given_listed_or_unknown(self):
        sh = [s for i, s in enumerate(SHAPES) if i not in (1, 2)]
        self.assertEqual(self.marks(sh)["missed"], {"n": 2, "accounted": NOT_GIVEN})
        self.assertEqual(self.marks(SHAPES)["missed"], {"n": 0, "accounted": NOT_GIVEN})      # never a pass by silence
        self.assertEqual(self.marks(sh, {"undecided": []})["missed"], {"n": 2, "accounted": 0})
        self.assertEqual(self.marks(sh, {"undecided": [SHAPES[1]]})["missed"], {"n": 2, "accounted": 1})
        dark = designs.polygon([(-3.0, 15.0), (3.0, 15.0), (3.0, 21.0), (-3.0, 21.0)])
        self.assertEqual(self.marks(sh, {"undecided": [SHAPES[1]], "unknown": [dark]})["missed"], {"n": 2, "accounted": 2})

    def test_margins_hold_or_do_not_each_kind_on_its_own(self):
        sh = copy.deepcopy(SHAPES)
        sh[1].update(r=4.03, cx=18.05, id="d", sigma={"r": 0.02, "cx": 0.02, "cy": 0.02}, sigma_m={"r": 0.01})
        sh[2].update(id="e")
        sh[3].update(points=[[3.0, -3.0], polar(14 * 2 ** 0.5, -44.0, (3.0, -3.0))], sigma={"angle": 0.6})
        m = self.marks(sh, {"ratios": [{"a": ["d", "r"], "b": ["e", "r"], "value": 4.03 / 2, "sigma": 0.02}]})["margins"]
        self.assertEqual((m["radii"]["given"], m["radii"]["within"]), (1, 1.0))               # 3 cm out, 2 sd is 4 cm
        self.assertEqual((m["metres"]["given"], m["metres"]["within"]), (1, 0.0))             # 3 cm out, 2 sd is 2 cm
        self.assertEqual((m["centres"]["given"], m["centres"]["within"]), (2, 0.5))           # x 5 cm out, y right
        self.assertEqual((m["angles"]["given"], m["angles"]["within"]), (1, 1.0))             # 1 degree out, 2 sd is 1.2
        self.assertAlmostEqual(max(m["angles"]["errs"]), 1.0, places=2)
        self.assertEqual((m["ratios"]["n"], m["ratios"]["within"]), (1, 1.0))                 # 0.015 out, 2 sd is 0.04
        self.assertEqual(m["radii"]["n"], 6)                             # the rest state a radius, and no margin

    def test_padded_margins_show(self):
        rng = np.random.default_rng(4)
        e = rng.normal(0, 0.01, 4000)
        honest, padded = passmarks.margins([(v, 0.01) for v in e]), passmarks.margins([(v, 0.05) for v in e])
        self.assertAlmostEqual(honest["width"], 1.0, delta=0.05)
        self.assertAlmostEqual(honest["within"], 0.954, delta=0.01)
        self.assertAlmostEqual(padded["width"], 5.0, delta=0.25)
        e[:40] = 1.0                                                     # a few wild misses do not hide the padding
        self.assertGreater(passmarks.margins([(v, 0.05) for v in e])["width"], 4.5)

    def test_size_apart_from_shape(self):
        """A trace 1% too large in its own metres: right on the ground, 60 cm too large across, and its radii in metres out."""
        sh = [{k: v for k, v in s.items()} for s in SHAPES]
        big = [dict(s, **{k: s[k] * 1.01 for k in ("cx", "cy", "r", "r_in", "r_out") if k in s}) for s in sh if s["type"] != "path"]
        m = self.marks(big, to_trace=lambda X, Y: (X * 1.01, Y * 1.01))
        self.assertAlmostEqual(m["size_err_m"], 0.60, delta=0.012)
        self.assertLess(m["margins"]["radii"]["err_med"], 1e-6)
        self.assertAlmostEqual(m["margins"]["metres"]["err_med"], 0.09, delta=0.03)
        self.assertLess(m["margins"]["ratios"]["err_med"], 1e-9)

    def test_round_edges_called_not_round(self):
        rounds = lambda sh: [(q["r"], q["called"], q["drawn"]) for q in self.marks(sh)["round"]]  # noqa: E731
        self.assertEqual(rounds(SHAPES), [(29.0, None, "ring"), (30.0, None, "ring"), (4.0, None, "circle"), (2.0, None, "circle")])
        sh = copy.deepcopy(SHAPES)
        sh[0]["round"] = {"r_in": False, "r_out": True}
        sh[1] = dict(designs.wavy(18.0, 0.0, 4.0, 2, 0.1), round=False)
        self.assertEqual(rounds(sh), [(29.0, False, "ring"), (30.0, True, "ring"), (4.0, False, "polygon"), (2.0, None, "circle")])
        self.assertAlmostEqual(self.marks(sh)["round"][2]["apparent"], 0.1, delta=0.006)
        p = passmarks.pool([dict(LAYER, marks=self.marks(sh))])
        self.assertEqual((p["round_called"], p["called_not_round"], p["drawn_round"]), (3, 2, 3))
        self.assertEqual(passmarks.pool([dict(LAYER, marks=self.marks(SHAPES))])["called_not_round"], NOT_GIVEN)

    def test_a_design_built_oval_has_no_true_radius(self):
        case = plain_case(SHAPES, build=[[1.015, 0.0], [0.0, 1 / 1.015]])
        m = passmarks.marks(scene(case), SHAPES, identity)
        self.assertEqual((m["radii"], m["round"], m["size_err_m"], m["margins"]["radii"]["n"]), ([], [], None, 0))


LAYER = {"recall": 1.0, "invented_m2": 0.0, "radius_err_med_pct": 0.1, "scale_err_pct": 0.0}


@unittest.skipIf(np is None, "needs numpy and OpenCV (the tracing environment)")
class Departures(unittest.TestCase):
    def test_planted_departures_kept_or_perfected(self):
        for case in designs.departures():
            sc, shapes = scene(case), case["design"]["shapes"]
            q = passmarks.marks(sc, shapes, identity)["departures"]
            self.assertEqual(len(q), len(case["planted"]))
            self.assertTrue(all(5 <= round(100 * abs(p["amp"])) <= 20 for p in case["planted"]))
            self.assertLess(max(x["err"] for x in q), 0.010, q)          # the truth, read off a 5 cm raster
            # every disc and hole made a circle, every path straight: the whole departure is lost
            neat = [circle(p["x"], p["y"], p["r"]) for p in case["planted"] if p["kind"] == "wave" and p["r"] < 20]
            neat += [path(p["line"], 0.8) for p in case["planted"] if p["kind"] == "bow"]
            q = [x for x in passmarks.marks(sc, neat, identity)["departures"] if x["err"] is not None]
            self.assertGreater(len(q), 3)
            for x in q:
                self.assertAlmostEqual(x["err"], abs(x["true"]), delta=0.01, msg=str(x))

    def test_two_straight_pieces_are_not_a_bow(self):
        case = designs.departures()[1]
        p = next(p for p in case["planted"] if p["kind"] == "bow" and abs(p["amp"]) == 0.2)
        a, b = (np.array(v, float) for v in p["line"])
        n = np.array([-(b - a)[1], (b - a)[0]]) / np.hypot(*(b - a))
        X, Y = render.ground_xy(20.0, 36.0)

        def pieces(step):
            m = render.paint_design([path([tuple(a), tuple(a + 0.7 * (b - a))], 0.8),
                                     path([tuple(a + 0.7 * (b - a) + step * n), tuple(b + step * n)], 0.8)], 20.0, 36.0)
            return m, passmarks.read_strip(m, X, Y, a, b, p["t0"], p["t1"])["bow"]
        step = 0.3 * p["amp"] / pieces(0.3)[1]                            # the step whose fitted bow is the planted one
        m, bow = pieces(step)
        self.assertAlmostEqual(bow, p["amp"], delta=0.03)
        q = next(x for x in passmarks.departures(case, m, scene(case)["design_mask"], X, Y) if x["name"] == p["name"])
        self.assertGreater(q["err"], 1.5 * passmarks.DEPARTURE_TOL_M[0])

    def test_a_departure_turned_the_wrong_way_is_not_recovered(self):
        case = designs.departures()[0]
        p = next(p for p in case["planted"] if p["fold"] == 2 and p["amp"] == 0.2)
        q = passmarks.departures(case, render.paint_design([designs.wavy(p["x"], p["y"], 4.0, 2, 0.2, p["deg"] + 90)], 20.0, 36.0),
                                 scene(case)["design_mask"], *render.ground_xy(20.0, 36.0))
        q = next(x for x in q if x["name"] == p["name"])
        self.assertAlmostEqual(q["read"], 0.2, delta=0.006)
        self.assertAlmostEqual(q["err"], 0.4, delta=0.01)


@unittest.skipIf(np is None, "needs numpy and OpenCV (the tracing environment)")
class Empty(unittest.TestCase):
    def test_everything_traced_in_an_empty_field_is_invented(self):
        case = next(c for c in designs.empty_fields() if not c["design"]["shapes"])
        sc = scene(case, damage=[circle(-10.0, -10.0, 1.0)])
        self.assertEqual(sc["design_mask"].sum(), 0)
        got = passmarks.empty(sc, [], identity)
        self.assertEqual((got["invented_m2"], got["pieces"], got["share_pct"]), (0.0, 0, 0.0))
        got = passmarks.empty(sc, [circle(5.0, 0.0, 2.0), circle(-10.0, -10.0, 1.0), circle(0, -20.0, 0.3)], identity)
        self.assertAlmostEqual(got["invented_m2"], math.pi * 4.09, delta=0.1)
        self.assertAlmostEqual(got["largest_m2"], math.pi * 4, delta=0.1)
        self.assertEqual(got["pieces"], 2)
        self.assertAlmostEqual(got["damage_m2"], math.pi, delta=0.05)     # flattened crop: not invented, not design
        wide = passmarks.empty(sc, [circle(-10.0, -10.0, 1.2)], identity)                      # traced a little too wide
        self.assertEqual(wide["invented_m2"], 0.0)
        self.assertEqual(got["on_tracks_m2"], 0.0)
        got = passmarks.empty(sc, [path([(-20.0, 12.95), (20.0, 12.95)], 0.4)], identity)      # along a wheel track
        self.assertGreater(got["on_tracks_m2"], 0.9 * got["invented_m2"])

    def test_a_bare_ring_is_not_invented(self):
        case = next(c for c in designs.empty_fields() if c["design"]["shapes"])
        sc = scene(case)
        got = passmarks.empty(sc, [ring(28.9, 30.1)], identity)
        self.assertEqual(got["invented_m2"], 0.0)
        got = passmarks.empty(sc, [ring(28.9, 30.1), circle(3.0, 3.0, 1.0)], identity)
        self.assertAlmostEqual(got["invented_m2"], math.pi, delta=0.05)

    def test_the_ring_marked_in_an_empty_field(self):
        case = designs.by_name()["empty_field"]
        self.assertEqual(render.outer_edge(case), (0.0, 0.0, 30.0))
        self.assertEqual(run.ring_of(case), ((29.0, 30.0), (0.0, 0.0)))


@unittest.skipIf(np is None, "needs numpy and OpenCV (the tracing environment)")
class Twins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = {p["name"]: p for p in twins.pairs()}

    def marks(self, pair, side, shapes):
        """One pair's marks for a trace (shapes) of one of its twins."""
        case = pair[side]
        sc = scene(case)
        elems = score.elements(case, sc["gppm"], sc["half"], None)
        return next(q for q in twins.marks(sc, shapes, identity, elems) if (q["pair"], q["side"]) == (pair["name"], side))

    def test_twins_differ_by_one_flaw(self):
        kinds = {p["flaw"] for p in self.pairs.values()}
        self.assertEqual(len(kinds), 5)
        for p in self.pairs.values():
            a, b = p["neat"]["design"]["shapes"], p["flawed"]["design"]["shapes"]
            if p["flaw"] == "one spoke missing":
                self.assertEqual([s for i, s in enumerate(a) if i not in p["part_neat"]], b)
            else:
                self.assertEqual(sum(x != y for x, y in zip(a, b)), 1, p["name"])
                self.assertEqual(len(a), len(b))

    def test_a_true_trace_keeps_every_flaw_and_a_neat_one_loses_it(self):
        for p in self.pairs.values():
            true = self.marks(p, "flawed", p["flawed"]["design"]["shapes"])
            self.assertTrue(true["found"], p["name"])
            got = twins.judge(p, "clean", true)
            self.assertEqual((got["kept"], got["close"]), (True, True), (p["name"], true))
            perfected = self.marks(p, "flawed", p["neat"]["design"]["shapes"])
            self.assertEqual([twins.judge(p, "clean", perfected)[k] for k in ("kept", "close")], [False, False], p["name"])
            neat = self.marks(p, "neat", p["neat"]["design"]["shapes"])
            self.assertTrue(neat["found"], p["name"])
            self.assertEqual(got["within"], NOT_GIVEN)                   # no margins: not a pass
            if p["flaw"] != "one spoke missing":
                self.assertLess(abs(neat["read"]["value"]), 0.06 if "turned" in p["flaw"] else 0.008, p["name"])

    def test_a_spoke_straightened_for_most_of_its_length_has_lost_its_turn(self):
        # as today's tracer draws it: most of the spoke where its neat twin's is, and a short piece where it truly ends
        p = self.pairs["spoke_1deg"]
        (a, b), (c, d) = (np.array(p[side]["design"]["shapes"][9]["points"]) for side in ("neat", "flawed"))
        shapes = list(p["flawed"]["design"]["shapes"])
        shapes[9:10] = [path([tuple(a), tuple(a + 0.7 * (b - a))], 0.6), path([tuple(c + 0.6 * (d - c)), tuple(d)], 0.6)]
        got = self.marks(p, "flawed", shapes)
        self.assertEqual([twins.judge(p, "clean", got)[k] for k in ("kept", "close")], [False, False], got)

    def test_a_flaw_within_its_margin(self):
        def sigma(shapes, sd, **more):
            keys = ("cx", "cy", "r", "r_in", "r_out")
            return [dict(s, sigma=dict({k: sd for k in keys if k in s}, **({"angle": 5 * sd} if s["type"] == "path" else {})), **more)
                    for s in shapes]
        for name in ("centre_20cm", "radius_3.5pct", "spoke_3deg"):
            p = self.pairs[name]
            right, wrong = p["flawed"]["design"]["shapes"], p["neat"]["design"]["shapes"]
            q = self.marks(p, "flawed", sigma(right, 0.01))
            self.assertAlmostEqual(q["stated"]["value"], abs(p["size"]), delta=1e-3, msg=name)
            self.assertIs(twins.judge(p, "clean", q)["within"], True, name)
            self.assertIs(twins.judge(p, "clean", self.marks(p, "flawed", sigma(wrong, 0.01)))["within"], False, name)
        p = self.pairs["oval_20cm"]
        oval = p["flawed"]["design"]["shapes"]
        for amp, deg, ok in ((0.18, p["at"]["deg"], True), (0.18, p["at"]["deg"] + 90, False)):
            sh = list(oval)
            sh[3] = dict(oval[3], waves={"r": [{"fold": 2, "amp": amp, "deg": deg, "sigma": 0.015}]})
            self.assertIs(twins.judge(p, "clean", self.marks(p, "flawed", sh))["within"], ok)
        # margins given, but none for the flaw: not recovered
        self.assertIs(twins.judge(p, "clean", self.marks(p, "flawed", sigma(oval, 0.01)))["within"], False)

    def test_pairs_are_counted_side_by_side(self):
        def run_of(case, shapes, seed, ok=True):
            q = {"case": case["name"], "condition": "hard", "stage": "B", "seed": seed, "ok": ok, "layers": {}}
            sc = scene(case)
            if ok:
                q["layers"]["measured"] = {"twins": twins.marks(sc, shapes, identity, score.elements(case, sc["gppm"], sc["half"], None))}
            return q
        p = self.pairs["spoke_missing"]
        neat, flawed = p["neat"]["design"]["shapes"], p["flawed"]["design"]["shapes"]
        # seed 1: both right. seed 2: the missing spoke filled in. seed 3: the flawed twin's run failed. seed 4: no twin
        rs = [run_of(p["neat"], neat, 1), run_of(p["flawed"], flawed, 1), run_of(p["neat"], neat, 2), run_of(p["flawed"], neat, 2),
              run_of(p["neat"], neat, 3), run_of(p["flawed"], neat, 3, ok=False), run_of(p["flawed"], flawed, 4)]
        got = twins.rows(rs)
        self.assertEqual([(q["seed"], q["neat_found"], q["flawed_found"]) for q in got], [(1, True, True), (2, True, False), (3, True, False)])
        line = next(ln for ln in twins.table(rs) if ln.startswith("| hard | one spoke missing"))
        self.assertIn("| 3 | 100.0% | 33.3% | +66.7 ✗ |", line)


@unittest.skipIf(np is None, "needs numpy and OpenCV (the tracing environment)")
class Table(unittest.TestCase):
    def test_what_is_not_given_never_passes(self):
        case = plain_case(SHAPES)
        m = passmarks.marks(scene(case), SHAPES, identity)
        lines = passmarks.table({"clean": [dict(LAYER, marks=m)]})
        for name in ("Missed shapes", "Truth within the margin: radii", "Truth within the margin: metres", "Margins against",
                     "Truly round edges called"):
            line = next(ln for ln in lines if ln.startswith("| " + name))
            self.assertIn(NOT_GIVEN, line)
            self.assertNotIn("✓", line)
        self.assertIn("100.0% of 4 ✓", next(ln for ln in lines if ln.startswith("| Radii within 0.05")))

    def test_every_set_has_its_own_names(self):
        names = [c["name"] for cases in run.CASE_SETS.values() for c in cases()]
        self.assertEqual(len(set(names)), len(names))
        self.assertEqual(run.suite([1], ["hard"], "empty", ["B"]), [("empty_field", "hard", "B", 1), ("bare_ring", "hard", "B", 1)])

    def test_a_saved_trace_scored_again(self):
        """rescore draws the field and the camera of the run again: a trace that was exact still is."""
        case, cond, seed = designs.by_name()["ring_5_discs"], "typical", 3
        flat = lambda flat, lay, tracks, cond, rng, ppm: np.zeros((*flat.shape, 3), np.float32)  # noqa: E731
        with mock.patch.object(render, "ground_image", flat), tempfile.TemporaryDirectory() as tmp:
            sc = render.scene(case, cond, seed)
            cam = render.camera(render.CONDITIONS[cond], sc["rng"])
            size, k = cam["size"], cam["k"]
            H = np.array([[10.0, 0, 400.5], [0, -10.0, 400.5], [0, 0, 1]]) @ np.linalg.inv(cam["H"])     # 10 px a metre
            traced = {"layers": {"measured": case["design"]["shapes"]}, "said": {}, "A": None, "H": H.tolist(),
                      "frame": {"cx": 400.5, "cy": 400.5, "s": 1.0, "work": 10.0},
                      "lens": {"k": k, "centre": [size[0] / 2, size[1] / 2], "R": cam["diag"]}}
            r = {"case": case["name"], "condition": cond, "stage": "B", "seed": seed, "ok": True, "tags": case["tags"],
                 "info": {"traced": traced}, "layers": {}}
            path = Path(tmp) / "x.json"
            path.write_text(json.dumps(r))
            got = run.rescore(path, Path(tmp) / "out")["layers"]["measured"]
        self.assertEqual((got["recall"], got["scale_err_pct"]), (1.0, 0.0))
        self.assertGreater(got["iou"], 0.998)
        self.assertLess(max(abs(q["err"]) for q in got["marks"]["radii"]), 0.006)

    def test_what_a_trace_says_besides_its_shapes_is_passed_on(self):
        d = {"shapes": [], "idealised": {"rotation": 6}, "undecided": [1], "measured": {"shapes": [], "unknown": [2]}}
        self.assertEqual(run._said(d), {"measured": {"unknown": [2]}, "idealised": {"undecided": [1]}})
        self.assertEqual(run._said({"shapes": []})["measured"], {})


if __name__ == "__main__":
    unittest.main()
