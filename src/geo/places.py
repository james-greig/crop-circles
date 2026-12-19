"""Turning a record's place and region text into names to look up.

Archives write places in many ways: "Girton, Cambridgeshire", "nr West
Overton, Wiltshire", "Cheesefoot Head - the gallops", "Hoeven (2)",
"Friuli Venezia Giulia, Ranzano (PN)". `parts` splits them into pieces and
marks each piece's role:

  place   a name from the place field (the formation's own location)
  region  a name from the region field (often a county or state, sometimes
          a nearby village)
  near    the piece followed "nr", "near", "north of" and similar: the
          formation is near it, not at it

`norm` is the form names are compared in, for records and gazetteers alike.
"""

import re
import unicodedata

COUNTRY_WORDS = {
    "uk", "united kingdom", "england", "great britain", "britain", "usa", "us", "united states",
    "united states of america", "america", "germany", "deutschland", "italy", "italia",
    "netherlands", "the netherlands", "holland", "nederland", "canada", "czech republic",
    "czechia", "belgium", "poland", "switzerland", "australia", "france", "brazil", "russia",
    "denmark", "norway", "slovenia", "spain", "slovakia", "austria", "croatia", "finland",
    "israel", "sweden", "argentina", "indonesia", "new zealand", "serbia", "yugoslavia",
    "mexico", "hungary", "ukraine", "japan", "malaysia", "lithuania", "cyprus",
    "bosnia and herzegovina", "bosnia", "south korea", "korea", "iran", "china", "bulgaria",
    "guernsey",
}

# Leading words meaning the formation is near the named place, not in it.
NEAR = re.compile(r"^(?:nr\.?|near|close to|outside|by|(?:just\s+)?(?:north|south|east|west|"
                  r"north[- ]?east|north[- ]?west|south[- ]?east|south[- ]?west)\s+of)\s+", re.I)
# Trailing markers of a second or third formation at the same place.
SERIAL = re.compile(r"\s*(?:\(\s*\d+\s*\)|#\s*\d+|\b\d{1,2}(?:\s*(?:and|&|-)\s*\d{1,2})?|\b(?:ii|iii|iv))\s*$",
                    re.I)
PAREN = re.compile(r"\(([^)]*)\)")


def norm(text):
    """Lower case, no accents or punctuation, '&' as 'and', 'st.' as 'st'."""
    t = unicodedata.normalize("NFKD", text or "")
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    t = t.replace("&", " and ").replace("'", "").replace("’", "")
    t = re.sub(r"\bsaint\b", "st", t)
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def _pieces(text):
    """Split on commas, semicolons, slashes, ' - ' and before a mid-text "near" or "nr",
    then add any bracketed text as its own piece."""
    inner = [m.group(1) for m in PAREN.finditer(text)]
    text = PAREN.sub(" ", text)
    return re.split(r",|;|/|\s+-\s+|\s+–\s+|\s+(?=(?:nr\.?|near)\s)", text, flags=re.I) + inner


def parts(place, region, name=""):
    """[(text, role, near)] in the order to try: place pieces first, then region pieces.

    Country names, serial markers ("(2)", " 3") and empty pieces are dropped,
    and a piece that repeats an earlier one is kept once.
    """
    out, seen = [], set()
    sources = [(place, "place"), (region, "region")]
    if not (place or "").strip():
        sources.insert(1, (name, "place"))
    for text, role in sources:
        for piece in _pieces(text or ""):
            piece = piece.strip(" .")
            near = bool(NEAR.match(piece))
            piece = NEAR.sub("", piece)
            piece = SERIAL.sub("", piece).strip(" .")
            n = norm(piece)
            if len(n) < 2 or n in COUNTRY_WORDS or n.isdigit() or n in seen:
                continue
            seen.add(n)
            out.append((n, role, near))
    return out


# Words that never identify a place on their own.
GENERIC = set("""
a an the of at in on by to from near nr and or below above behind beside between opposite next
east west north south upper lower great little new old top bottom middle far
field fields farm farms hill hills road roads lane lanes way track drove street avenue
wood woods down downs end common park centre center lake river stream brook barn barns manor
house hall cottage church chapel lodge mill windmill white horse castle camp fort ring
barrow barrows longbarrow area site sites crop circle circles formation formations mile miles
km yards valley gallops gallop estate grounds green bridge cross corner gate
""".split())


def subphrases(name):
    """Shorter word runs of a name to try when the whole name is not found, longest first:
    'east field alton barnes' -> 'east field alton', 'field alton barnes', 'field alton',
    'alton barnes'. Runs of only generic words are skipped, and so are single words: common
    village names ("Stanton", "Newton") then match the wrong village in the same county."""
    words = name.split()
    out = []
    for size in range(len(words) - 1, 1, -1):
        for i in range(len(words) - size + 1):
            run = words[i:i + size]
            if all(w in GENERIC or w.isdigit() for w in run):
                continue
            out.append(" ".join(run))
    return out
