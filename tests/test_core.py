"""Run: python3 -m unittest discover tests"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from db.ids import IdRegistry  # noqa: E402
from db.normalise import country_code, crop, iso_date, partial_date  # noqa: E402
from geo import osgrid  # noqa: E402
from ingest.vigay_parse import norm_id, parse_full, parse_rows  # noqa: E402


class OsGrid(unittest.TestCase):
    def test_os_worked_example(self):
        # Ordnance Survey, "A guide to coordinate systems in Great Britain", annex C
        lat, lon = osgrid.en_to_osgb36(651409.903, 313177.270)
        self.assertAlmostEqual(lat, 52.6575703, places=6)   # 52°39'27.2531"N
        self.assertAlmostEqual(lon, 1.7179216, places=6)    # 1°43'4.5177"E

    def test_wgs84(self):
        lat, lon = osgrid.osgb36_to_wgs84(*osgrid.en_to_osgb36(651409.903, 313177.270))
        self.assertAlmostEqual(lat, 52.65798, places=4)
        self.assertAlmostEqual(lon, 1.71605, places=4)

    def test_parse(self):
        self.assertEqual(osgrid.parse("SU 633202"), (463350, 120250, 100))
        self.assertEqual(osgrid.parse("SU633202"), (463350, 120250, 100))
        self.assertEqual(osgrid.parse("TQ 30 80")[2], 1000)
        self.assertEqual(osgrid.parse("SU 0996 6842")[2], 10)
        for bad in ("", "unknown", "SU 12345", "12 345", "IJ 123456"):
            self.assertIsNone(osgrid.parse(bad), bad)

    def test_silbury(self):
        lat, lon, p = osgrid.to_wgs84("SU 099684")
        self.assertAlmostEqual(lat, 51.415, places=2)
        self.assertAlmostEqual(lon, -1.858, places=2)


class Normalise(unittest.TestCase):
    def test_dates(self):
        self.assertEqual(partial_date("11th May", "2001"), ("2001-05-11", "day"))
        self.assertEqual(partial_date("1st-2nd Jul", "1990"), ("1990-07-01", "day"))
        self.assertEqual(partial_date("May", 2001), ("2001-05", "month"))
        self.assertEqual(partial_date("? Jul", 1990), ("1990-07", "month"))
        self.assertEqual(partial_date("Early September", 1995), ("1995-09", "month"))
        self.assertEqual(partial_date("Sept 3", 1995), ("1995-09-03", "day"))
        self.assertEqual(partial_date("Summer", 1980), ("1980-07", "season"))
        self.assertEqual(partial_date("", 1980), ("1980", "year"))
        self.assertEqual(partial_date("marks seen", 1980), ("1980", "year"))
        self.assertEqual(partial_date("11th May", ""), (None, "unknown"))

    def test_iso_dates(self):
        self.assertEqual(iso_date("2004-07-06"), ("2004-07-06", "day"))
        self.assertEqual(iso_date("2004-00-06"), ("2004", "year"))      # cropcirclesonline photo 429
        self.assertEqual(iso_date("2004-06-31"), ("2004-06", "month"))
        self.assertEqual(iso_date("2004-13"), ("2004", "year"))
        self.assertEqual(iso_date("2004"), ("2004", "year"))
        self.assertEqual(iso_date(""), (None, "unknown"))
        self.assertEqual(iso_date("6 July 2004"), (None, "unknown"))

    def test_country_and_crop(self):
        self.assertEqual(country_code("UK"), "GB")
        self.assertEqual(country_code("Czech Republic"), "CZ")
        self.assertIsNone(country_code("Atlantis"))
        self.assertEqual(crop("Oilseed rape"), "oilseed_rape")
        self.assertEqual(crop("Winter Wheat"), "wheat")
        self.assertEqual(crop("Corn"), "other")
        self.assertEqual(crop(""), "unknown")


class Ids(unittest.TestCase):
    def test_stable_and_sequential(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "id_map.csv"
            reg = IdRegistry(path)
            a = reg.assign("s", "x1", 2001, "GB")
            b = reg.assign("s", "x2", 2001, "GB")
            c = reg.assign("t", "y1", 2001, "GB", same_as=a)
            self.assertEqual((a, b, c), ("CC-2001-GB-0001", "CC-2001-GB-0002", a))
            reg.save()
            reg2 = IdRegistry(path)
            self.assertEqual(reg2.assign("s", "x2", 2001, "GB"), b)
            self.assertEqual(reg2.assign("s", "x3", 2001, "GB"), "CC-2001-GB-0003")
            self.assertEqual(reg2.assign("s", "z", "", None), "CC-0000-XX-0001")


class VigayParse(unittest.TestCase):
    PAGE_2001 = (
        '<table><tr><td>Reference<br><strong>uk01ab</strong></td><td><font size=5>'
        '<strong>Nr Old Winchester Hill</strong></font></td></tr>'
        '<tr><td><strong>Country:</strong><br><font>UK</font></td>'
        '<td><strong>County/State</strong><br><font>Hampshire</font></td></tr>'
        '<tr><td><strong>Year:</strong><br>2001</td><td><strong><a href="#">Date</a> Created:'
        '</strong><br>11th May</td><td><strong><a href="#">Date</a> Reported:</strong><br>13th May'
        '</td></tr></table><table><tr><td><strong>Description:</strong><br>A circle with two rings.'
        '<br><strong>Odd effects:</strong><br>---<br><strong>Additional notes:</strong><br>---</td>'
        '<td><strong>Crop Type:</strong><br>Oilseed rape</td></tr><tr><td><strong>OS Grid Ref:'
        '</strong><br><a href="#">SU 633202</a></td></tr></table>'
        '<table><tr><td><strong>Comments:</strong><br><a href="mailto:x@example.com">A Person</a>'
        ' wrote</td></tr></table>')

    def test_ids(self):
        self.assertEqual(norm_id("uk01ab"), "uk2001ab")
        self.assertEqual(norm_id("as96aa"), "as1996aa")
        self.assertEqual(norm_id("uk2008ak"), "uk2008ak")
        self.assertIsNone(norm_id("search"))

    def test_full_page(self):
        r = parse_full(self.PAGE_2001.encode("latin-1"), "uk2001ab")
        self.assertEqual(r["place"], "Nr Old Winchester Hill")
        self.assertEqual((r["country"], r["county"], r["year"]), ("UK", "Hampshire", "2001"))
        self.assertEqual((r["date_created"], r["date_reported"]), ("11th May", "13th May"))
        self.assertEqual((r["crop"], r["os_grid_ref"]), ("Oilseed rape", "SU 633202"))
        self.assertEqual(r["description"], "A circle with two rings.")
        self.assertEqual(r["odd_effects"], "")
        self.assertNotIn("example.com", str(r))
        self.assertNotIn("A Person", str(r))

    def test_rows_2006(self):
        page = ('<table><tr><td><p><a href="/info.cgi?d=uk1990bi">uk1990bi</a><br>1990<br><b>UK</b></p></td>'
                '<td><p>11th Jul<br>12th Jul</p></td><td><p>Wiltshire</p></td>'
                '<td><p><b><a href="#">Alton Barnes</a></b>&nbsp;<br>A huge pictogram.<br></p></td>'
                '<td><p>Wheat</p></td><td><p><a href="#">SU 116627</a></p></td></tr></table>')
        rows = parse_rows(page.encode())
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual((r["vigay_id"], r["year"], r["country"]), ("uk1990bi", "1990", "UK"))
        self.assertEqual((r["date_created"], r["date_reported"]), ("11th Jul", "12th Jul"))
        self.assertEqual((r["place"], r["crop"], r["os_grid_ref"]), ("Alton Barnes", "Wheat", "SU 116627"))


if __name__ == "__main__":
    unittest.main()


class IccraTest(unittest.TestCase):
    def test_report_title(self):
        import iccra_parse as ip
        t = ip.from_report_title("https://iccra.org/bystate/California/ICCRA - CA - Laguna Canyon, "
                                 "Laguna Beach, Orange County (March 9, 1996).html")
        self.assertEqual(t, {"state": "CA", "place": "Laguna Canyon, Laguna Beach",
                             "county": "Orange County", "date_text": "March 9, 1996"})

    def test_entry_takes_its_own_report(self):
        import iccra_parse as ip
        stray = "https://iccra.org/bystate/California/ICCRA - CA - Mt Palomar (Summer 1955).htm"
        own = "https://iccra.org/bystate/Oregon/ICCRA - OR - Hubbard, Marion County (May 18, 1964).htm"
        self.assertEqual(ip.pick_report([stray, own], "1964"), own)
        self.assertEqual(ip.pick_report([stray], "1964"), "")
