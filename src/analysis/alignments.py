"""T-M2a and T-M2b: do formations line up, or sit at telling distances and bearings, more than farmland at random?

Frozen settings (docs/hypotheses.md, "Test settings"):
- T-M2a: formations located to 100 m or better, same country. Count the
  3-point alignments that fit in a strip 50 m wide and at most 30 km long,
  (i) among formations and (ii) of formations with scheduled monuments.
  Baseline: random points on arable land, same number per region and decade,
  and the same distance-to-road distribution as the real points. Counts if
  the real count is at least 1.25 times the random count.
- T-M2b: pairs and triples in the same season within 20 km, location to
  100 m. Distance ratios against the T-M1b constants (1%), and bearings
  within 1 degree of north, east, or solstice sunrise or sunset. Same random
  points as T-M2a. Counts at 1.5 times the random count.

What the frozen text leaves open is settled here as PROPOSED (not yet
approved; see docs/analysis.md, "T-M2a and T-M2b: exploration"):
- Sample and region as T-A3 (proximity.py): Great Britain, each split group
  once at its best-located member, location errors left out, the formation's
  national-grid 10 km square as its region, with the same pools of 1,000
  arable points per square.
- Road matching: each formation's random point is drawn from its square's
  pool, restricted to points in the same band of distance to the nearest
  public road (ROAD_BANDS); if the square has fewer than MIN_BAND points in
  that band, from its 100 km square's pool in that band.
- Alignment: three points align when the narrowest strip holding all three
  (the triangle's smallest altitude) is at most WIDTH_M wide and its longest
  side is at most LENGTH_M. Every pair must be at least MIN_SEP_M apart: at
  100 m precision two closer points cannot be told apart, and any third point
  "aligns" with them.
- (ii) counts every triple with at least one formation and at least one
  scheduled monument (two formations and a monument, or a formation and two
  monuments). A monument is its list entry's own National Grid point, from
  Historic England's list as fetched (geo/monuments.py). Monuments are not
  moved in the baseline.
- T-M2b: a season is the calendar year found. Pairs: same year, at most
  PAIR_M apart. A pair's bearing is its axis (0-180 degrees) from true north
  at its midpoint; targets are north-south, east-west, and the axes of
  sunrise and sunset at both solstices for the pair's latitude and year (sun's
  centre at -0.833 degrees altitude, flat horizon). Triples: same year, all
  three sides at most PAIR_M; the three ratios of their sides are compared
  with phi, pi, sqrt2, sqrt3, sqrt5 and e in log space (tolerance 0.01), as
  ratios.py does. As in ratios.py, a bearing or ratio counts only if its own
  error, from the location precision (uniform error over the precision
  square), is within the tolerance. The statistic is bearing hits plus ratio
  hits.
- Draws: 10,000, seeded with confirm.py's seed; the baseline is the median
  of the draws' counts; p is the share of draws with a count at least as
  large as the real one (one-sided: more).

    python3 src/analysis/alignments.py <bundle> [--draws N] [--workers N]
"""

import argparse
import bisect
import csv
import math
import multiprocessing
import os
import random
import sqlite3
import statistics
import sys
from collections import defaultdict
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

from analysis import proximity  # noqa: E402
from analysis.ratios import TARGET_SETS  # noqa: E402
from geo import monuments as monuments_mod  # noqa: E402
from geo import osgrid  # noqa: E402

MAX_PRECISION_M = 100
WIDTH_M = 50.0
LENGTH_M = 30000.0
MIN_SEP_M = 100.0
PAIR_M = 20000.0
RATIO_TOL = 0.01
BEARING_TOL_DEG = 1.0
SUN_ALT_DEG = -0.833
ROAD_BANDS = (50.0, 100.0, 200.0, 400.0, 800.0)      # upper edges; the last band is 800 m and over
MIN_BAND = 10
DRAWS = 10_000
SEED = 20261219                                      # confirm.py's seed
MIN_GROUPS = 30
EFFECT = {"T-M2a(i)": 1.25, "T-M2a(ii)": 1.25, "T-M2b": 1.5}

