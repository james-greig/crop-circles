"""Load confirmed review decisions into the observations and claims tables.

data/review/decisions.csv holds one decision per candidate that
src/ingest/observe.py found (confirmed, rejected or duplicate), with the
fields each table needs written in our own words. Only confirmed rows are
loaded. A row whose formation is no longer in the index (merged away) is
skipped and counted.
"""

import csv
from pathlib import Path

DECISIONS = Path(__file__).resolve().parents[2] / "data" / "review" / "decisions.csv"
SCOPE = DECISIONS.parent / "scope.csv"


def _source_url(conn, row):
    if row["source"] == "iccra":
        return row["source_ref"]
    ref = row["source_ref"].split("#")[0]
    hit = conn.execute("SELECT url FROM source_records WHERE source = ? AND source_ref = ?",
                       (row["source"], ref)).fetchone()
    return hit[0] if hit else None


def load(conn, path=DECISIONS):
    """Returns (observations loaded, claims loaded, skipped)."""
    path = Path(path)
    if not path.exists():
        return 0, 0, 0
    with path.open(newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["decision"] == "confirmed"]
    known = {r[0] for r in conn.execute("SELECT id FROM formations")}
    n_obs = n_claims = skipped = 0
    for r in rows:
        if r["formation_id"] not in known:
            skipped += 1
            continue
        reviewed = f"{r['reviewed_by']} {r['reviewed_at']}".strip()
        if r["table"] == "observations":
            conn.execute(
                "INSERT INTO observations (formation_id, kind, negated, detail, reported_by, source_url, method, "
                "reviewed_by) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (r["formation_id"], r["kind"], int(r["negated"] or 0), r["detail"], r["who"] or None,
                 _source_url(conn, r), r["method"] or None, reviewed))
            n_obs += 1
        elif r["table"] == "claims":
            stake = r["stake"] if r["stake"] in ("maker", "researcher", "believer_group", "debunker", "press",
                                                 "government", "landowner", "other") else "unknown"
            before = r["evidence_before"] if r["evidence_before"] in ("yes", "no") else "unknown"
            conn.execute(
                "INSERT INTO claims (formation_id, claim, claimant, claimant_stake, claimed_at, evidence_offered, "
                "evidence_dated_before_formation, source_url, detail, reviewed_by) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (r["formation_id"], r["kind"], r["who"] or None, stake, r["claimed_at"] or None,
                 r["evidence"] or None, before, _source_url(conn, r), r["detail"] or None, reviewed))
            n_claims += 1
    return n_obs, n_claims, skipped


def load_scope(conn, path=SCOPE, resolve=lambda fid: fid):
    """Load data/review/scope.csv into the scope table; returns (rows loaded, skipped)."""
    path = Path(path)
    if not path.exists():
        return 0, 0
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    known = {r[0] for r in conn.execute("SELECT id FROM formations")}
    loaded = skipped = 0
    for r in rows:
        fid = resolve(r["formation_id"])
        if fid not in known or fid != r["formation_id"]:    # merged with another record: judge the pair again
            skipped += 1
            continue
        conn.execute("INSERT INTO scope (formation_id, verdict, kind, reason, evidence, reviewed_by, reviewed_at) "
                     "VALUES (?, ?, ?, ?, ?, ?, ?)",
                     (fid, r["verdict"], r["kind"], r["reason"], r["evidence"] or None,
                      r["reviewed_by"] or None, r["reviewed_at"] or None))
        loaded += 1
    return loaded, skipped
