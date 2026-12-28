"""Tests for the scorer of the rough photos (src/benchmark/rough_bench.py): a trace that is exactly true must score full marks, and one that is wrong in a
known way must lose just that."""

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import numpy as np
    from benchmark import render
    from benchmark import rough_bench as rb
except ImportError:                                   # the tracing environment only (README.md)
    rb = None

RING = {"type": "ring", "cx": 0.0, "cy": 0.0, "r_in": 9.0, "r_out": 11.0, "fill": "flat"}
GAP = {"type": "polygon", "points": [[7.0, -2.0], [13.0, -2.0], [13.0, 2.0], [7.0, 2.0]], "fill": "standing"}


def traced(name, change=lambda shapes: shapes, tramlines=()):
    """A photo from straight above, 10 px a metre, whose trace is the true design after change."""
    about = {"case": name, "condition": "rough", "seed": 41, "gppm": 10.0, "half": 70.0, "H": np.eye(3).tolist(), "lens": None, "tramlines": list(tramlines),
             "camera": {"H": [[10.0, 0.0, 600.0], [0.0, -10.0, 450.0], [0.0, 0.0, 1.0]], "k": 0.0, "centre": [600.0, 450.0], "diag": 750.0, "size": [1200, 900]}}
    n = render.ground_frame(10.0, 70.0)[1]
    shapes = change(copy.deepcopy(rb.bench.case_named(name)["design"]["shapes"]))
    f = {"cx": 600.0, "cy": 450.0, "s": 1.0, "work": 10.0}
    about["today"] = {"shapes": shapes, "A": None, "frame": f}
    tr = rb.Truth(about, np.zeros((n, n), bool), f"{name}.rough.41", {"photo": "p", "corrected": "c"})
    # the frame's own half pixel is taken out, so that the trace lies on the truth to the last digit
    x, y = rb.bench._to_trace(rb.bench._corrected(tr.cam, about["H"], None), f, None)(0.0, 0.0)
    f.update(cx=600.0 + float(x) * 10, cy=450.0 - float(y) * 10)
    return tr


@unittest.skipIf(rb is None, "needs the tracing environment")
class Shown(unittest.TestCase):
    def test_every_edge_of_a_ring_alone_shows(self):
        self.assertTrue(all(v.all() for v in rb.shown([RING])))

    def test_an_edge_painted_over_does_not_show(self):
        shapes = [RING, GAP]
        for (i, q), v in zip(rb.shape_lines(shapes), rb.shown(shapes)):
            x, y = q["P"].T
            if i == 0:                                  # the ring: hidden where the gap was painted over it, shown elsewhere
                under = (x > 7.3) & (np.abs(y) < 1.7)
                self.assertTrue(under.any())
                self.assertFalse(v[under].any())
                self.assertTrue(v[(x < 0)].all())
            else:                                       # the gap's own edge shows only where it cuts the ring
                r = np.hypot(x, y)
                self.assertTrue(v[(r > 9.3) & (r < 10.7)].all())
                self.assertFalse(v[(r < 8.7) | (r > 11.3)].any())