TWO_PI = 2 * math.pi
SIN60 = math.sin(math.pi / 3)
CONSTANTS = TARGET_SETS["constants"]["targets"]
LOG_CONSTANTS = sorted(math.log(t) for t in CONSTANTS.values())


# --- geometry ------------------------------------------------------------------------------

def triangle(a, b, c):
    """(width of the narrowest strip holding a, b and c; longest side; shortest side)."""
    ab = math.hypot(b[0] - a[0], b[1] - a[1])
    bc = math.hypot(c[0] - b[0], c[1] - b[1])
    ca = math.hypot(a[0] - c[0], a[1] - c[1])
    longest = max(ab, bc, ca)
    if longest == 0:
        return 0.0, 0.0, 0.0
    cross = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
    return cross / longest, longest, min(ab, bc, ca)


def is_aligned(a, b, c, width=WIDTH_M, length=LENGTH_M, min_sep=MIN_SEP_M):
    w, longest, shortest = triangle(a, b, c)
    return w <= width and longest <= length and shortest >= min_sep


def count_triples_brute(points, width=WIDTH_M, length=LENGTH_M, min_sep=MIN_SEP_M):
    """Aligned triples among points, by trying every triple (for tests)."""
    n, k = len(points), 0
    for i in range(n):
        for j in range(i + 1, n):
            for m in range(j + 1, n):
                k += is_aligned(points[i], points[j], points[m], width, length, min_sep)
    return k


def _window(angles, centre, half):
    """Indices into angles (sorted, in [-pi, pi)) within half of centre, each once; half < pi."""
    lo = (centre - half + math.pi) % TWO_PI - math.pi
    hi = lo + 2 * half
    n = len(angles)
    i0 = bisect.bisect_left(angles, lo)
    if hi < math.pi:
        return range(i0, bisect.bisect_right(angles, hi))
    i1 = bisect.bisect_right(angles, hi - TWO_PI)
    return list(range(i0, n)) + list(range(0, min(i1, i0)))


def _angle(dx, dy):
    t = math.atan2(dy, dx)
    return -math.pi if t >= math.pi else t


def count_triples(points, width=WIDTH_M, length=LENGTH_M, min_sep=MIN_SEP_M):
    """Aligned triples among points, as count_triples_brute, found around each middle point.

    Each triple is found at its middle point c (the vertex facing the longest
    side; ties to the lowest index), from its nearer end a: the far end b must
    lie nearly opposite a. With r_b >= r_a, the strip width w is at least
    r_a sin(d) / 2, d the angle between b and the direction opposite a, so only
    b with sin(d) <= 2 width / r_a need checking, and d <= 120 degrees since
    the angle at c is the triangle's largest.
    """
    n, total = len(points), 0
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    for ci in range(n):
        cx, cy = xs[ci], ys[ci]
        nb = []
        for j in range(n):
            if j != ci:
                dx, dy = xs[j] - cx, ys[j] - cy
                r = math.hypot(dx, dy)
                if min_sep <= r <= length:
                    nb.append((_angle(dx, dy), r, j))
        if len(nb) < 2:
            continue
        nb.sort()
        angles = [t for t, _, _ in nb]
        for ta, ra, ja in nb:
            if ra > 0:
                s = 2 * width / ra
                cand = _window(angles, ta + math.pi, math.asin(s) if s < SIN60 else 2 * math.pi / 3)
            else:                       # a coincides with c: it has no direction
                cand = range(len(nb))
            for q in cand:
                tb, rb, jb = nb[q]
                if jb == ja or rb < ra or (rb == ra and jb < ja):
                    continue
                ab = math.hypot(xs[jb] - xs[ja], ys[jb] - ys[ja])
                # c must be the middle: the side facing it is the longest (ties: lowest index)
                if (ab, -ci) <= (rb, -ja) or (ab, -ci) <= (ra, -jb):
                    continue
                if ab > length or min(ra, rb, ab) < min_sep:
                    continue
                cross = abs((xs[ja] - cx) * (ys[jb] - cy) - (ys[ja] - cy) * (xs[jb] - cx))
                if cross <= width * ab:
                    total += 1
    return total


