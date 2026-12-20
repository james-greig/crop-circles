"""The mask-first vectoriser on a synthetic photo with known geometry (offline).

The photo: a flattened ring, a flattened disc with a standing C cut into it and a flattened disc at
its centre, a square key shape (a flattened path round a square) between disc and ring, field noise
and uneven light, and a tramline's two wheel tracks running straight through: bright in standing
crop, dark in flattened. The vector must give back the circles and the key, leave the tracks out,
and agree with the true map almost everywhere. Squashing the photo 1.5% must be found and undone.

Needs numpy and OpenCV (the tracing environment, README.md); skipped otherwise:

    ~/research/crop-circles-env/bin/python -m unittest tests.test_vectorise
"""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geometry import shapes as shp, trace  # noqa: E402

try:
    import numpy as np
    import cv2
    from geometry import vectorise as vz
except ImportError:
    np = cv2 = vz = None

N, K = 800, 10.0                       # photo px, px per metre
F = {"cx": 400.0 * 8 / K, "cy": 400.0 * 8 / K, "s": 8 / K, "work": 8.0, "A": None, "Ainv": None}
RING = (24.0, 25.0)
KEY = [(15.5, -2.0), (19.5, -2.0), (19.5, 2.0), (15.5, 2.0)]        # outer square of the key path
KEY_IN = [(16.7, -0.8), (18.3, -0.8), (18.3, 0.8), (16.7, 0.8)]
TRACK_Y = -5.0                          # the tramline's midline; tracks 0.9 m either side
TRAM = [{"id": "tramline1", "type": "path", "points": [[-40.0, TRACK_Y], [40.0, TRACK_Y]], "width": 0.25}]


def truth_mask(f=F):
    """The true flattened map, 1 flattened, drawn at 4x subpixel precision."""
    m = np.zeros((N, N), np.uint8)
    P = lambda p: tuple(int(round(v * 16)) for v in trace.to_px(f, p))  # noqa: E731
    R = lambda r: int(round(r * K * 16))  # noqa: E731
    cv2.circle(m, P((0, 0)), R(RING[1]), 1, -1, cv2.LINE_8, 4)
    cv2.circle(m, P((0, 0)), R(RING[0]), 0, -1, cv2.LINE_8, 4)
    cv2.circle(m, P((0, 0)), R(14.0), 1, -1, cv2.LINE_8, 4)
    c = np.zeros_like(m)                                     # the standing C: 7-10 m, open on the right
    cv2.circle(c, P((0, 0)), R(10.0), 1, -1, cv2.LINE_8, 4)
    cv2.circle(c, P((0, 0)), R(7.0), 0, -1, cv2.LINE_8, 4)
    yy, xx = np.mgrid[:N, :N]
    cx, cy = trace.to_px(f, (0, 0))
    ang = np.degrees(np.arctan2(-(yy - cy), xx - cx))
    c[np.abs(ang) < 50] = 0
    m[c > 0] = 0
    cv2.fillPoly(m, [np.array([P(p) for p in KEY])], 1, cv2.LINE_8, 4)
    cv2.fillPoly(m, [np.array([P(p) for p in KEY_IN])], 0, cv2.LINE_8, 4)
    return m


def photo(m, f=F, seed=0):
    rng = np.random.default_rng(seed)
    flat, standing = np.array([110, 190, 200.0]), np.array([50, 115, 95.0])     # BGR
    soft = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.8)[..., None]
    img = standing * (1 - soft) + flat * soft
    track = np.zeros((N, N), np.uint8)                       # wheel tracks: lighter in standing, darker in flat
    for dy in (-0.9, 0.9):
        a, b = trace.to_px(f, (-40, TRACK_Y + dy)), trace.to_px(f, (40, TRACK_Y + dy))
        cv2.line(track, tuple(int(v) for v in a), tuple(int(v) for v in b), 1, 4)
    t = track.astype(bool)
    img[t & (m == 0)] = (img[t & (m == 0)] * 0.4 + flat * 0.6)
    img[t & (m == 1)] = (img[t & (m == 1)] * 0.6 + standing * 0.4)
    img += rng.normal(0, 14, (N, N, 3))
    img += cv2.GaussianBlur(rng.normal(0, 30, (N, N)).astype(np.float32), (0, 0), 10)[..., None]
    return np.clip(img, 0, 255).astype(np.uint8)


