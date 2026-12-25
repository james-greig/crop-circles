"""The proposers (src/geometry/propose.py) on small maps whose shapes are known, and their scorer
(src/benchmark/propose_bench.py) on answers that are known (offline).

What must hold: every edge is offered as an edge of its own with its own numbers; nothing neat is put in (two centres
stay two, a path may widen); a hidden stretch is said, never filled in; and competing readings are all kept.

Needs the tracing environment (README.md); skipped otherwise:

    ~/research/crop-circles-env/bin/python -m unittest tests.test_propose
"""

import json
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import numpy as np
    import cv2  # noqa: F401
    from benchmark import designs, propose_bench as bench, render, run, twins
    from geometry import propose, trace, vectorise as vz
except ImportError:
    np = propose = None

PPM = 10.0
HALF = 25.0


def scene(shapes, tracks=()):
    """A Look at a noiseless map of the shapes (metres), 10 px a metre; tracks: straight lines [((x, y), (x, y))] in metres
    under which the map shows standing crop."""
    flat = render.paint_design(shapes, PPM, HALF)
    f, n = render.ground_frame(PPM, HALF)
    px = [tuple(np.array(trace.to_px(f, p)) for p in t) for t in tracks]
    flat[propose.track_mask(flat.shape, px, PPM)] = 0
    yy, xx = np.mgrid[:n, :n]
    inside = np.hypot(xx - n / 2, yy - n / 2) < 24 * PPM
    colour = np.random.default_rng(0).normal(0, 1.0, flat.shape).astype(np.float32) + 60 + 80 * flat.astype(np.float32)
    colour = cv2.GaussianBlur(colour, (0, 0), 0.7)
    return propose.Look(flat, colour, colour, inside, px, f)


def of(doc, **want):
    return [p for p in doc["proposals"] if all(p[k] == v for k, v in want.items())]


def nearest(ps, *want, keys=("cx", "cy", "r")):
    return min((max(abs(p[k] - v) for k, v in zip(keys, want)) for p in ps), default=9.0)


@unittest.skipIf(np is None, "needs the tracing environment")
class Shapes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # a ring whose hole is 0.25 m off its edge's centre, a disc, and a path that widens from 0.6 to 1.0 m
        cls.widening = [(-12.0, -0.3), (-3.0, -0.5), (-3.0, 0.5), (-12.0, 0.3)]
        cls.lk = scene([designs.circle(0, 0, 20.0), designs.circle(0.25, 0, 18.0, "standing"), designs.circle(8, 6, 3.0),
                        designs.polygon(cls.widening)])
        cls.doc = propose.propose(cls.lk)

    def test_the_document_is_sound(self):
        self.assertEqual(propose.problems(json.loads(json.dumps(self.doc))), [])
        self.assertEqual(self.doc["coordinates"], propose.COORDINATES)
        for p in self.doc["proposals"]:
            self.assertTrue(p["detector"] and p["evidence"]["from"])
            self.assertIn("map", p["evidence"])
            self.assertNotIn("score", p)

    def test_a_ring_is_two_edges_with_two_centres(self):
        circles = of(self.doc, kind="circle", detector="find_circles")
        self.assertLess(nearest([p for p in circles if p["flattened_on"] == "inside"], 0, 0, 20.0), 0.03)
        self.assertLess(nearest([p for p in circles if p["flattened_on"] == "outside"], 0.25, 0, 18.0), 0.03)

    def test_a_path_is_two_lines_and_may_widen(self):
        paths = of(self.doc, detector="thin_paths", part_of="path")
        self.assertTrue(paths)
        by = {p["id"]: p for p in self.doc["proposals"]}
        p = max(paths, key=lambda p: p["length_m"])
        q = by[p["with"]]
        self.assertEqual(q["with"], p["id"])
        ends = sorted(math.dist((p[f"x{k}"], p[f"y{k}"]), (q[f"x{k}"], q[f"y{k}"])) for k in (0, 1))
        self.assertAlmostEqual(ends[0], 0.62, delta=0.12)
        self.assertAlmostEqual(ends[1], 0.98, delta=0.12)
        # each faces the other: flattened crop between them
        a, na = propose.points_along(p)
        b, _ = propose.points_along(q)
        self.assertGreater(((b.mean(0) - a.mean(0)) * na[0]).sum(), 0)

    def test_competing_readings_are_all_kept(self):
        # the disc: as a circle from more than one detector, as a free curve, and as an outline's straight pieces
        near = [p for p in self.doc["proposals"] if np.hypot(*(propose.points_along(p)[0] - [8, 6]).T).max() < 3.4]
        self.assertGreater(len({p["detector"] for p in near}), 1)
        self.assertEqual({"circle", "curve", "line"} - {p["kind"] for p in near}, set())

    def test_sides_and_places_agree_with_the_map(self):
        # half a step to the flattened side of every proposal is flattened wherever it is seen
        for p in self.doc["proposals"]:
            if p["seen"] < 0.95 or p["kind"] == "curve" and p["length_m"] < 5:
                continue
            X, N = propose.points_along(p)
            q = np.round(self.lk.to_px(X + 0.28 * N)).astype(int)
            self.assertGreater(self.lk.flat[q[:, 1], q[:, 0]].mean(), 0.75, p)

    def test_the_same_answer_twice(self):
        self.assertEqual(propose.propose(self.lk), self.doc)


