"""Parse cached ICCRA pages into records.

    python3 src/ingest/iccra_parse.py

Each year page lists that year's formations as "DATE - Place, County, ST",
most linked to a report page. Report pages add the crop type. Writes
data/sources/iccra/records.csv (facts only); report text (descriptions,
witness and lab notes, origin claims) stays in the cache for the
observations and claims layers.
"""

import csv
import re
import sys
import urllib.parse
from html import unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import iccra  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "data" / "sources" / "iccra" / "records.csv"
FIELDS = ["iccra_id", "year", "date_text", "state", "county", "place", "crop", "report_url",
          "year_page"]

STATES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California",
    "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware", "FL": "Florida", "GA": "Georgia",
    "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa",
    "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland",
    "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi",
    "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire",
    "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York", "NC": "North Carolina",
    "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania",
    "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee",
    "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington",
    "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
}
STATE_NAMES = {v.lower(): k for k, v in STATES.items()} | {"iowa": "IA"}


def text(html):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", html or ""))).strip()


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:70]


def split_location(loc):
    """'Laguna Canyon, Laguna Beach, Orange County' -> (place, county)."""
    loc = re.sub(r"[\ufffd\xa0]", " ", loc)
    parts = [p.strip() for p in loc.split(",") if p.strip()]
    parts = [p for p in parts if p.lower() not in STATE_NAMES]          # state repeated
    parts = [p for p in parts if not re.fullmatch(r"\[?unknown\]?( county)?", p, re.I)]
    county = next((p for p in reversed(parts) if re.search(r"\bcounty\b|\bparish\b", p, re.I)), "")
    place = ", ".join(p for p in parts if p != county)
    return place, county


def report_name(url):
    """Readable file name of a report URL, also used as its ID."""
    url, _, frag = url.partition("#")
    name = urllib.parse.unquote(Path(url).stem, encoding="latin-1")
    name = name + (f" #{frag}" if frag else "")
    return re.sub(r"\s+", " ", name.replace("\xa0", " ")).strip()


def from_report_title(url):
    """'.../ICCRA - CA - Laguna Canyon, ..., Orange County (March 9, 1996).html'."""
    name = report_name(url)
    name = re.sub(r"\s*#\w+$", "", name)
    name = re.sub(r"\)\s*\d+$", ")", name)            # "(May 26, 1998)2" -> second page
    m = re.match(r"ICCRA\s*-\s*([A-Za-z ]+?)\s*-\s*(.*?)\s*\(([^)]*)\)\s*$", name)
    if not m:
        return None
    st = m.group(1).strip()
    st = st.upper() if st.upper() in STATES else STATE_NAMES.get(st.lower(), st)
    place, county = split_location(m.group(2))
    return {"state": st, "place": place, "county": county, "date_text": m.group(3).strip()}


def from_heading(body):
    """'Reported Crop Circles for the State of Ohio - Middletown, Butler County (1941)'."""
    if not body:
        return None
    t = text(re.sub(r"(?is)<(script|style).*?</\1>", "", iccra.decode(body)))
    m = re.search(r"for the State\s+of\s+([A-Za-z ]+?)\s*-\s*(.*?)\s*\(([^)]*\d{4}[^)]*)\)", t)
    if not m:                       # "Reported Crop Circles from 1883 - Oskaloosa, Mahaska County, Iowa A family..."
        names = "|".join(sorted(STATES.values(), key=len, reverse=True))
        m2 = re.search(rf"Reported Crop Circles from (\d{{4}})\s*-\s*(.*?,\s*({names}))\b", t)
        if m2:
            loc = m2.group(2)[: -len(m2.group(3))].rstrip(", ")
            place, county = split_location(loc)
            return {"state": STATE_NAMES[m2.group(3).lower()], "place": place, "county": county,
                    "date_text": m2.group(1)}
        m2 = re.search(r"Reported Crop Circles from (\d{4})\s*-\s*(.{0,60}?USA)", t)
        if m2:                      # 1847: "General area of the Midwestern USA"
            return {"state": "", "place": m2.group(2), "county": "", "date_text": m2.group(1)}
        return None
    place, county = split_location(m.group(2))
    return {"state": STATE_NAMES.get(m.group(1).strip().lower(), m.group(1).strip()),
            "place": place, "county": county, "date_text": m.group(3).strip()}