def raster(shapes, f):
    """The vector drawn back as a map, in order: flattened shapes add, standing ones cut out."""
    m = np.zeros((N, N), np.uint8)
    for s in shapes:
        v = 1 if s.get("fill", "flat") == "flat" else 0
        if s["type"] in ("circle", "ring", "polygon"):
            pts = shp.outline(s, 0.1) if s["type"] == "polygon" and s.get("mids") else None
            if s["type"] == "polygon":
                poly = np.array([trace.to_px(f, p) for p in (pts or s["points"])]) * 16
                cv2.fillPoly(m, [np.round(poly).astype(np.int32)], v, cv2.LINE_8, 4)
            else:
                ring = np.array([trace.to_px(f, (s["cx"] + r * math.cos(a), s["cy"] + r * math.sin(a)))
                                 for r in [s.get("r", s.get("r_out"))] for a in np.linspace(0, 2 * math.pi, 400)]) * 16
                cv2.fillPoly(m, [np.round(ring).astype(np.int32)], v, cv2.LINE_8, 4)
                if s["type"] == "ring":
                    hole = np.array([trace.to_px(f, (s["cx"] + s["r_in"] * math.cos(a), s["cy"] + s["r_in"] * math.sin(a)))
                                     for a in np.linspace(0, 2 * math.pi, 400)]) * 16
                    cv2.fillPoly(m, [np.round(hole).astype(np.int32)], 0, cv2.LINE_8, 4)
    return m


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class Vectorise(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.truth = truth_mask()
        cls.res = vz.vectorise(photo(cls.truth), F, None, RING, TRAM)
        shp.validate({"formation_id": "CC-2099-GB-0001", "units": "m", "shapes": cls.res["shapes"],
                      "tramlines": cls.res["tramlines"]})

    def inside(self):
        yy, xx = np.mgrid[:N, :N]
        return np.hypot(xx - 400, yy - 400) < RING[1] * K * 1.02

    def test_circles(self):
        got = self.res["info"]["circles"]
        for r in (25.0, 24.0, 14.0, 10.0, 7.0):
            self.assertLess(min(abs(g - r) for g in got), 0.15, f"{r} m not among {got}")
        rings = [s for s in self.res["shapes"] if s["type"] == "ring"]
        self.assertTrue(any(abs(s["r_out"] - 25) < 0.15 and abs(s["r_in"] - 24) < 0.15 for s in rings))

    def test_agrees_with_the_true_map(self):
        got = raster(self.res["shapes"], F)
        wrong = ((got != self.truth) & self.inside()).sum() / self.inside().sum()
        self.assertLess(wrong, 0.02)

    def test_tracks_left_out(self):
        got = raster(self.res["shapes"], F)
        for dy in (-0.9, 0.9):           # along the tracks, between ring and disc (standing crop)
            for x in (-20.0, -17.0, 17.0, 20.0):
                if 15.5 <= abs(x) <= 19.5:
                    continue
                px = [int(round(v)) for v in trace.to_px(F, (x, TRACK_Y + dy))]
                self.assertEqual(got[px[1], px[0]], 0, f"track at {x}, {TRACK_Y + dy} drawn as design")

    def test_key_corners(self):
        polys = [s for s in self.res["shapes"] if s["type"] == "polygon" and s["fill"] == "flat"
                 and all(15 < p[0] < 20 for p in s["points"])]
        self.assertEqual(len(polys), 1)
        for p in KEY:
            self.assertLess(min(math.dist(p, q) for q in polys[0]["points"]), 0.25)
        holes = [s for s in self.res["shapes"] if s["type"] == "polygon" and s["fill"] == "standing"
                 and all(16 < p[0] < 19 for p in s["points"])]
        self.assertEqual(len(holes), 1)

    def test_squashed_photo_made_round(self):
        A = np.array([[1.0, 0, 0], [0, 0.985, 400 * 0.015]])     # 1.5% shorter top to bottom, about the centre
        img = cv2.warpAffine(photo(self.truth, seed=1), A, (N, N), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        res = vz.vectorise(img, F, None, RING, TRAM)
        self.assertAlmostEqual(res["info"]["out_of_round_pct"], 1.52, delta=0.3)
        self.assertIsNotNone(res["round_affine"])
        for r in (25.0, 14.0, 10.0):
            self.assertLess(min(abs(g - r) for g in res["info"]["circles"]), 0.25)
        f = dict(F, A=res["round_affine"], Ainv=trace.affine_inverse(res["round_affine"]))
        got = raster(res["shapes"], f)                         # drawn back onto the squashed photo
        want = cv2.warpAffine(self.truth, A, (N, N), flags=cv2.INTER_NEAREST)
        wrong = ((got != want) & self.inside()).sum() / self.inside().sum()
        self.assertLess(wrong, 0.03)


class Frame(unittest.TestCase):
    def test_round_trip_with_rounding(self):
        A = [[1.01, 0.002, -3.0], [0.002, 0.99, 2.5]]
        f = dict(F, A=A, Ainv=trace.affine_inverse(A))
        for p in ((0, 0), (12.5, -3.25), (-30, 28)):
            self.assertEqual(trace.to_m(f, trace.to_px(f, p)), [round(p[0], 3), round(p[1], 3)])


if __name__ == "__main__":
    unittest.main()
