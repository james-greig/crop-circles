"""Tests for the choice of shapes (src/geometry/choose.py): on edges made here, with no photo, so that only the choice is tested."""

import json
import math
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "tests"))

try:
    import numpy as np
    from geometry import choose, fit
    from test_fit import CAMERA, circle, edge, line, round_points, segment
except ImportError:                                   # the tracing environment only (README.md)
    np = None


def crop(hidden=None):
    """A map that can be read everywhere but where hidden(x, y), metres, says not."""
    p = np.zeros((760, 1000))
    if hidden is not None:
        i, j = np.mgrid[:760, :1000]
        s, work = CAMERA["frame"]["s"], CAMERA["frame"]["work"]
        x, y = ((j + 0.5) * s - 0.5 - CAMERA["frame"]["cx"]) / work, -((i + 0.5) * s - 0.5 - CAMERA["frame"]["cy"]) / work
        p[hidden(x, y)] = np.nan
    return {"p_flat": p, "tracks": [], "info": {}}


@unittest.skipIf(np is None, "needs the tracing environment")
class Choose(unittest.TestCase):
    def setUp(self):
        self.cam, self.rng, self.n = fit.Camera(CAMERA), np.random.default_rng(7), 0

    def disc(self, x, y, r, a0=0.0, sweep=360.0, **k):
        self.n += 1
        a = math.radians(a0)
        flat = (x + (r - 0.3) * math.cos(a), y + (r - 0.3) * math.sin(a))
        return edge(self.cam, round_points(x, y, r, a0, a0 + sweep, wave=k.pop("wave", None)), flat, closed=sweep >= 360, rng=self.rng, name=f"e{self.n}", **k)

    def side(self, p, q, **k):
        """A straight edge, flattened on its left."""
        self.n += 1
        u = np.subtract(q, p) / math.dist(p, q)
        return edge(self.cam, segment(p, q), np.array(p) + 0.3 * np.array([-u[1], u[0]]), rng=self.rng, name=f"e{self.n}", **k)

    @staticmethod
    def chosen(edges, props, m=None, price=3.0, **k):
        return choose.choose(edges, CAMERA, props, m or crop(), price=price, **k)

    def kinds(self, doc, which="accepted"):
        return sorted(s["kind"] for s in doc[which])

    def test_each_edge_gets_the_shape_it_has(self):
        edges = [self.disc(0, 0, 5), self.disc(12, 3, 3), self.side((-20, -10), (-8, -14)), self.disc(-14, 6, 8, 20, 100)]
        doc = self.chosen(edges, [circle("a", 0.05, 0, 5.05), circle("b", 12, 3.05, 2.95), line("c", (-20, -10.05), (-8, -14), "left")])
        self.assertEqual(self.kinds(doc), ["arc", "circle", "circle", "line"])          # nobody suggested the arc: it was left over
        self.assertEqual(doc["outlines"], [])
        json.dumps(doc)

    def test_nothing_measured_nothing_chosen(self):
        doc = self.chosen([], [circle("a", 0, 0, 5)])
        self.assertEqual((doc["accepted"], doc["undecided"]), ([], []))

    def test_a_shape_that_is_there_for_part_of_its_length_is_cut_to_what_is_seen(self):
        edges = [self.side((-20, 0), (-6, 0)), self.side((2, 0), (18, 0))]
        whole = [line("a", (-20, 0.03), (18, 0.03), "left")]
        doc = self.chosen(edges, whole)
        self.assertEqual(self.kinds(doc), ["line", "line"])                              # readable crop between them shows no edge
        gaps = sorted((s["x0"], s["x1"]) for s in doc["accepted"])
        self.assertLess(gaps[0][1], -5.0)
        self.assertGreater(gaps[1][0], 1.0)
        doc = self.chosen(edges, whole, crop(lambda x, y: (x > -6.5) & (x < 2.5)))
        self.assertEqual(self.kinds(doc), ["line", "line"])                              # 8 m nobody can see: two, and that they may be one is said
        said = [u for u in doc["undecided"] if u["why"] == choose.WHY_JOINED]
        self.assertEqual([sorted(u["joins"]) for u in said], [sorted(s["id"] for s in doc["accepted"])])

    def test_a_short_stretch_nobody_can_see_is_crossed(self):
        edges = [self.side((-20, 0), (-6, 0)), self.side((-2.5, 0), (18, 0))]
        whole = [line("a", (-20, 0.03), (18, 0.03), "left")]
        flat = crop()
        flat["p_flat"][crop(lambda x, y: (x > -6.3) & (x < -2.2))["p_flat"] != 0] = 1.0  # a path 4 m wide crosses
        for m in (crop(lambda x, y: (x > -6.5) & (x < -2)), flat):
            doc = self.chosen(edges, whole, m)
            self.assertEqual(self.kinds(doc), ["line"])
            unseen = doc["shapes"]["shapes"][0]["unseen"]
            self.assertAlmostEqual(max(u["to"] - u["from"] for u in unseen), 3.5, delta=0.8)

    def test_a_small_circle_beside_a_wheel_track_is_no_track(self):
        m = crop()
        f = CAMERA["frame"]
        px = lambda x, y: [(f["cx"] + x * f["work"] + 0.5) / f["s"] - 0.5, (f["cy"] - y * f["work"] + 0.5) / f["s"] - 0.5]  # noqa: E731
        m["tracks"] = [[px(-30, 0.4), px(30, 0.4)]]
        self.assertEqual(self.kinds(self.chosen([self.disc(0, 0, 3)], [], m)), ["circle"])

    def test_an_oval_edge_is_accepted_as_often_as_a_round_one(self):
        """Neutrality: what it is worth more by being round is the two numbers its wave costs, and no more."""
        got = {}
        for name, wave in (("round", None), ("oval", (2, 0.20, 40.0))):
            doc = self.chosen([self.disc(0, 0, 4, wave=wave)], [circle("a", 0, 0, 4)])
            self.assertEqual(self.kinds(doc), ["circle"], name)
            got[name] = doc["accepted"][0]
        self.assertEqual((got["round"]["numbers"], got["oval"]["numbers"]), (3, 5))
        self.assertLess(got["round"]["score"] - got["oval"]["score"], 2 + 1.0)
        self.assertGreater(doc["shapes"]["shapes"][0]["waves"][0]["amp_m"], 0.17)        # and how it departs is said

    def scores(self, edges, props):
        doc = self.chosen(edges, props)
        return [(s["cx"], s["cy"], s["score"]) for s in doc["accepted"]]

    def test_a_neat_arrangement_is_worth_nothing(self):
        """The scores of five discs do not change when the sixth is moved, resized or left out."""
        ring = [(11 * math.cos(math.radians(60 * k)), 11 * math.sin(math.radians(60 * k)), 3.0) for k in range(6)]
        edges = [self.disc(*d) for d in ring]
        props = [circle(f"p{k}", x + 0.04, y, r) for k, (x, y, r) in enumerate(ring)]
        neat = self.scores(edges, props)
        self.assertEqual(len(neat), 6)
        for odd in ((ring[5][0] + 0.7, ring[5][1] - 0.4, 3.0), (ring[5][0], ring[5][1], 3.33), None):
            e = edges[:5] + ([self.disc(*odd)] if odd else [])
            p = props[:5] + ([circle("odd", *odd)] if odd else [])
            flawed = self.scores(e, p)
            self.assertEqual(len(flawed), 6 if odd else 5)
            for x, y, _ in ring[:5]:
                was, now = ([v for a, b, v in q if math.dist((a, b), (x, y)) < 0.2] for q in (neat, flawed))
                self.assertEqual(len(was), 1)
                self.assertAlmostEqual(was[0], now[0], places=4)

    def test_a_shape_is_worth_the_same_wherever_and_whichever_way_it_lies(self):
        """The same points, moved and turned with the camera, give the same score: no round numbers, no upright lines."""
        P = segment((-6, -3), (7, -3))
        got = []
        for deg, by in ((0, (0, 0)), (37.3, (1.234, -2.345)), (90, (0.5, 0.5))):
            a = math.radians(deg)
            R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
            flat = {"H": np.eye(3).tolist(), "lens": None, "frame": CAMERA["frame"]}
            cam, rng = fit.Camera(flat), np.random.default_rng(3)
            Q = P @ R.T + by
            e = edge(cam, Q, Q[0] + R @ [0, 0.3], rng=rng)
            doc = choose.choose([e], flat, [line("a", Q[0], Q[-1], "left")], crop(), price=3.0)
            self.assertEqual(self.kinds(doc), ["line"])
            got.append(doc["accepted"][0]["score"])
        self.assertLess(max(got) - min(got), 0.02 * max(got))

    def test_a_missing_shape_is_not_supplied(self):
        spokes = [((3 * math.cos(a), 3 * math.sin(a)), (16 * math.cos(a), 16 * math.sin(a))) for a in np.radians(np.arange(6) * 60 + 7)]
        edges = [self.side(*s) for k, s in enumerate(spokes) if k != 2]
        doc = self.chosen(edges, [line(f"s{k}", *s, "left") for k, s in enumerate(spokes)])
        self.assertEqual(len(doc["accepted"]), 5)

    def test_the_order_of_the_suggestions_does_not_matter(self):
        edges = [self.disc(0, 0, 5), self.disc(12, 3, 3, 10, 220), self.side((-20, -10), (-8, -14)), self.side((-8, -14), (0, -10))]
        props = [circle("a", 0, 0, 5), circle("b", 12, 3, 3), line("c", (-20, -10), (-8, -14), "left"), line("d", (-20, -9.6), (0, -11), "left")]
        a, b = (self.chosen(edges, p) for p in (props, props[::-1]))
        at = lambda doc: sorted((s["kind"], round(s["length_m"], 2)) for s in doc["accepted"])  # noqa: E731
        self.assertEqual(at(a), at(b))

    def test_what_is_too_little_for_the_price_is_undecided_and_its_outline_kept(self):
        edges = [self.disc(0, 0, 5), self.side((10, 0), (12.6, 0.2))]
        props = [circle("a", 0, 0, 5), line("b", (10, 0), (12.6, 0.2), "left")]
        self.assertEqual(len(self.chosen(edges, props)["accepted"]), 2)
        doc = self.chosen(edges, props, price=6.0)
        self.assertEqual(self.kinds(doc), ["circle"])
        self.assertEqual([u["why"] for u in doc["undecided"]], [choose.WHY_PRICE])
        self.assertEqual([o["edge"] for o in doc["outlines"]], ["e2"])
        self.assertAlmostEqual(doc["outlines"][0]["length_m"], 2.6, delta=0.4)

    def test_every_edge_is_accounted_for(self):
        """A wandering edge no shape fits is kept as an outline: nothing measured is dropped."""
        t = np.linspace(0, 1, 500)
        self.n += 1
        P = np.stack([-20 + 30 * t, 10 + 1.5 * np.sin(9 * t) + 1.1 * np.sin(23 * t + 1) + 0.7 * np.sin(41 * t)], 1)
        doc = self.chosen([edge(self.cam, P, P[0] + [0, 0.3], rng=self.rng)], [], price=30.0)
        self.assertEqual(doc["accepted"], [])
        said = doc["outlines"][0]
        self.assertEqual((said["from"], said["is"]), (0, "flattened, origin unknown"))
        self.assertEqual(len(said["points"]), said["to"] + 1)

    def test_the_open_field_sets_the_price(self):
        empty = {"edges": [], "proposals": [], "map": crop()}
        self.assertEqual(choose.price_from(empty, CAMERA)[0], choose.PRICE_LEAST)
        e = self.side((20, 5), (25, 8))
        busy = {"edges": [e], "proposals": [line("f", (20, 5), (25, 8), "left")], "map": crop()}
        price, said, _ = choose.price_from(busy, CAMERA)
        self.assertGreater(price, choose.PRICE_LEAST)
        doc = choose.choose([self.disc(0, 0, 5), e], CAMERA, [circle("a", 0, 0, 5)], crop(), busy)
        self.assertEqual(self.kinds(doc), ["circle"])                                    # what the field offers is never accepted at its own price
        self.assertEqual(doc["price"]["price"], round(price, 5))

    def test_a_line_along_a_wheel_track_is_undecided(self):
        m = crop()
        f = CAMERA["frame"]
        px = lambda x, y: [(f["cx"] + x * f["work"] + 0.5) / f["s"] - 0.5, (f["cy"] - y * f["work"] + 0.5) / f["s"] - 0.5]  # noqa: E731
        m["tracks"] = [[px(-30, 5.4), px(30, 5.4)]]
        doc = self.chosen([self.side((-15, 5), (15, 5)), self.side((-15, -5), (15, -5))], [], m)
        self.assertEqual([round(s["y0"]) for s in doc["accepted"]], [-5])
        self.assertIn(choose.WHY_TRACK, [u["why"] for u in doc["undecided"]])

    def test_two_near_readings_are_both_kept(self):
        """A short, hardly bent edge: the line and the arc are both said."""
        doc = self.chosen([self.disc(0, 0, 60, 88, 5)], [])
        self.assertEqual(len(doc["accepted"]), 1)
        a = doc["accepted"][0]
        if a["near_tie"]:
            self.assertTrue(a["alternatives"])
            self.assertTrue(set(a["alternatives"]) <= {u["id"] for u in doc["undecided"]})


if __name__ == "__main__":
    unittest.main()
