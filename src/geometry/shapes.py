"""Formation geometry: the shapes a formation is made of, in metres.

The file format is described in docs/analysis.md. A design is a dict with a
list of shapes, each a dict:

    circle   {cx, cy, r}                      filled disc
    ring     {cx, cy, r_in, r_out}            annulus
    arc      {cx, cy, r_in, r_out, a0, a1}    annular sector, degrees anticlockwise from +x
    path     {points: [[x, y], ...], width}   straight segments of a given width
    polygon  {points: [[x, y], ...]}          closed area; optional mids: [null or [x, y], ...], one
                                              per edge, a point midway along a curved edge (a circular
                                              arc from point i to point i + 1 through mids[i])

plus optional "fill" ("flat" or "standing"), "err" (1-sigma metres) and "id".

    python3 src/geometry/shapes.py data/geometry/<id>.json ...   # writes <id>.svg beside each
"""

import json
import math
import sys
from pathlib import Path

TYPES = {
    "circle": ("cx", "cy", "r"),
    "ring": ("cx", "cy", "r_in", "r_out"),
    "arc": ("cx", "cy", "r_in", "r_out", "a0", "a1"),
    "path": ("points", "width"),
    "polygon": ("points",),
}
FILLS = ("flat", "standing")
DEFAULT_ERR_M = 0.5


def load(path):
    design = json.loads(Path(path).read_text())
    validate(design)
    return design


def validate(design):
    shapes = design.get("shapes")
    if not isinstance(shapes, list) or not shapes:
        raise ValueError("design has no shapes")
    for i, s in enumerate(shapes):
        where = f"shape {i} ({s.get('id', s.get('type'))})"
        if s.get("type") not in TYPES:
            raise ValueError(f"{where}: unknown type {s.get('type')!r}")
        missing = [k for k in TYPES[s["type"]] if k not in s]
        if missing:
            raise ValueError(f"{where}: missing {', '.join(missing)}")
        if s.get("fill", "flat") not in FILLS:
            raise ValueError(f"{where}: fill must be one of {FILLS}")
        if s["type"] in ("ring", "arc") and not 0 <= s["r_in"] < s["r_out"]:
            raise ValueError(f"{where}: need 0 <= r_in < r_out")
        if s["type"] == "circle" and s["r"] <= 0:
            raise ValueError(f"{where}: need r > 0")
        if s["type"] == "path" and (len(s["points"]) < 2 or s["width"] <= 0):
            raise ValueError(f"{where}: a path needs 2+ points and width > 0")
        if s["type"] == "polygon" and len(s["points"]) < 3 and not (
                len(s["points"]) == 2 and len(s.get("mids") or []) == 2 and any(m is not None for m in s["mids"])):
            raise ValueError(f"{where}: a polygon needs 3+ points (or 2 with a curved edge: a lens or a segment)")
        if s["type"] == "polygon" and "mids" in s:
            mids = s["mids"]
            if not isinstance(mids, list) or len(mids) != len(s["points"]):
                raise ValueError(f"{where}: mids needs one entry (null or [x, y]) per edge")
            if any(m is not None and (not isinstance(m, list) or len(m) != 2) for m in mids):
                raise ValueError(f"{where}: each of mids is null or [x, y]")


def err(shape, design):
    return shape.get("err", design.get("err_m", DEFAULT_ERR_M))


def fill(shape):
    return shape.get("fill", "flat")


def sweep(shape):
    """An arc's angular length in degrees, in (0, 360]."""
    d = (shape["a1"] - shape["a0"]) % 360
    return d or 360.0


def centroid(shape):
    """A point that any rotation or reflection of the design carries with the shape."""
    t = shape["type"]
    if t in ("circle", "ring"):
        return shape["cx"], shape["cy"]
    if t == "arc":
        if sweep(shape) >= 360:
            return shape["cx"], shape["cy"]
        a = math.radians(shape["a0"] + sweep(shape) / 2)
        r = (shape["r_in"] + shape["r_out"]) / 2
        return shape["cx"] + r * math.cos(a), shape["cy"] + r * math.sin(a)
    pts = shape["points"]
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def circle_through(p, m, q):
    """(cx, cy, r) of the circle through three points, or None when they are (nearly) in line."""
    ax, ay = p
    bx, by = m
    cx, cy = q
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    span = max(math.hypot(cx - ax, cy - ay), 1e-12)
    if abs(d) < 1e-9 * span * span:
        return None
    a2, b2, c2 = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy
    ux = (a2 * (by - cy) + b2 * (cy - ay) + c2 * (ay - by)) / d
    uy = (a2 * (cx - bx) + b2 * (ax - cx) + c2 * (bx - ax)) / d
    return ux, uy, math.hypot(ax - ux, ay - uy)


