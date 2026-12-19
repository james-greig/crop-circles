"""Find reported observations and origin claims in cached report text, for review.

    python3 -I src/ingest/observe.py     # -> data/review/candidates.csv

Reads ICCRA's report pages and Vigay's descriptions, odd effects and notes
from the cache, splits them into sentences, and looks for cues: lights
seen, sounds, node changes, magnetic or radiation readings, equipment
failing, soil or plant samples, construction marks, a time window ("the
field was empty the day before"), and claims about who made it.

These are candidates, not observations. Keywords miss and mislead, so a
person must confirm each one before it goes into the observations or
claims tables. To keep archive prose out of the repo, only the cue words
are stored, never the sentence; the sentence number points back to it in
the cache.

A cue in a sentence that negates it ("no lights were seen") is kept but
marked negated = yes, since a reported absence is evidence too.
"""

import csv
import json
import os
import re
import sys
import urllib.parse
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

REPO = SRC.parent
CACHE = Path(os.environ.get("CC_CACHE", Path.home() / "research" / "crop-circles-cache"))
OUT = REPO / "data" / "review" / "candidates.csv"
FIELDS = ["formation_id", "source", "source_ref", "table", "kind", "cue", "negated",
          "sentence_no", "status"]

# (table, kind, pattern). Kinds follow docs/data-model.md.
CUES = [
    ("observations", "witness_light", r"\b(?:balls? of light|lights?|glow(?:ing)?|orbs?|ufos?)\b.{0,40}\b(?:seen|saw|observed|spotted|hover\w*|over the field)\b"
                                      r"|\b(?:seen|saw|observed|spotted)\b.{0,40}\b(?:lights?|glow|orbs?|ufos?|balls? of light)\b"),
    ("observations", "witness_sound", r"\b(?:humming|buzzing|trilling|whirring|crackling|roaring|strange (?:noise|sound)s?)\b"),
    ("observations", "node_changes", r"\bnodes?\b.{0,40}\b(?:elongat\w*|expulsion|cavit\w*|blown|swollen|bent)\b"
                                     r"|\b(?:elongat\w*|blown|expulsion cavit\w*)\b.{0,40}\bnodes?\b"),
    ("observations", "stem_bending", r"\bstems?\b.{0,40}\b(?:bent|bending|not broken|unbroken)\b"),
    ("observations", "magnetic", r"\b(?:magnetic|magneti[sz]ed|compass(?:es)?|electro-?magnetic)\b"),
    ("observations", "radiation", r"\b(?:radiation|radioactiv\w*|geiger|sieverts?|ceverts?|millirem)\b"),
    ("observations", "equipment_failure", r"\b(?:batter(?:y|ies)|camera|electrics?|equipment|phone|engine|watch(?:es)?)\b.{0,40}\b(?:fail\w*|drain\w*|died|dead|stopp\w*|malfunction\w*)\b"),
    ("observations", "soil_sample", r"\b(?:soil|plant|seed|grain)\s+samples?\b|\bBLT\b|\blab(?:oratory)? (?:test|analysis|results?)\b"),
    ("observations", "animal_behaviour", r"\b(?:dogs?|cattle|cows|horses|animals|birds)\b.{0,40}\b(?:refus\w*|avoid\w*|agitat\w*|bark\w*|would not|wouldn't|disturbed|reacted)\b"),
    ("observations", "construction_mark", r"\b(?:footprints?|foot prints?|tracks? leading|centre holes?|center holes?|post holes?|survey (?:lines?|marks?)|stomper|plank)\b"),
    ("observations", "time_window", r"\b(?:not there|wasn't there|was not there|empty|nothing)\b.{0,40}\b(?:previous|day before|night before|evening before|earlier)\b"
                                    r"|\b(?:appeared|formed) overnight\b"),
    ("claims", "hoax", r"\b(?:hoax\w*|fake[ds]?|man-?made|prank\w*)\b"),
    ("claims", "made_by_named_team", r"\b(?:admitted|confessed|claimed (?:responsibility|credit)|owned up|made by)\b"),
    ("claims", "commissioned", r"\b(?:commissioned|advert\w*|promotion|sponsored|for a (?:film|tv|television|music video))\b"),
    ("claims", "natural", r"\b(?:whirlwinds?|vortex|vortices|plasma|wind damage|lodging|hail)\b"),
    ("claims", "non_human", r"\b(?:extraterrestrial|alien|non-?human|et\b)"),
]
CUES = [(t, k, re.compile(p, re.I)) for t, k, p in CUES]
NEGATION = re.compile(r"\b(?:no|not|never|nothing|none|without|nor|isnt|wasnt|werent|didnt|doesnt|cannot)\b"
                      r"|n't\b", re.I)


