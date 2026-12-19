"""Offline gazetteers: OS Open Names (Great Britain) and GeoNames (worldwide).

Both are read straight from their zip files in the cache
($CC_CACHE/gazetteer, see data/geo/README.md); nothing is extracted or
committed. Only names the records ask for are kept, so memory stays small.

A Feature is one named place:
  name, lat, lon   WGS84
  kind             city, town, village, hamlet, landform, wood, site or
                   municipality (an administrative area small enough to
                   stand for a village, as many are in Italy or Germany)
  labels           the normalised names of the areas it lies in (county,
                   district, state, region), for checking a record's region
  source, ref      "os" or "geonames", and the gazetteer's own ID
"""

import csv
import io
import zipfile
from collections import defaultdict, namedtuple
from pathlib import Path

from geo import osgrid
from geo.places import norm

Feature = namedtuple("Feature", "name lat lon kind labels source ref")

OS_KINDS = {
    "City": "city", "Town": "town", "Village": "village", "Hamlet": "hamlet",
    "Other Settlement": "hamlet", "Suburban Area": "town",
    "Woodland Or Forest": "wood",
}
OS_TYPES = {"populatedPlace", "landform", "landcover", "other"}

# GeoNames feature codes kept, beyond P (populated places).
GN_KINDS = {"T": "landform", "V": "wood", "S": "site"}
GN_ADMIN_KEEP = {"ADM3", "ADM4", "ADM5", "ADMD"}
GN_LOCALITY = {"LCTY"}

# Postal abbreviations records use for states and provinces whose GeoNames admin1 codes are numbers.
STATE_ABBREV = {
    "CA": {"Alberta": "AB", "British Columbia": "BC", "Manitoba": "MB", "New Brunswick": "NB",
           "Newfoundland and Labrador": "NL", "Nova Scotia": "NS", "Ontario": "ON",
           "Prince Edward Island": "PE", "Quebec": "QC", "Saskatchewan": "SK",
           "Northwest Territories": "NT", "Nunavut": "NU", "Yukon": "YT"},
    "AU": {"New South Wales": "NSW", "Victoria": "VIC", "Queensland": "QLD",
           "South Australia": "SA", "Western Australia": "WA", "Tasmania": "TAS",
           "Northern Territory": "NT", "Australian Capital Territory": "ACT"},
    "BR": {"Acre": "AC", "Alagoas": "AL", "Amapa": "AP", "Amazonas": "AM", "Bahia": "BA",
           "Ceara": "CE", "Federal District": "DF", "Espirito Santo": "ES", "Goias": "GO",
           "Maranhao": "MA", "Mato Grosso": "MT", "Mato Grosso do Sul": "MS",
           "Minas Gerais": "MG", "Para": "PA", "Paraiba": "PB", "Parana": "PR",
           "Pernambuco": "PE", "Piaui": "PI", "Rio de Janeiro": "RJ",
           "Rio Grande do Norte": "RN", "Rio Grande do Sul": "RS", "Rondonia": "RO",
           "Roraima": "RR", "Santa Catarina": "SC", "Sao Paulo": "SP", "Sergipe": "SE",
           "Tocantins": "TO"},
}


def _os_kind(type_, local_type):
    if local_type in OS_KINDS:
        return OS_KINDS[local_type]
    if type_ == "landform":
        return "landform"
    if type_ == "landcover":
        return "wood"
    return "site"


def _gn_kind(fclass, fcode, population):
    if fclass == "P":
        if population >= 100_000:
            return "city"
        if population >= 10_000:
            return "town"
        return "village"
    if fclass == "A" and fcode in GN_ADMIN_KEEP:
        return "municipality"
    if fclass == "L" and fcode in GN_LOCALITY:
        return "hamlet"
    return GN_KINDS.get(fclass)


