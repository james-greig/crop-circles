"""Finding a photo's tramlines automatically (offline, synthetic photos).

The photo: noisy crop with drill rows, tramlines (a pair of dark wheel tracks 16 px apart) evenly
spaced across the field, a bright formation with strong straight paths of its own in another
direction, and a frame line inside the photo's border. The seeds must be the tramlines, one per
wheel pair, and none of the formation's paths or the frame; through rectify's snapping they must
come out at the tramlines' middles, once each, with the wheels' gauge. Tramlines that run nearly
level, where the direction wraps round from 180 to 0 degrees, must come out the same. The scale
is the circle's size in wheel gauges, measured through the correction, times 1.9 m.

Needs numpy and OpenCV (the tracing environment, README.md); skipped otherwise:

    ~/research/crop-circles-env/bin/python -m unittest tests.test_automark
"""

import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "ingest"))

from geometry import rectify, trace  # noqa: E402

try:
    import numpy as np
    import cv2
    from geometry import automark as am
except ImportError:
    np = cv2 = am = None

W, H = 1000, 720
CENTRE, RADIUS = (480.0, 370.0), 120.0
SPACING = 150.0
OFFSETS = [-300.0, -150.0, 0.0, 150.0, 300.0]   # from the photo's centre; 0 crosses the formation


def photo(angle_deg, offsets=OFFSETS, paths_deg=75.0, seed=3):
    """Grey photo, the tramlines along angle_deg (image coordinates, y down) at offsets along the normal
    (-sin, cos) from the photo's centre."""
    rnd = np.random.default_rng(seed)
    t = math.radians(angle_deg)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = (x - W / 2) * -math.sin(t) + (y - H / 2) * math.cos(t)
    img = 140 + 2.5 * np.sin(d / 1.7) + rnd.normal(0, 6, (H, W))
    for c in offsets:
        for s in (-8, 8):
            img -= 35 * np.exp(-((d - c - s) ** 2) / 3.0)
    disc = (x - CENTRE[0]) ** 2 + (y - CENTRE[1]) ** 2 < RADIUS ** 2
    img[disc] = 215 + rnd.normal(0, 6, int(disc.sum()))
    # the formation's own straight paths: dark, long, all one direction
    p = math.radians(paths_deg)
    dp = (x - CENTRE[0]) * -math.sin(p) + (y - CENTRE[1]) * math.cos(p)
    for c in (-80, -40, 0, 40, 80):
        img[disc & (abs(dp - c) < 3)] = 90
    # a frame line inside the border
    img[10:12, :] = 40
    img[:, W - 12:W - 10] = 40
    return np.clip(img, 0, 255).astype(np.uint8)


def ring(n=24):
    return [[(CENTRE[0] + RADIUS * math.cos(2 * math.pi * k / n), CENTRE[1] + RADIUS * math.sin(2 * math.pi * k / n))
             for k in range(n)]]


def offset_of(line, angle_deg):
    """A line's direction (degrees, 0-180) and its middle's offset along the normal of angle_deg."""
    (x1, y1), (x2, y2) = line
    t = math.radians(angle_deg)
    mid = ((x1 + x2) / 2 - W / 2, (y1 + y2) / 2 - H / 2)
    return math.degrees(math.atan2(y2 - y1, x2 - x1)) % 180, mid[0] * -math.sin(t) + mid[1] * math.cos(t)


@unittest.skipIf(am is None, "needs numpy and OpenCV (the tracing environment)")
class Seeds(unittest.TestCase):
    ANGLE = 28.0

    @classmethod
    def setUpClass(cls):
        cls.img = photo(cls.ANGLE)
        cls.lines = am.tramline_lines(cls.img, ring())

    def test_the_seeds_are_the_tramlines_once_each(self):
        got = sorted(offset_of(ln, self.ANGLE)[1] for ln in self.lines)
        self.assertEqual(len(got), len(OFFSETS), got)
        for o, want in zip(got, OFFSETS):
            self.assertAlmostEqual(o, want, delta=3.0)      # the pair's middle, not one of its wheels

    def test_in_the_tramlines_direction_not_the_formations(self):
        for ln in self.lines:
            deg, _ = offset_of(ln, self.ANGLE)
            self.assertLess(am.angle_apart(deg, self.ANGLE), 0.5)

    def test_inside_the_photo(self):
        for (x1, y1), (x2, y2) in self.lines:
            for x, y in ((x1, y1), (x2, y2)):
                self.assertTrue(0 <= x <= W - 1 and 0 <= y <= H - 1)

    def test_snapped_once_each_at_the_middle(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "field.png"
            cv2.imwrite(str(path), cv2.cvtColor(self.img, cv2.COLOR_GRAY2BGR))
            mk = am.marks(path, ring())
            self.assertEqual(mk["even"], [True])
            res = rectify.snap_tramlines(path, W, H, mk["circles"], mk["tramlines"], mk["even"])[0]
        got = sorted(offset_of(e["line"], self.ANGLE)[1] for e in res if e.get("ok"))
        self.assertEqual(len(got), len(OFFSETS), got)
        for o, want in zip(got, OFFSETS):
            self.assertAlmostEqual(o, want, delta=0.5)
        for e in res:
            if e.get("ok"):
                self.assertAlmostEqual(e["half_width_px"], 8.0, delta=0.4)     # the wheels are 16 px apart


@unittest.skipIf(am is None, "needs numpy and OpenCV (the tracing environment)")
class NearlyLevel(unittest.TestCase):
    def test_tramlines_either_side_of_level(self):
        # at 179.6 degrees some tracks are seen at 179.x and some at 0.x: they are the same lines
        lines = am.tramline_lines(photo(179.6, paths_deg=60.0), ring())
        got = sorted(offset_of(ln, 179.6)[1] for ln in lines)
        self.assertEqual(len(got), len(OFFSETS), got)
        for o, want in zip(got, OFFSETS):
            self.assertAlmostEqual(o, want, delta=3.0)


def record(h, entries, used, spacing=None):
    """A solved correction as rectify saves it: H, the snapped lines (one set) and the ones used."""
    return {"marks": {"circles": ring()},
            "result": {"H": h, "snapped": [entries], "tramlines": [used] if used else [],
                       "tramline_even": [True] if used else [], "spacing": [spacing] if spacing else []}}


def level(y, half=10.0):
    return {"line": [[0.0, y], [999.0, y]], "ok": True, "half_width_px": half}


@unittest.skipIf(am is None, "needs numpy and OpenCV (the tracing environment)")
class Scale(unittest.TestCase):
    """The circle's size in wheel gauges, times GAUGE_M (the gauge itself: tests/test_trace.py, WheelGauge)."""
    IDENTITY = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]

    def test_circle_in_wheel_gauges(self):
        lines = [level(y) for y in (60.0, 210.0, 360.0, 510.0)]
        rec = record(self.IDENTITY, lines, [e["line"] for e in lines], [[0, 1, 2, 3], [1, 1, 1]])
        sc = am.scale(rec)
        self.assertAlmostEqual(sc["diameter_m"], 2 * RADIUS / 20.0 * trace.GAUGE_M, places=6)
        self.assertEqual(sc["lines"], 4)
        self.assertAlmostEqual(sc["spacing_m"], SPACING / 20.0 * trace.GAUGE_M, places=6)   # a check, not the scale

    def test_no_tramline_no_scale(self):
        self.assertIsNone(am.scale(record(self.IDENTITY, [dict(level(60.0), ok=False)], [])))


if __name__ == "__main__":
    unittest.main()
