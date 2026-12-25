"""True designs for the benchmark: each one known exactly, in metres, in the shape format of docs/analysis.md.

A case is {name, family, design, probes, build, tags}:
  design  the shapes as laid out (the truth), centred on the outer ring's centre, +y north
  probes  the features a measuring instrument must not lose, invent or alter, each
            {"name", "kind": "region", "x", "y", "r", "want": "flat" | "standing"}: a disc of radius r
                must come out flattened or standing;
            {"name", "kind": "radius", "x", "y", "r"}: a circular edge of radius r about (x, y) must be
                measured at its own radius, not made equal to its neighbours';
            {"name", "kind": "round", "pct"}: the outer ring is pct% out of round as built, and must be
                measured so
  build   a 2x2 matrix applied to the laid-out design on the ground (an out-of-round build), or None
  tags    what the case tests: "symmetric", "asymmetric", "encoded", "imperfect", "unsupported", ...
  thin    thin_widths() only: the thin features measured one by one (run.thin_features), each {"shape": its
          place in the design's shapes, "width": metres as laid out, "line": a straight path's two ends}

  planted departures() only: what departs from its circle or line, and by how much, for passmarks.departures:
            {"name", "kind": "wave", "x", "y", "r", "fold", "amp", "deg"}: an edge r + amp cos(fold (a - deg));
            {"name", "kind": "bow", "line": its two ends, "t0", "t1", "amp"}: a path whose middle lies amp to the
                left of its chord, a parabola, read from t0 to t1 of its length
  marked  empty_fields() only: the circle (cx, cy, r) the photo is marked with, as if a formation were there

library() is the suite. The rest are kept apart from it (run.py all --set thin, departures, empty), so that the
suite's cases, medians and seeds, and the other benches that read library(), stay as they were. The pairs of the
neutrality test are in twins.py.

Every design is made here, from fixed numbers: no photo or trace of a real formation is used, so the
benchmark cannot weaken the sealed holdout (docs/analysis.md).
"""

import math
import random

PHI = (1 + 5 ** 0.5) / 2


def polar(r, deg, c=(0.0, 0.0)):
    return (c[0] + r * math.cos(math.radians(deg)), c[1] + r * math.sin(math.radians(deg)))


def circle(x, y, r, fill="flat"):
    return {"type": "circle", "cx": round(x, 4), "cy": round(y, 4), "r": round(r, 4), "fill": fill}


def ring(r_in, r_out, x=0.0, y=0.0, fill="flat"):
    return {"type": "ring", "cx": x, "cy": y, "r_in": r_in, "r_out": r_out, "fill": fill}


def arc(r_in, r_out, a0, a1, x=0.0, y=0.0, fill="flat"):
    return {"type": "arc", "cx": x, "cy": y, "r_in": r_in, "r_out": r_out, "a0": a0 % 360, "a1": a1 % 360,
            "fill": fill}


def path(points, width):
    return {"type": "path", "points": [[round(x, 4), round(y, 4)] for x, y in points], "width": width,
            "fill": "flat"}


def polygon(points, fill="flat"):
    return {"type": "polygon", "points": [[round(x, 4), round(y, 4)] for x, y in points], "fill": fill}


def region(name, x, y, r, want="flat"):
    return {"name": name, "kind": "region", "x": round(x, 4), "y": round(y, 4), "r": r, "want": want}


def radius(name, x, y, r):
    return {"name": name, "kind": "radius", "x": round(x, 4), "y": round(y, 4), "r": r}


def case(name, family, shapes, probes=(), build=None, tags=()):
    return {"name": name, "family": family, "design": {"units": "m", "shapes": shapes}, "probes": list(probes),
            "build": build, "tags": list(tags)}


OUTER = (29.0, 30.0)          # the usual outer ring: 1 m wide, 60 m across


def _discs(n, r_place, r_disc, skip=(), sizes=None, moves=None, turn=0.0):
    out = []
    for k in range(n):
        if k in skip:
            continue
        deg = turn + 360 * k / n + (moves or {}).get(k, 0.0)
        out.append(circle(*polar(r_place, deg), (sizes or {}).get(k, r_disc)))
    return out