def edge_points(p, m, q, step):
    """Points from p towards q (q itself left out): straight, or along the arc through m."""
    c = circle_through(p, m, q) if m is not None else None
    if c is None:
        n = max(1, int(math.ceil(math.hypot(q[0] - p[0], q[1] - p[1]) / step)))
        return [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n)]
    cx, cy, r = c
    a0 = math.atan2(p[1] - cy, p[0] - cx)
    am = (math.atan2(m[1] - cy, m[0] - cx) - a0) % (2 * math.pi)
    a1 = (math.atan2(q[1] - cy, q[0] - cx) - a0) % (2 * math.pi)
    sw = a1 if am <= a1 else a1 - 2 * math.pi          # the way round that passes m
    n = max(2, int(math.ceil(abs(sw) * r / step)))
    return [(cx + r * math.cos(a0 + sw * k / n), cy + r * math.sin(a0 + sw * k / n)) for k in range(n)]


def outline(shape, step):
    """A polygon's boundary as points about step apart, curved edges followed (the closing point left out)."""
    pts = shape["points"]
    mids = shape.get("mids") or [None] * len(pts)
    out = []
    for i, p in enumerate(pts):
        out += edge_points(p, mids[i], pts[(i + 1) % len(pts)], step)
    return out


def outer_radius(shape):
    return shape.get("r", shape.get("r_out", 0.0))


def arc_reach(shape, point):
    """Largest distance from point to an arc (annular sector). Distance is convex, so it is largest at a
    corner of the sector or on its outer edge, where it peaks at the angle pointing away from point."""
    cx, cy, r_in, r_out = shape["cx"], shape["cy"], shape["r_in"], shape["r_out"]
    a0, sw = shape["a0"], sweep(shape)

    def at(r, deg):
        a = math.radians(deg)
        return math.hypot(cx + r * math.cos(a) - point[0], cy + r * math.sin(a) - point[1])
    far = max(at(r, a) for r in (r_in, r_out) for a in (a0, a0 + sw))
    away = math.degrees(math.atan2(cy - point[1], cx - point[0]))
    if (away - a0) % 360 <= sw:
        far = max(far, math.hypot(cx - point[0], cy - point[1]) + r_out)
    return far


def measured(design):
    """The design as the photo showed it: an idealised trace's measured layer, otherwise the design.

    An idealised trace (one with a design["idealised"] record) has symmetry, shared radii and exact
    copies put into its shapes (src/geometry/vectorise.py); design["measured"] keeps the trace from
    before that. Raises ValueError for an idealised trace without its measured layer.

    Even the measured layer is not free of assumptions: the perspective correction treats the outer
    ring as a circle, and the vectoriser makes it round before tracing (round_up). Roundness, angles
    and anything else a one-way stretch changes are not measured by either layer
    (docs/vectoriser-review-2026-12.md, 2.2 and 2.5).
    """
    if not design.get("idealised"):
        return design
    layer = design.get("measured")
    if not layer or not layer.get("shapes"):
        raise ValueError("idealised trace without its measured layer")
    return dict(design, shapes=layer["shapes"])


def extent(design, centre=(0.0, 0.0)):
    """Largest distance from centre to any part of the design."""
    cx, cy = centre
    far = 0.0
    for s in design["shapes"]:
        if s["type"] == "arc":
            far = max(far, arc_reach(s, centre))
        elif s["type"] in ("circle", "ring"):
            far = max(far, math.hypot(s["cx"] - cx, s["cy"] - cy) + outer_radius(s))
        else:
            pad = s.get("width", 0) / 2
            pts = outline(s, 0.25) if s.get("mids") else s["points"]
            far = max(far, max(math.hypot(x - cx, y - cy) for x, y in pts) + pad)
    return far


def _reach(shape, u, v):
    """How far a shape goes in the direction of the unit vector (u, v), measured from the origin."""
    if shape["type"] in ("circle", "ring"):
        return shape["cx"] * u + shape["cy"] * v + outer_radius(shape)
    if shape["type"] == "arc":
        mid, a0, sw = shape["cx"] * u + shape["cy"] * v, shape["a0"], sweep(shape)
        way = math.degrees(math.atan2(v, u))
        if (way - a0) % 360 <= sw:
            return mid + shape["r_out"]
        return mid + max(r * math.cos(math.radians(way - a)) for r in (shape["r_in"], shape["r_out"]) for a in (a0, a0 + sw))
    pts = outline(shape, 0.25) if shape.get("mids") else shape["points"]
    return max(x * u + y * v for x, y in pts) + shape.get("width", 0) / 2


