"""Nearest distance from a point to lines and polygon edges, in metres.

Segments are bucketed into square cells; a query searches rings of cells
outwards and stops once no cell further out could hold anything nearer.
Coordinates are British National Grid metres.

    grid = SegmentGrid(cell=250)
    grid.add_line([(x0, y0), (x1, y1), ...], tag="A Road")
    d, tag = grid.nearest(x, y, cap=3000)        # (inf, None) if nothing within cap

Polygons answer "inside?" by ray crossing (even-odd over all their rings).
"""

import math


def seg_dist(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy
    if L2 == 0:
        return math.hypot(px - x0, py - y0)
    t = max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / L2))
    return math.hypot(px - (x0 + t * dx), py - (y0 + t * dy))


class SegmentGrid:
    def __init__(self, cell=250.0):
        self.cell = cell
        self.cells = {}
        self.n = 0
        self.bounds = None     # (min i, min j, max i, max j) of occupied cells

    def _key(self, x, y):
        return int(math.floor(x / self.cell)), int(math.floor(y / self.cell))

    def add_segment(self, x0, y0, x1, y1, tag=None):
        c = self.cell
        i0, i1 = sorted((int(math.floor(x0 / c)), int(math.floor(x1 / c))))
        j0, j1 = sorted((int(math.floor(y0 / c)), int(math.floor(y1 / c))))
        seg = (x0, y0, x1, y1, tag)
        b = self.bounds
        self.bounds = (i0, j0, i1, j1) if b is None else (min(b[0], i0), min(b[1], j0), max(b[2], i1), max(b[3], j1))
        for i in range(i0, i1 + 1):           # every cell of the segment's box: simple, and
            for j in range(j0, j1 + 1):       # segments are short next to the cell size
                self.cells.setdefault((i, j), []).append(seg)
        self.n += 1

    def add_line(self, points, tag=None):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            self.add_segment(x0, y0, x1, y1, tag)
        if len(points) == 1:
            x, y = points[0]
            self.add_segment(x, y, x, y, tag)

    def _ring(self, ci, cj, k):
        """Cell keys at Chebyshev distance k from (ci, cj)."""
        if k == 0:
            yield ci, cj
            return
        for i in range(ci - k, ci + k + 1):
            yield i, cj - k
            yield i, cj + k
        for j in range(cj - k + 1, cj + k):
            yield ci - k, j
            yield ci + k, j

    def nearest(self, x, y, cap=math.inf, accept=None):
        """(distance, tag) of the nearest segment (whose tag passes accept) within cap; else (inf, None)."""
        if not self.cells:
            return math.inf, None
        ci, cj = self._key(x, y)
        i0, j0, i1, j1 = self.bounds
        reach = max(abs(i0 - ci), abs(i1 - ci), abs(j0 - cj), abs(j1 - cj))   # no cells beyond this ring
        best, best_tag, seen = math.inf, None, set()
        for k in range(reach + 1):
            floor = max(0, k - 1) * self.cell      # nothing in ring k is nearer than this
            if floor >= best or floor > cap:
                break
            for key in self._ring(ci, cj, k):
                for seg in self.cells.get(key, ()):
                    if id(seg) in seen:
                        continue
                    seen.add(id(seg))
                    if accept is not None and not accept(seg[4]):
                        continue
                    d = seg_dist(x, y, seg[0], seg[1], seg[2], seg[3])
                    if d < best:
                        best, best_tag = d, seg[4]
        return (best, best_tag) if best <= cap else (math.inf, None)


def inside(rings, x, y):
    """Even-odd test over closed rings [[(x, y), ...], ...] (first point may repeat at the end)."""
    hit = False
    for ring in rings:
        n = len(ring)
        if n < 3:
            continue
        for k in range(n):
            x0, y0 = ring[k]
            x1, y1 = ring[(k + 1) % n]
            if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
                hit = not hit
    return hit


class Polygon:
    """A polygon with holes, its edges bucketed in horizontal bands for a fast inside test (even-odd)."""

    def __init__(self, rings, band=200.0):
        xs = [x for r in rings for x, _ in r]
        ys = [y for r in rings for _, y in r]
        self.box = (min(xs), min(ys), max(xs), max(ys))
        self.band = band
        self.bands = {}
        for r in rings:
            n = len(r)
            for k in range(n):
                (x0, y0), (x1, y1) = r[k], r[(k + 1) % n]
                if y0 == y1:
                    continue
                lo, hi = (y0, y1) if y0 < y1 else (y1, y0)
                for b in range(int((lo - self.box[1]) // band), int((hi - self.box[1]) // band) + 1):
                    self.bands.setdefault(b, []).append((x0, y0, x1, y1))

    def contains(self, x, y):
        x0b, y0b, x1b, y1b = self.box
        if not (x0b <= x <= x1b and y0b <= y <= y1b):
            return False
        hit = False
        for x0, y0, x1, y1 in self.bands.get(int((y - y0b) // self.band), ()):
            if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
                hit = not hit
        return hit
