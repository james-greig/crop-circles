"""The candidate list for T-M1c, T-M1e and T-D1 (docs/encoded-content.md)."""
import csv
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from analysis import encoded  # noqa: E402


def row(**kw):
    base = {"formation_id": "CC-2000-GB-0001", "split": "explore", "kind": "ring", "diagram_type": "", "cells": "16",
            "cells_how": "counted", "repeats": "no", "certainty": "clear", "photo": "readable",
            "photo_url": "https://example.org/a.jpg", "picture": "photo", "found_by": "photo", "t_m1e": "no",
            "source_url": "https://example.org/a", "claimed_reading": "", "claimed_by": "", "claim_url": "",
            "note": "", "reviewed_by": "tester", "reviewed_at": "2026-12-25"}
    return {**base, **kw}


class Rules(unittest.TestCase):
    def test_good_rows_pass(self):
        orbits = {"kind": "diagram", "diagram_type": "orbits", "repeats": "", "t_m1e": "yes"}
        claim = {"claimed_reading": "Claim: a date", "claimed_by": "a visitor", "claim_url": "https://example.org/b"}
        for good in ({}, orbits, claim, {"cells": "", "cells_how": ""},
                     {"photo": "none", "photo_url": "", "picture": ""}, {"kind": "other", "repeats": "", **claim}):
            self.assertEqual(encoded.problems(row(**good)), [], good)

    def test_a_row_that_breaks_a_rule_is_refused(self):
        for bad in ({"split": "holdout"}, {"kind": "spiral"}, {"cells": "7"}, {"cells": "about 20"}, {"cells_how": ""},
                    {"repeats": ""}, {"diagram_type": "stars"}, {"kind": "diagram", "repeats": ""}, {"t_m1e": "yes"},
                    {"certainty": ""}, {"photo": "good"}, {"photo": "none"}, {"picture": ""}, {"found_by": "fame"},
                    {"claimed_reading": "Claim: a date"}, {"kind": "other", "repeats": ""}, {"source_url": ""},
                    {"claimed_reading": "a date", "claimed_by": "x", "claim_url": "https://example.org"},
                    {"kind": "diagram", "diagram_type": "other", "repeats": "", "t_m1e": "yes"}, {"reviewed_by": ""}):
            self.assertTrue(encoded.problems(row(**bad)), bad)


class Words(unittest.TestCase):
    def test_whole_words_and_endings(self):
        for text in ("a binary code", "it was Decoded by", "the planets shown", "bar codes", "star map"):
            self.assertTrue(encoded.WORD_RE.search(text), text)
        for text in ("a picture of orange barley", "picnic", "marshland", "a lettered stone"):
            self.assertFalse(encoded.WORD_RE.search(text), text)

    def test_photos_and_text_stay_outside_the_repo(self):
        with self.assertRaises(SystemExit):
            encoded._outside_repo(ROOT / "data")


@unittest.skipUnless(encoded.CANDIDATES.exists(), "no candidates collected yet")
class File(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = encoded.read()

    def test_every_row_keeps_the_rules(self):
        for n, r in enumerate(self.rows, 2):
            self.assertEqual(list(r), encoded.FIELDS)
            self.assertEqual(encoded.problems(r), [], f"line {n}")

    def test_one_row_per_formation_and_kind(self):
        seen = Counter((r["formation_id"], r["kind"], r["diagram_type"]) for r in self.rows)
        self.assertEqual([k for k, n in seen.items() if n > 1], [])

    def test_only_exploration_formations(self):
        with (ROOT / "data" / "analysis" / "split.csv").open(newline="") as f:
            side = {r["formation_id"]: r["split"] for r in csv.DictReader(f)}
        self.assertEqual([r["formation_id"] for r in self.rows if side[r["formation_id"]] != "explore"], [])

    def test_every_formation_is_still_in_the_index(self):
        # split.csv keeps the ids of formations merged into others, so it cannot show this
        with (ROOT / "data" / "index" / "formations.csv").open(newline="") as f:
            ids = {r["id"] for r in csv.DictReader(f)}
        self.assertEqual([r["formation_id"] for r in self.rows if r["formation_id"] not in ids], [])


if __name__ == "__main__":
    unittest.main()
