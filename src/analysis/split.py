"""Split the formations into an exploration set and a sealed holdout.

    python3 src/analysis/split.py              # assign new formations, rebuild data/analysis/explore/
    python3 src/analysis/split.py --out DIR    # also write the exploration bundle to DIR

The rule is public and reproducible: a group of formations goes to the
holdout when sha256("cc-holdout-v1:<group key>") / 2^256 < 0.30.

Groups keep related formations on one side, so the holdout never holds a
near-copy of something explored:
  - pairs that de-duplication listed as possible matches (matches.csv);
  - formations in the same year within MERGE_M of each other, or, without
    coordinates from an archive, with the same country, year and place name.
    Coordinates from the gazetteer (src/geo/geocode.py) are kilometres out
    and change when the geocoder is rerun, so they are not used here.
The group key is the group's smallest formation ID.

data/analysis/split.csv is append-only and hash-chained (ledger.py). Once a
formation is assigned it never moves. A new formation joins the side its
group is already on. If later evidence joins two groups from different
sides, the group's holdout members are excluded from the holdout (they may
resemble something explored); they are never moved into exploration.

A record merged into another keeps counting here: its side is read through
the ID it was retired into (id_map.csv). So a holdout formation that absorbs
an explored record is excluded like any other mix, though only one of the
two IDs is still in the index.
"""

import argparse
import csv
import hashlib
import json
import math
import re
import shutil
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

from analysis import ledger  # noqa: E402
from db.ids import IdRegistry  # noqa: E402

RULE = "cc-holdout-v1"
HOLDOUT_SHARE = 0.30
MERGE_M = 1500
SPLIT_FIELDS = ["formation_id", "split", "group_key", "assigned_at", "rule"]
# tables keyed by formation, and the column holding the ID
FORMATION_TABLES = {"formations": "id", "source_records": "formation_id", "observations": "formation_id",
                    "claims": "formation_id", "press_reports": "formation_id", "encoded_content": "formation_id",
                    "context": "formation_id", "geometry": "formation_id", "photos": "formation_id",
                    "hypothesis_scores": "formation_id", "scope": "formation_id"}
OTHER_TABLES = ["sources"]
# files in data/analysis that are not per-formation data and never go in a bundle
NOT_DATA = {"split.csv", "ideas.csv", "registry.csv", "holdout_results.csv"}


class Layout:
    """Where everything lives, relative to a repo root (tests use a temporary one)."""

    def __init__(self, repo=SRC.parent):
        repo = Path(repo)
        self.repo = repo
        self.db = repo / "data" / "index" / "index.sqlite"
        self.matches = repo / "data" / "index" / "matches.csv"
        self.id_map = repo / "data" / "index" / "id_map.csv"
        self.analysis = repo / "data" / "analysis"
        self.geometry = repo / "data" / "geometry"
        self.split = self.analysis / "split.csv"
        self.explore = self.analysis / "explore"
        self.ideas = self.analysis / "ideas.csv"
        self.registry = self.analysis / "registry.csv"
        self.results = self.analysis / "holdout_results.csv"
        self.registered = repo / "src" / "analysis" / "registered"


def share(key):
    """Where a group key falls in [0, 1) under the public rule."""
    return int(hashlib.sha256(f"{RULE}:{key}".encode()).hexdigest(), 16) / 2 ** 256


def rule_split(key):
    return "holdout" if share(key) < HOLDOUT_SHARE else "explore"


def _place_key(country, year, place):
    words = re.findall(r"[a-z0-9]+", (place or "").lower())
    return (country or "XX", year, " ".join(words)) if words else None


def groups(conn, matches_path):
    """{formation_id: group key}."""
    rows = conn.execute("SELECT id, substr(date_found, 1, 4), country, place, "
                        "CASE WHEN location_method = 'gazetteer' THEN NULL ELSE lat END, "
                        "CASE WHEN location_method = 'gazetteer' THEN NULL ELSE lon END "
                        "FROM formations").fetchall()
    parent = {r[0]: r[0] for r in rows}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def join(a, b):
        if a in parent and b in parent:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[max(ra, rb)] = min(ra, rb)

    if Path(matches_path).exists():
        with Path(matches_path).open(newline="") as f:
            for m in csv.DictReader(f):
                join(m["formation_a"], m["formation_b"])

    by_place, by_year = {}, {}
    for fid, year, country, place, lat, lon in rows:
        if not year:
            continue
        if lat is not None and lon is not None:
            by_year.setdefault(year, []).append((fid, lat, lon))
        else:
            key = _place_key(country, year, place)
            if key:
                by_place.setdefault(key, []).append(fid)
    for ids in by_place.values():
        for other in ids[1:]:
            join(ids[0], other)
    for pts in by_year.values():
        for i, (a, lat1, lon1) in enumerate(pts):
            for b, lat2, lon2 in pts[i + 1:]:
                dy = (lat2 - lat1) * 111_320
                dx = (lon2 - lon1) * 111_320 * math.cos(math.radians((lat1 + lat2) / 2))
                if math.hypot(dx, dy) <= MERGE_M:
                    join(a, b)
    return {fid: find(fid) for fid in parent}


def _sides(known, key_of, layout):
    """{key: sides} of every assigned ID, with a merged-away ID counted under the one it was merged into.

    key_of maps today's formation IDs to whatever is being checked (their group, or themselves).
    """
    registry = IdRegistry(layout.id_map)
    out = {}
    for fid, side in known.items():
        key = key_of.get(registry.resolve(fid))
        if key is not None:
            out.setdefault(key, set()).add(side)
    return out


