"""The measured sizes of the timed builds, and the measuring itself."""
import csv
import math
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

try:
    from src.geometry import build_sizes
except ImportError:  # needs the tracing environment
    build_sizes = None


def rows(name):
    with (ROOT / "data/reference" / name).open(newline="") as f:
        return {r["build_id"]: r for r in csv.DictReader(f)}


class SizesTable(unittest.TestCase):
    def test_every_counting_build_with_a_scale_is_measured_and_no_other(self):
        builds = rows("timed_builds.csv")
        want = {b for b, r in builds.items() if r["counts"] == "yes" and not r["geometry_scale"].startswith("none")}
        self.assertEqual(set(rows("build_sizes.csv")), want)

    def test_best_values_lie_in_their_ranges(self):
        for b, r in rows("build_sizes.csv").items():
            for k in ("area", "edge"):
                best = float(r["area_m2" if k == "area" else "edge_m"])
                with self.subTest(b, of=k):
                    self.assertLess(float(r[k + "_low"]), float(r[k + "_high"]))
                    self.assertLessEqual(float(r[k + "_low"]), best)
                    self.assertLessEqual(best, float(r[k + "_high"]))

    def test_every_picture_read_is_listed_with_its_build(self):
        script = (ROOT / "src/geometry/build_sizes.py").read_text()
        builds = rows("timed_builds.csv")
        read = re.findall(r'def (tb\d+)\(\):(?:(?!\ndef ).)*?image\("([^"]+)"\)', script, re.S)
        self.assertEqual(len(read), 3)
        for b, name in read:
            self.assertIn("/" + name, builds[b.upper()]["geometry_urls"])

    def test_no_shape_is_flatter_than_possible(self):
        # For its area, no shape has less edge than a circle.
        for b, r in rows("build_sizes.csv").items():
            self.assertGreater(float(r["edge_m"]), 2 * math.sqrt(math.pi * float(r["area_m2"])), b)


@unittest.skipUnless(build_sizes, "needs numpy, OpenCV and scikit-image")
class Measuring(unittest.TestCase):
    def test_ring_and_square_of_known_size(self):
        s = build_sizes.Sheet(300, 300)
        s.disc(150, 150, 100)
        s.poly([(110, 110), (190, 110), (190, 190), (110, 190)], 0)
        area, edge = build_sizes.size(s.m, 0.5)
        self.assertAlmostEqual(area / ((math.pi * 1e4 - 6400) * 0.25), 1, delta=0.01)
        self.assertAlmostEqual(edge / ((2 * math.pi * 100 + 320) * 0.5), 1, delta=0.03)

    def test_a_path_has_two_edges(self):
        s = build_sizes.Sheet(300, 50)
        s.line([(20, 25), (280, 25)], 2)
        self.assertAlmostEqual(build_sizes.size(s.m, 1)[1] / 520, 1, delta=0.04)


if __name__ == "__main__":
    unittest.main()
