"""The measured edges (src/geometry/boundaries.py): placed where the photo has them, no shape assumed, no gap hidden.

Run: python3 -m unittest discover tests    # needs the tracing environment (README.md)
"""

import math
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import cv2
    import numpy as np
    import scipy  # noqa: F401
    import skimage  # noqa: F401
    from benchmark import designs, edge_bench
    from geometry import boundaries as bd, cropmap, evidence as ev, homography as hg, rectify as rf
except ImportError:
    cv2 = np = designs = edge_bench = bd = cropmap = ev = hg = rf = None

FID = "CC-0000-BM-0001"
ONE = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
H = [[1.02, 0.05, -14.0], [-0.03, 0.97, 9.0], [2e-5, -3e-5, 1.0]]
LENS = {"centre": [100.0, 80.0], "R": 128.0, "k": -0.06}


def shares(flat, size, n=8):
    """The share of each pixel where flat(x, y) holds, pixel centres at whole numbers."""
    h, w = size
    s = (np.arange(n) + 0.5) / n - 0.5
    y, x = np.meshgrid((np.arange(h)[:, None] + s).ravel(), (np.arange(w)[:, None] + s).ravel(), indexing="ij")
    return flat(x, y).reshape(h, n, w, n).mean((1, 3))


def photo(share, on=200.0, off=110.0, blur=0.8, noise=0.0, seed=1):
    """A grey photo: flattened crop on, standing crop off (numbers, or images of them)."""
    g = cv2.GaussianBlur((share * on + (1 - share) * off).astype(np.float64), (0, 0), blur)
    g = g + np.random.default_rng(seed).normal(0, noise, g.shape)
    return np.repeat(np.clip(np.rint(g), 0, 255).astype(np.uint8)[..., None], 3, 2)


def a_map(share, blur=1.0, sharp=16.0):
    """A map like cropmap's, of the same picture: its 50% line where the share, blurred, is a half."""
    z = np.clip((cv2.GaussianBlur(share.astype(np.float64), (0, 0), blur) - 0.5) * sharp, -50, 50)
    return {"p_flat": (1 / (1 + np.exp(-z))).astype(np.float32), "unknown": np.zeros(share.shape, np.uint8)}


def hide(m, where, why):
    m["p_flat"][where] = np.nan
    m["unknown"][where] = why
    return m


def points(e, key="photo_px"):
    return np.array([p for p in e[key] if p is not None], float)


def document(edges):
    no = "0" * 64
    return ev.edges_document({"formation_id": FID, "map": {"sha256": no}, "photo": {"read_as": [{"pixels_sha256": no}]}},
                             bd.method(), edges)


@unittest.skipIf(np is None, "needs the tracing environment")
class Between(unittest.TestCase):
    def test_to_the_photo_by_the_maps_own_rule(self):
        for lens in (None, LENS):
            px, py, ok = cropmap.photo_px(H, lens, (200, 160))
            i, j = np.mgrid[0:160:13, 0:200:17]
            got = bd.to_photo(H, lens, np.stack([j.ravel(), i.ravel()], 1))
            self.assertTrue(ok.all())
            np.testing.assert_allclose(got, np.stack([px[i, j].ravel(), py[i, j].ravel()], 1), atol=1e-9)

    def test_and_back(self):
        q = np.random.default_rng(1).uniform(0, 160, (50, 2))
        np.testing.assert_allclose(bd.to_corrected(H, LENS, bd.to_photo(H, LENS, q)), q, atol=1e-9)

    def test_half_a_pixel(self):
        # H counts from the first pixel's corner, the edges from its centre: twice the size moves 0 to 0.5, not to 0
        np.testing.assert_allclose(bd.to_corrected([[2, 0, 0], [0, 2, 0], [0, 0, 1]], None, [[0.0, 0.0]]), [[0.5, 0.5]])

    def test_reading_between_pixels(self):
        a = np.arange(12.0).reshape(3, 4)
        np.testing.assert_allclose(bd._at(a, np.array([[1.5, 1.0], [3.0, 2.0], [0.25, 0.5]])), [5.5, 11.0, 2.25])
        self.assertTrue(np.isnan(bd._at(a, np.array([[3.1, 1.0]]))).all())


