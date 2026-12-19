"""T-A3, T-A5 and T-B3: are formations nearer roads, less remote, nearer military sites than farmland at random?

As defined in docs/hypotheses.md (change log, 2026-12-20):
- Sample: UK formations located to 500 m or better; each split group once, at
  its member with the finest location precision (ties: lowest ID).
- Baseline: random points spread evenly over CORINE 2018 class 211 land
  (non-irrigated arable) in the formation's national-grid 10 km square, or its
  100 km square if the 10 km square has none. Each square has a fixed pool of
  POOL points seeded by the square's name; each of DRAWS draws takes, per
  square and decade, as many points as there are formation groups, from the
  pool with replacement.
- Statistics: T-A3 median distance to a public road (OS Open Roads, every
  function but Restricted Local Access Road); T-A5 share more than 1 km from
  any public road or footpath (OSM, as defined); T-B3 median distance to the
  nearest site on the fixed list (0 inside one).
- p: share of draws whose statistic is at least as small as the real one.
  The effect needs real <= 0.8 x the baseline median (T-A3, T-B3) or <= 0.5 x
  (T-A5); the baseline is the median of the draws' statistics.

Road and footpath geometry for each 10 km square (with CAP_M around it) is
copied once into the cache (context/proximity/), so later runs read only
what they need. Nothing here depends on which formations are in a bundle
except the squares it asks for.

    python3 src/analysis/proximity.py <bundle>      # prints the three results
"""

import csv
import gzip
import json
import math
import random
import sqlite3
import statistics
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

from geo import osgrid, shapefile  # noqa: E402
from geo.footpaths import CACHE  # noqa: E402
from geo.nearest import Polygon, SegmentGrid, inside  # noqa: E402

CONTEXT = CACHE / "context"
ROADS_ZIP = CONTEXT / "os_open_roads" / "raw" / "oproad_essh_gb.zip"
FOOTPATHS = CONTEXT / "osm" / "footpaths-2026-12-01.tsv.gz"
SITES = CONTEXT / "osm" / "sites-2026-12-01.json.gz"
CORINE_211 = CONTEXT / "corine" / "clc2018_211_gb.json.gz"    # src/geo/corine_eea.py
SPILL = CONTEXT / "proximity"

MAX_PRECISION_M = 500
CAP_M = 3000.0
POOL = 1000
DRAWS = 10_000
SEED = 20261220
MIN_GROUPS = 30
REMOTE_M = 1000.0
RESTRICTED = "Restricted Local Access Road"
EFFECT = {"T-A3": 0.8, "T-A5": 0.5, "T-B3": 0.8}


# --- the sample ------------------------------------------------------------------

DISAGREEMENTS = SRC.parent / "data" / "geo" / "disagreements.csv"


def location_errors(path=DISAGREEMENTS):
    """Formations whose archive coordinates a county-confirmed place match puts over 100 km away (geo/geocode.py)."""
    if not Path(path).exists():
        return set()
    with Path(path).open(newline="") as f:
        return {r["formation_id"] for r in csv.DictReader(f)}


def sample(bundle, in_gb=None, errors=None):
    """[(group key, easting, northing, decade)], one per split group, UK, located to 500 m.

    Left out as location errors: formations listed in disagreements.csv, and
    (when in_gb is given) formations whose coordinates are not in Great Britain.
    """
    bundle = Path(bundle)
    errors = location_errors() if errors is None else errors
    conn = sqlite3.connect(bundle / "index.sqlite")
    rows = conn.execute(
        "SELECT id, lat, lon, location_precision_m, date_found FROM formations "
        "WHERE country = 'GB' AND lat IS NOT NULL AND lon IS NOT NULL "
        "AND location_precision_m IS NOT NULL AND location_precision_m <= ?", (MAX_PRECISION_M,)).fetchall()
    conn.close()
    group_of = {}
    gpath = bundle / "groups.csv"
    if gpath.exists():
        with gpath.open(newline="") as f:
            group_of = {r["formation_id"]: r["group_key"] for r in csv.DictReader(f)}
    best = {}
    for fid, lat, lon, prec, found in rows:
        if fid in errors or (in_gb is not None and not in_gb(*osgrid.wgs84_to_en(lat, lon))):
            continue
        g = group_of.get(fid, fid)
        key = (prec, fid)
        if g not in best or key < best[g][0]:
            best[g] = (key, lat, lon, found)
    out = []
    for g, ((_, fid), lat, lon, found) in sorted(best.items()):
        e, n = osgrid.wgs84_to_en(lat, lon)
        decade = f"{found[:3]}0s" if found and found[:4].isdigit() else "unknown"
        out.append((g, e, n, decade))
    return out


