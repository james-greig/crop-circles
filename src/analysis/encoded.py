"""Search the exploration bundle for designs that may carry content (docs/encoded-content.md).

    PY=~/research/crop-circles-env/bin/python      # sheets need Pillow; words does not
    $PY src/analysis/encoded.py sheets BUNDLE OUT  # thumbnails of two photos per formation
    $PY src/analysis/encoded.py words BUNDLE OUT   # sentences with a word from WORDS

BUNDLE must be the exploration split (split.py --out). OUT holds photos and page text, so it
must be outside the repo. Nothing here decodes a design or works out a sky position.
The candidates are in data/review/encoded_candidates.csv; problems() checks a row of it.
"""

import argparse
import csv
import json
import re
import sqlite3
import sys
import urllib.parse
from collections import Counter
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
REPO = SRC.parent
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC / "ingest"))

CANDIDATES = REPO / "data" / "review" / "encoded_candidates.csv"
MIN_SIDE = 100
PER_FORMATION = 2
COLS, ROWS, TILE, LABEL = 8, 5, 200, 16

FIELDS = ["formation_id", "split", "kind", "diagram_type", "cells", "cells_how", "repeats", "certainty", "photo",
          "photo_url", "picture", "found_by", "t_m1e", "source_url", "claimed_reading", "claimed_by", "claim_url",
          "note", "reviewed_by", "reviewed_at"]
KINDS = {"grid", "ring", "diagram", "other"}
DIAGRAMS = {"orbits", "stars", "phases", "other"}
SKY = {"orbits", "stars", "phases"}

# Fixed before the search. Whole words, any case; * allows any ending.
WORDS = [
    "binary", "ascii", "code", "codes", "coded", "encod*", "decod*", "decipher*", "cipher*", "cypher*", "crypto*",
    "message*", "alphabet*", "letters", "script", "hieroglyph*", "glyph writing", "language", "digit*", "numeral*",
    "bit", "bits", "byte*", "pixel*", "barcode*", "bar code*", "qr", "morse", "braille", "calendar*", "arecibo",
    "prime number*", "pi", "euler*", "fibonacci", "equation*", "formula*", "grid*", "matrix", "segments", "segmented",
    "chequer*", "checker*", "chessboard", "solar system", "orbit*", "planet*", "mercury", "venus", "mars", "jupiter",
    "saturn", "uranus", "neptune", "pluto", "asteroid*", "comet*", "constellation*", "star map", "star chart",
    "zodiac*", "pleiades", "orion", "eclipse*", "conjunction*", "transit*", "moon phase*", "phases of the moon",
    "lunar", "astronom*", "ephemeris", "molecul*", "molecule*", "atom*", "chemical", "dna", "helix", "diagram of",
    "circuit*", "map of", "represent*", "depict*", "translat*", "interpret*",
]
WORD_RE = re.compile(r"\b(" + "|".join(re.escape(w).replace(r"\*", r"\w*") for w in WORDS) + r")\b", re.I)


def problems(row):
    """Why a candidate row breaks the rules (empty when it does not)."""
    out = []
    if row["split"] != "explore":
        out.append("not an exploration formation")
    if row["kind"] not in KINDS:
        out.append(f"unknown kind {row['kind']!r}")
    if (row["kind"] == "diagram") != (row["diagram_type"] in DIAGRAMS):
        out.append("diagram_type goes with diagrams, and only with them")
    if row["cells"]:
        if not row["cells"].isdigit():
            out.append(f"cells must be a whole number, not {row['cells']!r}")
        elif row["kind"] in ("grid", "ring") and int(row["cells"]) < 8:
            out.append("a grid or ring needs at least 8 cells")
    if row["cells_how"] not in ({"counted", "estimated"} if row["cells"] else {""}):
        out.append("cells_how must say how cells were counted, and be empty without a count")
    if row["repeats"] not in ({"yes", "no", "unclear"} if row["kind"] in ("grid", "ring") else {""}):
        out.append("repeats goes with grids and rings, and only with them")
    if row["certainty"] not in {"clear", "doubtful"}:
        out.append(f"unknown certainty {row['certainty']!r}")
    if row["photo"] not in {"readable", "partial", "poor", "none"}:
        out.append(f"unknown photo quality {row['photo']!r}")
    if (row["photo"] == "none") != (row["photo_url"] == ""):
        out.append("photo_url goes with a photo")
    if row["picture"] not in ({""} if row["photo"] == "none" else {"photo", "drawing"}):
        out.append("picture must say photo or drawing")
    if row["found_by"] not in {"photo", "words", "both"}:
        out.append(f"unknown found_by {row['found_by']!r}")
    if row["t_m1e"] not in {"yes", "no"} or (row["t_m1e"] == "yes" and row["diagram_type"] not in SKY):
        out.append("only orbits, stars and phases can be marked for T-M1e")
    claim = [bool(row[k]) for k in ("claimed_reading", "claimed_by", "claim_url")]
    if any(claim) != all(claim):
        out.append("a claimed reading needs who claims it and where")
    if row["claimed_reading"] and not row["claimed_reading"].startswith("Claim: "):
        out.append("a claimed reading must start with 'Claim: '")
    if row["kind"] == "other" and not row["claimed_reading"]:
        out.append("kind other needs a claimed reading")
    if not row["source_url"].startswith(("http://", "https://")):
        out.append("no source URL")
    if not row["reviewed_by"] or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["reviewed_at"]):
        out.append("no reviewer or review date")
    return out