def library():
    """The cases. Shapes are drawn in order and a ring's hole is drawn as standing crop (as the vectoriser
    paints), so a ring comes before anything inside it."""
    cases = []

    # -- symmetric references: what the vectoriser was built for
    for n in (5, 6, 8):
        cases.append(case(f"ring_{n}_discs", "ring and discs",
                          [ring(*OUTER)] + _discs(n, 18.0, 4.0) + [circle(0, 0, 5.0)],
                          [radius("centre disc", 0, 0, 5.0), radius("disc 0", *polar(18.0, 0), 4.0)],
                          tags=["symmetric"]))

    # -- deliberate asymmetries: each must survive
    cases.append(case("extra_disc", "ring and discs",
                      [ring(*OUTER)] + _discs(5, 18.0, 4.0) + [circle(*polar(10.0, 100), 1.5)],
                      [region("extra disc", *polar(10.0, 100), 1.5, "flat"),
                       region("no copy of it", *polar(10.0, 172), 1.5, "standing")],
                      tags=["asymmetric"]))
    cases.append(case("missing_disc", "ring and discs",
                      [ring(*OUTER)] + _discs(6, 18.0, 4.0, skip={5}),
                      [region("empty place", *polar(18.0, 300), 4.0, "standing")],
                      tags=["asymmetric"]))
    cases.append(case("small_disc", "ring and discs",
                      [ring(*OUTER)] + _discs(6, 18.0, 4.0, sizes={0: 3.2}),
                      [radius("small disc", *polar(18.0, 0), 3.2), radius("full disc", *polar(18.0, 60), 4.0)],
                      tags=["asymmetric"]))
    cases.append(case("moved_disc", "ring and discs",
                      [ring(*OUTER)] + _discs(6, 18.0, 4.0, moves={0: math.degrees(1.0 / 18.0)}),
                      [radius("moved disc", *polar(18.0, math.degrees(1.0 / 18.0)), 4.0)],
                      tags=["asymmetric"]))
    bits = [1, 0, 1, 1, 0, 1, 0, 0]
    cases.append(case("bit_ring", "ring and discs",
                      [ring(*OUTER)] + _discs(8, 13.0, 3.0)
                      + [circle(*polar(21.0, 45 * k + 22.5), 1.2) for k, b in enumerate(bits) if b],
                      [region(f"bit {k} = {b}", *polar(21.0, 45 * k + 22.5), 1.2, "flat" if b else "standing")
                       for k, b in enumerate(bits)],
                      tags=["asymmetric", "encoded"]))
    rng = random.Random(7)
    jit = [(rng.gauss(0, 0.15), rng.gauss(0, 0.3), rng.gauss(0, 0.3)) for _ in range(8)]
    shapes = [ring(*OUTER)]
    probes = []
    for k, (dr, dx, dy) in enumerate(jit):
        x, y = polar(18.0, 45 * k)
        shapes.append(circle(x + dx, y + dy, 3.5 + dr))
        probes.append(radius(f"disc {k} ({3.5 + dr:.2f} m)", x + dx, y + dy, 3.5 + dr))
    cases.append(case("hand_built_discs", "ring and discs", shapes, probes, tags=["imperfect"]))
    cases.append(case("out_of_round", "ring and discs",
                      [ring(*OUTER)] + _discs(6, 18.0, 4.0),
                      [{"name": "outer ring 3% out of round", "kind": "round", "pct": 3.0}],
                      build=[[1.015, 0.0], [0.0, 1.0 / 1.015]], tags=["imperfect"]))

    # -- other kinds of geometry
    cases.append(case("concentric_rings", "rings",
                      [ring(*OUTER)] + [ring(r - 0.6, r) for r in (8.0 * PHI ** 2, 8.0 * PHI, 8.0)]
                      + [circle(0, 0, 3.0)],
                      [radius("ring 8 m", 0, 0, 8.0), radius("ring 12.9 m", 0, 0, 8.0 * PHI),
                       radius("ring 20.9 m", 0, 0, 8.0 * PHI ** 2), radius("centre 3 m", 0, 0, 3.0)],
                      tags=["symmetric", "ratios"]))
    cases.append(case("close_rings", "rings",
                      [ring(*OUTER), ring(26.8, 27.8), circle(0, 0, 9.0)],
                      [radius("inner ring outer edge", 0, 0, 27.8), radius("outer ring inner edge", 0, 0, 29.0)],
                      tags=["symmetric", "hard"]))
    cases.append(case("thin_outer_ring", "rings",
                      [ring(29.5, 30.0)] + _discs(6, 15.0, 4.5) + [circle(0, 0, 4.0)],
                      [radius("thin ring", 0, 0, 29.75)], tags=["symmetric", "hard"]))
    spokes = [path([polar(5.0, 30 * k), polar(29.0, 30 * k)], 0.6) for k in range(12)]
    cases.append(case("spokes", "paths",
                      [ring(*OUTER), circle(0, 0, 5.0)] + spokes,
                      [region("spoke 0 midway", *polar(17.0, 0), 0.25, "flat"),
                       region("between spokes", *polar(17.0, 15), 1.5, "standing")],
                      tags=["symmetric", "thin"]))
    cases.append(case("spokes_one_missing", "paths",
                      [ring(*OUTER), circle(0, 0, 5.0)] + spokes[:-1],
                      [region("missing spoke midway", *polar(17.0, 330), 0.25, "standing")],
                      tags=["asymmetric", "thin"]))
    cases.append(case("pinwheel", "arcs",
                      [ring(*OUTER), circle(0, 0, 4.0)]
                      + [arc(9.0, 13.0, 60 * k, 60 * k + 40) for k in range(6)]
                      + [arc(17.0, 21.0, 60 * k + 20, 60 * k + 65) for k in range(6)],
                      [region("arc inner", *polar(11.0, 20), 1.5, "flat"),
                       region("gap inner", *polar(11.0, 50), 1.5, "standing")],
                      tags=["symmetric", "rotation only"]))
    star = [polar(20.0 if k % 2 == 0 else 8.0, 90 + 36 * k) for k in range(10)]
    cases.append(case("star", "polygons",
                      [ring(*OUTER), polygon(star), circle(0, 0, 3.0, "standing")],
                      [region("star tip", *polar(17.0, 90), 0.8, "flat"),
                       region("between tips", *polar(17.0, 126), 1.5, "standing"),
                       region("standing centre", 0, 0, 2.0, "standing")],
                      tags=["symmetric", "straight edges", "standing"]))
    cases.append(case("standing_islands", "standing",
                      [circle(0, 0, 30.0)] + [dict(c, fill="standing") for c in _discs(7, 16.0, 3.0)]
                      + [circle(0, 0, 4.0, "standing")],
                      [region("island 0", *polar(16.0, 0), 2.5, "standing"),
                       region("between islands", *polar(16.0, 360 / 14), 1.5, "flat")],
                      tags=["symmetric", "standing"]))
    cases.append(case("flower", "overlapping",
                      [ring(*OUTER)] + _discs(6, 9.0, 9.0) + [circle(0, 0, 3.0, "standing")],
                      [region("petal tip", *polar(17.0, 0), 0.8, "flat"),
                       region("between petals", *polar(16.5, 30), 1.0, "standing"),
                       region("standing centre", 0, 0, 2.0, "standing")],
                      tags=["symmetric", "overlapping"]))
    cases.append(case("pictogram", "no outer ring",
                      [circle(-20, 0, 6.0), path([(-14, 0), (2, 0)], 1.0), circle(8, 0, 6.0),
                       path([(14, 0), (26, 0)], 1.0), circle(29, 0, 3.0)],
                      [region("first circle", -20, 0, 5.0), region("bar", -6, 0, 0.3)],
                      tags=["asymmetric", "unsupported"]))
    return cases


