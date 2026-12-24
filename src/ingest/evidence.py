"""Load dated claims collected under docs/evidence-collection.md.

data/review/dated_claims.csv holds origin claims collected after the first
review (data/review/decisions.csv), each with its own source URL. They are
loaded after it, so the claim ids of earlier rows, which scores cite, do not
change. A row whose formation is no longer in the index is skipped and counted.

data/review/press_reports.csv holds dated press reports in the same way. The
index has no table for them yet, so they are checked here but not loaded.
"""

import csv
import re
from pathlib import Path

REVIEW = Path(__file__).resolve().parents[2] / "data" / "review"
CLAIMS = REVIEW / "dated_claims.csv"
PRESS = REVIEW / "press_reports.csv"

KINDS = {"made_by_named_team", "commissioned", "hoax", "non_human", "natural", "government", "not_human_made",
         "not_natural", "other"}
STAKES = {"maker", "researcher", "believer_group", "debunker", "press", "government", "landowner", "other", "unknown"}
EVIDENCE = {"none", "plans", "footage", "photos", "physical_traces", "eyewitness", "lab_tests", "court_conviction",
            "investigation", "unknown"}
DATE = re.compile(r"^\d{4}(-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?)?$")
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def read(path):
    path = Path(path)
    if not path.exists():
        return []
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def claim_problems(row):
    """Why a claim row breaks the collection rules (empty when it does not)."""
    out = []
    if row["claim"] not in KINDS:
        out.append(f"unknown claim {row['claim']!r}")
    if row["claimant_stake"] not in STAKES:
        out.append(f"unknown stake {row['claimant_stake']!r}")
    if row["evidence_offered"] not in EVIDENCE:
        out.append(f"unknown evidence {row['evidence_offered']!r}")
    if row["evidence_dated_before_formation"] not in {"yes", "no", "unknown"}:
        out.append("evidence_dated_before_formation must be yes, no or unknown")
    if row["claimed_at"] and not DATE.match(row["claimed_at"]):
        out.append(f"bad date {row['claimed_at']!r}")
    if not row["claimant"]:
        out.append("no claimant")
    return out + _common_problems(row)


def press_problems(row):
    out = []
    if not DAY.match(row["published_at"]) or not DATE.match(row["published_at"]):
        out.append(f"publication date must be a full day, not {row['published_at']!r}")
    if not row["publication"]:
        out.append("no publication")
    return out + _common_problems(row)


def _common_problems(row):
    out = []
    if not row["source_url"].startswith(("http://", "https://")):
        out.append("no source URL")
    if not row["reviewed_by"] or not DAY.match(row["reviewed_at"]):
        out.append("no reviewer or review date")
    return out


def load_claims(conn, path=CLAIMS):
    """Returns (claims loaded, skipped). Raises on a row that breaks the rules."""
    known = {r[0] for r in conn.execute("SELECT id FROM formations")}
    loaded = skipped = 0
    for n, r in enumerate(read(path), 2):
        problems = claim_problems(r)
        if problems:
            raise ValueError(f"{Path(path).name} line {n}: {'; '.join(problems)}")
        if r["formation_id"] not in known:
            skipped += 1
            continue
        conn.execute(
            "INSERT INTO claims (formation_id, claim, claimant, claimant_stake, claimed_at, evidence_offered, "
            "evidence_dated_before_formation, source_url, detail, reviewed_by) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (r["formation_id"], r["claim"], r["claimant"], r["claimant_stake"], r["claimed_at"] or None,
             r["evidence_offered"], r["evidence_dated_before_formation"], r["source_url"], r["detail"] or None,
             f"{r['reviewed_by']} {r['reviewed_at']}"))
        loaded += 1
    return loaded, skipped
