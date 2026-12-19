"""Parse cached Vigay ICCDB pages into records.

    python3 src/ingest/vigay_parse.py            # parse the cache, write outputs
    python3 src/ingest/vigay_parse.py FILE...    # print what each page parses to

Outputs:
  <cache>/vigay_iccdb/records.jsonl   everything we parse, incl. free text (local only)
  data/sources/vigay_iccdb/records.csv  facts only, committed

Visitor comments (names, emails) are never parsed. Farm and contact details
stay in the local file only.
"""

import csv
import json
import re
import sys
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ID_RE = re.compile(r"^([a-z]{2,3})(\d{2}|\d{4})([a-z]{1,3})$")
REPO = Path(__file__).resolve().parents[2]
OUT_CSV = REPO / "data" / "sources" / "vigay_iccdb" / "records.csv"
BLANK = {"", "-", "--", "---", "unknown", "?", "n/a"}

BREAK_TAGS = {"br", "p", "div", "td", "th", "tr", "table", "h1", "h2", "h3",
              "li", "hr", "strong", "b", "font", "a", "em", "i", "small"}


class Tokens(HTMLParser):
    """Flatten a page into text lines, and tables into rows of cells."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines = []
        self.rows = []          # each row: list of cells; cell: list of lines
        self._row = None
        self._cell = None
        self._buf = []
        self._skip = 0
        self.h1 = None
        self._in_h1 = False

    def _flush(self):
        text = re.sub(r"\s+", " ", "".join(self._buf)).strip()
        self._buf = []
        if text:
            self.lines.append(text)
            if self._cell is not None:
                self._cell.append(text)
            if self._in_h1 and self.h1 is None:
                self.h1 = text

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "select", "option", "form", "textarea"):
            self._skip += 1
        if tag in BREAK_TAGS:
            self._flush()
        if tag == "h1":
            self._in_h1 = True
        if tag == "tr":
            self._row = []
            self.rows.append(self._row)
        if tag in ("td", "th"):
            self._cell = []
            if self._row is not None:
                self._row.append(self._cell)

    def handle_endtag(self, tag):
        if tag in ("script", "style", "select", "option", "form", "textarea"):
            self._skip = max(0, self._skip - 1)
        if tag in BREAK_TAGS:
            self._flush()
        if tag == "h1":
            self._in_h1 = False
        if tag in ("td", "th"):
            self._cell = None

    def handle_data(self, data):
        if not self._skip:
            self._buf.append(data)


def tokens(body):
    t = Tokens()
    text = body.decode("latin-1", "replace") if isinstance(body, bytes) else body
    # Cut visitor comments off before parsing: they hold names and emails.
    for marker in ("<strong>Comments:</strong>", "Visitor comments", "Add your own comment"):
        i = text.find(marker)
        if i != -1:
            text = text[:i]
    t.feed(text)
    t.close()
    return t


def clean(v):
    v = unescape(v or "").strip("  :")
    return "" if v.lower() in BLANK else v


def norm_id(raw):
    m = ID_RE.match(raw.lower())
    if not m:
        return None
    cc, yr, seq = m.groups()
    if len(yr) == 2:
        yr = ("19" if int(yr) >= 50 else "20") + yr
    return f"{cc}{yr}{seq}"


def after(lines, label, stop=None, n=1):
    """Text of the line(s) after the first line equal to label."""
    lab = label.lower()
    for i, line in enumerate(lines):
        if line.lower().rstrip(":. ") == lab:
            out = []
            for nxt in lines[i + 1:]:
                if stop and nxt.lower().rstrip(":. ") in stop:
                    break
                out.append(nxt)
                if len(out) >= n:
                    break
            return " ".join(out)
    return ""


BOILERPLATE = {
    "click on small images to view the fullsize photo (external links open in a new window)",
    "click on the diagram above for a detailed diagram - if one is available",
}
FULL_LABELS = BOILERPLATE | {"year", "date created", "date reported", "crop type", "os grid ref",
               "farm details", "contact", "odd effects", "additional notes",
               "description", "country", "county/state", "ccdb ref.id", "reference"}


def parse_full(body, fid):
    """A full record page (CCdb/CCdb2 2001-02 or info.cgi 2011-15)."""
    t = tokens(body)
    L = t.lines
    # Skip the site navigation (it has its own "Contact" link).
    for i, line in enumerate(L):
        if line == "Reference" or (t.h1 and line == t.h1):
            L = L[i:]
            break
    rec = {"vigay_id": fid}
    # 2001 template splits "Date" (a link) from "Created:"
    joined = []
    for line in L:
        if joined and joined[-1] == "Date" and line.lower().startswith(("created", "reported")):
            joined[-1] = "Date " + line
        else:
            joined.append(line)
    L = joined

    rec["year"] = clean(after(L, "year"))
    rec["date_created"] = clean(after(L, "date created"))
    rec["date_reported"] = clean(after(L, "date reported"))
    rec["crop"] = clean(after(L, "crop type"))
    rec["os_grid_ref"] = clean(after(L, "os grid ref"))
    rec["farm_details"] = clean(after(L, "farm details"))
    rec["contact"] = clean(after(L, "contact"))
    rec["odd_effects"] = clean(after(L, "odd effects", stop=FULL_LABELS, n=20))
    rec["notes"] = clean(after(L, "additional notes", stop=FULL_LABELS, n=20))
    rec["description"] = clean(after(L, "description", stop=FULL_LABELS, n=20))

    country = clean(after(L, "country"))
    county = clean(after(L, "county/state"))
    place = ""
    if t.h1 and "," in t.h1:                      # info.cgi: "Place, County, Country"
        parts = [p.strip() for p in t.h1.split(",")]
        place = ", ".join(parts[:-2]) if len(parts) >= 3 else parts[0]
        county = county or (parts[-2] if len(parts) >= 3 else "")
        country = country or parts[-1]
    else:                                         # 2001: name follows the reference ID
        for i, line in enumerate(L):
            if line.lower() == fid_raw_of(fid, L) and i + 1 < len(L):
                place = L[i + 1]
                break
    rec.update(place=clean(place), county=clean(county), country=clean(country))
    return rec


def fid_raw_of(fid, lines):
    """The ID as printed on the page (2-digit years in 2001)."""
    for line in lines:
        if norm_id(line) == fid:
            return line.lower()
    return fid


def parse_rows(body):
    """Record rows in list and search-result pages (2001 and 2006-08 templates)."""
    t = tokens(body)
    out = []
    for row in t.rows:
        if len(row) < 6 or not row[0]:
            continue
        fid = norm_id(row[0][0])
        if not fid:
            continue
        cells = [[clean(x) for x in c] for c in row]
        if len(row) >= 7:      # 2001: ref | created | found | location+desc | county | crop | grid
            loc = cells[3]
            rec = {"date_created": (cells[1] or [""])[0],
                   "date_reported": (cells[2] or [""])[0],
                   "county": " ".join(cells[4]), "crop": " ".join(cells[5]),
                   "os_grid_ref": " ".join(cells[6]), "country": "", "year": ""}
        else:                  # 2006-08: id/year/country | created/found | county | loc+desc | crop | grid
            first = cells[0] + ["", "", ""]
            dates = cells[1] + ["", ""]
            loc = cells[3]
            rec = {"year": first[1], "country": first[2],
                   "date_created": dates[0], "date_reported": dates[1],
                   "county": " ".join(cells[2]), "crop": " ".join(cells[4]),
                   "os_grid_ref": " ".join(cells[5])}
        loc = [x for x in loc if x and x != "[image]"]
        rec["place"] = loc[0] if loc else ""
        desc = " ".join(loc[1:])
        desc = re.sub(r"\s*An\s+additional report\s+is available for this formation\.?", "", desc)
        rec["description"] = desc
        rec["vigay_id"] = fid
        out.append({k: clean(v) if k != "vigay_id" else v for k, v in rec.items()})
    return out


FIELDS_CSV = ["vigay_id", "year", "id_year", "id_country_code", "country", "county", "place", "date_created",
              "date_reported", "crop", "os_grid_ref", "has_description",
              "has_odd_effects", "record_page", "capture_timestamp", "wayback_url"]


def run():
    import vigay
    from vigay import classify, cache, INVENTORY

    merged = {}       # id -> record
    def put(rec, page_kind, mrec, full):
        fid = rec["vigay_id"]
        cur = merged.setdefault(fid, {"vigay_id": fid})
        for k, v in rec.items():
            if v and (full or not cur.get(k)):
                if not (cur.get("_full") and not full):
                    cur[k] = v
        if full or "record_page" not in cur:
            cur["record_page"] = page_kind
            cur["capture_timestamp"] = mrec["timestamp"]
            cur["wayback_url"] = mrec["wayback_url"]
        if full:
            cur["_full"] = True

    full_n = rows_n = 0
    for mrec in cache.manifest.values():
        if mrec["status"] != 200 or not mrec.get("path"):
            continue
        body = (cache.dir / mrec["path"]).read_bytes()
        kind, fid = classify(mrec["original"])
        if kind in ("info", "ccdb", "ccdb2"):
            nid = norm_id(fid)
            if nid and fid in body.decode("latin-1").lower():
                rec = parse_full(body, nid)
                if rec.get("crop") or rec.get("description") or rec.get("place"):
                    put(rec, kind, mrec, True)
                    full_n += 1
        for rec in parse_rows(body):
            put(rec, "list", mrec, False)
            rows_n += 1

    for rec in merged.values():
        rec.pop("_full", None)
        id_year = re.match(r"[a-z]+(\d{4})", rec["vigay_id"]).group(1)
        year = rec.get("year") or ""
        if year and not re.fullmatch(r"\d{4}", year):
            # a few 2007 list rows have no year cell, so the country lands there
            if not rec.get("country"):
                rec["country"] = year
            year = ""
        rec["year"] = year or id_year
        rec["id_year"] = id_year
        rec["id_country_code"] = re.match(r"[a-z]+", rec["vigay_id"]).group(0)
        rec["has_description"] = "yes" if rec.get("description") else "no"
        rec["has_odd_effects"] = "yes" if rec.get("odd_effects") else "no"

    local = cache.dir / "records.jsonl"
    with local.open("w") as f:
        for fid in sorted(merged):
            f.write(json.dumps(merged[fid], ensure_ascii=False) + "\n")
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS_CSV, extrasaction="ignore")
        w.writeheader()
        for fid in sorted(merged):
            w.writerow(merged[fid])
    print(f"full pages parsed: {full_n}; list rows parsed: {rows_n}")
    print(f"formations: {len(merged)} -> {OUT_CSV.relative_to(REPO)} and {local}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for p in sys.argv[1:]:
            body = Path(p).read_bytes()
            m = re.search(r"([a-z]{2,3}\d{2,4}[a-z]{1,3})\.html$", p)
            print("=====", p)
            if m:
                print(json.dumps(parse_full(body, norm_id(m.group(1))), indent=1, ensure_ascii=False))
            rows = parse_rows(body)
            print(f"rows: {len(rows)}")
            for r in rows[:3]:
                print(json.dumps(r, ensure_ascii=False))
    else:
        run()