def square10(e, n):
    return osgrid.square(e, n, 10000)


def _square_box(name, pad=0.0):
    """(xmin, ymin, xmax, ymax) of a named grid square, padded by pad metres."""
    letters, digits = name[:2], name[2:]
    half = len(digits) // 2
    size = 10 ** (5 - half) if digits else 100000
    e, n, _ = osgrid.parse(f"{letters} {digits[:half]} {digits[half:]}" if digits else f"{letters} 0 0")
    x0 = e - (size / 2 if digits else 5000)          # parse gives the centre of the smallest square
    y0 = n - (size / 2 if digits else 5000)
    if not digits:
        x0, y0 = x0 - x0 % 100000, y0 - y0 % 100000
    return x0 - pad, y0 - pad, x0 + size + pad, y0 + size + pad


# --- arable land (CORINE) -----------------------------------------------------------

class Arable:
    """CORINE 2018 class 211 polygons (as fetched by geo/corine_eea.py), indexed by 10 km square."""

    def __init__(self, path=CORINE_211):
        self.polys = []                 # (bbox, rings)
        self.by_square = defaultdict(list)
        with gzip.open(path, "rt") as f:
            for line in f:
                poly = Polygon([[tuple(p) for p in ring] for ring in json.loads(line)["rings"]])
                box = poly.box
                k = len(self.polys)
                self.polys.append(poly)
                for i in range(int(box[0] // 10000), int(box[2] // 10000) + 1):
                    for j in range(int(box[1] // 10000), int(box[3] // 10000) + 1):
                        self.by_square[(i, j)].append(k)

    def is_arable(self, x, y):
        return any(self.polys[k].contains(x, y) for k in self.by_square.get((int(x // 10000), int(y // 10000)), ()))

    def pool(self, name, size=POOL, keep=None, max_tries=400_000):
        """size points spread evenly over the class 211 land of a grid square (that keep accepts); [] if none."""
        x0, y0, x1, y1 = _square_box(name)
        rng = random.Random(f"{SEED}:{name}")
        out, tries = [], 0
        while len(out) < size and tries < max_tries:
            tries += 1
            x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
            if self.is_arable(x, y) and (keep is None or keep(x, y)):
                out.append((x, y))
        return out if len(out) == size else []


# --- Great Britain mask ------------------------------------------------------------------

GB_MASK = SPILL / "gb_road_cells_1km.json.gz"
MASK_REACH = 3          # 1 km squares in each direction: a road within about 3 km


def build_gb_mask():
    """The 1 km squares any OS Open Roads link (any function) passes through; OS Open Roads covers Great Britain only."""
    cells = set()
    for base in shapefile.members(ROADS_ZIP):
        if not base.endswith("_RoadLink"):
            continue
        for _, parts in shapefile.records(ROADS_ZIP, base):
            for line in parts:
                for (x0, y0), (x1, y1) in zip(line, line[1:] or line):
                    steps = max(1, int(math.hypot(x1 - x0, y1 - y0) // 250))
                    for s in range(steps + 1):
                        cells.add((int((x0 + (x1 - x0) * s / steps) // 1000),
                                   int((y0 + (y1 - y0) * s / steps) // 1000)))
    SPILL.mkdir(parents=True, exist_ok=True)
    with gzip.open(GB_MASK, "wt") as f:
        json.dump(sorted(cells), f)


class GreatBritain:
    """Is a point in Great Britain? True if an OS Open Roads link passes within MASK_REACH 1 km squares of it."""

    def __init__(self):
        if not GB_MASK.exists():
            build_gb_mask()
        with gzip.open(GB_MASK, "rt") as f:
            self.cells = {tuple(c) for c in json.load(f)}

    def __call__(self, x, y):
        i, j = int(x // 1000), int(y // 1000)
        r = MASK_REACH
        return any((a, b) in self.cells for a in range(i - r, i + r + 1) for b in range(j - r, j + r + 1))


# --- roads, footpaths and sites ------------------------------------------------------

def _spill_path(name):
    return SPILL / f"{name}.json.gz"


def build_spills(names):
    """Copy roads and footpaths within CAP_M of each 10 km square into the cache, for squares not yet there."""
    todo = sorted(n for n in set(names) if not _spill_path(n).exists())
    if not todo:
        return
    boxes = {n: _square_box(n, CAP_M) for n in todo}
    roads = {n: [] for n in todo}
    paths = {n: [] for n in todo}

    # roads: one shapefile per 100 km square, read only where a padded box reaches it
    wanted = defaultdict(list)
    for n, (x0, y0, x1, y1) in boxes.items():
        for e in range(int(x0 // 100000), int(x1 // 100000) + 1):
            for nn in range(int(y0 // 100000), int(y1 // 100000) + 1):
                sq = osgrid.square(e * 100000 + 1, nn * 100000 + 1, 100000)
                if sq:
                    wanted[sq].append(n)
    available = set(shapefile.members(ROADS_ZIP))
    for sq, ns in sorted(wanted.items()):
        base = f"data/{sq}_RoadLink"
        if base not in available:
            continue
        union = (min(boxes[n][0] for n in ns), min(boxes[n][1] for n in ns),
                 max(boxes[n][2] for n in ns), max(boxes[n][3] for n in ns))
        for attrs, parts in shapefile.records(ROADS_ZIP, base, bbox_filter=union):
            for line in parts:
                xs, ys = [p[0] for p in line], [p[1] for p in line]
                lb = (min(xs), min(ys), max(xs), max(ys))
                for n in ns:
                    b = boxes[n]
                    if lb[2] >= b[0] and lb[0] <= b[2] and lb[3] >= b[1] and lb[1] <= b[3]:
                        roads[n].append([attrs["function"], [round(v, 1) for p in line for v in p]])

    # footpaths: one pass over the extract; ways are tested against the boxes in lat/lon first
    corners = {}
    for n, (x0, y0, x1, y1) in boxes.items():
        pts = [osgrid.osgb36_to_wgs84(*osgrid.en_to_osgb36(x, y)) for x in (x0, x1) for y in (y0, y1)]
        corners[n] = (min(p[0] for p in pts) - 0.01, min(p[1] for p in pts) - 0.02,
                      max(p[0] for p in pts) + 0.01, max(p[1] for p in pts) + 0.02)
    coarse = defaultdict(list)          # 0.1 degree cells -> squares whose box touches them
    for n, (la0, lo0, la1, lo1) in corners.items():
        for a in range(int(math.floor(la0 * 10)), int(math.floor(la1 * 10)) + 1):
            for b in range(int(math.floor(lo0 * 10)), int(math.floor(lo1 * 10)) + 1):
                coarse[(a, b)].append(n)
    with gzip.open(FOOTPATHS, "rt") as f:
        next(f)
        for line in f:
            coords = line.rstrip("\n").split("\t")[4]
            pts = [tuple(map(float, c.split(","))) for c in coords.split(";") if c]
            if not pts:
                continue
            cand = set()
            for lat, lon in (pts[0], pts[-1], pts[len(pts) // 2]):
                cand.update(coarse.get((int(math.floor(lat * 10)), int(math.floor(lon * 10))), ()))
            if not cand:
                continue
            en = [osgrid.wgs84_to_en(lat, lon) for lat, lon in pts]
            xs, ys = [p[0] for p in en], [p[1] for p in en]
            lb = (min(xs), min(ys), max(xs), max(ys))
            for n in cand:
                b = boxes[n]
                if lb[2] >= b[0] and lb[0] <= b[2] and lb[3] >= b[1] and lb[1] <= b[3]:
                    paths[n].append([round(v, 1) for p in en for v in p])

    SPILL.mkdir(parents=True, exist_ok=True)
    for n in todo:
        body = json.dumps({"square": n, "cap_m": CAP_M, "roads": roads[n], "footpaths": paths[n]})
        with gzip.open(_spill_path(n), "wt") as f:
            f.write(body)


def _pairs(flat):
    return list(zip(flat[0::2], flat[1::2]))


class Square:
    """Road and footpath grids for one 10 km square (with CAP_M around it)."""

    def __init__(self, name):
        with gzip.open(_spill_path(name), "rt") as f:
            d = json.load(f)
        self.roads = SegmentGrid(250)
        for function, flat in d["roads"]:
            if function != RESTRICTED:
                self.roads.add_line(_pairs(flat), function)
        self.paths = SegmentGrid(250)
        for flat in d["footpaths"]:
            self.paths.add_line(_pairs(flat))

    def distances(self, x, y):
        road = min(self.roads.nearest(x, y, CAP_M)[0], CAP_M)
        path = min(self.paths.nearest(x, y, CAP_M)[0], CAP_M)
        return road, path


class Sites:
    """The fixed T-B3 list: distance to the nearest outline, 0 inside a site."""

    def __init__(self, path=SITES):
        self.grid = SegmentGrid(2000)
        self.polys = []
        with gzip.open(path, "rt") as f:
            for line in f:
                site = json.loads(line)
                rings = []
                for part in site["lines"]:
                    pts = [osgrid.wgs84_to_en(lat, lon) for lat, lon in part]
                    self.grid.add_line(pts, site["osm"])
                    if len(pts) >= 4 and pts[0] == pts[-1]:
                        rings.append(pts)
                if rings:
                    xs = [x for r in rings for x, _ in r]
                    ys = [y for r in rings for _, y in r]
                    self.polys.append(((min(xs), min(ys), max(xs), max(ys)), rings))

    def distance(self, x, y):
        for (x0, y0, x1, y1), rings in self.polys:
            if x0 <= x <= x1 and y0 <= y <= y1 and inside(rings, x, y):
                return 0.0
        return self.grid.nearest(x, y)[0]


# --- the test ----------------------------------------------------------------------------

def statistics_of(points):
    """(median road distance, share remote, median site distance) for [(road, path, site)]."""
    roads = [p[0] for p in points]
    remote = sum(1 for r, f, _ in points if min(r, f) > REMOTE_M) / len(points)
    sites = [p[2] for p in points]
    return statistics.median(roads), remote, statistics.median(sites)


def run_all(bundle, draws=DRAWS, arable=None, sites=None, gb=None, log=print):
    gb = gb or GreatBritain()
    rows = sample(bundle, in_gb=gb)
    if len(rows) < MIN_GROUPS:
        return {name: {"n": len(rows), "p": 1.0, "not_run": 1} for name in EFFECT}
    arable = arable or Arable()
    sites = sites or Sites()

    # pools: the formation's 10 km square, else its 100 km square
    strata = Counter((square10(e, n), decade) for _, e, n, decade in rows)
    pools, fallback = {}, 0
    for name in sorted({s for s, _ in strata}):
        pts = arable.pool(name, keep=gb)
        if not pts:
            pts = arable.pool(name[:2], keep=gb)
            fallback += 1
        pools[name] = pts
    # a formation with no arable land in Great Britain in either square cannot be matched: left out, and counted
    empty = {name for name, pts in pools.items() if not pts}
    unmatched = sum(1 for _, e, n, _ in rows if square10(e, n) in empty)
    rows = [r for r in rows if square10(r[1], r[2]) not in empty]
    strata = Counter((square10(e, n), decade) for _, e, n, decade in rows)
    pools = {name: pts for name, pts in pools.items() if pts}
    log(f"proximity: {len(rows)} groups in {len(pools)} squares ({fallback} use their 100 km square, "
        f"{unmatched} unmatched)")
    if len(rows) < MIN_GROUPS:
        return {name: {"n": len(rows), "p": 1.0, "not_run": 1, "unmatched": unmatched} for name in EFFECT}

    need = {square10(x, y) for pts in pools.values() for x, y in pts} | {square10(e, n) for _, e, n, _ in rows}
    build_spills(need)
    cache = {}

    def dist(x, y):
        name = square10(x, y)
        if name not in cache:
            cache[name] = Square(name)
        road, path = cache[name].distances(x, y)
        return road, path, sites.distance(x, y)

    real = statistics_of([dist(e, n) for _, e, n, _ in rows])
    pool_d = {name: [dist(x, y) for x, y in pts] for name, pts in pools.items()}

    rng = random.Random(SEED)
    stats = [[], [], []]
    order = sorted(strata.items())
    for _ in range(draws):
        pts = []
        for (name, _), k in order:
            pts.extend(rng.choices(pool_d[name], k=k))
        for i, v in enumerate(statistics_of(pts)):
            stats[i].append(v)

    out = {}
    for i, name in enumerate(("T-A3", "T-A5", "T-B3")):
        base = statistics.median(stats[i])
        p = (1 + sum(1 for v in stats[i] if v <= real[i])) / (1 + draws)
        out[name] = {"n": len(rows), "real": round(real[i], 4), "baseline": round(base, 4),
                     "ratio": round(real[i] / base, 4) if base else math.nan,
                     "meets_effect": int(base > 0 and real[i] <= EFFECT[name] * base), "p": p,
                     "fallback_squares": fallback, "unmatched": unmatched}
    return out


def run(bundle, test="T-A3", **kw):
    """Entry point in the form confirm.py expects, for one of the three tests."""
    return run_all(bundle, **kw)[test]


if __name__ == "__main__":
    for name, r in run_all(Path(sys.argv[1])).items():
        print(name, r)
