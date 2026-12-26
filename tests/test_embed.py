"""Embeddings for T-M4a (embed.py, embed_checks.py): the holdout guard, which photos are used, the checks' sums.

The checks need numpy (the separate environment, README.md) and are skipped otherwise. No model is loaded.
"""

import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from analysis import embed  # noqa: E402

try:
    import numpy as np
    from analysis import embed_checks as checks
except ImportError:
    np = checks = None


def bundle(tmp, split="explore"):
    tmp = Path(tmp)
    (tmp / "MANIFEST.json").write_text(json.dumps({"split": split}))
    conn = sqlite3.connect(tmp / "index.sqlite")
    conn.execute("CREATE TABLE photos (formation_id, source, photo_url, how, credit)")
    conn.executemany("INSERT INTO photos VALUES (?,?,?,?,?)", [
        ("A", "s", "http://x/a1.jpg", "img", None), ("A", "s", "http://x/a1-again.jpg", "img", "Ann"),
        ("A", "s", "http://x/stock.jpg", "img", None), ("B", "s", "http://x/stock.jpg", "img", None),
        ("B", "s", "http://x/tiny.jpg", "img", None), ("B", "s", "http://x/lost.jpg", "img", None)])
    conn.commit()
    conn.close()
    ok = {"outcome": "ok", "width": 800, "height": 600, "path": "files/x.jpg"}
    return tmp, {"http://x/a1.jpg": dict(ok, sha256="1"), "http://x/a1-again.jpg": dict(ok, sha256="1"),
                 "http://x/stock.jpg": dict(ok, sha256="2"), "http://x/tiny.jpg": dict(ok, sha256="3", height=90),
                 "http://x/lost.jpg": {"outcome": "gone"}}


class Photos(unittest.TestCase):
    def test_holdout_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            b, manifest = bundle(tmp, "holdout")
            with self.assertRaises(SystemExit):
                embed.bundle_photos(b, manifest)

    def test_usable(self):
        with tempfile.TemporaryDirectory() as tmp:
            photos = embed.bundle_photos(*bundle(tmp))
        self.assertEqual([(p["formation_id"], p["sha256"], p["credit"], p["formations"]) for p in photos],
                         [("A", "1", "Ann", 1), ("A", "2", None, 2), ("B", "2", None, 2), ("B", "3", None, 1)])
        self.assertEqual([p["sha256"] for p in embed.usable(photos)], ["1"])     # not the stock picture, not the tiny one

    def test_shortlist_takes_photographers_in_turn(self):
        def p(i, credit, name="p"):
            return {"formation_id": "A", "sha256": str(i), "credit": credit, "url": f"http://x/{name}{i}.jpg",
                    "width": 800, "height": 600}
        photos = [p(i, "Ann") for i in range(9)] + [p(20, "Bob", "ground"), p(21, "Bob", "overhead")]
        got = embed.shortlist(photos, 3)
        self.assertEqual({q["credit"] for q in got}, {"Ann", "Bob"})
        self.assertIn("21", [q["sha256"] for q in got])                          # Bob's overhead shot before his ground shot
        self.assertEqual(len(got), 3)


@unittest.skipIf(checks is None, "needs numpy (the separate environment)")
class Checks(unittest.TestCase):
    def test_more_often(self):
        self.assertEqual(checks.more_often([3, 4], [1, 2]), 1.0)
        self.assertEqual(checks.more_often([1, 2], [1, 2]), 0.5)
        self.assertEqual(checks.more_often([0], [1, 2]), 0.0)

    def test_formation_vector_weighs_photographers_equally(self):
        photos = [{"formation_id": "A", "sha256": s, "credit": c} for s, c in (("1", "Ann"), ("2", "Ann"), ("3", "Bob"))]
        v = checks.formation_vectors(photos, {"1": np.array([1.0, 0]), "2": np.array([1.0, 0]), "3": np.array([0, 1.0])})
        np.testing.assert_allclose(v["A"], [2 ** -0.5] * 2)

    def test_same_picture_under_two_formations_is_dropped(self):
        photos = [{"formation_id": f, "sha256": s} for f, s in (("A", "1"), ("B", "2"), ("C", "3"), ("C", "4"))]
        same = np.array([1.0, 0])
        vectors = {"1": same, "2": same, "3": np.array([0, 1.0]), "4": np.array([0, 1.0])}
        keep, checks.average_hashes = checks.average_hashes, lambda ps: np.ones((len(ps), 64), np.float32)
        try:
            kept, dropped = checks.drop_filed_twice(photos, vectors)
        finally:
            checks.average_hashes = keep
        self.assertEqual([p["sha256"] for p in dropped], ["1", "2"])             # 3 and 4 are one formation's
        self.assertEqual([p["sha256"] for p in kept], ["3", "4"])

    def drawings_check(self, design_weight, field_weight):
        """Check 3 on made-up formations whose photos mix a design (their drawing) with a field (their corners)."""
        rng = np.random.default_rng(1)
        n = 60

        def unit(a):
            return a / np.linalg.norm(a, axis=1, keepdims=True)
        design, field = unit(rng.normal(size=(n, 8))), unit(rng.normal(size=(n, 8)))
        photo = unit(np.hstack([design_weight * design, field_weight * field]))
        ids = [f"F{i}" for i in range(n)]
        photos = [{"formation_id": f, "sha256": f, "credit": f} for f in ids]
        info = {f: {"doy": int(rng.integers(150, 240)), "year": 2000 + i % 5, "crop": "wheat"} for i, f in enumerate(ids)}
        pad = np.zeros((n, 8))
        whole = dict(zip(ids, unit(np.hstack([design, pad]))))
        return checks.check_drawings(photos, photos, dict(zip(ids, photo)), whole, dict(zip(ids, field)), info,
                                     {f: f for f in ids}, log=lambda *_: None)

    def test_drawings_check_tells_design_from_field(self):
        r = self.drawings_check(2.0, 1.0)
        self.assertGreater(r["difference, 95%"][0], 0)
        self.assertGreater(r["own drawing picked over another"], 0.95)
        r = self.drawings_check(1.0, 2.0)
        self.assertLess(r["difference, 95%"][1], 0)


if __name__ == "__main__":
    unittest.main()