def labels(layout, formations):
    """{formation_id: side in split.csv}, or excluded for a holdout formation that absorbed an explored record.

    Looks at merges only, not at the group: membership() is the one that builds bundles.
    """
    known = {r["formation_id"]: r["split"] for r in ledger.read(layout.split)}
    sides = _sides(known, {f: f for f in formations}, layout)
    return {f: "excluded" if known[f] == "holdout" and len(sides[f]) > 1 else known[f]
            for f in formations if f in known}


def assign(layout, now=None):
    """Append newly seen formations to split.csv. Returns {explore: n, holdout: n} added."""
    if not layout.db.exists():
        sys.exit(f"{layout.db} missing: run python3 src/db/build.py first")
    problem = ledger.verify(layout.split, SPLIT_FIELDS)
    if problem:
        sys.exit(f"refusing to continue: {problem}")
    now = now or datetime.now(timezone.utc).isoformat(timespec="seconds")
    known = {r["formation_id"]: r["split"] for r in ledger.read(layout.split)}
    conn = sqlite3.connect(layout.db)
    group_of = groups(conn, layout.matches)
    conn.close()
    members = {}
    for fid, g in group_of.items():
        members.setdefault(g, []).append(fid)

    new = []
    group_sides = _sides(known, group_of, layout)
    for g in sorted(members):
        ids = sorted(members[g])
        sides = group_sides.get(g, set())
        for fid in ids:
            if fid in known:
                continue
            # join the group's existing side; a group already on both sides gets nothing new in the holdout
            side = rule_split(g) if not sides else ("explore" if len(sides) > 1 else sides.pop())
            sides.add(side)
            known[fid] = side
            new.append({"formation_id": fid, "split": side, "group_key": g, "assigned_at": now, "rule": RULE})
    ledger.append(layout.split, SPLIT_FIELDS, new)
    return {s: sum(r["split"] == s for r in new) for s in ("explore", "holdout")}


def membership(layout):
    """{formation_id: explore | holdout | excluded}, from split.csv and today's groups.

    Formations not yet in split.csv are left out: run assign first.
    """
    known = {r["formation_id"]: r["split"] for r in ledger.read(layout.split)}
    conn = sqlite3.connect(layout.db)
    group_of = groups(conn, layout.matches)
    conn.close()
    sides = _sides(known, group_of, layout)
    out = {}
    for fid, side in known.items():
        g = group_of.get(fid)
        if g is None:
            continue    # merged away: its side still counts in sides, under the ID it became
        out[fid] = "excluded" if side == "holdout" and len(sides[g]) > 1 else side
    return out


def build_bundle(layout, split, out_dir):
    """Write the formations of one split (explore or holdout) to out_dir as a bundle."""
    ids = sorted(f for f, s in membership(layout).items() if s == split)
    out_dir = Path(out_dir)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    (out_dir / "geometry").mkdir(parents=True)

    db = out_dir / "index.sqlite"
    shutil.copyfile(layout.db, db)
    conn = sqlite3.connect(db)
    conn.execute("CREATE TEMP TABLE keep (id TEXT PRIMARY KEY)")
    conn.executemany("INSERT INTO keep VALUES (?)", [(i,) for i in ids])
    for table, col in reversed(list(FORMATION_TABLES.items())):
        conn.execute(f"DELETE FROM {table} WHERE {col} NOT IN (SELECT id FROM keep)")
    conn.commit()
    conn.execute("VACUUM")
    for table in list(FORMATION_TABLES) + OTHER_TABLES:
        cur = conn.execute(f"SELECT * FROM {table}")
        with (out_dir / f"{table}.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow([d[0] for d in cur.description])
            w.writerows(cur)
    conn.close()

    # which formations count as one: tests resample and count groups, not formations
    conn = sqlite3.connect(layout.db)
    group_of = groups(conn, layout.matches)
    conn.close()
    with (out_dir / "groups.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["formation_id", "group_key"])
        w.writerows((i, group_of[i]) for i in ids)

    keep = set(ids)
    if layout.analysis.exists():
        for p in sorted(layout.analysis.glob("*.csv")):
            if p.name in NOT_DATA or p.stem in FORMATION_TABLES or p.stem in OTHER_TABLES:
                continue
            with p.open(newline="") as f:
                r = csv.DictReader(f)
                if "formation_id" not in (r.fieldnames or []):
                    continue
                kept = [row for row in r if row["formation_id"] in keep]
                fields = r.fieldnames
            with (out_dir / p.name).open("w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=fields)
                w.writeheader()
                w.writerows(kept)
    if layout.geometry.exists():
        for p in layout.geometry.iterdir():
            if p.stem in keep and p.suffix in (".json", ".svg"):
                shutil.copyfile(p, out_dir / "geometry" / p.name)

    (out_dir / "MANIFEST.json").write_text(json.dumps({
        "split": split, "n_formations": len(ids), "rule": RULE, "holdout_share": HOLDOUT_SHARE,
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }, indent=2) + "\n")
    return len(ids)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, help="also write the exploration bundle here")
    args = ap.parse_args(argv)
    layout = Layout()
    added = assign(layout)
    counts = {}
    for side in membership(layout).values():
        counts[side] = counts.get(side, 0) + 1
    print(f"split: added {added['explore']} explore, {added['holdout']} holdout; "
          f"now {counts.get('explore', 0)} explore, {counts.get('holdout', 0)} holdout, "
          f"{counts.get('excluded', 0)} excluded")
    n = build_bundle(layout, "explore", layout.explore)
    print(f"explore bundle: {n} formations -> {layout.explore.relative_to(layout.repo)}")
    if args.out:
        build_bundle(layout, "explore", args.out)
        print(f"explore bundle: copied to {args.out}")


if __name__ == "__main__":
    main()