THIN_LADDER = (0.8, 0.6, 0.5, 0.4, 0.3, 0.2)      # metres: 8.8 to 2.2 px at 11 px/m, 5.6 to 1.4 at 7 px/m


def thin_widths():
    """How thin a feature can be and still be traced: rings, straight paths and curved paths, each at every
    width of THIN_LADDER, in designs otherwise plain. Not part of library(). In each, neighbours differ in
    width, so nothing about one feature can be read off the next."""
    cases = []

    def add(name, family, shapes, first):
        cases.append(dict(case(name, family, shapes, tags=["thin", "ladder"]),
                          thin=[{"shape": i, "width": w} for i, w in first]))
    # rings about one centre, 3.6 m apart, the widths out of order so that thin is not also small
    order = (0.4, 0.2, 0.6, 0.3, 0.8, 0.5)
    shapes = [ring(*OUTER)] + [ring(round(25.5 - 3.6 * k - w, 3), round(25.5 - 3.6 * k, 3)) for k, w in enumerate(order)]
    add("thin_rings", "rings", shapes, [(k + 1, w) for k, w in enumerate(order)])
    # straight paths from the disc to the ring, each width twice, in directions 90 degrees apart or more
    # (drawn as outlines: a "path" is painted a whole number of ground pixels wide, too coarse for this)
    turns = (0.4, 0.2, 0.6, 0.3, 0.8, 0.5, 0.3, 0.8, 0.5, 0.4, 0.2, 0.6)
    lines = [(polar(4.9, 30 * k + 7), polar(29.1, 30 * k + 7)) for k in range(12)]
    shapes = [ring(*OUTER), circle(0, 0, 5.0)]
    for k, w in enumerate(turns):
        nx, ny = polar(w / 2, 30 * k + 97)
        (x0, y0), (x1, y1) = lines[k]
        shapes.append(polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]))
    add("thin_paths", "paths", shapes, [(k + 2, w) for k, w in enumerate(turns)])
    for t, ln in zip(cases[-1]["thin"], lines):
        t["line"] = [[round(v, 4) for v in q] for q in ln]
    # curved paths of 20 m radius from the disc to the ring, all bending one way
    shapes = [ring(*OUTER), circle(0, 0, 5.0)]
    for k, w in enumerate(turns):
        d = 17.0                                  # the curve's centre is this far from the design's
        c = polar(d, 30 * k)
        reach = [math.degrees(math.acos((r * r - d * d - 400.0) / (2 * d * 20.0))) for r in (29.0, 5.0)]
        shapes.append(arc(round(20 - w / 2, 3), round(20 + w / 2, 3), 30 * k + reach[0], 30 * k + reach[1], *c))
    add("thin_curves", "arcs", shapes, [(k + 2, w) for k, w in enumerate(turns)])
    return cases