@unittest.skipIf(rb is None, "needs the tracing environment")
class Scores(unittest.TestCase):
    def test_a_true_trace_scores_full_marks(self):
        r = rb.score_trace(traced("ring_6_discs"))
        self.assertTrue(all(r["shapes"]) and all(e["found"] for e in r["edges"]))
        self.assertLess(max(e["apart"] for e in r["edges"]), 0.001)
        self.assertGreater(r["shows_m"]["design"], 100)
        self.assertEqual([r["shows_m"][u] for u in ("damage", "wheel track", "nothing")], [0, 0, 0])

    def test_a_disc_left_out_and_one_too_large(self):
        def change(shapes):
            discs = [k for k, s in enumerate(shapes) if s["type"] == "circle"]
            shapes[discs[0]]["r"] += 0.10
            del shapes[discs[1]]
            return shapes
        whole, r = rb.score_trace(traced("ring_6_discs")), rb.score_trace(traced("ring_6_discs", change))
        self.assertEqual(sum(r["shapes"]), sum(whole["shapes"]) - 1)
        off = [e["dr"] for e in r["edges"] if "dr" in e and abs(e["dr"]) > 0.01]
        self.assertEqual(len(off), 1)
        self.assertAlmostEqual(off[0], 0.10, places=3)

    def test_a_false_path_lies_on_nothing_or_on_a_wheel_track(self):
        false = {"type": "path", "points": [[-20.0, 40.0], [20.0, 40.0]], "width": 1.0, "fill": "flat"}
        r = rb.score_trace(traced("ring_6_discs", lambda s: s + [false]))
        self.assertTrue(all(r["shapes"]))
        self.assertAlmostEqual(r["shows_m"]["nothing"], 82, delta=3)             # both sides and both ends
        track = [[0.0, 40.0 - render.GAUGE_M / 2], [1.0, 0.0]]
        r = rb.score_trace(traced("ring_6_discs", lambda s: s + [dict(false, width=0.4)], [track]))
        self.assertGreater(r["shows_m"]["wheel track"], 78)
        self.assertLess(r["shows_m"]["nothing"], 1)

    def test_an_edge_painted_over_is_in_no_figure(self):
        x, y, r = 0.0, 40.0, 3.0
        hidden = [{"type": "circle", "cx": x, "cy": y, "r": r, "fill": "flat"}, {"type": "circle", "cx": x, "cy": y, "r": r + 1, "fill": "standing"}]
        r = rb.score_trace(traced("ring_6_discs", lambda s: s + hidden))
        self.assertLess(r["shows_m"]["nothing"], 0.01)


@unittest.skipIf(rb is None, "needs the tracing environment")
class Runs(unittest.TestCase):
    def test_keys(self):
        got = rb.keys(range(41, 60))
        self.assertEqual((len(got), len(set(got))), (114, 114))
        self.assertEqual(got[:6], ["meeting_neat.rough.41", "meeting_bend_3.rough.41", "meeting_step_20cm.rough.41", "concentric_rings.rough.41",
                                   "departing_edges.rough.41", "flower.rough.41"])
        for k in got:
            rb.bench.case_named(k.split(".")[0])

    def test_the_sealed_seeds_are_refused(self):
        for seed in (101, 108):
            with tempfile.TemporaryDirectory() as d, self.assertRaises(SystemExit):
                rb.one(f"star.rough.{seed}", d)
            with self.assertRaises(SystemExit):
                rb.keys([seed])

    def test_only_rough_keys_are_taken(self):
        with tempfile.TemporaryDirectory() as d, self.assertRaises(SystemExit):
            rb.one("star.typical.41", d)

    def test_a_photo_that_fails_is_told_and_one_of_another_tracer_is_not_scored(self):
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(rb, "prepare_one", side_effect=ValueError("no ring")):
                rb.one("star.rough.41", d)
            got, bad = rb.results(d)
            self.assertEqual((got, bad), ({}, {"star.rough.41": "ValueError: no ring"}))
            self.assertIn("star.rough.41", "\n".join(rb.report(got, bad)))
            (Path(d) / "photos").mkdir()
            np.savez(Path(d) / "photos" / "star.rough.41.npz", about=np.array(json.dumps({"tracer_sha256": "another"})))
            with self.assertRaises(SystemExit):
                rb.one("star.rough.41", d)

    def test_two_folders_compared(self):
        def folder(d, r):
            (Path(d) / "scores").mkdir()
            (Path(d) / "scores" / f"{r['key']}.json").write_text(json.dumps(r))
        whole = rb.score_trace(traced("ring_6_discs"))
        less = rb.score_trace(traced("ring_6_discs", lambda s: s[:-1]))
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            folder(a, whole)
            folder(b, less)
            text = "\n".join(rb.compare(a, b))
            self.assertIn("less on 1", text)
            self.assertIn(f"| true shapes found | {rb.cell((8, 8))} | {rb.cell((7, 8))} |", text)
            edges = next(line for line in text.splitlines() if "over how many edges" in line).split("|")
            self.assertEqual(edges[2], edges[3])                                # the distances are over the same edges
            (Path(b) / "scores" / f"{whole['key']}.json").write_text(json.dumps(dict(whole, photo_sha256="other")))
            with self.assertRaises(SystemExit):
                rb.compare(a, b)


if __name__ == "__main__":
    unittest.main()
