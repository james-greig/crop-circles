"""Stage A of the benchmark hands the vectoriser what a real trace would: a frame centred on the largest ring."""

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from benchmark import designs  # noqa: E402

try:
    import numpy as np
    import cv2  # noqa: F401
    from benchmark import render, run
    from geometry import trace
except ImportError:
    np = render = run = trace = None


@unittest.skipIf(render is None, "needs numpy and OpenCV (the tracing environment)")
class StageA(unittest.TestCase):
    def _scene(self, name):
        sc = render.scene(designs.by_name()[name], "clean", 1)
        ov = render.overhead(sc)
        return sc, ov

    def _handed(self, sc, ov):
        """What stage_a hands the vectoriser (frame, ring, tramlines), and its map from ground to trace metres."""
        seen = {}

        def vectorise(bgr, f, weights, ring_m, tramlines, **kw):
            seen.update(f=f, ring=ring_m, tramlines=tramlines)
            return {"shapes": [], "round_affine": None, "info": {"symmetry": {"order": 1}}}
        with mock.patch.object(run.render, "overhead", lambda _: ov), mock.patch.object(run.vz, "vectorise", vectorise):
            layers, _ = run.stage_a(sc)
        return seen, layers["measured"][1]

    def test_the_ring_is_about_the_frames_centre(self):
        """The pictogram's largest circle is at x = -20 m: the frame handed over is centred there, the
        tramlines stay where they are on the image, and the trace is carried back to the right place."""
        sc, ov = self._scene("pictogram")
        seen, to_trace = self._handed(sc, ov)
        self.assertEqual(seen["ring"][1], 6.0)
        for m, ground in (((0, 0), (-20, 0)), ((6, 0), (-14, 0)), ((0, 6), (-20, 6))):
            np.testing.assert_allclose(trace.to_px(seen["f"], m), trace.to_px(ov["frame"], ground), atol=1e-6)
            np.testing.assert_allclose(to_trace(*ground), m, atol=1e-6)
        self.assertTrue(ov["tramlines"])
        for t, was in zip(seen["tramlines"], ov["tramlines"]):
            for p, q in zip(t["points"], was["points"]):
                np.testing.assert_allclose(trace.to_px(seen["f"], p), trace.to_px(ov["frame"], q), atol=1e-6)

    def test_a_centred_design_is_handed_over_as_it_was(self):
        for case in designs.library():
            ring, centre = run.ring_of(case)
            if case["name"] != "pictogram":
                self.assertEqual(centre, (0, 0), case["name"])
        sc, ov = self._scene("ring_6_discs")
        seen, _ = self._handed(sc, ov)
        self.assertEqual(seen["f"], ov["frame"])
        self.assertEqual(seen["tramlines"], ov["tramlines"])

    def test_the_pictograms_circle_is_traced(self):
        """Traced about the design's centre, 20 m away, the vectoriser never looked at this circle."""
        sc, ov = self._scene("pictogram")
        with mock.patch.object(run.render, "overhead", lambda _: ov):
            layers, _ = run.stage_a(sc)
        shapes, to_trace = layers["measured"]
        circles = [s for s in shapes if s["type"] == "circle" and s["fill"] == "flat"]
        x, y = to_trace(-20.0, 0.0)
        self.assertTrue([s for s in circles if abs(s["r"] - 6.0) < 0.1 and np.hypot(s["cx"] - x, s["cy"] - y) < 0.1],
                        shapes)


if __name__ == "__main__":
    unittest.main()
