"""Geometry and analysis on synthetic designs with known answers.

Run: python3 -m unittest discover tests
"""

import math
import random
import sys
import unittest
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from analysis import construction, ratios, sky, symmetry  # noqa: E402
from analysis import features  # noqa: E402
from analysis.features import compute  # noqa: E402
from geometry import raster, shapes  # noqa: E402


def circle(x, y, r, **kw):
    return {"type": "circle", "cx": x, "cy": y, "r": r, **kw}


def polar(d, deg):
    return d * math.cos(math.radians(deg)), d * math.sin(math.radians(deg))


def flower(petals=6):
    """A centre circle, a ring of touching petals and an outer ring: D<petals>."""
    s = [circle(0, 0, 5)] + [circle(*polar(10, k * 360 / petals), 5) for k in range(petals)]
    s.append({"type": "ring", "cx": 0, "cy": 0, "r_in": 18, "r_out": 20})
    return {"err_m": 0.1, "shapes": s}


def pinwheel(n=7):
    """n arcs, each with a small circle at its starting end: rotation only, no mirrors."""
    s = []
    for k in range(n):
        a0 = k * 360 / n
        s.append({"type": "arc", "cx": 0, "cy": 0, "r_in": 20, "r_out": 22, "a0": a0, "a1": a0 + 30})
        s.append(circle(*polar(21, a0 - 6), 1.5))
    return {"err_m": 0.1, "shapes": s}


def sampled_reach(arc, point, n=3000):
    """The farthest of many points along an arc's inner and outer edges and its two ends."""
    far = 0.0
    for k in range(n + 1):
        a = math.radians(arc["a0"] + shapes.sweep(arc) * k / n)
        for r in (arc["r_in"], arc["r_out"]):
            far = max(far, math.hypot(arc["cx"] + r * math.cos(a) - point[0],
                                      arc["cy"] + r * math.sin(a) - point[1]))
    return far