def wavy(x, y, r, fold, amp, deg=0.0, fill="flat"):
    """A disc whose edge departs from its circle by a wave: r + amp cos(fold (a - deg)). fold 2 is an oval."""
    return polygon([polar(r + amp * math.cos(math.radians(fold * (a - deg))), a, (x, y)) for a in range(360)], fill)


def bowed(p, q, width, amp):
    """A path from p to q whose middle lies amp to the left of the straight line, as a parabola, drawn as an outline."""
    L = math.dist(p, q)
    u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    mid = [(t / 40, 4 * amp * t / 40 * (1 - t / 40)) for t in range(41)]
    side = lambda h: [(p[0] + t * L * u[0] - (d + h) * u[1], p[1] + t * L * u[1] + (d + h) * u[0]) for t, d in mid]  # noqa: E731
    return polygon(side(width / 2) + side(-width / 2)[::-1])


def departures():
    """Edges built 5 to 20 cm off a true circle or line, with true ones beside them. The outer ring is round, as the
    camera assumes: what departs there cannot be told from the camera (docs/phase-3-plan.md, 2.2)."""
    def wave(name, x, y, r, fold, amp, deg):
        return {"name": name, "kind": "wave", "x": round(x, 4), "y": round(y, 4), "r": r, "fold": fold, "amp": amp, "deg": deg}
    cases = []
    shapes, planted = [ring(*OUTER)], []
    plan = [(2, 0.05), (3, 0.10), None, (2, 0.20), (4, 0.05), (2, 0.10), None, (3, 0.20)]
    for k, w in enumerate(plan):
        x, y = polar(18.0, 45 * k + 10)
        if w is None:
            shapes.append(circle(x, y, 4.0))
            continue
        deg = 23.0 * k + 5
        shapes.append(wavy(x, y, 4.0, *w, deg))
        planted.append(wave(f"disc {k}: {w[0]}-fold, {100 * w[1]:.0f} cm", x, y, 4.0, *w, deg))
    cases.append(dict(case("departing_discs", "ring and discs", shapes, tags=["imperfect", "departures"]), planted=planted))
    # an inner ring whose hole is not round, a disc that is not, and four paths, one of them straight
    shapes = [ring(*OUTER), circle(0, 0, 22.0), wavy(0, 0, 20.5, 3, 0.10, 17.0, "standing")]
    planted = [wave("hole of the inner ring: 3-fold, 10 cm", 0, 0, 20.5, 3, 0.10, 17.0)]
    for k, amp in enumerate((0.05, 0.0, 0.20, -0.10)):
        p, q = polar(7.0, 90 * k + 40), polar(21.3, 90 * k + 40)
        shapes.append(bowed(p, q, 0.8, amp))
        if amp:
            planted.append({"name": f"path {k}: bowed {100 * abs(amp):.0f} cm", "kind": "bow", "t0": 0.14, "t1": 0.92, "amp": amp,
                            "line": [[round(v, 4) for v in p], [round(v, 4) for v in q]]})
    shapes.append(wavy(0, 0, 8.0, 2, 0.15, 65.0))
    planted.append(wave("centre disc: 2-fold, 15 cm", 0, 0, 8.0, 2, 0.15, 65.0))
    cases.append(dict(case("departing_edges", "rings", shapes, tags=["imperfect", "departures"]), planted=planted))
    return cases


def empty_fields():
    """Fields with tramlines, texture and light, and nothing in them: whatever is traced there is invented. A formation is
    marked in the first all the same, since the pipeline starts from a marked ring; the second has that ring and nothing
    in it, which lets the pipeline run as it is meant to."""
    return [dict(case("empty_field", "empty", [], tags=["empty"]), marked=(0.0, 0.0, OUTER[1])),
            case("bare_ring", "empty", [ring(*OUTER)], tags=["empty"])]


def by_name():
    return {c["name"]: c for c in library() + thin_widths() + departures() + empty_fields()}