class Gazetteer:
    """Features by country and normalised name, and every area label seen per country."""

    def __init__(self):
        self.features = defaultdict(list)     # (country, norm name) -> [Feature]
        self.labels = defaultdict(set)        # country -> {norm area label}
        self.versions = {}                    # source -> description of the file read

    def add(self, country, names, feature):
        for n in {norm(x) for x in names if x}:
            if n:
                self.features[(country, n)].append(feature)

    def lookup(self, country, name):
        return self.features.get((country, name), [])

    def is_area(self, country, name):
        return name in self.labels[country]

    # ---- OS Open Names -------------------------------------------------
    def load_os(self, zip_path, wanted):
        """Read opname_csv_gb.zip. wanted: set of normalised names to keep."""
        zip_path = Path(zip_path)
        with zipfile.ZipFile(zip_path) as z:
            header_name = next(n for n in z.namelist() if n.lower().endswith("header.csv"))
            header = next(csv.reader(io.TextIOWrapper(z.open(header_name), encoding="utf-8-sig")))
            col = {h.strip(): i for i, h in enumerate(header)}
            data = [n for n in z.namelist()
                    if n.lower().endswith(".csv") and "data" in n.lower().split("/")[:-1]]
            for member in data:
                with z.open(member) as f:
                    for row in csv.reader(io.TextIOWrapper(f, encoding="utf-8")):
                        self._os_row(row, col, wanted)
        self.versions["os"] = f"{zip_path.name}, {zip_path.stat().st_size} bytes"

    def _os_row(self, row, col, wanted):
        type_, local_type = row[col["TYPE"]], row[col["LOCAL_TYPE"]]
        if type_ not in OS_TYPES or local_type == "Postcode":
            return
        area = [row[col[k]] for k in ("DISTRICT_BOROUGH", "COUNTY_UNITARY", "REGION", "COUNTRY")]
        labels = frozenset(norm(a) for a in area if a)
        self.labels["GB"].update(labels)
        names = [row[col["NAME1"]], row[col["NAME2"]]]
        if not any(norm(n) in wanted for n in names if n):
            return
        e, n = float(row[col["GEOMETRY_X"]]), float(row[col["GEOMETRY_Y"]])
        lat, lon = osgrid.osgb36_to_wgs84(*osgrid.en_to_osgb36(e, n))
        self.add("GB", names, Feature(names[0], round(lat, 6), round(lon, 6),
                                      _os_kind(type_, local_type), labels, "os", row[col["ID"]]))

    # ---- GeoNames ------------------------------------------------------
    def load_geonames(self, folder, countries, wanted):
        """Read <CC>.zip per country, with admin1CodesASCII.txt and admin2Codes.txt for area names."""
        folder = Path(folder)
        admin = defaultdict(set)   # "CC.A1" or "CC.A1.A2" -> {names}
        for fname in ("admin1CodesASCII.txt", "admin2Codes.txt"):
            with (folder / fname).open(encoding="utf-8") as f:
                for line in f:
                    code, name, ascii_name = line.rstrip("\n").split("\t")[:3]
                    admin[code].update({name, ascii_name})
        for cc in countries:
            path = folder / f"{cc}.zip"
            if not path.exists():
                continue
            with zipfile.ZipFile(path) as z, z.open(f"{cc}.txt") as f:
                for line in io.TextIOWrapper(f, encoding="utf-8"):
                    self._gn_row(line.rstrip("\n").split("\t"), admin, wanted)
            self.versions[f"geonames:{cc}"] = f"{path.name}, {path.stat().st_size} bytes"

    def _gn_row(self, r, admin, wanted):
        if len(r) < 15:
            return
        cc, a1, a2 = r[8], r[10], r[11]
        area = set(admin.get(f"{cc}.{a1}", ())) | set(admin.get(f"{cc}.{a1}.{a2}", ()))
        if cc == "US":
            area.add(a1)     # GeoNames uses postal codes (MN, WV) for US states
        abbrev = STATE_ABBREV.get(cc, {})
        area |= {abbrev[a] for a in admin.get(f"{cc}.{a1}", ()) if a in abbrev}
        labels = frozenset(norm(a) for a in area if a)
        self.labels[cc].update(labels)
        if r[6] == "A" and r[7] in ("ADM1", "ADM2"):
            return
        kind = _gn_kind(r[6], r[7], int(r[14] or 0))
        if not kind:
            return
        alt = [a for a in r[3].split(",") if len(a) >= 3 and any(c.isalpha() for c in a)]
        names = [r[1], r[2]] + alt
        if not any(norm(n) in wanted for n in names):
            return
        self.add(cc, names, Feature(r[1], float(r[4]), float(r[5]), kind, labels, "geonames", r[0]))
