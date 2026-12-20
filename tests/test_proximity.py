"""Shapefile reading, grid conversions, nearest-distance search and the proximity sample.

Run: python3 -m unittest discover tests
"""

import csv
import io
import math
import random
import sqlite3
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from analysis import proximity  # noqa: E402
from geo import osgrid, shapefile  # noqa: E402
from geo.nearest import SegmentGrid, inside, seg_dist  # noqa: E402


def _shp(kind, shapes):
    """A minimal .shp body for polyline/polygon shapes [[part points], ...]."""
    recs = b""
    for k, parts in enumerate(shapes, 1):
        pts = [p for part in parts for p in part]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        starts, o = [], 0
        for part in parts:
            starts.append(o)
            o += len(part)
        body = struct.pack("<i4d2i", kind, min(xs), min(ys), max(xs), max(ys), len(parts), len(pts))
        body += struct.pack(f"<{len(parts)}i", *starts)
        body += struct.pack(f"<{2 * len(pts)}d", *[v for p in pts for v in p])
        recs += struct.pack(">2i", k, len(body) // 2) + body
    head = struct.pack(">7i", 9994, 0, 0, 0, 0, 0, (100 + len(recs)) // 2)
    head += struct.pack("<2i4d4d", 1000, kind, 0, 0, 0, 0, 0, 0, 0, 0)
    return head + recs


def _dbf(fields, rows):
    """fields [(name, 'C'|'N', length, decimals)]."""
    rec_len = 1 + sum(f[2] for f in fields)
    head_len = 32 + 32 * len(fields) + 1
    out = struct.pack("<B3BIHH20x", 3, 126, 1, 1, len(rows), head_len, rec_len)
    for name, kind, length, dec in fields:
        out += name.encode().ljust(11, b"\0") + kind.encode() + b"\0" * 4 + bytes([length, dec]) + b"\0" * 14
    out += b"\r"
    for row in rows:
        out += b" "
        for (name, kind, length, dec), v in zip(fields, row):
            s = str(v)
            out += (s.rjust(length) if kind == "N" else s.ljust(length)).encode()
    return out + b"\x1a"


class ShapefileTest(unittest.TestCase):
    def test_reads_lines_attributes_and_skips_by_box(self):
        shapes = [[[(0, 0), (10, 0), (10, 5)]], [[(100, 100), (110, 100)], [(120, 120), (130, 130)]]]
        with tempfile.TemporaryDirectory() as tmp:
            z = Path(tmp) / "t.zip"
            with zipfile.ZipFile(z, "w") as zf:
                zf.writestr("data/X_RoadLink.shp", _shp(3, shapes))
                zf.writestr("data/X_RoadLink.dbf", _dbf([("function", "C", 20, 0), ("length", "N", 6, 0)],
                                                        [("A Road", 15), ("Minor Road", 20)]))
            self.assertEqual(shapefile.members(z), ["data/X_RoadLink"])
            got = list(shapefile.records(z, "data/X_RoadLink"))
            self.assertEqual(got[0][0], {"function": "A Road", "length": 15})
            self.assertEqual(got[0][1], [[(0.0, 0.0), (10.0, 0.0), (10.0, 5.0)]])
            self.assertEqual(len(got[1][1]), 2)
            self.assertEqual(got[1][0]["function"], "Minor Road")      # attributes stay paired after a skip
            near = list(shapefile.records(z, "data/X_RoadLink", bbox_filter=(90, 90, 200, 200)))
            self.assertEqual([a["function"] for a, _ in near], ["Minor Road"])


class GridTest(unittest.TestCase):
    def test_os_worked_example(self):
        # Ordnance Survey, "A guide to coordinate systems in Great Britain", annex C
        e, n = osgrid.osgb36_to_en(52 + 39 / 60 + 27.2531 / 3600, 1 + 43 / 60 + 4.5177 / 3600)
        self.assertAlmostEqual(e, 651409.903, places=2)
        self.assertAlmostEqual(n, 313177.270, places=2)

    def test_round_trip_through_wgs84(self):
        for e, n in [(400000, 100000), (651410, 313177), (300000, 900000)]:
            lat, lon = osgrid.osgb36_to_wgs84(*osgrid.en_to_osgb36(e, n))
            e2, n2 = osgrid.wgs84_to_en(lat, lon)
            self.assertLess(math.hypot(e2 - e, n2 - n), 0.01)

    def test_square_names_agree_with_parse(self):
        for ref, ten in [("SU 633202", "SU62"), ("TQ 30 80", "TQ38"), ("NT 2575 7330", "NT27"), ("HP 60 10", "HP61")]:
            e, n, _ = osgrid.parse(ref)
            self.assertEqual(osgrid.square(e, n), ten)
            self.assertEqual(osgrid.square(e, n, 100000), ten[:2])
        self.assertIsNone(osgrid.square(-5, 10))
        self.assertEqual(proximity._square_box("SU14"), (410000.0, 140000.0, 420000.0, 150000.0))
        self.assertEqual(proximity._square_box("SU"), (400000.0, 100000.0, 500000.0, 200000.0))


class NearestTest(unittest.TestCase):
    def test_matches_brute_force(self):
        rng = random.Random(1)
        grid, segs = SegmentGrid(100), []
        for k in range(2000):
            x, y, a, L = rng.uniform(0, 4000), rng.uniform(0, 4000), rng.uniform(0, 6.3), rng.uniform(1, 80)
            s = (x, y, x + L * math.cos(a), y + L * math.sin(a))
            segs.append((s, k % 3))
            grid.add_segment(*s, tag=k % 3)
        for _ in range(500):
            px, py = rng.uniform(-500, 4500), rng.uniform(-500, 4500)
            want = min(seg_dist(px, py, *s) for s, _ in segs)
            self.assertAlmostEqual(grid.nearest(px, py)[0], want, places=9)
            want0 = min(seg_dist(px, py, *s) for s, t in segs if t == 0)
            self.assertAlmostEqual(grid.nearest(px, py, accept=lambda t: t == 0)[0], want0, places=9)
        self.assertEqual(grid.nearest(-5000, -5000, cap=100), (math.inf, None))

    def test_inside_with_hole(self):
        outer = [(0, 0), (10, 0), (10, 10), (0, 10)]
        hole = [(2, 2), (8, 2), (8, 8), (2, 8)]
        self.assertTrue(inside([outer], 5, 5))
        self.assertFalse(inside([outer, hole], 5, 5))
        self.assertTrue(inside([outer, hole], 1, 5))
        self.assertFalse(inside([outer], 11, 5))


class SampleTest(unittest.TestCase):
    def test_one_per_group_at_finest_precision(self):
        with tempfile.TemporaryDirectory() as tmp:
            b = Path(tmp)
            conn = sqlite3.connect(b / "index.sqlite")
            conn.execute("CREATE TABLE formations (id TEXT, lat REAL, lon REAL, location_precision_m INTEGER,"
                         " date_found TEXT, country TEXT)")
            conn.executemany("INSERT INTO formations VALUES (?,?,?,?,?,?)", [
                ("A1", 51.40, -1.80, 500, "1996-07-01", "GB"),
                ("A2", 51.41, -1.81, 100, "1996-07-02", "GB"),    # same group, finer: chosen
                ("A3", 51.42, -1.82, 100, "1996-07-03", "GB"),    # same group, same precision, later ID
                ("B1", 51.10, -1.50, 1000, "2001-06-01", "GB"),   # too coarse
                ("C1", 50.00, 8.00, 100, "2001-06-01", "DE"),     # not UK
                ("D1", 52.00, -1.00, 250, None, "GB"),
            ])
            conn.commit()
            conn.close()
            with (b / "groups.csv").open("w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["formation_id", "group_key"])
                w.writerows([("A1", "g1"), ("A2", "g1"), ("A3", "g1"), ("B1", "B1"), ("C1", "C1"), ("D1", "D1")])
            rows = proximity.sample(b, errors=set())
            self.assertEqual([g for g, *_ in proximity.sample(b, errors={"A2"})], ["D1", "g1"])
            east = lambda x, y: x > 450000                       # a stand-in for the Great Britain mask
            self.assertEqual([g for g, *_ in proximity.sample(b, in_gb=east, errors=set())], ["D1"])
        self.assertEqual([(g, d) for g, _, _, d in rows], [("D1", "unknown"), ("g1", "1990s")])
        e, n = rows[1][1], rows[1][2]
        self.assertEqual(osgrid.square(e, n), osgrid.square(*osgrid.wgs84_to_en(51.41, -1.81)))

    def test_statistics(self):
        pts = [(100, 2000, 5), (1500, 1200, 10), (3000, 3000, 20)]
        road, remote, site = proximity.statistics_of(pts)
        self.assertEqual(road, 1500)
        self.assertAlmostEqual(remote, 2 / 3)
        self.assertEqual(site, 10)


if __name__ == "__main__":
    unittest.main()