# --- monuments -------------------------------------------------------------------------------

class MonumentField:
    """Fixed points (scheduled monuments) bucketed in 10 km cells, for lookups within LENGTH_M."""

    CELL = 10000.0

    def __init__(self, points, length=LENGTH_M):
        self.points = points
        self.length = length
        self.cells = defaultdict(list)
        for k, (x, y) in enumerate(points):
            self.cells[(int(x // self.CELL), int(y // self.CELL))].append(k)

    def around(self, x, y, min_sep=0.0):
        """[(angle, r, k)] of points k with min_sep <= r <= length from (x, y)."""
        reach = int(math.ceil(self.length / self.CELL))
        i0, j0 = int(x // self.CELL), int(y // self.CELL)
        out = []
        for i in range(i0 - reach, i0 + reach + 1):
            for j in range(j0 - reach, j0 + reach + 1):
                for k in self.cells.get((i, j), ()):
                    dx, dy = self.points[k][0] - x, self.points[k][1] - y
                    r = math.hypot(dx, dy)
                    if min_sep <= r <= self.length:
                        out.append((_angle(dx, dy), r, k))
        out.sort()
        return out


def count_point_monuments(p, field, width=WIDTH_M, length=LENGTH_M, min_sep=MIN_SEP_M):
    """Pairs of monuments that align with point p (one formation, two monuments).

    Each pair is found from its monument nearer p (m1). Either p is the middle
    (m2 nearly opposite m1: as count_triples) or m1 is (m2 nearly in line
    behind m1: the strip is at least r1 sin(d) wide).
    """
    nb = field.around(p[0], p[1], min_sep)
    angles = [t for t, _, _ in nb]
    pts = field.points
    total = 0
    for t1, r1, k1 in nb:
        if r1 > 0:
            s = 2 * width / r1
            half_opp = math.asin(s) if s < SIN60 else 2 * math.pi / 3
            s = width / r1
            half_same = math.asin(s) if s < 1 else math.pi / 2
            windows = (_window(angles, t1 + math.pi, half_opp), _window(angles, t1, half_same))
        else:                           # m1 coincides with p: it has no direction
            windows = (range(len(nb)),)
        seen = set()
        for rng in windows:
            for q in rng:
                if q in seen:
                    continue
                seen.add(q)
                _, r2, k2 = nb[q]
                if k2 == k1 or r2 < r1 or (r2 == r1 and k2 < k1):
                    continue
                if is_aligned(p, pts[k1], pts[k2], width, length, min_sep):
                    total += 1
    return total


class PairIndex:
    """Monuments around one point a, in distance bands sorted by angle, to count monuments aligned with a pair (a, b).

    For a monument at distance r from a and angle d off the line ab (or its
    extension behind a), the strip is at least |ab| r sin(d) / (|ab| + r)
    wide, so in a band with r >= R only sin(d) <= width (1/R + 1/|ab|) needs
    checking.
    """

    EDGES = [0.0] + [250.0 * 2 ** k for k in range(8)]          # 0, 250, 500, ... 32 km

    def __init__(self, a, field, width=WIDTH_M, length=LENGTH_M, min_sep=MIN_SEP_M):
        self.a, self.field = a, field
        self.width, self.length, self.min_sep = width, length, min_sep
        bands = [[] for _ in self.EDGES]
        for t, r, k in field.around(a[0], a[1], min_sep):
            bands[bisect.bisect_right(self.EDGES, r) - 1].append((t, k))
        self.bands = [(max(self.EDGES[i], min_sep), [t for t, _ in b], [k for _, k in b])
                      for i, b in enumerate(bands) if b]

    def count(self, b):
        a, w = self.a, self.width
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        if d < self.min_sep or d > self.length:
            return 0
        theta = _angle(b[0] - a[0], b[1] - a[1])
        pts = self.field.points
        total = 0
        for lo, angles, ks in self.bands:
            s = w * (1 / lo + 1 / d) if lo > 0 and d > 0 else math.inf
            if s >= 1:
                cand = range(len(ks))
            else:
                half = math.asin(s)
                cand = list(_window(angles, theta, half)) + list(_window(angles, theta + math.pi, half))
            for q in cand:
                if is_aligned(a, b, pts[ks[q]], w, self.length, self.min_sep):
                    total += 1
        return total


def count_pair_monuments_brute(points, mons, width=WIDTH_M, length=LENGTH_M, min_sep=MIN_SEP_M):
    """(two points and a monument, one point and two monuments) aligned triples, by trying all (for tests)."""
    two = sum(is_aligned(points[i], points[j], m, width, length, min_sep)
              for i in range(len(points)) for j in range(i + 1, len(points)) for m in mons)
    one = sum(is_aligned(p, mons[i], mons[j], width, length, min_sep)
              for p in points for i in range(len(mons)) for j in range(i + 1, len(mons)))
    return two, one


# --- bearings and ratios (T-M2b) ---------------------------------------------------------------

A_WGS84 = 6378137.0
E2_WGS84 = 6.69437999014e-3


def obliquity_deg(year):
    t = (year + 0.5 - 2000) / 100.0
    return 23.439291 - 0.0130042 * t


def solstice_azimuths(lat_deg, year):
    """Azimuths (degrees from true north) of sunrise at the June and December solstices."""
    eps = math.radians(obliquity_deg(year))
    phi, h = math.radians(lat_deg), math.radians(SUN_ALT_DEG)
    out = []
    for dec in (eps, -eps):
        c = (math.sin(dec) - math.sin(phi) * math.sin(h)) / (math.cos(phi) * math.cos(h))
        out.append(math.degrees(math.acos(max(-1.0, min(1.0, c)))))
    return out


def target_axes(lat_deg, year):
    """Axes (0-180 degrees) a pair's bearing is compared with: N-S, E-W, and solstice sunrise and sunset."""
    summer, winter = solstice_azimuths(lat_deg, year)
    return [0.0, 90.0, summer % 180, (360 - summer) % 180, winter % 180, (360 - winter) % 180]


def axis_bearing(lat1, lon1, lat2, lon2):
    """(axis 0-180 degrees from true north, distance m) between two WGS84 points, on the ellipsoid's local plane at their midpoint."""
    phi = math.radians((lat1 + lat2) / 2)
    s2 = math.sin(phi) ** 2
    nu = A_WGS84 / math.sqrt(1 - E2_WGS84 * s2)
    rho = A_WGS84 * (1 - E2_WGS84) / (1 - E2_WGS84 * s2) ** 1.5
    de = math.radians(lon2 - lon1) * nu * math.cos(phi)
    dn = math.radians(lat2 - lat1) * rho
    return math.degrees(math.atan2(de, dn)) % 180.0, math.hypot(de, dn)


def _axis_off(a, b):
    d = abs(a - b) % 180.0
    return min(d, 180.0 - d)


def sigma_m(precision_m):
    """1-sigma error of one coordinate for a location known to a square of side precision_m."""
    return (precision_m or MAX_PRECISION_M) / math.sqrt(12)


def season_hits(pts, pair_m=PAIR_M, tol=RATIO_TOL, bearing_tol=BEARING_TOL_DEG, resolvable=True):
    """(bearing hits, resolvable pairs, ratio hits, resolvable ratios) for points of one season.

    pts: [(e, n, lat, lon, sigma, year)]. Pair distances use the national grid
    (e, n); bearings use lat/lon.
    """
    n = len(pts)
    pairs = {}
    b_hits = b_n = 0
    btol = math.radians(bearing_tol)
    for i in range(n):
        for j in range(i + 1, n):
            pi_, pj = pts[i], pts[j]
            d = math.hypot(pj[0] - pi_[0], pj[1] - pi_[1])
            if d > pair_m or d == 0:
                continue
            sig = math.hypot(pi_[4], pj[4])
            pairs[(i, j)] = (d, sig)
            if resolvable and sig / d > btol:
                continue
            axis, _ = axis_bearing(pi_[2], pi_[3], pj[2], pj[3])
            b_n += 1
            lat = (pi_[2] + pj[2]) / 2
            if min(_axis_off(axis, t) for t in target_axes(lat, pi_[5])) <= bearing_tol:
                b_hits += 1
    r_hits = r_n = 0
    for i in range(n):
        for j in range(i + 1, n):
            if (i, j) not in pairs:
                continue
            for k in range(j + 1, n):
                if (i, k) not in pairs or (j, k) not in pairs:
                    continue
                sides = (pairs[(i, j)], pairs[(i, k)], pairs[(j, k)])
                for u in range(3):
                    for v in range(u + 1, 3):
                        (d1, s1), (d2, s2) = sorted((sides[u], sides[v]))
                        x = math.log(d2 / d1)
                        if x <= 0:
                            continue
                        if resolvable and math.hypot(s1 / d1, s2 / d2) > tol:
                            continue
                        r_n += 1
                        q = bisect.bisect_left(LOG_CONSTANTS, x)
                        near = min(abs(x - LOG_CONSTANTS[m]) for m in (q - 1, q) if 0 <= m < len(LOG_CONSTANTS))
                        if near <= tol:
                            r_hits += 1
    return b_hits, b_n, r_hits, r_n


def m2b_counts(points, **kw):
    """(bearing hits, ratio hits, resolvable pairs, resolvable ratios) over all seasons."""
    by_year = defaultdict(list)
    for p in points:
        if p[5] is not None:
            by_year[p[5]].append(p)
    tot = [0, 0, 0, 0]
    for year in sorted(by_year):
        bh, bn, rh, rn = season_hits(by_year[year], **kw)
        tot[0] += bh
        tot[1] += rh
        tot[2] += bn
        tot[3] += rn
    return tuple(tot)


# --- sample and random points ----------------------------------------------------------------------

def sample(bundle, in_gb=None, errors=None, max_precision=MAX_PRECISION_M):
    """[dict] one per split group: GB, located to max_precision, location errors left out (as proximity.py)."""
    bundle = Path(bundle)
    errors = proximity.location_errors() if errors is None else errors
    conn = sqlite3.connect(bundle / "index.sqlite")
    rows = conn.execute(
        "SELECT id, lat, lon, location_precision_m, date_found FROM formations "
        "WHERE country = 'GB' AND lat IS NOT NULL AND lon IS NOT NULL "
        "AND location_precision_m IS NOT NULL AND location_precision_m <= ?", (max_precision,)).fetchall()
    conn.close()
    group_of = {}
    gpath = bundle / "groups.csv"
    if gpath.exists():
        with gpath.open(newline="") as f:
            group_of = {r["formation_id"]: r["group_key"] for r in csv.DictReader(f)}
    best, left_out = {}, 0
    for fid, lat, lon, prec, found in rows:
        if fid in errors or (in_gb is not None and not in_gb(*osgrid.wgs84_to_en(lat, lon))):
            left_out += 1
            continue
        g = group_of.get(fid, fid)
        key = (prec, fid)
        if g not in best or key < best[g][0]:
            best[g] = (key, lat, lon, found)
    out = []
    for g, ((prec, fid), lat, lon, found) in sorted(best.items()):
        e, n = osgrid.wgs84_to_en(lat, lon)
        year = int(found[:4]) if found and found[:4].isdigit() else None
        decade = f"{found[:3]}0s" if year else "unknown"
        out.append({"group": g, "e": e, "n": n, "lat": lat, "lon": lon, "prec": prec, "year": year,
                    "decade": decade})
    return out, left_out


def band_of(road_m, bands=ROAD_BANDS):
    return bisect.bisect_left(bands, road_m)


class Pools:
    """Arable points per square (proximity.py's pools), each with its distance to the nearest public road."""

    def __init__(self, gb, arable=None, log=print):
        self.gb = gb
        self.arable = arable or proximity.Arable()
        self.points = {}        # square name -> [(x, y, road m, lat, lon)]
        self.cache = {}
        self.log = log

    def _square(self, name):
        if name not in self.cache:
            self.cache[name] = proximity.Square(name)
        return self.cache[name]

    def road(self, x, y):
        return self._square(proximity.square10(x, y)).distances(x, y)[0]

    def load(self, names):
        todo = [nm for nm in sorted(set(names)) if nm not in self.points]
        raw = {nm: self.arable.pool(nm, keep=self.gb) for nm in todo}
        proximity.build_spills({proximity.square10(x, y) for pts in raw.values() for x, y in pts})
        for nm, pts in raw.items():
            out = []
            for x, y in pts:
                lat, lon = osgrid.osgb36_to_wgs84(*osgrid.en_to_osgb36(x, y))
                out.append((x, y, self.road(x, y), lat, lon))
            self.points[nm] = out


def strata(rows, pools, match_roads=True, bands=ROAD_BANDS, min_band=MIN_BAND):
    """For each formation, the list of pool points its random stand-in is drawn from, and how many fell back."""
    names10 = {proximity.square10(r["e"], r["n"]) for r in rows}
    pools.load(names10)
    need100 = set()
    for r in rows:
        nm = proximity.square10(r["e"], r["n"])
        if not pools.points[nm]:
            need100.add(nm[:2])
        elif match_roads:
            b = band_of(r["road"], bands)
            if sum(1 for p in pools.points[nm] if band_of(p[2], bands) == b) < min_band:
                need100.add(nm[:2])
    pools.load(need100)
    out, fallback, unmatched = [], 0, []
    for k, r in enumerate(rows):
        nm = proximity.square10(r["e"], r["n"])
        choices = []
        for cand in (nm, nm[:2]):
            pts = pools.points.get(cand) or []
            if match_roads:
                b = band_of(r["road"], bands)
                pts = [p for p in pts if band_of(p[2], bands) == b]
            if len(pts) >= (min_band if match_roads else 1):
                choices = pts
                break
        if not choices:
            unmatched.append(k)
        elif cand != nm:
            fallback += 1
        out.append(choices)
    return out, fallback, unmatched


# --- the test -------------------------------------------------------------------------------------

_W = {}      # data shared with worker processes (fork)


def _pt(p):
    return p[0], p[1]


def _work_triples(chunk):
    draws, kw = _W["draws"], _W["kw"]
    return [(d, count_triples([_pt(p) for p in draws[d]], **kw)) for d in chunk]


def _work_point_monuments(chunk):
    field, kw = _W["field"], _W["kw"]
    return [(key, count_point_monuments(p, field, **kw)) for key, p in chunk]


def _work_pairs(i):
    """Counts, per draw, of monuments aligned with formation i's point and each later formation's point."""
    draws, field, kw = _W["draws"], _W["field"], _W["kw"]
    by_point = defaultdict(list)
    for d, pts in enumerate(draws):
        by_point[_pt(pts[i])].append(d)
    out = [0] * len(draws)
    for a, ds in by_point.items():
        idx = PairIndex(a, field, **kw)
        if not idx.bands:
            continue
        for d in ds:
            pts = draws[d]
            out[d] = sum(idx.count(_pt(pts[j])) for j in range(i + 1, len(pts)))
    return out


def _work_m2b(chunk):
    draws, kw = _W["draws"], _W["m2b_kw"]
    return [(d, m2b_counts(draws[d], **kw)) for d in chunk]


def _pool(workers):
    return multiprocessing.get_context("fork").Pool(workers) if workers > 1 else None


def _map(pool, fn, items):
    return pool.map(fn, items, chunksize=1) if pool else list(map(fn, items))


def _chunks(seq, k):
    seq = list(seq)
    size = max(1, len(seq) // k)
    return [seq[i:i + size] for i in range(0, len(seq), size)]


def _result(real, sims, effect, n, extra=None):
    base = statistics.median(sims)
    out = {"n": n, "real": real, "baseline": base, "mean": round(statistics.fmean(sims), 3),
           "ratio": round(real / base, 4) if base else (math.inf if real else math.nan),
           "meets_effect": int(base > 0 and real >= effect * base) if base else int(real > 0),
           "p": (1 + sum(1 for v in sims if v >= real)) / (1 + len(sims))}
    out.update(extra or {})
    return out


def run_all(bundle, draws=DRAWS, workers=None, width=WIDTH_M, length=LENGTH_M, min_sep=MIN_SEP_M,
            match_roads=True, resolvable=True, parts=("i", "ii", "m2b"), gb=None, pools=None,
            monument_points=None, jitter_m=None, log=print):
    """The three tests on one bundle. jitter_m (exploratory only) replaces the arable baseline with the
    real points each moved a random distance up to jitter_m in a random direction: it keeps where
    formations cluster, down to that distance, and asks whether alignments survive the move."""
    workers = workers or os.cpu_count() or 1
    gb = gb or proximity.GreatBritain()
    rows, left_out = sample(bundle, in_gb=gb)
    names = ("T-M2a(i)", "T-M2a(ii)", "T-M2b")
    if len(rows) < MIN_GROUPS:
        return {k: {"n": len(rows), "p": 1.0, "not_run": 1} for k in names}
    pools = pools or Pools(gb)
    pools.load({proximity.square10(r["e"], r["n"]) for r in rows})
    proximity.build_spills({proximity.square10(r["e"], r["n"]) for r in rows})
    for r in rows:
        r["road"] = pools.road(r["e"], r["n"])
    choices, fallback, unmatched = strata(rows, pools, match_roads=match_roads)
    rows = [r for k, r in enumerate(rows) if k not in set(unmatched)]
    choices = [c for k, c in enumerate(choices) if k not in set(unmatched)]
    log(f"alignments: {len(rows)} groups ({left_out} formations left out as location errors, "
        f"{fallback} drawn from their 100 km square, {len(unmatched)} unmatched)")
    if len(rows) < MIN_GROUPS:
        return {k: {"n": len(rows), "p": 1.0, "not_run": 1} for k in names}

    # every draw: one random stand-in per formation, keeping its season and location precision
    rng = random.Random(SEED)
    sig = [sigma_m(r["prec"]) for r in rows]
    real_pts = [(r["e"], r["n"], r["lat"], r["lon"], sig[k], r["year"]) for k, r in enumerate(rows)]
    all_draws = []
    for _ in range(draws):
        pts = []
        for k, c in enumerate(choices):
            if jitter_m:
                r, t = jitter_m * math.sqrt(rng.random()), rng.uniform(0, TWO_PI)
                x, y = rows[k]["e"] + r * math.cos(t), rows[k]["n"] + r * math.sin(t)
                lat, lon = osgrid.osgb36_to_wgs84(*osgrid.en_to_osgb36(x, y))
            else:
                x, y, _, lat, lon = rng.choice(c)
            pts.append((x, y, lat, lon, sig[k], rows[k]["year"]))
        all_draws.append(pts)
    kw = {"width": width, "length": length, "min_sep": min_sep}
    _W.update(draws=all_draws, kw=kw, m2b_kw={"resolvable": resolvable})
    extra = {"fallback": fallback, "unmatched": len(unmatched), "left_out": left_out}
    out = {}

    if "ii" in parts:
        mons = monument_points if monument_points is not None else [(e, n) for _, e, n in monuments_mod.load()]
        _W["field"] = MonumentField(mons, length)
    pool = _pool(workers)
    try:
        if "i" in parts:
            real = count_triples([_pt(p) for p in real_pts], **kw)
            sims = [0] * draws
            for res in _map(pool, _work_triples, _chunks(range(draws), workers * 4)):
                for d, v in res:
                    sims[d] = v
            out["T-M2a(i)"] = _result(real, sims, EFFECT["T-M2a(i)"], len(rows), extra)
            log(f"T-M2a(i) {out['T-M2a(i)']}")
        if "ii" in parts:
            field = _W["field"]
            # one formation, two monuments: a value per point, computed once
            keys = {_pt(p): p for p in real_pts}
            for pts in all_draws:
                for p in pts:
                    keys.setdefault(_pt(p), p)
            per_point = {}
            for res in _map(pool, _work_point_monuments, _chunks([(k, _pt(p)) for k, p in keys.items()],
                                                               workers * 8)):
                per_point.update(res)
            real_one = sum(per_point[_pt(p)] for p in real_pts)
            sims_one = [sum(per_point[_pt(p)] for p in pts) for pts in all_draws]
            # two formations, one monument
            real_two = 0
            for i in range(len(real_pts)):
                idx = PairIndex(_pt(real_pts[i]), field, **kw)
                real_two += sum(idx.count(_pt(real_pts[j])) for j in range(i + 1, len(real_pts)))
            sims_two = [0] * draws
            for col in _map(pool, _work_pairs, range(len(rows))):
                for d, v in enumerate(col):
                    sims_two[d] += v
            sims = [a + b for a, b in zip(sims_one, sims_two)]
            parts_ii = {"two_formations": real_two, "two_formations_baseline": statistics.median(sims_two),
                        "one_formation": real_one, "one_formation_baseline": statistics.median(sims_one),
                        "monuments": len(field.points)}
            out["T-M2a(ii)"] = _result(real_one + real_two, sims, EFFECT["T-M2a(ii)"], len(rows),
                                       dict(extra, **parts_ii))
            log(f"T-M2a(ii) {out['T-M2a(ii)']}")
        if "m2b" in parts:
            rb = m2b_counts(real_pts, resolvable=resolvable)
            sims_b = [None] * draws
            for res in _map(pool, _work_m2b, _chunks(range(draws), workers * 4)):
                for d, v in res:
                    sims_b[d] = v
            sims = [b + r for b, r, _, _ in sims_b]
            parts_b = {"bearing_hits": rb[0], "bearing_baseline": statistics.median(v[0] for v in sims_b),
                       "ratio_hits": rb[1], "ratio_baseline": statistics.median(v[1] for v in sims_b),
                       "bearing_pairs": rb[2], "ratios": rb[3],
                       "seasons": len({r["year"] for r in rows if r["year"] is not None})}
            out["T-M2b"] = _result(rb[0] + rb[1], sims, EFFECT["T-M2b"], len(rows), dict(extra, **parts_b))
            log(f"T-M2b {out['T-M2b']}")
    finally:
        if pool:
            pool.close()
            pool.join()
        _W.clear()
    return out


def run(bundle, test="T-M2a(i)", **kw):
    """Entry point in the form confirm.py expects, for one of the three tests."""
    part = {"T-M2a(i)": "i", "T-M2a(ii)": "ii", "T-M2b": "m2b"}[test]
    return run_all(bundle, parts=(part,), **kw)[test]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("bundle", type=Path)
    ap.add_argument("--draws", type=int, default=DRAWS)
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--parts", default="i,ii,m2b")
    ap.add_argument("--min-sep", type=float, default=MIN_SEP_M)
    ap.add_argument("--width", type=float, default=WIDTH_M)
    ap.add_argument("--no-road-match", action="store_true")
    ap.add_argument("--no-resolvable", action="store_true")
    ap.add_argument("--jitter-m", type=float, default=None, help="exploratory: baseline of the real points moved")
    a = ap.parse_args()
    res = run_all(a.bundle, draws=a.draws, workers=a.workers, parts=tuple(a.parts.split(",")),
                  min_sep=a.min_sep, width=a.width, match_roads=not a.no_road_match,
                  resolvable=not a.no_resolvable, jitter_m=a.jitter_m)
    for name, r in res.items():
        print(name, r)
