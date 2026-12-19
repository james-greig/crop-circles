import gzip
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geo import footpaths, osm_pbf, sites  # noqa: E402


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


STRINGS = ["", "highway", "footway", "access", "private", "designation", "public_footpath", "residential",
           "military", "base", "landuse", "type", "multipolygon", "outer", "name", "AWE Aldermaston", "historic", "yes"]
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


def build_sites(path):
    """Nodes 1-5 with tags on 3 (military=base) and 4 (historic military=base), a relation over way 13."""
    table = field(1, b"".join(field(1, s.encode()) for s in STRINGS))
    kv = [0, 0, S["military"], S["base"], 0, S["military"], S["base"], S["historic"], S["yes"], 0, 0]
    dense = (field(1, packed([n[0] for n in NODES], True, True))
             + field(8, packed([round(n[1] * 1e7) for n in NODES], True, True))
             + field(9, packed([round(n[2] * 1e7) for n in NODES], True, True)) + field(10, packed(kv)))
    ways_block = table + field(2, way(13, {"highway": "residential"}, [4, 5, 1, 4])
                               + way(14, {"name": "AWE Aldermaston"}, [1, 2, 3, 1]))
    rel = (field(1, 20) + field(2, packed([S["landuse"], S["type"]])) + field(3, packed([S["military"], S["multipolygon"]]))
           + field(8, packed([S["outer"]])) + field(9, packed([13], True, True)) + field(10, packed([1])))
    path.write_bytes(blob("OSMHeader", field(4, b"DenseNodes")) + blob("OSMData", table + field(2, field(2, dense)))
                     + blob("OSMData", ways_block) + blob("OSMData", table + field(2, field(4, rel))))


class Sites(unittest.TestCase):
    def test_rules(self):
        self.assertTrue(sites.is_military({"landuse": "military"}))
        self.assertTrue(sites.is_military({"military": "range"}))
        self.assertFalse(sites.is_military({"military": "bunker"}))
        self.assertFalse(sites.is_military({"landuse": "military", "disused:military": "airfield"}))
        self.assertEqual(sites.research_match({"name": "AWE Aldermaston", "landuse": "industrial"}), ["AWE Aldermaston"])
        self.assertEqual(sites.research_match({"name": "Porton Down Road", "highway": "unclassified"}), [])
        self.assertEqual(sites.research_match({"name": "GCHQ Bude"}), ["GCHQ Bude"])

    def test_reader_relations_and_tagged_nodes(self):
        with tempfile.TemporaryDirectory() as d:
            pbf = Path(d) / "s.osm.pbf"
            build_sites(pbf)
            rels = list(osm_pbf.relations(pbf))
            nodes = list(osm_pbf.tagged_nodes(pbf, keep=lambda tags: "military" in tags))
            feats = {f["osm"]: f for f in sites.extract(pbf, Path(d) / "c.json.gz")}
        self.assertEqual(rels, [(20, {"landuse": "military", "type": "multipolygon"}, [("way", 13, "outer")])])
        self.assertEqual([(n[0], n[2]) for n in nodes], [(3, 514020000), (4, 514030000)])
        self.assertEqual(sorted(feats), ["node/3", "relation/20", "way/14"])
        self.assertEqual(len(feats["relation/20"]["lines"][0]), 4)
        self.assertEqual(feats["relation/20"]["members_missing"], 0)

    def test_build_is_repeatable_and_needs_pinned_features(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            build_sites(d / "s.osm.pbf")
            sites.extract(d / "s.osm.pbf", d / "c.json.gz")
            pinned = sites.RESEARCH_IDS
            try:
                sites.RESEARCH_IDS = {"AWE Aldermaston": ["way/14"]}
                chosen, h1 = sites.build(d / "c.json.gz", d / "s1.json.gz", d / "s1.csv")
                _, h2 = sites.build(d / "c.json.gz", d / "s2.json.gz", d / "s2.csv")
                self.assertEqual(h1, h2)
                self.assertEqual((d / "s1.json.gz").read_bytes(), (d / "s2.json.gz").read_bytes())
                self.assertEqual([(s["osm"], s["category"]) for s in chosen],
                                 [("node/3", "military"), ("relation/20", "military"), ("way/14", "research")])
                sites.RESEARCH_IDS = {"AWE Aldermaston": ["way/99"]}
                with self.assertRaises(SystemExit):
                    sites.build(d / "c.json.gz", d / "s3.json.gz", d / "s3.csv")
            finally:
                sites.RESEARCH_IDS = pinned


if __name__ == "__main__":
    unittest.main()