class Shapes(unittest.TestCase):
    def test_validate(self):
        shapes.validate(flower())
        for bad in ({"shapes": []},
                    {"shapes": [{"type": "square"}]},
                    {"shapes": [{"type": "ring", "cx": 0, "cy": 0, "r_in": 5, "r_out": 4}]},
                    {"shapes": [circle(0, 0, 1, fill="trampled")]}):
            with self.assertRaises(ValueError):
                shapes.validate(bad)

    def test_extent_of_an_arc_is_where_it_reaches(self):
        # a petal: an arc centred 26 m out, curving back past the middle; its centre distance plus its
        # radius (57 m) is nowhere on it
        petal = {"type": "arc", "cx": 26.0, "cy": 0.0, "r_in": 30.0, "r_out": 31.0, "a0": 150.0, "a1": 210.0}
        self.assertAlmostEqual(shapes.extent({"shapes": [petal]}), sampled_reach(petal, (0, 0)), places=3)
        self.assertLess(shapes.extent({"shapes": [petal]}), 16.0)

    def test_width_does_not_depend_on_the_origin(self):
        ring = {"type": "ring", "cx": 0.7, "cy": -0.4, "r_in": 29.0, "r_out": 30.0}
        self.assertAlmostEqual(shapes.across({"shapes": [ring]}), 60.0, places=9)
        path = {"type": "path", "points": [[5.0, 5.0], [35.0, 45.0]], "width": 2.0}       # long, and far from the origin
        self.assertAlmostEqual(shapes.across({"shapes": [path]}), 52.0, delta=0.003)
        disc = {"type": "circle", "cx": 40.0, "cy": 0.0, "r": 5.0}
        self.assertAlmostEqual(shapes.across({"shapes": [ring, disc]}), 40.0 + 5.0 - 0.7 + 30.0, delta=0.01)
        half = {"type": "arc", "cx": 3.0, "cy": 4.0, "r_in": 8.0, "r_out": 10.0, "a0": 0.0, "a1": 180.0}
        self.assertAlmostEqual(shapes.across({"shapes": [half]}), 20.0, places=9)
        lens = {"type": "polygon", "points": [[0.0, 0.0], [6.0, 0.0]], "mids": [[3.0, 3.0], [3.0, -3.0]]}   # a circle
        self.assertAlmostEqual(shapes.across({"shapes": [lens]}), 6.0, delta=0.01)
        rnd = random.Random(7)
        for _ in range(200):
            a0 = rnd.uniform(0, 360)
            arc = {"type": "arc", "cx": rnd.uniform(-30, 30), "cy": rnd.uniform(-30, 30),
                   "r_in": rnd.uniform(1, 10), "r_out": rnd.uniform(11, 30), "a0": a0, "a1": a0 + rnd.uniform(1, 359)}
            centre = (rnd.uniform(-10, 10), rnd.uniform(-10, 10))
            self.assertAlmostEqual(shapes.arc_reach(arc, centre), sampled_reach(arc, centre), places=3)

    def test_standing_crop_past_the_edge_does_not_widen_a_design(self):
        """A standing strip drawn on past the outer circle (CC-2022-GB-0012) can't be seen there."""
        disc = {"type": "circle", "cx": 1.0, "cy": 0.0, "r": 20.0}
        strip = {"type": "path", "points": [[10.0, 0.0], [23.0, 0.0]], "width": 1.0, "fill": "standing"}
        self.assertAlmostEqual(shapes.across({"shapes": [disc, strip]}), 40.0, places=9)
        self.assertGreater(shapes.across({"shapes": [disc, dict(strip, fill="flat")]}), 42.0)

    def test_reflect_arc(self):
        arc = {"type": "arc", "cx": 0, "cy": 0, "r_in": 1, "r_out": 2, "a0": 10, "a1": 40}
        out = shapes.transform(arc, shapes.reflection(0), (0, 0))
        self.assertAlmostEqual(out["a0"], 320)
        self.assertAlmostEqual(shapes.sweep(out), 30)

    def test_svg(self):
        svg = shapes.to_svg(pinwheel())
        self.assertTrue(svg.startswith("<svg") and svg.count("<path") == 7)

    def test_svg_in_the_site_colours(self):
        d = {"shapes": [{"type": "circle", "cx": 0, "cy": 0, "r": 5},
                        {"type": "circle", "cx": 0, "cy": 0, "r": 2, "fill": "standing"},
                        {"type": "path", "points": [[5, 0], [9, 0]], "width": 1, "seen": "faint"}],
             "tramlines": [{"points": [[-9, 3], [9, 3]]}]}
        svg = shapes.to_svg(d)
        P = shapes.PALETTE
        self.assertIn(f'r="5" fill="{P["ink"]}"', svg)
        self.assertIn(f'r="2" fill="{P["field"]}"', svg)
        self.assertIn(f'stroke="{P["muted"]}"', svg)
        self.assertIn(f'stroke="{P["red"]}"', svg)
        self.assertIn("stroke-dasharray", svg)

    def test_palette_is_the_sites_and_the_editors(self):
        root = Path(__file__).resolve().parents[1]
        site = (root / "site" / "public" / "index.html").read_text()
        for name in ("paper", "field", "ink", "red", "muted"):
            self.assertIn(f"--{name}: {shapes.PALETTE[name]};", site)
        rgb = lambda h: [int(h[k:k + 2], 16) for k in (1, 3, 5)]  # noqa: E731
        page = (root / "src" / "geometry" / "review_page.html").read_text()
        col = page[page.index("const COL = {"):].split("\n")[0]
        for key, name in (("flat", "ink"), ("standing", "paper"), ("path", "ink"), ("tram", "red")):
            self.assertIn(f"{key}: {rgb(shapes.PALETTE[name])}", col)

    def test_curved_polygon_edges(self):
        # a half disc of radius 10: the straight side along y = 0, the curve through (0, 10)
        d = {"type": "polygon", "points": [[-10, 0], [0, 0], [10, 0]], "mids": [None, None, [0, 10]]}
        shapes.validate({"shapes": [d]})
        pts = shapes.outline(d, 0.5)
        self.assertAlmostEqual(max(y for _, y in pts), 10, delta=0.05)
        self.assertGreaterEqual(min(y for _, y in pts), -1e-9)
        out = shapes.transform(d, shapes.reflection(0), (0, 0))      # mirrored in the x axis: the curve below
        self.assertEqual(out["mids"][2], [0.0, -10.0])
        self.assertIn(" A10.000,10.000 ", shapes.to_svg({"shapes": [d]}))
        with self.assertRaises(ValueError):
            shapes.validate({"shapes": [dict(d, mids=[None])]})