@unittest.skipIf(np is None, "needs the tracing environment")
class Hidden(unittest.TestCase):
    def test_a_path_across_a_hidden_stretch_is_one_and_two(self):
        # crossed at a right angle by a wheel track, which hides 0.7 m of it
        lk = scene([designs.path([(-10, 0), (10, 0)], 1.0)], tracks=[((2, -24), (2, 24))])
        doc = propose.propose(lk)
        paths = of(doc, kind="line", part_of="path")
        whole = [p for p in paths if p["length_m"] > 18.5]
        parts = [p for p in paths if p["length_m"] < 14]
        self.assertTrue(whole and parts)
        joined = max(whole, key=lambda p: len(p["joins"]))
        self.assertGreaterEqual(len(joined["joins"]), 2)
        self.assertIn(propose.WHY_TRACK, {u["why"] for u in joined["unseen"]})
        gap = next(u for u in joined["unseen"] if u["why"] == propose.WHY_TRACK)
        self.assertAlmostEqual(gap["to"] - gap["from"], 0.7, delta=0.5)
        self.assertLess(joined["seen"], 1.0)

    def test_paths_that_are_not_in_line_are_not_joined(self):
        lk = scene([designs.path([(-12, 0), (-2, 0)], 1.0), designs.path([(2, 0.6), (12, 0.6)], 1.0)])
        self.assertFalse([p for p in propose.propose(lk)["proposals"] if p["kind"] == "line" and p["length_m"] > 13])

    def test_wheel_tracks_are_not_filled_in(self):
        bgr, f, tram = photo()
        lk = propose.look(bgr, f, None, (19.0, 20.0), tram)
        self.assertEqual(len(lk.tracks), 2)
        self.assertGreater(lk.hidden.sum(), 0)
        for p in propose.propose(lk)["proposals"]:
            self.assertTrue(all(u["why"] in (propose.WHY_TRACK, propose.WHY_OUTSIDE, propose.WHY_NOTHING) for u in p["unseen"]))


