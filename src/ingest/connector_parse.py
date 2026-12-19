"""Parse cached Crop Circle Connector listing pages into records.

    python3 src/ingest/connector_parse.py

One record per formation page linked from a listing page, from the link
text: "Juggler's Lane (2), Nr Cherhill, Wiltshire. Reported 28th August."
Writes data/sources/connector/records.csv (facts only).
"""

import csv
import re
import sys
import urllib.parse
from html import unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import connector  # noqa: E402
from db.normalise import COUNTRIES, country_code  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "data" / "sources" / "connector" / "records.csv"
FIELDS = ["connector_id", "year", "place", "region", "country", "country_from", "date_text",
          "listing_kind", "link_text", "formation_url", "listing_url"]

# link text that names a formation: "Place, nr Town, County. Reported 2nd July."
ENTRY = re.compile(r"^(?=.{8,200}$)[^,]{2,80},.*(\b(Reported|Formed|Appeared|Discovered|Found)\b"
                   r"|\b[A-Z][a-z]+(shire|set|sex|ey|on|wall|folk|ent)\b\.?\s*$"
                   r"|\((early|mid|late)?\s*[A-Z][a-z]+\))", re.S)

US_STATES = {"alabama", "alaska", "arizona", "arkansas", "california", "colorado", "connecticut",
             "delaware", "florida", "georgia", "hawaii", "idaho", "illinois", "indiana", "iowa",
             "kansas", "kentucky", "louisiana", "maine", "maryland", "massachusetts", "michigan",
             "minnesota", "mississippi", "missouri", "montana", "nebraska", "nevada",
             "new hampshire", "new jersey", "new mexico", "new york", "north carolina",
             "north dakota", "ohio", "oklahoma", "oregon", "pennsylvania", "rhode island",
             "south carolina", "south dakota", "tennessee", "texas", "utah", "vermont", "virginia",
             "washington", "west virginia", "wisconsin", "wyoming"}
UK_PARTS = {"scotland", "wales", "england", "northern ireland", "isle of wight", "uk"}


def text(html):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", html or ""))).strip()


def year_of(url):
    sec = connector.section(url) or ""
    m = re.search(r"((?:19|20)\d\d)", sec)
    if m:
        return m.group(1)
    m = re.search(r"inter(\d{2})/", sec, re.I)
    return ("19" + m.group(1)) if m else ""


def kind_of(listing_url):
    name = Path(listing_url).name.lower()
    if "rumour" in name:
        return "rumour"
    if "ghost" in name:
        return "ghost"
    if re.search(r"/inter", listing_url, re.I) or re.match(r"(inter|germ)", name):
        return "international"
    return "main"


def split_entry(t):
    """'Place (2), Nr Town, County. Reported 28th August.' -> (place, region, date_text)."""
    m = re.search(r"\b(?:Reported|Formed|Appeared|Discovered|Found)\s*:?\s*(?:on\s+)?(.*?)\.?\s*$", t, re.I)
    if not m:                                       # "Kings Sombourn, ... (Early May)"
        m = re.search(r"\(([^)]*\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b[^)]*)\)\s*\.?$", t, re.I)
    date_text = m.group(1).strip() if m else ""
    loc = t[: m.start()] if m else t
    loc = loc.strip(" .,;")
    parts = [p.strip(" .") for p in re.split(r"[,.]\s*", loc) if p.strip(" .")]
    if not parts:
        return "", "", date_text
    return parts[0], ", ".join(parts[1:]), date_text


CA_PROVINCES = {"alberta", "british columbia", "manitoba", "new brunswick", "newfoundland",
                "nova scotia", "ontario", "quebec", "saskatchewan", "prince edward island"}


# regions a foreign entry may name instead of its country
REGIONS = {"sicily": "IT", "sardinia": "IT", "tuscany": "IT", "noord brabant": "NL",
           "noord-brabant": "NL", "north brabant": "NL", "zeeland": "NL", "friesland": "NL",
           "north holland": "NL", "south holland": "NL", "southern holland": "NL",
           "noord holland": "NL", "zuid holland": "NL", "gelderland": "NL", "drenthe": "NL",
           "alsace": "FR", "pas-de-calais": "FR", "hauts-de-france": "FR", "normandy": "FR",
           "brittany": "FR", "thurgau": "CH", "aargau": "CH", "bayern": "DE", "bavaria": "DE",
           "niedersachsen": "DE", "lower saxony": "DE", "hessen": "DE", "hessia": "DE",
           "mecklenburg": "DE", "baden": "DE", "wurttemberg": "DE", "schleswig": "DE",
           "nordrhein": "DE", "swietokrzyska": "PL", "santa catarina": "BR", "santa catarin": "BR", "shiraz": "IR", "guernsey": "GG",
           "jersey": "JE", "demark": "DK", "sjælland": "DK", "jutland": "DK"}