class Symmetry(unittest.TestCase):
    def test_flower_is_d6(self):
        r = symmetry.find(flower())
        self.assertEqual((r["rot_order"], r["mirror_axes"], r["group"]), (6, 6, "D6"))

    def test_pinwheel_is_c7(self):
        r = symmetry.find(pinwheel())
        self.assertEqual((r["rot_order"], r["mirror_axes"], r["group"]), (7, 0, "C7"))

    def test_tail_breaks_rotation_only(self):
        d = flower(12)
        d["shapes"].append({"type": "path", "points": [[20, 0], [40, 0]], "width": 2})
        r = symmetry.find(d)
        self.assertEqual((r["rot_order"], r["group"]), (1, "D1"))
        self.assertEqual(r["rot_order_approx"], 12)
        self.assertAlmostEqual(r["centre"][0], 0, places=6)

    def test_dense_ring_not_next_order(self):
        # a 360/25 turn moves each of 24 petals less than the tolerance; the full group must fit
        self.assertEqual(symmetry.find(flower(24))["group"], "D24")
        d = {"err_m": 0.2, "shapes": [circle(*polar(16 * ring, 12 * k), 1 + ring / 2)
                                      for ring in range(1, 6) for k in range(30)]}
        self.assertEqual(symmetry.find(d)["rot_order"], 30)

    def test_concentric_is_continuous(self):
        d = {"shapes": [circle(0, 0, 5), {"type": "ring", "cx": 0, "cy": 0, "r_in": 10, "r_out": 12}]}
        self.assertEqual(symmetry.find(d)["rot_order"], math.inf)

    def test_off_by_more_than_tolerance(self):
        d = flower()
        d["shapes"][1]["r"] = 6.5
        self.assertEqual(symmetry.find(d)["rot_order"], 1)


class Construction(unittest.TestCase):
    def test_flower_relations(self):
        r = construction.relations(flower())
        self.assertEqual(r["n_centres"], 7)
        self.assertEqual(r["n_radii"], 3)
        self.assertEqual(r["concentric"], 3)
        self.assertEqual(r["tangent"], 12)       # centre-petal x6, petal-petal x6

    def test_description_length(self):
        d = flower()
        dl = construction.description_length(d, symmetry.find(d), symmetry.Index)
        self.assertEqual(dl["orbits"], 3)
        self.assertEqual(dl["params_raw"], 25)
        self.assertEqual(dl["params_symmetric"], 13)


class Ratios(unittest.TestCase):
    def test_diatonic_hits(self):
        r = ratios.test([(10, 0.01), (15, 0.01), (20, 0.01)], "diatonic", trials=500)
        self.assertEqual((r["n_resolvable"], r["hits"]), (3, 3))
        self.assertGreaterEqual(r["expected"], 1)   # 20/10 is an octave in every random design too

    def test_unresolvable(self):
        r = ratios.test([(10, 1.0), (15, 1.0)], "diatonic", trials=50)
        self.assertEqual((r["n_resolvable"], r["hits"]), (0, 0))

    def test_phi(self):
        r = ratios.test([(10, 0.01), (10 * ratios.PHI, 0.01)], "constants", trials=50)
        self.assertEqual(r["hit_list"][0][2], "phi")

    def test_area_measure(self):
        r = ratios.test([(10, 0.01), (10 * math.sqrt(1.5), 0.01)], "diatonic", "area", trials=50)
        self.assertEqual(r["hit_list"][0][2], "3/2")

    def test_too_few(self):
        self.assertIsNone(ratios.test([(10, 0.1)]))