def read(path=CANDIDATES):
    with Path(path).open(newline="") as f:
        return list(csv.DictReader(f))


def _outside_repo(out):
    out = Path(out).resolve()
    if out == REPO or REPO in out.parents:
        sys.exit("OUT must be outside the repo: it holds photos and page text")
    out.mkdir(parents=True, exist_ok=True)
    return out


def _in_scope(bundle):
    from analysis.embed import require_explore
    require_explore(bundle)
    conn = sqlite3.connect(Path(bundle) / "index.sqlite")
    ids = {r[0] for r in conn.execute("SELECT id FROM formations WHERE id NOT IN (SELECT formation_id FROM scope)")}
    conn.close()
    return ids


def sheets(bundle, out):
    """Contact sheets of COLS x ROWS thumbnails, two per formation side by side, and sheets.json."""
    from analysis import embed
    from PIL import Image, ImageDraw
    out, ids = _outside_repo(out), _in_scope(bundle)
    photos = [p for p in embed.bundle_photos(bundle) if p["formation_id"] in ids]
    by = {}
    for p in embed.shortlist(embed.usable(photos, MIN_SIDE), PER_FORMATION):
        by.setdefault(p["formation_id"], []).append(p)
    per, order, index = COLS * ROWS // PER_FORMATION, sorted(by), {}
    for n in range(0, len(order), per):
        name = f"sheet-{n // per + 1:03d}.jpg"
        sheet = Image.new("RGB", (COLS * TILE, ROWS * (TILE + LABEL)), "white")
        draw = ImageDraw.Draw(sheet)
        for k, fid in enumerate(order[n:n + per]):
            for j, p in enumerate(by[fid]):
                x, y = (k * PER_FORMATION + j) % COLS * TILE, (k * PER_FORMATION + j) // COLS * (TILE + LABEL)
                try:
                    im = Image.open(p["path"]).convert("RGB")
                    im.thumbnail((TILE - 4, TILE - 4))
                    sheet.paste(im, (x + 2, y + LABEL))
                except OSError as e:
                    draw.text((x + 2, y + 40), type(e).__name__, "red")
                draw.text((x + 2, y + 2), fid if j == 0 else "  same", "black")
        sheet.save(out / name, quality=88)
        index[name] = {fid: [p["path"] for p in by[fid]] for fid in order[n:n + per]}
    (out / "sheets.json").write_text(json.dumps(index, indent=1))
    return len(order), len(index)


def pages(bundle, every_record):
    """(formation, source, url, text) for each cached page or record about one formation.

    every_record is the full index's source_records.csv. Only its URLs are read, to leave out a page
    that several formations share, since the others may be in the holdout.
    """
    from ingest.observe import iccra_body, page_text
    from ingest.wayback import CACHE_ROOT
    ids, unquote = _in_scope(bundle), urllib.parse.unquote
    csv.field_size_limit(10 ** 9)
    with Path(every_record).open(newline="") as f:
        shared = Counter(unquote(r["url"]) for r in csv.DictReader(f))
    conn = sqlite3.connect(Path(bundle) / "index.sqlite")
    rows = conn.execute("SELECT formation_id, source, source_ref, url FROM source_records").fetchall()
    conn.close()
    held = {}
    for source, key, fields in (("crop_decoder", "cd_id", ("facts", "writeup")),
                                ("vigay_iccdb", "vigay_id", ("description", "notes", "odd_effects"))):
        with (CACHE_ROOT / source / "records.jsonl").open() as f:
            for r in map(json.loads, f):
                held[source, r[key]] = " ".join(str(r.get(k) or "") for k in fields)
    for source in ("connector", "iccra", "cropcirclesonline"):
        with (CACHE_ROOT / source / "manifest.jsonl").open() as f:
            for r in map(json.loads, f):
                if r.get("path") and r.get("url"):
                    held[source, unquote(r["url"])] = CACHE_ROOT / source / r["path"]
    for fid, source, ref, url in sorted(rows):
        if fid not in ids:
            continue
        if (source, ref) in held:        # an archive's own record: about one formation by construction
            yield fid, source, url, held[source, ref]
        elif shared[unquote(url)] == 1 and (source, unquote(url)) in held:
            text = page_text(held[source, unquote(url)].read_text(errors="ignore"))
            yield fid, source, url, iccra_body(text) if source == "iccra" else text


def words(bundle, out, every_record=REPO / "data" / "index" / "source_records.csv"):
    """words.tsv: every sentence with a word from WORDS, leaving out sentences found on 5 or more pages."""
    from ingest.observe import sentences
    out = _outside_repo(out)
    read_, seen = [], Counter()
    for fid, source, url, text in pages(bundle, every_record):
        ss = sentences(text)
        seen.update(set(ss))
        read_.append((fid, source, url, ss))
    hits = [(fid, source, url, ",".join(sorted({m.lower() for m in WORD_RE.findall(s)})), s)
            for fid, source, url, ss in read_ for s in ss if seen[s] < 5 and WORD_RE.search(s)]
    with (out / "words.tsv").open("w", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["formation_id", "source", "url", "words", "sentence"])
        w.writerows(hits)
    return len(hits), len({h[0] for h in hits}), len(read_)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["sheets", "words"])
    ap.add_argument("bundle", type=Path)
    ap.add_argument("out", type=Path)
    a = ap.parse_args()
    if a.what == "sheets":
        print("%d formations on %d sheets" % sheets(a.bundle, a.out))
    else:
        print("%d sentences from %d formations; %d pages read" % words(a.bundle, a.out))


if __name__ == "__main__":
    main()
