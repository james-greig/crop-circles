"""Flattened area and boundary length of a design, by scanlines.

Each shape is reduced to discs, annuli and polygons. Every horizontal line
across the design is cut into intervals of flattened crop, painting the
shapes in order: a flat shape adds its intervals, a standing one removes
them. The area is the sum of interval lengths times the line spacing.

The boundary between flattened and standing crop is measured with Crofton's
formula: the number of times lines cross the boundary, averaged over several
line directions. This is exact for circles and within about 1% for polygons
with 8 directions.
"""

import math

from geometry.shapes import fill, outline, rotation, sweep


def primitives(design):
    """[(fill, kind, data)], kind in disc (cx, cy, r), annulus (cx, cy, r_in, r_out), poly [pts]."""
    out = []
    for s in design["shapes"]:
        f, t = fill(s), s["type"]
        if t == "circle":
            out.append((f, "disc", (s["cx"], s["cy"], s["r"])))
        elif t == "ring" or (t == "arc" and sweep(s) >= 360):
            out.append((f, "annulus", (s["cx"], s["cy"], s["r_in"], s["r_out"])))
        elif t == "arc":
            n = max(4, int(sweep(s) / 2))
            angles = [math.radians(s["a0"] + sweep(s) * k / n) for k in range(n + 1)]
            outer = [(s["cx"] + s["r_out"] * math.cos(a), s["cy"] + s["r_out"] * math.sin(a)) for a in angles]
            inner = [(s["cx"] + s["r_in"] * math.cos(a), s["cy"] + s["r_in"] * math.sin(a)) for a in angles]
            out.append((f, "poly", outer + inner[::-1]))
        elif t == "polygon" and s.get("mids"):
            out.append((f, "poly", outline(s, 0.1)))
        elif t == "polygon":
            out.append((f, "poly", [tuple(p) for p in s["points"]]))
        else:  # path: a quad per segment and a disc at every vertex (round joins and ends)
            h = s["width"] / 2
            pts = s["points"]
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                L = math.hypot(x1 - x0, y1 - y0)
                if L == 0:
                    continue
                nx, ny = -(y1 - y0) / L * h, (x1 - x0) / L * h
                out.append((f, "poly", [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                                        (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]))
            out += [(f, "disc", (x, y, h)) for x, y in pts]
    return out


def _rotate(prims, theta_deg):
    (a, b), (c, d) = rotation(theta_deg)

    def pt(x, y):
        return a * x + b * y, c * x + d * y

    out = []
    for f, kind, data in prims:
        if kind == "poly":
            out.append((f, kind, [pt(x, y) for x, y in data]))
        else:
            x, y = pt(data[0], data[1])
            out.append((f, kind, (x, y) + tuple(data[2:])))
    return out


def _intervals(kind, data, y):
    if kind == "disc":
        cx, cy, r = data
        dy = y - cy
        if abs(dy) >= r:
            return []
        h = math.sqrt(r * r - dy * dy)
        return [(cx - h, cx + h)]
    if kind == "annulus":
        cx, cy, ri, ro = data
        outer = _intervals("disc", (cx, cy, ro), y)
        return _subtract(outer, _intervals("disc", (cx, cy, ri), y)) if ri > 0 else outer
    xs = []
    pts = data
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        if (y0 <= y < y1) or (y1 <= y < y0):
            xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    xs.sort()
    return [(xs[i], xs[i + 1]) for i in range(0, len(xs) - 1, 2)]


def _union(a, b):
    out = []
    for lo, hi in sorted(a + b):
        if out and lo <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], hi))
        else:
            out.append((lo, hi))
    return out


def _subtract(a, b):
    out = []
    for lo, hi in a:
        pieces = [(lo, hi)]
        for blo, bhi in b:
            nxt = []
            for plo, phi in pieces:
                if bhi <= plo or blo >= phi:
                    nxt.append((plo, phi))
                    continue
                if plo < blo:
                    nxt.append((plo, blo))
                if bhi < phi:
                    nxt.append((bhi, phi))
            pieces = nxt
        out += pieces
    return out


def _bounds(prims):
    ys = []
    for _, kind, data in prims:
        if kind == "poly":
            ys += [p[1] for p in data]
        else:
            r = data[-1]
            ys += [data[1] - r, data[1] + r]
    return min(ys), max(ys)


def _scan(prims, rows):
    """(area, boundary crossings x line spacing) for horizontal lines."""
    lo, hi = _bounds(prims)
    dy = (hi - lo) / rows
    area = crossings = 0.0
    for i in range(rows):
        y = lo + (i + 0.5) * dy
        row = []
        for f, kind, data in prims:
            iv = _intervals(kind, data, y)
            if iv:
                row = _union(row, iv) if f == "flat" else _subtract(row, iv)
        area += sum(b - a for a, b in row) * dy
        crossings += 2 * len(row) * dy
    return area, crossings


def measure(design, rows=800, directions=8):
    """{flattened_area_m2, boundary_m}: scanline area and Crofton boundary length."""
    prims = primitives(design)
    area, _ = _scan(prims, rows)
    total = 0.0
    for k in range(directions):
        total += _scan(_rotate(prims, 180 * k / directions), max(200, rows // 2))[1]
    return {"flattened_area_m2": area, "boundary_m": math.pi / 2 * total / directions}