@unittest.skipIf(np is None, "needs the tracing environment")
class Placed(unittest.TestCase):
    size = (160, 200)

    def disc(self, x, y, r=40.0, cx=100.3, cy=79.6):
        return np.hypot(x - cx, y - cy) < r

    def test_a_disc_is_one_closed_edge_where_it_is(self):
        s = shares(self.disc, self.size)
        for m in (a_map(s), a_map(shares(lambda x, y: self.disc(x, y, 41.5), self.size))):      # the second: 1.5 px too large
            (e,), info = bd.measure(photo(s, noise=3), m, ONE)
            self.assertTrue(e["closed"])
            self.assertEqual(e["unseen"], [])
            r = np.hypot(*(points(e) - [100.3, 79.6]).T)
            self.assertLess(abs(r.mean() - 40), 0.05)
            self.assertLess(np.abs(r - 40).max(), 0.5)
        self.assertAlmostEqual(np.hypot(*(points(e, "map_px") - [100.3, 79.6]).T).mean(), 41.5, delta=0.1)

    def test_the_same_through_a_correction_and_its_lens(self):
        s = shares(self.disc, self.size)
        px, py, _ = cropmap.photo_px(H, LENS, (200, 160))
        m = a_map(cv2.remap(s.astype(np.float32), px.astype(np.float32), py.astype(np.float32), cv2.INTER_LINEAR))
        edges, _ = bd.measure(photo(s), m, H, LENS)
        e = max(edges, key=lambda q: len(q["map_px"]))
        for key in ("map_px", "photo_px"):
            r = np.hypot(*(points(e, key) - [100.3, 79.6]).T)
            self.assertLess(np.abs(r - 40).max(), 0.15, key)

    def test_the_flattened_side_is_told_as_seen_in_the_photo(self):
        for flip in (False, True):                                      # a disc of flattened crop, and a hole in it
            s = shares(lambda x, y: self.disc(x, y) != flip, self.size)
            for on, off in ((200, 110), (90, 160)):                     # whichever crop is the brighter
                edges, _ = bd.measure(photo(s, on, off), a_map(s), ONE)
                (e,) = [q for q in edges if q["closed"]]
                P = points(e, "map_px")
                T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
                left = np.stack([T[:, 1], -T[:, 0]], 1)                 # x right, y down
                inside = ((left * ([100.3, 79.6] - P)).sum(1) > 0).mean() > 0.5
                self.assertEqual(e["flattened_on"], "left" if inside != flip else "right")
                self.assertLess(np.abs(np.hypot(*(points(e) - [100.3, 79.6]).T) - 40).max(), 0.15)

    def test_crop_laid_in_a_swirl_does_not_make_a_disc_oval(self):
        y, x = np.mgrid[:160, :200]
        lay = 170 + 25 * np.cos(2 * np.arctan2(y - 79.6, x - 100.3))
        s = shares(self.disc, self.size)
        seen = photo(s, on=lay)
        # one level for the whole map puts its line off to either side: what the photo is there to mend
        g = cv2.GaussianBlur(seen[..., 0].astype(np.float64), (0, 0), 1.0)
        m = {"p_flat": (1 / (1 + np.exp(-np.clip((g - 140) / 5, -50, 50)))).astype(np.float32), "unknown": np.zeros(s.shape, np.uint8)}
        (e,), _ = bd.measure(seen, m, ONE)
        oval = {}
        for key in ("map_px", "photo_px"):
            d = points(e, key) - [100.3, 79.6]
            oval[key] = math.hypot(*edge_bench.waves(np.hypot(*d.T) - 40, np.degrees(np.arctan2(d[:, 1], d[:, 0])))[2])
        self.assertGreater(oval["map_px"], 0.25)
        self.assertLess(oval["photo_px"], 0.05)

    def test_a_departure_from_round_is_kept(self):
        def wavy(x, y):
            return np.hypot(x - 100.3, y - 79.6) < 40 + 1.2 * np.cos(3 * np.arctan2(y - 79.6, x - 100.3))
        s = shares(wavy, self.size)
        (e,), _ = bd.measure(photo(s, noise=3), a_map(s), ONE)
        d = points(e) - [100.3, 79.6]
        w = edge_bench.waves(np.hypot(*d.T), np.degrees(np.arctan2(d[:, 1], d[:, 0])))
        self.assertAlmostEqual(w[3][0], 1.2, delta=0.06)
        self.assertLess(math.hypot(*w[2]), 0.06)

    def test_a_straight_edge_with_a_jog_keeps_it(self):
        s = shares(lambda x, y: y > np.where(x < 100, 80.0, 82.0), self.size)
        (e,), _ = bd.measure(photo(s), a_map(s), ONE)
        P = points(e)
        self.assertAlmostEqual(np.median(P[P[:, 0] < 90, 1]), 80.0, delta=0.05)
        self.assertAlmostEqual(np.median(P[P[:, 0] > 110, 1]), 82.0, delta=0.05)

    def test_a_thin_path_keeps_its_width(self):
        for wide in (3.0, 4.0, 6.0):
            s = shares(lambda x, y: np.abs(y - 80.25) < wide / 2, self.size)
            edges, _ = bd.measure(photo(s, noise=2), a_map(s, blur=0.6), ONE)
            y = sorted(np.median(points(e)[:, 1]) for e in edges)
            self.assertEqual(len(y), 2)
            self.assertAlmostEqual(y[1] - y[0], wide, delta=0.2)
            self.assertAlmostEqual(sum(y) / 2, 80.25, delta=0.05)

    def test_a_path_too_narrow_to_place_says_so(self):
        s = shares(lambda x, y: np.abs(y - 80.25) < 0.7, self.size)
        edges, _ = bd.measure(photo(s, noise=2), a_map(s, blur=0.4), ONE)
        self.assertEqual(len(edges), 2)
        for e in edges:
            self.assertEqual({p for p in map(str, e["photo_px"])}, {"None"})
            self.assertIn(bd.WHY_THIN, {u["why"] for u in e["unseen"]})

    def test_stated_errors_hold(self):
        off, sd = [], []
        for seed in range(6):
            s = shares(self.disc, self.size)
            for e in bd.measure(photo(s, noise=10, seed=seed), a_map(s), ONE)[0]:
                off += list(np.hypot(*(points(e) - [100.3, 79.6]).T) - 40)
                sd += [v for v in e["photo_sd_px"] if v is not None]
        z = np.abs(np.array(off) / np.array(sd))
        self.assertGreater((z < 2).mean(), 0.93)
        self.assertLess(np.median(sd) * 0.6745 / np.median(np.abs(off)), 2.5)