class Raster(unittest.TestCase):
    def test_disc(self):
        m = raster.measure({"shapes": [circle(0, 0, 10)]})
        self.assertAlmostEqual(m["flattened_area_m2"], math.pi * 100, delta=1)
        self.assertAlmostEqual(m["boundary_m"], 2 * math.pi * 10, delta=0.3)

    def test_standing_island(self):
        m = raster.measure({"shapes": [circle(0, 0, 10), circle(0, 0, 5, fill="standing")]})
        self.assertAlmostEqual(m["flattened_area_m2"], math.pi * 75, delta=1)
        self.assertAlmostEqual(m["boundary_m"], 2 * math.pi * 15, delta=0.5)

    def test_square_and_path(self):
        sq = raster.measure({"shapes": [{"type": "polygon", "points": [[0, 0], [10, 0], [10, 10], [0, 10]]}]})
        self.assertAlmostEqual(sq["flattened_area_m2"], 100, delta=0.5)
        self.assertAlmostEqual(sq["boundary_m"], 40, delta=0.8)
        p = raster.measure({"shapes": [{"type": "path", "points": [[0, 0], [10, 0]], "width": 2}]})
        self.assertAlmostEqual(p["flattened_area_m2"], 20 + math.pi, delta=0.3)

    def test_curved_polygon(self):
        d = {"type": "polygon", "points": [[-10, 0], [0, 0], [10, 0]], "mids": [None, None, [0, 10]]}
        m = raster.measure({"shapes": [d]})
        self.assertAlmostEqual(m["flattened_area_m2"], math.pi * 50, delta=0.5)
        self.assertAlmostEqual(m["boundary_m"], 20 + math.pi * 10, delta=0.8)

    def test_arc_band(self):
        m = raster.measure({"shapes": [{"type": "arc", "cx": 0, "cy": 0, "r_in": 10, "r_out": 12,
                                        "a0": 0, "a1": 90}]})
        self.assertAlmostEqual(m["flattened_area_m2"], math.pi * (144 - 100) / 4, delta=0.3)


class Sky(unittest.TestCase):
    def test_london_midsummer(self):
        # Sunset 21 June 2001 20:21 UTC, sunrise 22 June 03:43 UTC
        n = sky.night(date(2001, 6, 22), 51.5074, -0.1278)
        self.assertTrue(n["sunset_utc"].startswith("2001-06-21T20:2"))
        self.assertTrue(n["sunrise_utc"].startswith("2001-06-22T03:4"))
        self.assertAlmostEqual(n["dark_hours_sun"], 7.37, delta=0.08)
        self.assertLess(n["dark_hours_nautical"], n["dark_hours_civil"])

    def test_equator_equinox(self):
        self.assertAlmostEqual(sky.dark_hours(date(2001, 3, 21), 0, 0), 11.88, delta=0.1)

    def test_no_nautical_dark_in_scottish_midsummer(self):
        self.assertEqual(sky.dark_hours(date(2001, 6, 21), 58.0, -4.0, sky.NAUTICAL), 0.0)

    def test_moon(self):
        self.assertGreater(sky.moon_lit(datetime(2001, 7, 5, 15)), 0.97)    # full moon
        self.assertLess(sky.moon_lit(datetime(2001, 7, 20, 20)), 0.03)      # new moon


class Features(unittest.TestCase):
    def test_row(self):
        row = compute(flower(), trials=50)
        self.assertEqual(row["geometry_layer"], "measured")
        self.assertEqual(row["n_shapes"], 8)
        self.assertGreater(row["flattened_area_m2"], 0)
        self.assertIn("ratio_diatonic_radius_p", row)
        self.assertEqual(row["symmetry_found"], 1)

    def test_unmeasurable_columns_left_blank(self):
        row = compute(flower(), trials=50)
        for k in features.NOT_MEASURED:
            self.assertEqual(row[k], "", k)

    def test_every_column_read_from_the_measured_trace(self):
        # an idealised flower whose trace as measured had one petal missing: nothing is read from
        # the idealised shapes, and the order the vectoriser found is reported apart
        d = flower()
        d["measured"] = {"shapes": d["shapes"][:3] + d["shapes"][4:]}
        d["idealised"] = {"rotation": 6, "mirror_deg": 0.0, "centre": [0.0, 0.0], "score": 0.8}
        row, whole = compute(d, trials=50), compute(flower(), trials=50)
        self.assertEqual(row["n_shapes"], 7)
        self.assertLess(row["flattened_area_m2"], whole["flattened_area_m2"])
        self.assertLess(row["tangent"], whole["tangent"])
        self.assertEqual((row["symmetry_found"], row["symmetry_score"]), (6, 0.8))

    def test_idealised_trace_without_its_measured_layer_refused(self):
        d = flower()
        d["idealised"] = {"rotation": 6}
        with self.assertRaises(ValueError):
            compute(d, trials=50)


if __name__ == "__main__":
    unittest.main()