def across(design):
    """The design's greatest width, whichever way it lies: a round design's diameter, a long one's length.

    Unlike twice the extent it does not depend on where the origin is, so a ring drawn a little off it is not
    read too wide. Only flattened crop counts: a standing strip run on past the edge is lost in the standing
    crop there, and widens nothing (CC-2022-GB-0012). Looked for in every direction, a degree apart (short by
    less than 1 part in 25,000)."""
    flat = [s for s in design["shapes"] if fill(s) != "standing"] or design["shapes"]
    ways = [(math.cos(math.radians(d)), math.sin(math.radians(d))) for d in range(180)]
    return max(max(_reach(s, u, v) for s in flat) + max(_reach(s, -u, -v) for s in flat) for u, v in ways)


def transform(shape, m, origin):
    """Apply the orthogonal 2x2 matrix m about origin to a shape (rotation or reflection)."""
    (a, b), (c, d) = m
    ox, oy = origin

    def pt(x, y):
        x, y = x - ox, y - oy
        return [ox + a * x + b * y, oy + c * x + d * y]

    out = dict(shape)
    if "cx" in shape:
        out["cx"], out["cy"] = pt(shape["cx"], shape["cy"])
    if "points" in shape:
        out["points"] = [pt(x, y) for x, y in shape["points"]]
    if shape.get("mids"):
        out["mids"] = [None if q is None else pt(*q) for q in shape["mids"]]
    if shape["type"] == "arc":
        def ang(deg):
            r = math.radians(deg)
            u, v = math.cos(r), math.sin(r)
            return math.degrees(math.atan2(c * u + d * v, a * u + b * v)) % 360

        a0, a1 = ang(shape["a0"]), ang(shape["a0"] + sweep(shape))
        if a * d - b * c < 0:          # a reflection reverses direction
            a0, a1 = a1, a0
        out["a0"], out["a1"] = a0, a0 + ((a1 - a0) % 360 or 360)
    return out


LENGTHS = ("cx", "cy", "r", "r_in", "r_out", "width", "err")


def scaled(design, k):
    """A copy of a design with every length times k, about its origin: the shapes, the tramlines, the
    measured shapes behind an idealised design, the idealised centre and the position error."""
    def shape(s):
        out = dict(s)
        for key in LENGTHS:
            if key in s:
                out[key] = round(s[key] * k, 3)
        if "points" in s:
            out["points"] = [[round(x * k, 3), round(y * k, 3)] for x, y in s["points"]]
        if s.get("mids"):
            out["mids"] = [None if q is None else [round(q[0] * k, 3), round(q[1] * k, 3)] for q in s["mids"]]
        return out
    out = dict(design)
    out["shapes"] = [shape(s) for s in design["shapes"]]
    out["tramlines"] = [shape(s) for s in design.get("tramlines", [])]
    if design.get("measured"):
        out["measured"] = dict(design["measured"], shapes=[shape(s) for s in design["measured"]["shapes"]])
    if design.get("idealised") and design["idealised"].get("centre"):
        out["idealised"] = dict(design["idealised"], centre=[round(v * k, 3) for v in design["idealised"]["centre"]])
    if "err_m" in design:
        out["err_m"] = round(design["err_m"] * k, 2)
    return out


def rotation(theta_deg):
    t = math.radians(theta_deg)
    return ((math.cos(t), -math.sin(t)), (math.sin(t), math.cos(t)))


def reflection(axis_deg):
    """Reflection across a line through the origin at axis_deg from +x."""
    t = math.radians(2 * axis_deg)
    return ((math.cos(t), math.sin(t)), (math.sin(t), -math.cos(t)))


def sample(shape, step):
    """Points along a path's centre line or a polygon's boundary, about step apart."""
    if shape["type"] == "polygon" and shape.get("mids"):
        return outline(shape, step)
    pts = shape["points"]
    if shape["type"] == "polygon":
        pts = pts + [pts[0]]
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.ceil(math.hypot(x1 - x0, y1 - y0) / step)))
        out += [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n) for k in range(n)]
    if shape["type"] == "path":
        out.append(tuple(pts[-1]))
    return out


# --- SVG, for viewing and review -------------------------------------------------

# The colours of mowedbymartians.com (site/public/index.html, its :root), used wherever a vector is drawn:
# the review editor (review_page.html, kept the same by a test) and the SVG here.
PALETTE = {"paper": "#f4eedd", "field": "#ebe3cc", "ink": "#1d2b4f", "red": "#c2412d", "muted": "#5c6782"}
COLOURS = {"page": PALETTE["paper"],        # around the formation
           "field": PALETTE["field"],       # standing crop
           "standing": PALETTE["field"],
           "flat": PALETTE["ink"],          # flattened crop
           "faint": PALETTE["muted"],       # a shape the photo shows only faintly
           "tram": PALETTE["red"]}          # wheel tracks, drawn dashed