REGIONS_UK_AMBIGUOUS = {"baden", "jersey"}        # names that also occur in English places


def country_in_text(low, uk_page):
    """A country (or a region that implies one) named anywhere in the text."""
    for name in sorted(COUNTRIES, key=len, reverse=True):
        if len(name) > 3 and re.search(rf"\b{re.escape(name)}\b", low):
            return COUNTRIES[name]
    if re.search(r"\busa\b", low):
        return "US"
    if re.search(r"\bcanda\b", low):
        return "CA"
    for name, cc in REGIONS.items():
        if uk_page and name in REGIONS_UK_AMBIGUOUS:
            continue
        if re.search(rf"\b{re.escape(name)}\b", low):
            return cc
    if not uk_page:     # on UK pages, Washington or Georgia may be an English place
        if any(re.search(rf"\b{x}\b", low) for x in CA_PROVINCES):
            return "CA"
        if any(re.search(rf"\b{x}\b", low) for x in US_STATES):
            return "US"
    return None


def page_country(listing_url):
    """International pages split by country: germany2009.html, usa2008.htm, Czech2009.html."""
    stem = re.sub(r"\d+[a-z]?$", "", Path(listing_url).stem.lower())
    stem = {"czech": "czech republic", "holland": "netherlands", "dutch": "netherlands",
            "belguim": "belgium", "russian": "russia", "german": "germany", "polish": "poland",
            "italian": "italy", "swiss": "switzerland", "brazilian": "brazil",
            "canadian": "canada", "iran": "iran"}.get(stem, stem)
    return country_code(stem)


def country_of(region, place, listing_kind, listing_url=""):
    parts = [x.strip() for x in (region or place).split(",") if x.strip()]
    if parts and parts[-1].lower() in ("north america", "america", "n. america"):
        prev = [x.lower() for x in parts[:-1]]
        if any(x in CA_PROVINCES for x in prev):
            return "CA", "text"
        if any(x in US_STATES for x in prev):
            return "US", "text"
    last = (region.split(",")[-1] if region else place).strip()
    last = re.sub(r"^the\s+", "", last, flags=re.I)
    cc = country_code(last)
    if cc:
        return cc, "text"
    if last.lower() in UK_PARTS:
        return "GB", "text"
    uk_page = listing_kind in ("main", "rumour", "ghost")
    if uk_page and last.lower() in US_STATES and last.lower() not in ("washington", "georgia"):
        return "US", "text"
    cc = country_in_text(f"{place}, {region}".lower(), uk_page)
    if cc:
        return cc, "text"
    cc = page_country(listing_url)
    if cc:
        return cc, "listing_page"
    if uk_page:
        return "GB", "uk_page"          # the UK pages name a county, not a country
    return "", ""


def run():
    c = connector.cache
    by_url = {r["url"]: r for r in c.manifest.values() if r.get("url")}
    records = {}
    for url, rec in sorted(by_url.items()):
        if rec["status"] != 200 or not rec.get("path"):
            continue
        listing = connector.canonical(url)
        if not connector.is_listing(listing):
            continue
        body = (c.dir / rec["path"]).read_bytes()
        kind = kind_of(listing)
        for f_url, inner in connector.anchors(body, listing):
            # newer years keep formation pages in a subfolder; older years in the year folder
            if not (connector.is_formation(f_url) or connector.is_listing(f_url)):
                continue
            t = text(inner)
            if not ENTRY.search(t):
                continue                # thumbnails, month links, navigation
            fid = re.sub(r"^/archives", "", urllib.parse.urlsplit(f_url).path)
            fid = re.sub(r"\.html?$", "", fid).strip("/")
            place, region, date_text = split_entry(t)
            cc, cfrom = country_of(region, place, kind, listing)
            row = {"connector_id": fid, "year": year_of(f_url) or year_of(listing), "place": place,
                   "region": region, "country": cc, "country_from": cfrom, "date_text": date_text,
                   "listing_kind": kind, "link_text": t[:200], "formation_url": f_url,
                   "listing_url": listing}
            old = records.get(fid)
            # keep the fullest entry; a main listing beats a rumour listing of the same page
            if old is None or (bool(date_text), kind == "main", len(t)) > \
                    (bool(old["date_text"]), old["listing_kind"] == "main", len(old["link_text"])):
                records[fid] = row
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for k in sorted(records):
            w.writerow(records[k])
    kinds = {}
    for r in records.values():
        kinds[r["listing_kind"]] = kinds.get(r["listing_kind"], 0) + 1
    print(f"connector: {len(records)} formation pages linked {kinds} -> {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    run()