@unittest.skipIf(np is None, "needs the tracing environment")
class MapError(unittest.TestCase):
    """What the map's stated error rests on: things a point can know without the truth."""
    size = (200, 260)

    def sds(self, share, bgr=None, **settings):
        m = dict(a_map(share, blur=0.6), info={"px_per_m": 10.0})
        with mock.patch.multiple(bd, **{"MAP_STEEP": bd.MAP_STEEP, **settings}):
            return bd.measure(photo(share, noise=3) if bgr is None else bgr, m, ONE)[0]

    def test_it_moves_no_edge(self):
        s = shares(lambda x, y: np.abs(y - 80.25) < 2, self.size)
        bare = self.sds(s, MAP_STEEP=0.0, MAP_SHADE=0.0, MAP_GRAIN=0.0, MAP_NARROW=0.0, MAP_BORROWED=0.0)
        full = self.sds(s)
        for a, b in zip(bare, full, strict=True):
            self.assertEqual({k: v for k, v in a.items() if k != "map_sd_px"}, {k: v for k, v in b.items() if k != "map_sd_px"})
            self.assertEqual(set(a["map_sd_px"]), {bd.FLOOR_PX})
            self.assertTrue((np.array(b["map_sd_px"]) > bd.FLOOR_PX).all())

    def test_shading_and_narrow_crop_widen_it(self):
        y, x = np.mgrid[:self.size[0], :self.size[1]]
        broad = shares(lambda x, y: y > 100.25, self.size)
        (plain,), (shaded,) = self.sds(broad), self.sds(broad, photo(broad, on=170 + 35 * np.sin(x / 8), noise=3))
        self.assertGreater(np.median(shaded["map_sd_px"]), 1.3 * np.median(plain["map_sd_px"]))
        thin = self.sds(shares(lambda x, y: np.abs(y - 80.25) < 1.5, self.size))
        self.assertGreater(np.median(thin[0]["map_sd_px"]), 1.3 * np.median(plain["map_sd_px"]))

    def test_a_level_is_borrowed_only_where_no_wide_crop_is_near(self):
        both = shares(lambda x, y: (np.abs(y - 80.25) < 2) | (np.hypot(x - 40, y - 80) < 25), self.size)
        m = dict(a_map(both, blur=0.6), info={"px_per_m": 10.0})
        bgr = photo(both, noise=3) + (np.mgrid[:self.size[0], :self.size[1]][1][..., None] // 8).astype(np.uint8)
        edges, info = bd.measure(bgr, m, ONE)
        P = np.concatenate([e["map_px"] for e in edges])
        borrowed = np.concatenate([v["causes"] for v in info["look"]])[:, 4]
        path = np.abs(P[:, 1] - 80) < 4
        self.assertLess(borrowed[path & (P[:, 0] < 75)].max(), 0.2 * borrowed[path & (P[:, 0] > 150)].min())


@unittest.skipIf(np is None, "needs the tracing environment")
class NotSeen(unittest.TestCase):
    size = (160, 200)

    def setUp(self):
        self.s = shares(lambda x, y: np.hypot(x - 100.3, y - 79.6) < 40, self.size)

    def test_an_edge_stops_at_a_wheel_track_and_says_so(self):
        y, x = np.mgrid[:160, :200]
        m = hide(a_map(self.s), np.abs(x - 110) < 4, cropmap.TRACK)
        edges, _ = bd.measure(photo(self.s), m, ONE)
        self.assertEqual(len(edges), 2)                                 # nothing joined across it
        for e in edges:
            self.assertFalse(e["closed"])
            n = len(e["map_px"])
            self.assertEqual((e["unseen"][0]["from"], e["unseen"][-1]["to"]), (0, n - 1))
            self.assertEqual({u["why"] for u in e["unseen"]}, {"wheel track"})
            self.assertTrue((np.abs(np.array(e["map_px"])[:, 0] - 110) > 3.5).all())
        self.assertEqual(ev.edges_problems(document(edges)), [])

    def test_the_edge_of_the_photo_and_low_contrast_are_told_apart(self):
        y, x = np.mgrid[:160, :200]
        for why in (cropmap.OUTSIDE, cropmap.LOW_CONTRAST):
            edges, _ = bd.measure(photo(self.s), hide(a_map(self.s), x > 120, why), ONE)
            self.assertEqual({u["why"] for e in edges for u in e["unseen"]}, {cropmap.REASONS[why]})

    def test_where_the_photo_shows_no_difference_there_is_no_position(self):
        y, x = np.mgrid[:160, :200]
        on = np.where(x > 100, 200.0, 111.0)                            # the left half laid so that it looks like standing crop
        (e,), _ = bd.measure(photo(self.s, on=on, noise=4), a_map(self.s), ONE)
        P = np.array(e["map_px"])
        placed = np.array([p is not None for p in e["photo_px"]])
        self.assertTrue(placed[P[:, 0] > 110].all())
        self.assertLess(placed[P[:, 0] < 85].mean(), 0.1)
        self.assertLessEqual({u["why"] for u in e["unseen"]}, {bd.WHY_FAINT, bd.WHY_NONE})
        self.assertEqual(ev.edges_problems(document([e])), [])

    def test_specks_are_left_out_and_counted(self):
        s = self.s.copy()
        s[20:22, 20:22] = 1
        edges, info = bd.measure(photo(s), a_map(s, blur=0.5), ONE)
        self.assertEqual((len(edges), info["left_out"]), (1, 1))
        self.assertGreater(info["left_out_px"], 3)

    def test_a_map_with_nothing_flattened_gives_no_edges(self):
        s = np.zeros(self.size)
        edges, info = bd.measure(photo(s, noise=3), a_map(s), ONE)
        self.assertEqual((edges, info["points"]), ([], 0))
        self.assertEqual(ev.edges_problems(document(edges)), [])


@unittest.skipIf(np is None, "needs the tracing environment")
class Kept(unittest.TestCase):
    """Added to an evidence record, in a temporary folder: real records stay off."""

    def setUp(self):
        from test_evidence_record import small
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "evidence"
        p = mock.patch.object(rf.photo_fetch, "CACHE_ROOT", Path(tmp.name) / "cache")
        p.start()
        self.addCleanup(p.stop)
        s = shares(lambda x, y: np.hypot(x - 100.3, y - 79.6) < 40, (160, 200))
        self.path = Path(tmp.name) / "photo.png"
        cv2.imwrite(str(self.path), photo(s, noise=3))
        self.map = dict(a_map(s), info={})
        digest = cropmap.digest(self.map)
        cropmap.save(self.map, rf.photo_fetch.CACHE_ROOT / "evidence" / FID / f"{digest[:16]}.npz")
        record = small()
        record["photo"]["read_as"][0].update(size_px=[200, 160], pixels_sha256=rf.pixels_sha256(*rf.read_image(self.path, None, "opencv")))
        self.first = ev.write(record, self.root)
        self.with_map = ev.add(FID, {"map": {"sha256": digest, "version": cropmap.VERSION, "light": "field", "unknown_pct": {}, "settings": {"x": 1}}}, "crop map added",
                               ["cropmap"], root=self.root)

    def test_edges_go_into_a_new_record_and_come_again(self):
        ref, info = bd.for_record(FID, self.path, root=self.root)
        record = ev.read(ref, self.root)
        doc = ev.read_edges(record["edges"], self.root)
        self.assertEqual(record["replaces"], dict(self.with_map, why="measured edges added"))
        self.assertEqual((record["edges"]["edges"], record["edges"]["points"]), (info["edges"], info["points"]))
        self.assertEqual(doc["method"]["settings"]["STEP_PX"], bd.STEP_PX)
        again, _ = bd.measure(cv2.imread(str(self.path)), self.map, ONE)
        self.assertEqual(doc["edges"], again)
        self.assertEqual(ev.check(self.root), [])

    def test_another_photo_or_map_is_refused(self):
        other = self.path.with_name("other.png")
        cv2.imwrite(str(other), np.zeros((160, 200, 3), np.uint8))
        with self.assertRaisesRegex(ValueError, "does not decode to the record's photo"):
            bd.for_record(FID, other, root=self.root)
        (kept,) = (rf.photo_fetch.CACHE_ROOT / "evidence" / FID).glob("*.npz")
        cropmap.save(dict(self.map, unknown=self.map["unknown"] + 1), kept)
        with self.assertRaisesRegex(ValueError, "not the record's"):
            bd.for_record(FID, self.path, root=self.root)

    def test_real_records_stay_off(self):
        with self.assertRaises(ValueError):
            bd.for_record("CC-2020-GB-0005", self.path)


@unittest.skipIf(np is None, "needs the tracing environment")
class Bench(unittest.TestCase):
    """The benchmark's own arithmetic: its truth, and its answers on edges known to be right or wrong."""

    def test_the_truth_is_the_visible_outline(self):
        case = designs.by_name()["star"]                                # a ring, a star, and a standing disc in it
        true, lines = edge_bench.true_edges(case)
        r = np.hypot(*true["P"].T)
        ring = true["kind"] == edge_bench.KINDS.index("ring")
        self.assertAlmostEqual(ring.sum() * edge_bench.TRUE_STEP_M, 2 * math.pi * 59, delta=0.2)
        out = (true["P"] * true["N"]).sum(1) / r
        self.assertTrue((out[ring & (r > 29.5)] > 0.99).all() and (out[ring & (r < 29.5)] < -0.99).all())
        standing = true["kind"] == edge_bench.KINDS.index("standing")
        self.assertTrue((out[standing] < -0.99).all())                  # standing crop is inside it
        hidden, _ = edge_bench.true_edges(designs.by_name()["pictogram"])
        self.assertFalse((np.hypot(hidden["P"][:, 0] + 14, hidden["P"][:, 1]) < 0.3).any())     # where a path meets its disc

    def test_gaps_are_signed_towards_standing_crop(self):
        a = np.radians(np.arange(0, 360, 5))
        ring = lambda r: [[r * math.cos(t), r * math.sin(t)] for t in a]  # noqa: E731
        e = {"closed": True, "map_px": ring(40), "photo_px": ring(40.5), "map_sd_px": [0.3] * 72, "photo_sd_px": [0.4] * 72,
             "flattened_on": "right"}                                   # y down: this way round the inside is on the right
        g, sd, _ = edge_bench.gaps([e])
        np.testing.assert_allclose(g, 0.5, atol=1e-6)
        np.testing.assert_allclose(sd, 0.5)
        np.testing.assert_allclose(edge_bench.gaps([dict(e, flattened_on="left")])[0], -0.5, atol=1e-6)

    def test_spread_is_one_when_honest(self):
        x = np.random.default_rng(1).normal(0, 0.2, 20000)
        within1, within2, _, ratio = edge_bench.spread(x, np.full(20000, 0.2))
        self.assertAlmostEqual(within1, 68.3, delta=1.5)
        self.assertAlmostEqual(within2, 95.4, delta=1)
        self.assertAlmostEqual(ratio, 1, delta=0.03)

    def test_colour_places_edges_that_brightness_cannot(self):
        s = shares(lambda x, y: np.hypot(x - 100.3, y - 79.6) < 40, (160, 200))
        bgr = edge_bench.colour_picture(s, 60, 0, 6, True, 1)
        plain, _ = bd.measure(bgr, a_map(s), ONE)
        mixed, info = bd.measure(bgr, a_map(s), ONE, weights_rgb=edge_bench.COLOUR_MIX)
        self.assertEqual([e["map_px"] for e in plain], [e["map_px"] for e in mixed])
        self.assertLess(len(points(plain[0])), 0.05 * len(plain[0]["map_px"]))
        off = np.hypot(*(points(mixed[0]) - [100.3, 79.6]).T) - 40
        self.assertGreater(len(off), 0.95 * len(mixed[0]["map_px"]))
        self.assertLess(np.median(np.abs(off)), 0.3)
        r = edge_bench.by_colour(plain, mixed, info)
        self.assertGreater(r["colour_only_pct"], 90)
        self.assertEqual(edge_bench.by_colour(mixed, mixed, info)["colour_gap_p95_px"], 0)

    def test_the_stop_rule_is_settled_only_with_enough_photos(self):
        r = {k: 1.0 for k in edge_bench.REAL_COLUMNS if k != "error"}
        yes, no, lost = dict(r, differs=True), dict(r, differs=False), {"formation": "x", "error": "no photo"}
        for rs, want in (([yes, yes, no], "is **met by"), ([yes, no, no], "is not met"), ([yes, no], "is not met"),
                         ([no, lost, lost], "not settled"), ([yes, lost, lost], "not settled"), ([lost], "not settled"),
                         ([yes, yes, lost], "is **met by"), ([no, no, lost], "is not met")):
            self.assertIn(want, edge_bench.real_md(rs))

    def test_disagreement_is_counted_three_ways(self):
        n = 40
        e = {"closed": False, "flattened_on": "left", "map_px": [[float(3 * i), 0.0] for i in range(n)], "map_sd_px": [0.3] * n,
             "photo_px": [[float(3 * i), 2.0 if i < 4 else 0.1] for i in range(n)], "photo_sd_px": [0.4] * n, "unseen": []}
        for i in (10, 11, 12, 13):
            e["photo_px"][i] = e["photo_sd_px"][i] = None
        e["unseen"] = [{"from": 10, "to": 11, "why": bd.WHY_NONE}, {"from": 12, "to": 13, "why": bd.WHY_FAINT}]
        room = np.full(n, 4.0)
        room[[10, *range(20, 30)]] = 0.9                                # under two errors together (1.0)
        got = edge_bench.disagree([e], [{"room": room, "sd": np.full(n, 0.4)}])
        self.assertEqual(got, {"fixed": [4, 36], "room": [5, 27], "strict": [6, 38]})

    def test_the_final_seeds_are_refused(self):
        with self.assertRaises(SystemExit):
            edge_bench.prepare_one("star", "clean", 101)

    def test_the_holdout_is_refused(self):
        from geometry import pick
        held = next(f for f, side in pick.splits().items() if side == "holdout")
        (r,) = edge_bench.real([held])
        self.assertIn("weaken the holdout seal", r["error"])


if __name__ == "__main__":
    unittest.main()