@unittest.skipIf(np is None, "needs the tracing environment")
class TwoMaps(unittest.TestCase):
    def test_a_disc_whose_rim_paths_break_up_is_found(self):
        ends = [designs.polar(18.0, 10 + 30 * k) for k in range(12)]
        lk = scene([designs.circle(0, 0, 5.0)] + [designs.path([(0, 0), tuple(e)], 1.0) for e in ends])
        found = [p for p in of(propose.propose(lk), kind="circle", flattened_on="inside")]
        self.assertLess(nearest(found, 0, 0, 5.0), 0.1)

    def test_the_brightness_map_keeps_a_dim_path_the_first_map_lost(self):
        lk = scene([designs.circle(-8, 0, 6.0)])
        dim = render.paint_design([designs.path([(3, -8), (3, 8)], 1.0)], PPM, HALF)
        bright = lk.bright + 40 * dim                   # half as bright as the disc, and not on the first map
        two = propose.second_map(lk.flat, bright, lk.inside, PPM)
        self.assertGreater((two & dim).sum(), 0.75 * dim.sum())   # a dim path loses a sliver at its edges
        self.assertLess((two & (1 - dim) & (1 - lk.flat)).sum(), 0.2 * dim.sum())
        lk.also = [propose.Look(two, bright, bright, lk.inside, [], lk.frame, name="brightness map")]
        doc = propose.propose(lk)
        got = [p for p in of(doc, kind="line") if p["evidence"]["map"] == "brightness map" and p["length_m"] > 14]
        self.assertTrue([p for p in got if abs(p["x0"] - 2.5) < 0.2 and abs(p["x1"] - 2.5) < 0.2])
        self.assertTrue([p for p in got if abs(p["x0"] - 3.5) < 0.2 and abs(p["x1"] - 3.5) < 0.2])
        self.assertTrue([p for p in of(doc, kind="circle") if p["evidence"]["map"] is None])

    def test_no_second_map_where_brightness_does_not_tell(self):
        lk = scene([designs.circle(0, 0, 6.0)])
        noise = np.random.default_rng(1).normal(100, 5, lk.flat.shape).astype(np.float32)
        self.assertIsNone(propose.second_map(lk.flat, noise, lk.inside, PPM))


def photo():
    """A plain picture: a ring of 19-20 m and a disc, noise, and one tramline's two tracks."""
    flat = render.paint_design([designs.ring(19.0, 20.0), designs.circle(5, 5, 4.0)], PPM, HALF)
    f, n = render.ground_frame(PPM, HALF)
    f = dict(f, s=1.0)
    img = 90.0 + 80.0 * flat
    x = (np.arange(n) + 0.5) / PPM - HALF
    for side in (-0.95, 0.95):
        img[:, np.abs(x + 8 - side) < 0.2] += 30
    img = np.clip(img + np.random.default_rng(1).normal(0, 5, img.shape), 0, 255).astype(np.uint8)
    return np.dstack([img] * 3), f, [{"id": "t", "points": [[-8.0, -24.0], [-8.0, 24.0]]}]


@unittest.skipIf(np is None, "needs the tracing environment")
class NoHabits(unittest.TestCase):
    """What the kept detectors assume is switched off while they run, and put back."""

    def test_the_tracer_is_left_as_it_was(self):
        was = vz.concentric_edges, vz.extend_ends
        propose.propose(scene([designs.ring(14.0, 15.0)]))
        self.assertEqual((vz.concentric_edges, vz.extend_ends), was)
        with self.assertRaises(ZeroDivisionError):
            with propose.without(extend_ends=None):
                1 / 0
        self.assertEqual((vz.concentric_edges, vz.extend_ends), was)

    def test_retired_steps_are_never_called(self):
        retired = ("concentric_edges", "paint_circles", "choose_circles", "_rings", "round_up", "smooth", "extend_ends",
                   "join_corners", "clean", "leftover_pieces", "remove_tracks", "place_edges", "symmetry_centre",
                   "choose_symmetry", "symmetrise", "symmetrise_bands", "replicate", "exact_symmetry", "exact_arcs",
                   "drop_straight", "disagreement")

        def stop(name):
            def f(*a, **k):
                raise AssertionError(f"{name} was called")
            return f
        bgr, f, tram = photo()
        with propose.without(**{k: stop(k) for k in retired}):
            pass                                            # every name is there to be replaced
        was = {k: getattr(vz, k) for k in retired}
        try:
            for k in retired:
                setattr(vz, k, stop(k))
            self.assertTrue(propose.propose(propose.look(bgr, f, None, (19.0, 20.0), tram))["proposals"])
        finally:
            for k, v in was.items():
                setattr(vz, k, v)

    def test_a_path_alone_in_the_field_is_offered(self):
        # thin_paths itself drops one that comes near nothing else
        doc = propose.propose(scene([designs.path([(-5, 3), (6, 5)], 0.8)]))
        self.assertTrue([p for p in of(doc, part_of="path") if p["length_m"] > 9])

    def test_a_path_is_not_carried_on_to_its_neighbour(self):
        # it stops 1.2 m short of a disc: thin_paths would carry it on over standing crop to meet it, on a faint ridge
        doc = propose.propose(scene([designs.path([(-12, 0), (-4, 0)], 0.8), designs.circle(1.2, 0, 4.0)]))
        ends = [max(p["x0"], p["x1"]) for p in of(doc, part_of="path") if p["length_m"] > 6]
        self.assertTrue(ends)
        self.assertLess(max(ends), -3.3)


