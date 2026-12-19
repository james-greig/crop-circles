import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ingest import observe  # noqa: E402


class Find(unittest.TestCase):
    def kinds(self, text):
        return [(k, neg) for _, k, _, neg, _ in observe.find(text)]

    def test_cues(self):
        self.assertIn(("witness_light", False), self.kinds("Two witnesses saw orange lights over the field."))
        self.assertIn(("radiation", False), self.kinds("Increased readings on a Geiger counter."))
        self.assertIn(("hoax", False), self.kinds("The sheriff declared it a hoax."))
        self.assertIn(("node_changes", False), self.kinds("The nodes were elongated on the bent stems."))

    def test_negation(self):
        self.assertIn(("construction_mark", True), self.kinds("There were no footprints anywhere."))
        self.assertIn(("made_by_named_team", True), self.kinds("Stems show it isnt mechanically made by people."))

    def test_sentence_numbers(self):
        found = observe.find("A circle was found. Later, lights were seen nearby.")
        self.assertEqual([(k, n) for _, k, _, _, n in found], [("witness_light", 2)])

    def test_iccra_body(self):
        text = ("ICCRA - Ohio | Home Reported Crop Circles for the State of Ohio - X (1979) "
                "Multiple circles. Eyewitness report only. City / County / Date: Y (1980)")
        self.assertEqual(observe.iccra_body(text), "Multiple circles. Eyewitness report only. ")


if __name__ == "__main__":
    unittest.main()
