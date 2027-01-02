"""Photos saved as ordinary JPEGs, whose colour has half the detail of their brightness (docs/notes/jpeg-compression-2027-01.md)."""

import json
import math
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC / "ingest"))

try:
    import cv2
    import numpy as np
    from benchmark import jpeg_bench as jb
    from benchmark import render, rough
    from geometry import rectify
    from geometry import trace
except ImportError:
    raise unittest.SkipTest("needs the tracing environment (numpy, OpenCV, SciPy)")

N, C, R_IN, R_OUT = 420, (210.0, 205.0), 110.0, 130.0


def field(seed=0):
    """A flattened ring with a flattened disc in it, on crop whose brightness is as restless from pixel to pixel as its colour."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[:N, :N]
    d = np.hypot(x - C[0], y - C[1])
    flat = ((d < R_OUT) & (d > R_IN)) | (d < 40)
    img = np.where(flat[..., None], (144.0, 178.0, 196.0), (88.0, 120.0, 128.0))
    img += rng.normal(0, 24, (N, N, 1)) + rng.normal(0, 14, (N, N, 3))
    img += cv2.GaussianBlur(rng.normal(0, 1, (N, N, 3)), (0, 0), 2.5) * 45      # colour that no halving of its detail takes away
    return np.clip(img, 0, 255).astype(np.uint8), flat


def rows(img):
    return N, N, 3, [r.tobytes() for r in img]


RING = [[(C[0] + R_OUT * math.cos(a), C[1] + R_OUT * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]]


def back(data):
    return cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)


class Saves(unittest.TestCase):
    def setUp(self):
        self.img, _ = field()

    def test_without_loss_is_without_loss(self):
        self.assertTrue((back(jb.saved(self.img, "raw")) == self.img).all())

    def test_saves_follow_one_another(self):
        first = back(jb.saved(self.img, "q99-444"))
        self.assertEqual(jb.saved(self.img, "q99-444+q85-420"), jb.saved(first, "q85-420"))

    def test_an_unknown_save_is_refused(self):
        for s in ("q85", "q0-420", "q101-444", "png"):
            with self.assertRaises(SystemExit):
                jb.saved(self.img, s)

    def test_the_photo_is_the_same_before_it_is_saved(self):
        case, got = jb.bench.case_named("star"), []
        for saves in ("raw", "raw", "q85-420"):
            with jb.photo_as(saves):
                got.append(render.photo(render.scene(case, "clean", 3)))
        self.assertTrue((got[0]["image"] == got[1]["image"]).all())
        self.assertEqual(got[2]["file"], jb.saved(got[0]["image"], "q85-420"))
        self.assertEqual(got[0]["marks"], got[2]["marks"])

    def test_other_benchmarks_photos_are_as_before(self):
        ok, buf = cv2.imencode(".jpg", self.img, [cv2.IMWRITE_JPEG_QUALITY, 85])
        self.assertTrue((render.as_saved(self.img, 85) == back(buf)).all())
        self.assertIs(render.as_saved(self.img, None), self.img)

    def test_crop_of_one_photo_for_any_seed(self):
        with jb.photo_as("raw", crop="CC-2021-GB-0017"):
            self.assertEqual(render.settings("rough", 2)["crop"]["id"], "CC-2021-GB-0017")
        self.assertEqual(render.settings("rough", 2)["crop"]["id"], rough.crop(2)["id"])


class HowSaved(unittest.TestCase):
    """What a photo's file tells of its last save."""

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name) / "p.jpg"
        self.img, _ = field()

    def test_colour_detail(self):
        got = []
        for s in ("raw", "q99-444", "q85-444", "q99-420", "q85-420"):
            self.path.write_bytes(jb.saved(self.img, s))
            got.append(jb.photo_saved(self.path)[0])
        self.assertEqual(got, ["full"] * 3 + ["half"] * 2)

    def test_quality(self):
        for q in (40, 75, 85, 90, 91, 95, 99):
            self.path.write_bytes(jb.saved(self.img, f"q{q}-420"))
            self.assertAlmostEqual(jb.jpeg_quality(self.path), q, delta=1)
        self.path.write_bytes(jb.saved(self.img, "raw"))
        self.assertIsNone(jb.jpeg_quality(self.path))


