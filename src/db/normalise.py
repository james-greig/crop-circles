"""Normalising source values: partial dates, countries, crops."""

import re
from datetime import date

MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
MONTH_NAMES = {k: (full, "sept") if k == "sep" else (full,) for k, full in zip(MONTHS, [
    "january", "february", "march", "april", "may", "june", "july", "august",
    "september", "october", "november", "december"])}
SEASONS = {"spring": 4, "summer": 7, "autumn": 10, "fall": 10, "winter": 1}


def iso_date(text):
    """An ISO date the source gave as text -> (value, precision), dropping parts that are not real.

    '2004-07-06' -> ('2004-07-06', 'day'); '2004-00-06' -> ('2004', 'year');
    '2004-06-31' -> ('2004-06', 'month'); '' or 'n/a' -> (None, 'unknown').
    """
    m = re.fullmatch(r"(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?", (text or "").strip())
    if not m:
        return None, "unknown"
    y, mo, d = m.groups()
    if not mo or not 1 <= int(mo) <= 12:
        return y, "year"
    if not d:
        return f"{y}-{mo}", "month"
    try:
        date(int(y), int(mo), int(d))
    except ValueError:
        return f"{y}-{mo}", "month"
    return f"{y}-{mo}-{d}", "day"


def partial_date(text, year):
    """'11th May' + 2001 -> ('2001-05-11', 'day'); 'May' -> ('2001-05', 'month').

    Ranges ('1st-2nd Jul') take the first day. Without a year, returns
    (None, 'unknown'); with a year but nothing usable, (year, 'year').
    """
    year = str(year or "").strip()
    if not re.fullmatch(r"\d{4}", year):
        return None, "unknown"
    t = (text or "").lower()
    month = None
    for word in re.findall(r"[a-z]+", t):
        # "jul", "july", "sept" count; "marks" or "mayfield" do not
        if len(word) >= 3 and any(full.startswith(word) for full in MONTH_NAMES.get(word[:3], ())):
            month = MONTHS[word[:3]]
            break
    if month is None:
        for s, mo in SEASONS.items():
            if s in t:
                return f"{year}-{mo:02d}", "season"
        return year, "year"
    day = re.search(r"\b(\d{1,2})(st|nd|rd|th)?\b", t)
    if day and 1 <= int(day.group(1)) <= 31:
        return f"{year}-{month:02d}-{int(day.group(1)):02d}", "day"
    return f"{year}-{month:02d}", "month"


COUNTRIES = {
    "uk": "GB", "united kingdom": "GB", "england": "GB", "scotland": "GB", "wales": "GB",
    "northern ireland": "GB", "great britain": "GB", "britain": "GB",
    "usa": "US", "united states": "US", "us": "US", "america": "US",
    "australia": "AU", "austria": "AT", "belgium": "BE", "brazil": "BR", "bulgaria": "BG",
    "canada": "CA", "croatia": "HR", "czech republic": "CZ", "czechia": "CZ",
    "czechoslovakia": "CS", "denmark": "DK", "finland": "FI", "france": "FR",
    "germany": "DE", "hungary": "HU", "ireland": "IE", "eire": "IE", "israel": "IL",
    "italy": "IT", "japan": "JP", "korea": "KR", "south korea": "KR", "latvia": "LV",
    "lithuania": "LT", "malaysia": "MY", "netherlands": "NL", "holland": "NL",
    "the netherlands": "NL", "new zealand": "NZ", "norway": "NO", "peru": "PE",
    "poland": "PL", "portugal": "PT", "puerto rico": "PR", "romania": "RO", "russia": "RU",
    "slovakia": "SK", "slovenia": "SI", "spain": "ES", "sweden": "SE", "switzerland": "CH",
    "yugoslavia": "YU", "south africa": "ZA", "mexico": "MX", "argentina": "AR",
    "chile": "CL", "india": "IN", "china": "CN", "ukraine": "UA", "estonia": "EE",
    "greece": "GR", "turkey": "TR", "indonesia": "ID", "afghanistan": "AF", "iceland": "IS",
    "swiss": "CH", "czech": "CZ", "the czech republic": "CZ", "slovak republic": "SK",
    "u.s.a.": "US", "u.k.": "GB", "deutschland": "DE", "nederland": "NL",
    "netherland": "NL", "korea, s": "KR", "n. zealand": "NZ", "cyprus": "CY",
    "bosnia – h": "BA", "bosnia - h": "BA", "bosnia and herzegovina": "BA",
    "luxembourg": "LU", "serbia": "RS", "bosnia": "BA", "macedonia": "MK", "belarus": "BY",
}


def country_code(name):
    """Country name as a source writes it -> ISO 3166-1 alpha-2, or None."""
    key = re.sub(r"\s+", " ", (name or "").strip().lower().strip("."))
    return COUNTRIES.get(key)


CROPS = [
    (r"oil\s*seed|\brape\b|canola|colza", "oilseed_rape"),
    (r"wheat", "wheat"),
    (r"barley", "barley"),
    (r"maize", "maize"),
    (r"\boats?\b", "oats"),
    (r"\brye\b", "rye"),
    (r"grass|meadow|pasture|lawn", "grass"),
]


def crop(raw):
    """Source crop text -> controlled value. 'corn' stays 'other': it means
    maize in North America but any cereal in Britain, so crop_raw keeps it."""
    t = (raw or "").strip().lower()
    if not t or t in {"unknown", "?", "---", "n/a"}:
        return "unknown"
    for pattern, value in CROPS:
        if re.search(pattern, t):
            return value
    return "other"
