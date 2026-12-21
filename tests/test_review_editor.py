"""The review editor's server side (offline).

Frame arithmetic and saving run on the standard library. Snapping and turning a
mask into shapes need numpy and OpenCV, so those tests run only in the tracing
environment (README.md) and are skipped otherwise:

    python3 -m unittest discover tests                                  # skips them
    ~/research/crop-circles-env/bin/python -m unittest tests.test_review_editor
"""

import json
import math
import random
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geometry import rectify, review, trace  # noqa: E402

try:
    import numpy as np
    import cv2
except ImportError:
    np = cv2 = None

K = 12.0                                  # photo px per metre
N = 900
FRAME = {"cx": 450.0 * 8.0 / K, "cy": 450.0 * 8.0 / K, "s": 8.0 / K, "work": 8.0}   # design origin at the photo centre
TRUTH = [
    {"type": "ring", "cx": 0.0, "cy": 0.0, "r_in": 33.0, "r_out": 35.0},
    {"type": "ring", "cx": 0.0, "cy": 0.0, "r_in": 14.0, "r_out": 16.5},
    {"type": "circle", "cx": 0.0, "cy": 0.0, "r": 6.0},
    {"type": "polygon", "points": [[18, -10], [27, -12], [24, -21], [17, -19]]},
    {"type": "path", "points": [[-30, -12], [-8, -28]], "width": 0.8},
]


def draft(shapes):
    return {"formation_id": "CC-2099-GB-0001", "status": "draft", "note": "",
            "work": {"px_per_m": 8.0, "scale_from_corrected": FRAME["s"], "centre_px": [FRAME["cx"], FRAME["cy"]]},
            "design": {"formation_id": "CC-2099-GB-0001", "units": "m", "err_m": 0.3, "scale_rel_err": 0.08,
                       "source": {"by": "trace.py (automatic draft)", "reviewed": False},
                       "shapes": shapes, "tramlines": []}}


class Frame(unittest.TestCase):
    def test_round_trip(self):
        f = review.frame(draft(TRUTH))
        for p in ((0, 0), (12.5, -3.25), (-30, 28)):
            self.assertEqual(review.to_m(f, review.to_px(f, p)), [round(p[0], 3), round(p[1], 3)])
        self.assertAlmostEqual(review.px_per_m(f), K)
        x, y = review.to_px(f, (0, 0))
        self.assertAlmostEqual(x, 450.0, delta=0.5)
        self.assertLess(review.to_px(f, (0, 10))[1], y)          # y up in the design, down in the photo