TRAM_WIDTH_M = 0.4


def _arc_d(s):
    sw = sweep(s)
    if sw >= 360:
        return _ring_d(s)
    a0, a1 = math.radians(s["a0"]), math.radians(s["a0"] + sw)
    big = 1 if sw > 180 else 0
    cx, cy, ri, ro = s["cx"], s["cy"], s["r_in"], s["r_out"]

    def p(r, a):
        return f"{cx + r * math.cos(a):.3f},{-(cy + r * math.sin(a)):.3f}"

    # y is flipped in SVG, so anticlockwise in the design is sweep-flag 0
    return (f"M{p(ro, a0)} A{ro},{ro} 0 {big} 0 {p(ro, a1)} "
            f"L{p(ri, a1)} A{ri},{ri} 0 {big} 1 {p(ri, a0)} Z")


def _ring_d(s):
    cx, cy = s["cx"], -s["cy"]
    d = ""
    for r in (s["r_out"], s["r_in"]):
        if r > 0:
            d += f"M{cx - r:.3f},{cy:.3f} a{r},{r} 0 1 0 {2 * r},0 a{r},{r} 0 1 0 {-2 * r},0 "
    return d


def _polygon_d(s):
    """SVG path of a polygon with curved edges (y flipped)."""
    pts, mids = s["points"], s["mids"]
    d = f"M{pts[0][0]:.3f},{-pts[0][1]:.3f} "
    for i, p in enumerate(pts):
        q, m = pts[(i + 1) % len(pts)], mids[i]
        c = circle_through(p, m, q) if m is not None else None
        if c is None:
            d += f"L{q[0]:.3f},{-q[1]:.3f} "
            continue
        cx, cy, r = c
        a0 = math.atan2(p[1] - cy, p[0] - cx)
        am = (math.atan2(m[1] - cy, m[0] - cx) - a0) % (2 * math.pi)
        a1 = (math.atan2(q[1] - cy, q[0] - cx) - a0) % (2 * math.pi)
        anticlockwise = am <= a1
        sw = a1 if anticlockwise else 2 * math.pi - a1
        # y is flipped in SVG, so anticlockwise in the design is sweep-flag 0
        d += f"A{r:.3f},{r:.3f} 0 {1 if sw > math.pi else 0} {0 if anticlockwise else 1} {q[0]:.3f},{-q[1]:.3f} "
    return d + "Z"


def to_svg(design, px=800, colours=None):
    """The design as SVG, 1 unit = 1 m, y up. colours overrides COLOURS (field, flat, standing)."""
    colours = {**COLOURS, **(colours or {})}
    far = extent(design) * 1.05 or 1.0
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px}" '
           f'viewBox="{-far:.3f} {-far:.3f} {2 * far:.3f} {2 * far:.3f}">',
           f'<rect x="{-far}" y="{-far}" width="{2 * far}" height="{2 * far}" fill="{colours["field"]}"/>']
    for s in design["shapes"]:
        colour = colours["faint"] if s.get("seen") == "faint" and fill(s) == "flat" else colours[fill(s)]
        t = s["type"]
        if t == "circle":
            out.append(f'<circle cx="{s["cx"]}" cy="{-s["cy"]}" r="{s["r"]}" fill="{colour}"/>')
        elif t == "ring":
            out.append(f'<path d="{_ring_d(s)}" fill="{colour}" fill-rule="evenodd"/>')
        elif t == "arc":
            out.append(f'<path d="{_arc_d(s)}" fill="{colour}" fill-rule="evenodd"/>')
        elif t == "polygon" and s.get("mids"):
            out.append(f'<path d="{_polygon_d(s)}" fill="{colour}"/>')
        elif t == "polygon":
            pts = " ".join(f"{x},{-y}" for x, y in s["points"])
            out.append(f'<polygon points="{pts}" fill="{colour}"/>')
        else:
            pts = " ".join(f"{x},{-y}" for x, y in s["points"])
            out.append(f'<polyline points="{pts}" fill="none" stroke="{colour}" '
                       f'stroke-width="{s["width"]}" stroke-linecap="round" stroke-linejoin="round"/>')
    for t in design.get("tramlines", []):
        pts = " ".join(f"{x},{-y}" for x, y in t["points"])
        out.append(f'<polyline points="{pts}" fill="none" stroke="{colours["tram"]}" stroke-width="{TRAM_WIDTH_M}" '
                   f'stroke-dasharray="{4 * TRAM_WIDTH_M} {3 * TRAM_WIDTH_M}"/>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        p = Path(arg)
        p.with_suffix(".svg").write_text(to_svg(load(p)))
        print(p.with_suffix(".svg"))
