import gzip
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geo import footpaths, osm_pbf  # noqa: E402


# A minimal protobuf / PBF writer, just enough to build test files.
def uvarint(v):
    out = bytearray()
    while True:
        b = v & 127
        v >>= 7
        if v:
            out.append(b | 128)
        else:
            out.append(b)
            return bytes(out)


def zz(v):
    return (v << 1) ^ (v >> 63)


def field(num, value):
    if isinstance(value, int):
        return uvarint(num << 3) + uvarint(value & ((1 << 64) - 1))
    return uvarint(num << 3 | 2) + uvarint(len(value)) + value


def packed(values, signed=False, delta=False):
    out, prev = bytearray(), 0
    for v in values:
        x = v - prev if delta else v
        prev = v
        out += uvarint(zz(x) if signed else x)
    return bytes(out)


def blob(btype, payload, compress=True):
    body = field(2, len(payload)) + field(3, zlib.compress(payload)) if compress else field(1, payload)
    head = field(1, btype.encode()) + field(3, len(body))
    return struct.pack(">I", len(head)) + head + body


STRINGS = ["", "highway", "footway", "access", "private", "designation", "public_footpath", "residential"]
S = {s: i for i, s in enumerate(STRINGS)}
NODES = [(1, 51.4, -1.8), (2, 51.401, -1.801), (3, 51.402, -1.802), (4, 51.403, -1.803), (5, 51.404, -1.804)]


def way(wid, tags, refs):
    return field(3, field(1, wid) + field(2, packed([S[k] for k in tags]))
                 + field(3, packed([S[v] for v in tags.values()])) + field(8, packed(refs, signed=True, delta=True)))


def build(path, lat_offset=0, granularity=100):
    header = (field(4, b"OsmSchema-V0.6") + field(4, b"DenseNodes") + field(5, b"Sort.Type_then_ID")
              + field(32, 1796158693))
    table = field(1, b"".join(field(1, s.encode()) for s in STRINGS))
    raw = lambda deg, off: round((deg * 1e9 - off) / granularity)  # noqa: E731
    dense = (field(1, packed([n[0] for n in NODES], True, True))
             + field(8, packed([raw(n[1], lat_offset) for n in NODES], True, True))
             + field(9, packed([raw(n[2], 0) for n in NODES], True, True)))
    nodes_block = table + field(2, field(2, dense)) + field(17, granularity) + field(19, lat_offset)
    ways_block = table + field(2, b"".join([
        way(10, {"highway": "footway"}, [1, 2]),
        way(11, {"highway": "footway", "access": "private"}, [2, 3]),
        way(12, {"designation": "public_footpath", "access": "private"}, [3, 4]),
        way(13, {"highway": "residential"}, [4, 5]),
    ]))
    path.write_bytes(blob("OSMHeader", header) + blob("OSMData", nodes_block)
                     + blob("OSMData", ways_block, compress=False))


class Reader(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pbf = Path(self.tmp.name) / "t.osm.pbf"

    def tearDown(self):
        self.tmp.cleanup()

    def test_header(self):
        build(self.pbf)
        h = osm_pbf.header(self.pbf)
        self.assertEqual(h["required"], ["OsmSchema-V0.6", "DenseNodes"])
        self.assertEqual(h["replication_timestamp"], 1796158693)

    def test_nodes_with_offset_and_granularity(self):
        for off, gran in ((0, 100), (-5_000_000_000, 100), (123_000, 1000)):
            build(self.pbf, lat_offset=off, granularity=gran)
            ids, lats, lons = next(osm_pbf.dense_nodes(self.pbf))
            self.assertEqual(ids, [1, 2, 3, 4, 5])
            for (_, la, lo), a, b in zip(NODES, lats, lons):
                self.assertAlmostEqual(a / 1e7, la, delta=gran / 1e9)
                self.assertAlmostEqual(b / 1e7, lo, delta=gran / 1e9)

    def test_ways(self):
        build(self.pbf)
        got = {w: (t, r) for w, t, r in osm_pbf.ways(self.pbf)}
        self.assertEqual(got[12], ({"designation": "public_footpath", "access": "private"}, [3, 4]))
        self.assertEqual(sorted(got), [10, 11, 12, 13])


class Footpaths(unittest.TestCase):
    def test_definition(self):
        self.assertTrue(footpaths.is_footpath({"highway": "track"}))
        self.assertFalse(footpaths.is_footpath({"highway": "track", "access": "no"}))
        self.assertTrue(footpaths.is_footpath({"highway": "track", "access": "no", "designation": "restricted_byway"}))
        self.assertFalse(footpaths.is_footpath({"highway": "service"}))

    def test_extract(self):
        with tempfile.TemporaryDirectory() as d:
            pbf, out = Path(d) / "t.osm.pbf", Path(d) / "f.tsv.gz"
            build(pbf)
            stats, kinds = footpaths.extract(pbf, out)
            with gzip.open(out, "rt") as f:
                rows = [line.rstrip("\n").split("\t") for line in f][1:]
        self.assertEqual([r[0] for r in rows], ["10", "12"])
        self.assertEqual(rows[1][4], "51.4020000,-1.8020000;51.4030000,-1.8030000")
        self.assertEqual(stats["ways_written"], 2)
        self.assertEqual(stats["nodes_needed"], 4)


if __name__ == "__main__":
    unittest.main()
