import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "ingest"))

import connector  # noqa: E402
import connector_parse as cp  # noqa: E402


class ConnectorTest(unittest.TestCase):
    def test_urls(self):
        a = "https://www.cropcirclearchives.co.uk/archives/"
        self.assertTrue(connector.is_listing(a + "2005/august2005.html"))
        self.assertTrue(connector.is_formation(a + "2005/Juggler/juggler2005a.html"))
        self.assertTrue(connector.is_listing(a + "Inter95/inter95.html"))
        self.assertFalse(connector.is_listing("https://www.cropcircleconnector.com/anasazi/faq98.html"))

    def test_entry(self):
        t = "Juggler's Lane (2), Nr Cherhill, Wiltshire. Reported 28th August."
        self.assertTrue(cp.ENTRY.search(t))
        self.assertEqual(cp.split_entry(t), ("Juggler's Lane (2)", "Nr Cherhill, Wiltshire", "28th August"))
        self.assertEqual(cp.split_entry("Punchbowl, Cheesefoot Head, Nr Winchester, Hampshire. Formed 18th May.")[2],
                         "18th May")
        self.assertFalse(cp.ENTRY.search("APRIL"))
        self.assertFalse(cp.ENTRY.search("Image Use Policy"))

    def test_country(self):
        self.assertEqual(cp.country_of("Nr Cherhill, Wiltshire", "Juggler's Lane", "main"), ("GB", "uk_page"))
        self.assertEqual(cp.country_of("California, North America", "Gilroy", "international"), ("US", "text"))
        self.assertEqual(cp.country_of("Kassel, Hessen - Germany", "Ehlen", "international"), ("DE", "text"))
        self.assertEqual(cp.country_of("Liberec, The Czech Republic", "Bohdankov", "main"), ("CZ", "text"))


if __name__ == "__main__":
    unittest.main()