def pick_report(hrefs, year):
    """The entry's own report: a segment can also hold a stray link from higher up
    the page, so take the last link whose file name carries the entry's year (or no
    year at all, as in ICCRA_Dellroy_1965-style names that don't parse)."""
    for u in reversed(hrefs):
        if year in report_name(u):
            return u
    return ""


def parse_year_page(body, page_url):
    """List entries: (date_text, location text, state, report URL or '')."""
    s = iccra.decode(body)
    s = re.sub(r"(?is)<(script|style).*?</\1>", "", s)
    out = []
    for seg in re.split(r"(?i)<br\s*/?>|</p>|</li>|</tr>", s):
        t = text(seg)
        m = re.match(r"^((?:[A-Z][a-z]+\.?,?\s*)?(?:\d{1,2}(?:-\d{1,2})?,?\s*)?\d{4}"
                     r"|[A-Z][a-z]+(?:\s*-\s*[A-Z][a-z]+)?,?\s+\d{4})\s*-\s*(.+)$", t)
        if m:
            date_text, loc = m.group(1).strip(), m.group(2).strip()
        else:                       # 1968 style: "Place, County, ST (Date)"
            m = re.match(r"^(.+?,\s*[A-Z]{2})\.?\s*\(([^)]*\d{4}[^)]*)\)\s*$", t)
            if not m:
                continue
            date_text, loc = m.group(2).strip(), m.group(1).strip()
        st_m = re.search(r",\s*([A-Za-z]{2})\.?$", loc)
        state = st_m.group(1).upper() if st_m else ""
        if st_m:
            loc = loc[:st_m.start()]
        hrefs = [u for u in iccra.links(seg.encode("utf-8"), page_url) if iccra.is_report(u)]
        year = re.findall(r"\d{4}", date_text)[-1]
        out.append((date_text, loc, state, pick_report(hrefs, year)))
    return out


def parse_report(body):
    s = text(re.sub(r"(?is)<(script|style).*?</\1>", "", iccra.decode(body)))
    crop = ""
    m = re.search(r"Crop\s+type:\s*(.*?)(?:Source|Photo|Diagram|Additional|City\s*/|$)", s, re.I)
    if m:
        crop = m.group(1).strip(" ,.&")[:80]
    return {"crop": crop}


def run():
    c = iccra.cache
    by_url = {r["url"]: r for r in c.manifest.values() if r.get("url")}

    def body(url):
        r = by_url.get(iccra.wayback.quote_original(url))
        return (c.dir / r["path"]).read_bytes() if r and r.get("path") else None

    records = {}
    idx = body(iccra.INDEX)
    pages = sorted({u for u in iccra.links(idx, iccra.INDEX) if iccra.is_year_page(u)}) if idx else []
    direct = [u for u in iccra.links(idx, iccra.INDEX) if iccra.is_report(u)] if idx else []

    for page in pages:
        b = body(page)
        if b is None:
            continue
        for date_text, loc, state, rep in parse_year_page(b, page):
            place, county = split_location(loc)
            rec = {"date_text": date_text, "state": state, "county": county, "place": place,
                   "crop": "", "report_url": rep, "year_page": page}
            if rep:
                t = from_report_title(rep)
                if t:
                    rec.update({k: v or rec[k] for k, v in t.items()})
            rid = report_name(rep) if rep else f"{date_text}-{state}-{slug(loc)}"
            if rid in records and (records[rid]["date_text"], records[rid]["place"]) != (date_text, place):
                rid = f"{rid} [{date_text}, {slug(loc)}]"     # a second formation on one report page
            records.setdefault(rid, rec)
    for rep in direct:             # one-report years link straight to the report
        t = from_report_title(rep) or from_heading(body(rep))
        if t:
            records.setdefault(report_name(rep), {**t, "crop": "", "report_url": rep,
                                                "year_page": iccra.INDEX})
    for rid, rec in records.items():
        if rec["report_url"]:
            b = body(rec["report_url"])
            if b:
                rec.update(parse_report(b))
        y = re.findall(r"\d{4}", rec["date_text"])
        rec["year"] = y[-1] if y else ""
        rec["iccra_id"] = rid

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for rid in sorted(records):
            w.writerow(records[rid])
    with_report = sum(1 for r in records.values() if r["report_url"])
    print(f"iccra: {len(records)} records ({with_report} with report pages) -> {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    run()
