"""The real-photo benchmark's photo list and check (src/benchmark/fetch_photos.py). No network."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from benchmark import fetch_photos as fp  # noqa: E402


class BenchmarkPhotos(unittest.TestCase):
    def test_a_holdout_record_is_refused(self):
        """One formation outside the exploration split stops the whole list."""
        with mock.patch.object(fp.trace, "check_side", side_effect=SystemExit("holdout")) as side:
            with self.assertRaises(SystemExit):
                fp.wanted()
        self.assertFalse(side.call_args[0][1])          # never asks for the holdout

    def test_lists_every_record_and_second_photo(self):
        items = fp.wanted()
        self.assertEqual(len(items), len(list(fp.RECORDS.glob("*.json"))) + len(list(fp.PAIRS.glob("*.json"))))
        self.assertTrue(all(url and len(sha) == 64 for _, _, url, sha in items))

    def test_check_tells_missing_and_changed_photos_apart(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "a.jpg").write_bytes(b"as solved")
            (d / "b.jpg").write_bytes(b"changed since")
            sha = hashlib.sha256(b"as solved").hexdigest()
            man = {"u/a": {"outcome": "ok", "path": "a.jpg"}, "u/b": {"outcome": "ok", "path": "b.jpg"},
                   "u/c": {"outcome": "missing", "path": None}}
            with mock.patch.object(fp.photo_fetch, "read_manifest", return_value=man), \
                    mock.patch.object(fp.photo_fetch, "DIR", d):
                got = fp.check([("F", "picked", u, sha) for u in ("u/a", "u/b", "u/c", "u/d")])
        self.assertEqual(got, {"u/a": "ok", "u/b": "different bytes", "u/c": "missing", "u/d": "missing"})


if __name__ == "__main__":
    unittest.main()