class Cause(unittest.TestCase):
    def test_halved_colour_makes_the_mix_leave_brightness_out(self):
        """The cause found, as it stands in the tracer: a mix's weights add up to what it takes of brightness alone."""
        for seed in range(3):
            img, _ = field(seed)
            full, half = (abs(sum(trace.colour_map(*rows(back(jb.saved(img, s))), RING)[1]["weights_rgb"])) for s in ("raw", "q85-420"))
            self.assertLess(half, full)


class Marks(unittest.TestCase):
    """The check's marks, on made-up results."""

    def folder(self, **change):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        for g, photos in jb.groups([500, 501]).items():
            for k, w in photos:
                r = {"photo_sha256": k, "overlap": 0.8, "edges": [{"found": True}, {"found": False}], "shapes": [True, False],
                     "shows_m": {"nothing": 10.0}, "drawing": "a"}
                r.update(change.get(g, {}))
                (Path(d.name) / w).mkdir(exist_ok=True)
                (Path(d.name) / w / f"{k}.json").write_text(json.dumps(r))
        return d.name

    def kept(self, new):
        return [k for _, k, _ in jb.marks(self.folder(), new, [500, 501])]

    def test_better_on_all_counts(self):
        better = {"overlap": 0.82, "edges": [{"found": True}] * 2, "shapes": [True] * 2, "shows_m": {"nothing": 5.0}}
        self.assertEqual(self.kept(self.folder(compressed=better)), [True] * 8)

    def test_no_change_is_no_gain(self):
        self.assertEqual(self.kept(self.folder()), [False] * 4 + [True] * 4)

    def test_harm_elsewhere_is_a_miss(self):
        self.assertEqual(self.kept(self.folder(light={"drawing": "b"}))[6], False)
        self.assertEqual(self.kept(self.folder(ordinary={"overlap": 0.79}))[5], False)


class RealPhotos(unittest.TestCase):
    """The command for the Mac, on a made-up cache."""

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = Path(d.name)
        (self.dir / "p.png").write_bytes(jb.saved(field()[0], "raw"))
        rec = {"photo_url": "u", "photo_sha256": "abc", "photo_size": [N, N], "marks": {"circles": RING}}
        (self.dir / "CC-2021-GB-0017.json").write_text(json.dumps(rec))
        self.sha, self.traced = "abc", []

        def traced(fid, url, sha, path, w, h, marks):
            self.traced.append((Path(path).read_bytes(), marks))
            return {"n": len(self.traced)}
        for q in (mock.patch.object(jb.repeat.photo_fetch, "DIR", self.dir), mock.patch.object(jb.repeat, "_trace", traced),
                  mock.patch.object(jb.repeat, "compare", lambda a, b: {"iou": a["n"] / b["n"]}),
                  mock.patch.object(rectify, "picked_photo", lambda fid: ("u", {"path": "p.png", "sha256": self.sha, "outcome": "ok"}))):
            q.start()
            self.addCleanup(q.stop)

    def test_each_copy_is_laid_over_the_originals_trace(self):
        out = jb.real("CC-2021-GB-0017", ["q85-420", "q85-444"], self.dir / "out", self.dir)
        img = field()[0]
        self.assertEqual([t[0] for t in self.traced], [jb.saved(img, s) for s in ("raw", "q85-420", "q85-444")])
        self.assertEqual({s: c["iou"] for s, c in out["against_original"].items()}, {"q85-420": 1 / 2, "q85-444": 1 / 3})
        self.assertTrue((self.dir / "out" / "CC-2021-GB-0017.json").exists())

    def test_another_photo_than_the_corrections_is_refused(self):
        self.sha = "other"
        with self.assertRaises(ValueError):
            jb.real("CC-2021-GB-0017", ["q85-420"], self.dir / "out", self.dir)


if __name__ == "__main__":
    unittest.main()