class Save(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.old = trace.DRAFTS, trace.FINAL
        trace.DRAFTS, trace.FINAL = self.tmp / "drafts", self.tmp
        trace.save_draft(draft([dict(s) for s in TRUTH]))
        self.paused = trace.ACCEPT_PAUSED

    def tearDown(self):
        trace.DRAFTS, trace.FINAL = self.old
        trace.ACCEPT_PAUSED = self.paused
        shutil.rmtree(self.tmp)

    def test_accepting_is_paused(self):
        fid = "CC-2099-GB-0001"
        trace.ACCEPT_PAUSED = "paused"
        design = trace.load_draft(fid)["design"]
        with self.assertRaises(ValueError):
            review.save(fid, design, {"seconds": 5}, "accepted", "fine")
        self.assertEqual(trace.load_draft(fid)["status"], "draft")
        self.assertFalse((self.tmp / f"{fid}.json").exists())
        review.save(fid, design, {"seconds": 5}, "rejected", "thin rings")      # rejecting still works
        self.assertEqual(trace.load_draft(fid)["status"], "rejected")

    def test_saves_accumulate_and_accept_writes_the_design(self):
        fid = "CC-2099-GB-0001"
        trace.ACCEPT_PAUSED = ""
        d = trace.load_draft(fid)
        design = d["design"]
        design["shapes"].append({"type": "circle", "cx": 1.0, "cy": 2.0, "r": 0.5, "fill": "standing"})
        review.save(fid, design, {"seconds": 40, "edits": {"added": 1}})
        review.save(fid, design, {"seconds": 20.5, "edits": {"added": 1, "moved": 2}}, "accepted", "fine")
        d = trace.load_draft(fid)
        self.assertEqual(d["status"], "accepted")
        self.assertEqual(d["review"]["seconds"], 60.5)
        self.assertEqual(d["review"]["sessions"], 2)
        self.assertEqual(d["review"]["edits"], {"added": 2, "moved": 2})
        final = json.loads((self.tmp / f"{fid}.json").read_text())
        self.assertTrue(final["source"]["reviewed"])
        self.assertEqual(final["source"]["edited_in"], "src/geometry/review.py")
        self.assertEqual(final["source"]["review_seconds"], 60.5)
        self.assertEqual(len(final["shapes"]), len(TRUTH) + 1)

    def test_refuses_a_broken_design(self):
        fid = "CC-2099-GB-0001"
        bad = dict(trace.load_draft(fid)["design"], shapes=[{"type": "ring", "cx": 0, "cy": 0, "r_in": 3, "r_out": 2}])
        with self.assertRaises(ValueError):
            review.save(fid, bad, {"seconds": 1})
        bad = dict(trace.load_draft(fid)["design"], tramlines=[{"type": "path", "points": [[0, 0]]}])
        with self.assertRaises(ValueError):
            review.save(fid, bad, {"seconds": 1})
        self.assertNotIn("review", trace.load_draft(fid))


@unittest.skipIf(np is None, "needs numpy and OpenCV (the tracing environment)")
class Snap(unittest.TestCase):
    """Shapes moved up to 0.4 m off a synthetic photo's shapes come back onto them."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.old = rectify.IMAGES
        rectify.IMAGES = cls.tmp
        rng = np.random.default_rng(0)
        mask = np.zeros((N, N), np.uint8)
        P = lambda p: [int(v * 16) for v in review.to_px(FRAME, p)]  # noqa: E731
        for s in TRUTH:
            if s["type"] in ("circle", "ring"):
                cv2.circle(mask, P((s["cx"], s["cy"])), int(s.get("r", s.get("r_out")) * K * 16), 1, -1, cv2.LINE_AA, 4)
                if s["type"] == "ring":
                    cv2.circle(mask, P((s["cx"], s["cy"])), int(s["r_in"] * K * 16), 0, -1, cv2.LINE_AA, 4)
            elif s["type"] == "polygon":
                cv2.fillPoly(mask, [np.array([P(p) for p in s["points"]], np.int32)], 1, cv2.LINE_AA, 4)
            else:
                cv2.line(mask, P(s["points"][0]), P(s["points"][1]), 1, int(s["width"] * K), cv2.LINE_AA, 4)
        m = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 0.8)[..., None]
        flat, standing = np.array([120, 185, 175.0]), np.array([60, 120, 100.0])      # BGR
        img = standing * (1 - m) + flat * m + rng.normal(0, 18, (N, N, 3))
        img += cv2.GaussianBlur(rng.normal(0, 40, (N, N)).astype(np.float32), (0, 0), 6)[..., None]
        cv2.imwrite(str(cls.tmp / "CC-2099-GB-0001.jpg"), np.clip(img, 0, 255).astype(np.uint8))
        cls.mask = mask.astype(bool)

    @classmethod
    def tearDownClass(cls):
        rectify.IMAGES = cls.old
        review._images.clear()
        shutil.rmtree(cls.tmp)

    def jitter(self, s, e, rnd):
        s = json.loads(json.dumps(s))
        if "cx" in s:
            s["cx"] += rnd.uniform(-e, e)
            s["cy"] += rnd.uniform(-e, e)
            for k in ("r", "r_in", "r_out"):
                if k in s:
                    s[k] += rnd.uniform(-e, e)
        if "points" in s:
            s["points"] = [[p[0] + rnd.uniform(-e, e), p[1] + rnd.uniform(-e, e)] for p in s["points"]]
        return s

    def off(self, a, b):
        if a["type"] == "path":       # how far the true line's ends lie off the snapped line (ends slide along it)
            (x0, y0), (x1, y1) = a["points"]
            L = math.hypot(x1 - x0, y1 - y0)
            return max(abs((x1 - x0) * (q[1] - y0) - (y1 - y0) * (q[0] - x0)) / L for q in b["points"])
        if "points" in a:
            return max(math.dist(p, q) for p, q in zip(a["points"], b["points"]))
        return max(abs(a[k] - b[k]) for k in ("cx", "cy", "r", "r_in", "r_out") if k in a)

    def test_snaps_back(self):
        rnd = random.Random(2)
        for cmap in (None, {"weights_rgb": [0.5, 0.6, 0.6]}):        # brightness, and a colour mix (flat bright)
            for s in TRUTH:
                worst = max(self.off(s, review.snap("CC-2099-GB-0001", FRAME, self.jitter(s, 0.4, rnd), cmap))
                            for _ in range(4))
                with self.subTest(shape=s["type"], colour=bool(cmap)):
                    self.assertLess(worst, 0.15)

    def test_mask_to_shapes(self):
        # the inner ring's mask: a flattened ring is a circle with a standing circle cut out
        inner = np.zeros((N, N), bool)
        c = review.to_px(FRAME, (0, 0))
        yy, xx = np.mgrid[:N, :N]
        d = np.hypot(xx - c[0], yy - c[1]) / K
        inner[(d >= 14) & (d <= 16.5)] = True
        out = review.mask_shapes(FRAME, inner, "flat")
        self.assertEqual([(s["type"], s["fill"]) for s in out], [("circle", "flat"), ("circle", "standing")])
        self.assertAlmostEqual(out[0]["r"], 16.5, delta=0.1)
        self.assertAlmostEqual(out[1]["r"], 14.0, delta=0.1)
        # the four-sided area: a polygon with its corners near the true ones
        quad = np.zeros((N, N), np.uint8)
        cv2.fillPoly(quad, [np.array([[round(v) for v in review.to_px(FRAME, p)] for p in TRUTH[3]["points"]], np.int32)], 1)
        (s,) = review.mask_shapes(FRAME, quad.astype(bool), "standing")
        self.assertEqual((s["type"], s["fill"]), ("polygon", "standing"))
        for p in TRUTH[3]["points"]:
            self.assertLess(min(math.dist(p, q) for q in s["points"]), 0.25)


if __name__ == "__main__":
    unittest.main()