def sentences(text):
    text = re.sub(r"\s+", " ", text or "").strip()
    return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'])", text) if s]


def page_text(html):
    html = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", html)
    text = re.sub(r"<[^>]+>", " ", html)
    text = text.replace("&nbsp;", " ").replace("&amp;", "&")
    return re.sub(r"\s+", " ", text)


def iccra_body(text):
    """The report itself: after the page heading, before the state's list of other reports."""
    start = text.find("Reported Crop Circles for the State of")
    end = text.find("City / County / Date:")
    body = text[start:end] if start >= 0 else text[:end]
    return re.sub(r"^Reported Crop Circles for the State of [^)]*\)\s*", "", body)


def find(text):
    """[(table, kind, cue, negated, sentence_no)] for one text."""
    out = []
    for i, s in enumerate(sentences(text), 1):
        for table, kind, pat in CUES:
            m = pat.search(s)
            if not m:
                continue
            before = s[:m.start()]
            negated = bool(NEGATION.search(before[-60:]) or NEGATION.search(m.group(0)))
            out.append((table, kind, re.sub(r"\s+", " ", m.group(0))[:60], negated, i))
    return out


def _source_ids():
    out = {}
    csv.field_size_limit(10 ** 9)
    with (REPO / "data" / "index" / "source_records.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            out[(r["source"], r["source_ref"])] = r["formation_id"]
            if r["url"]:
                out[(r["source"], "url:" + urllib.parse.unquote(r["url"]))] = r["formation_id"]
    return out


def iccra(ids):
    d = CACHE / "iccra"
    rows = []
    with (d / "manifest.jsonl").open() as f:
        manifest = [json.loads(line) for line in f]
    for m in manifest:
        if not m.get("path") or "/bystate/" not in m.get("url", ""):
            continue
        fid = ids.get(("iccra", "url:" + urllib.parse.unquote(m["url"])))
        if not fid:
            continue
        body = iccra_body(page_text((d / m["path"]).read_text(errors="ignore")))
        for table, kind, cue, neg, n in find(body):
            rows.append({"formation_id": fid, "source": "iccra", "source_ref": m["url"],
                         "table": table, "kind": kind, "cue": cue, "negated": "yes" if neg else "no",
                         "sentence_no": n, "status": "unreviewed"})
        if "eyewitness report only" in body.lower():
            rows.append({"formation_id": fid, "source": "iccra", "source_ref": m["url"],
                         "table": "observations", "kind": "report_basis",
                         "cue": "eyewitness report only", "negated": "no", "sentence_no": "",
                         "status": "unreviewed"})
    return rows


def vigay(ids):
    path = CACHE / "vigay_iccdb" / "records.jsonl"
    rows = []
    if not path.exists():
        return rows
    with path.open() as f:
        for line in f:
            r = json.loads(line)
            fid = ids.get(("vigay_iccdb", r["vigay_id"]))
            if not fid:
                continue
            for field in ("odd_effects", "notes", "description"):
                for table, kind, cue, neg, n in find(r.get(field) or ""):
                    rows.append({"formation_id": fid, "source": "vigay_iccdb",
                                 "source_ref": f"{r['vigay_id']}#{field}", "table": table,
                                 "kind": kind, "cue": cue, "negated": "yes" if neg else "no",
                                 "sentence_no": n, "status": "unreviewed"})
    return rows


DECISIONS = REPO / "data" / "review" / "decisions.csv"


def apply_decisions(rows, path=DECISIONS):
    """Set each candidate's status from its review decision; new candidates stay unreviewed."""
    if not Path(path).exists():
        return rows
    with open(path, newline="") as f:
        done = {(d["formation_id"], d["source"], d["source_ref"], str(d["sentence_no"]), d["cue_kind"]): d["decision"]
                for d in csv.DictReader(f) if d["item"] == "1"}
    for r in rows:
        r["status"] = done.get((r["formation_id"], r["source"], r["source_ref"], str(r["sentence_no"]), r["kind"]),
                               "unreviewed")
    return rows


def main():
    ids = _source_ids()
    rows = apply_decisions(iccra(ids) + vigay(ids))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r["formation_id"], r["source"], r["source_ref"],
                                                str(r["sentence_no"]), r["kind"])))
    counts = {}
    for r in rows:
        counts[(r["table"], r["kind"])] = counts.get((r["table"], r["kind"]), 0) + 1
    status = {}
    for r in rows:
        status[r["status"]] = status.get(r["status"], 0) + 1
    print(f"candidates: {len(rows)} -> {OUT.relative_to(REPO)} {status}")
    for k in sorted(counts):
        print(f"  {k[0]}.{k[1]}: {counts[k]}")


if __name__ == "__main__":
    main()