@unittest.skipIf(np is None, "needs the tracing environment")
class Scorer(unittest.TestCase):
    def edges(self, shapes, damage=None):
        d = render.paint_design(shapes, 20.0, 35.0).astype(bool)
        case = designs.case("x", "x", shapes)
        return bench.true_edges(case, d, np.zeros_like(d) if damage is None else damage, 20.0, 35.0)

    def test_the_sides_of_each_shape(self):
        es = self.edges([designs.ring(29, 30), designs.path([(-10, 0), (10, 0)], 0.6), designs.arc(9, 13, 100, 140)])
        self.assertEqual([e["kind"] for e in es], ["circle"] * 2 + ["line"] * 2 + ["arc"] * 2 + ["line"] * 2)

    def test_a_hidden_side_is_not_asked_for(self):
        # the path runs under the disc: 5 of its 15 m
        es = self.edges([designs.path([(0, 0), (15, 0)], 0.6), designs.circle(0, 0, 5)])
        self.assertAlmostEqual([e for e in es if e["kind"] == "line"][0]["seen_m"], 10.0, delta=0.5)

    def test_built_off_true(self):
        case = designs.departures()[1]
        d = render.paint_design(case["design"]["shapes"], 20.0, 35.0).astype(bool)
        kinds = [e["kind"] for e in bench.true_edges(case, d, np.zeros_like(d), 20.0, 35.0)]
        self.assertEqual(kinds.count("bowed line"), 8)      # four paths drawn as bowed, one of them by nothing
        self.assertEqual(kinds.count("circle"), 5)

    def judge(self, shapes, proposals):
        es = self.edges(shapes)
        lines = bench.carried({"proposals": proposals}, lambda X, Y: (np.asarray(X), np.asarray(Y)))
        pairs = bench.compare(es, lines)
        return [any(c >= bench.COVER and a >= bench.ALONG for (k, _), (c, a, _) in pairs.items() if k == i) for i in range(len(es))]

    def test_close_enough(self):
        c = lambda r, side="inside", x=0.0: {"kind": "circle", "cx": x, "cy": 0.0, "r": r, "flattened_on": side}  # noqa: E731
        disc = [designs.circle(0, 0, 5)]
        self.assertEqual(self.judge(disc, [c(5.2)]), [True])
        self.assertEqual(self.judge(disc, [c(5.4)]), [False])
        self.assertEqual(self.judge(disc, [c(5.0, "outside")]), [False])          # facing the other way
        self.assertEqual(self.judge(disc, []), [False])
        path = [designs.path([(-10, 0), (10, 0)], 0.6)]
        side = lambda y, a, b, on: {"kind": "line", "x0": a, "y0": y, "x1": b, "y1": y, "flattened_on": on}  # noqa: E731
        self.assertEqual(self.judge(path, [side(0.3, -10, 10, "right"), side(-0.3, -10, 10, "left")]), [True, True])
        self.assertEqual(self.judge(path, [side(0.3, -10, 10, "right")]).count(True), 1)
        self.assertEqual(self.judge(path, [side(0.3, -10, 4, "right")]), [False, False])       # too little of it
        self.assertEqual(self.judge(path, [side(0.3, -34, 34, "right")]), [False, False])      # mostly somewhere else

    def test_the_reserved_seeds_are_refused(self):
        for seed in range(101, 109):
            with self.assertRaises(SystemExit):
                bench.inputs("star", "clean", seed)

    def test_every_twin_is_scored(self):
        for c in twins.cases():
            d = render.paint_design(c["design"]["shapes"], 20.0, 35.0).astype(bool)
            shapes = {e["shape"] for e in bench.true_edges(c, d, np.zeros_like(d), 20.0, 35.0)}
            self.assertEqual(shapes, set(range(len(c["design"]["shapes"]))), c["name"])


if __name__ == "__main__":
    unittest.main()
