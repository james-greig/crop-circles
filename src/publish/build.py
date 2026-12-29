"""Build the public catalogue's files from the index database.

    python3 src/db/build.py             # the index, with accepted traces and their SVGs
    python3 src/publish/build.py        # then: cd site && npx wrangler deploy

Reads data/index/index.sqlite and writes (rebuilt each time, not committed):
    site/public/data/formations.json    every formation, its archive links, claims and observations
    site/public/geometry/<id>.svg       the drawing stored with each trace in the geometry table
    site/public/geometry/<id>.json      the trace itself, without its photo URL

New traces nobody has accepted yet (status "draft" in data/geometry/drafts/) are shown too, marked as
drafts with their known faults, so they can be looked at on the site. They are read here only: they
never enter the index, so no count, export or test uses them.

The home page, the catalogue (site/public/index.html), searches formations.json in
the browser, so the site needs no database of its own. Raw archive records
and photos never go in: only each archive's name, its ID and its page's URL.
Records reviewed as not crop formations (the scope table) are left out; they
stay in the index with the reason.
"""

import json
import sqlite3
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DB_PATH = REPO / "data" / "index" / "index.sqlite"
PUBLIC = REPO / "site" / "public"
DRAFTS = REPO / "data" / "geometry" / "drafts"
sys.path.insert(0, str(REPO / "src"))

from geometry import store  # noqa: E402

# Short names for the archive links; the full ones are in the sources table.
SOURCE_LABELS = {
    "connector": "Crop Circle Connector",
    "crop_decoder": "Crop Decoder",
    "cropcirclesonline": "cropcirclesonline.com",
    "iccra": "ICCRA",
    "vigay_iccdb": "Vigay ICCDB",
}

# The only columns published from each table. Anything else (source_records.raw above all) stays out.
FORMATION_FIELDS = ["id", "name", "date_found", "date_found_precision", "date_appeared",
                    "date_appeared_precision", "country", "region", "place", "lat", "lon",
                    "location_precision_m", "location_method", "crop", "crop_raw", "diameter_m",
                    "area_m2", "element_count", "symmetry_order", "status"]
LINK_FIELDS = ["source", "source_ref", "url"]
CLAIM_FIELDS = ["claim", "claimant", "claimant_stake", "claimed_at", "evidence_offered",
                "evidence_dated_before_formation", "source_url", "detail"]
OBSERVATION_FIELDS = ["kind", "negated", "detail", "reported_by", "reported_at", "source_url",
                      "confirmed_by", "method"]
GEOMETRY_FIELDS = ["method", "reviewed", "shapes", "across_m", "design", "svg"]


def rows(conn, table, fields, order, key=None):
    cols = ", ".join(([key] if key else []) + fields)
    conn.row_factory = sqlite3.Row
    return [dict(r) for r in conn.execute(f"SELECT {cols} FROM {table} ORDER BY {order}")]


def compact(d):
    """Drop empty values so the file stays small."""
    return {k: v for k, v in d.items() if v not in ("", None, [], {})}


def public_design(design_json):
    """The trace as published: no photo URL (photos stay with their archives)."""
    d = json.loads(design_json)
    if isinstance(d.get("source"), dict):
        d["source"].pop("photo", None)
    return d


def new_drafts(drafts_dir, formations, accepted):
    """{formation id: its row, as the geometry table's, with the draft's faults} for each trace still
    waiting to be looked at. A formation with an accepted trace, or not in the catalogue, has none."""
    ids = {f["id"] for f in formations} - set(accepted)
    out = {}
    for p in sorted(Path(drafts_dir).glob("CC-*.json")):
        d = json.loads(p.read_text())
        if d.get("status") == "draft" and d["formation_id"] in ids:
            out[d["formation_id"]] = dict(store.row(p, d["design"], d["formation_id"]), faults=d.get("note", ""))
    return out


def check(formations, by_table):
    counts = Counter(f["id"] for f in formations)
    problems = [f"duplicate formation id {i}" for i, n in sorted(counts.items()) if n > 1]
    for table, rs in by_table.items():
        problems += [f"{table} row points to unknown formation {r['formation_id']}"
                     for r in rs if r["formation_id"] not in counts]
    if problems:
        raise SystemExit("not built:\n  " + "\n  ".join(problems[:20]))


def commit():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, check=True,
                              capture_output=True, text=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def build(db_path=DB_PATH, public=PUBLIC, drafts_dir=DRAFTS):
    if not Path(db_path).exists():
        raise SystemExit(f"{db_path} not found: run python3 src/db/build.py first")
    conn = sqlite3.connect(db_path)
    formations = rows(conn, "formations", FORMATION_FIELDS, "id")
    linked = {
        "source_records": rows(conn, "source_records", LINK_FIELDS, "source, source_ref", "formation_id"),
        "claims": rows(conn, "claims", CLAIM_FIELDS, "claim_id", "formation_id"),
        "observations": rows(conn, "observations", OBSERVATION_FIELDS, "obs_id", "formation_id"),
        "geometry": rows(conn, "geometry", GEOMETRY_FIELDS, "formation_id", "formation_id"),
    }
    out_of_scope = {i for (i,) in conn.execute("SELECT formation_id FROM scope WHERE verdict = 'not_crop_formation'")}
    conn.close()
    check(formations, linked)
    formations = [f for f in formations if f["id"] not in out_of_scope]
    linked = {t: [r for r in rs if r["formation_id"] not in out_of_scope] for t, rs in linked.items()}

    by = defaultdict(lambda: defaultdict(list))
    for r in linked["source_records"]:
        by[r["formation_id"]]["sources"].append([r["source"], r["source_ref"], r["url"]])
    for r in linked["claims"]:
        by[r["formation_id"]]["claims"].append(compact({k: r[k] for k in CLAIM_FIELDS}))
    for r in linked["observations"]:
        o = compact({k: r[k] for k in OBSERVATION_FIELDS})
        o["negated"] = str(r["negated"]) == "1"
        by[r["formation_id"]]["observations"].append(o)
    traces = {r["formation_id"]: r for r in linked["geometry"]}
    drafts = new_drafts(drafts_dir, formations, traces)

    out_rows = []
    for f in formations:
        row = dict(f)
        row.update(by[f["id"]])
        t = traces.get(f["id"]) or drafts.get(f["id"])
        if t:
            # the drawing is the intended design where the trace was idealised (symmetry, shared radii and
            # exact copies inferred from the photo), else the trace as measured; the JSON keeps both
            row["trace"] = {"shapes": t["shapes"], "across_m": t["across_m"],
                            "reviewed": t["reviewed"] == "yes",
                            "drawing": "intended" if json.loads(t["design"]).get("idealised") else "traced"}
            if f["id"] in drafts:
                row["trace"].update(draft=True, faults=t["faults"])
        out_rows.append(compact(row))

    # The geometry folder holds only what this build writes, so clear it first.
    geo_out = Path(public) / "geometry"
    geo_out.mkdir(parents=True, exist_ok=True)
    for p in list(geo_out.glob("CC-*.svg")) + list(geo_out.glob("CC-*.json")):
        p.unlink()
    for fid, t in {**traces, **drafts}.items():
        design = public_design(t["design"])
        if fid in drafts:
            design = {"status": "draft, not accepted", "known_faults": t["faults"], **design}
        (geo_out / f"{fid}.svg").write_text(t["svg"] + "\n")
        (geo_out / f"{fid}.json").write_text(json.dumps(design, indent=1) + "\n")

    data = {
        "built_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "commit": commit(),
        "sources": SOURCE_LABELS,
        "formations": out_rows,
    }
    out = Path(public) / "data" / "formations.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False))
    return {"formations": len(out_rows), "traced": len(traces), "drafts": len(drafts), "left_out": len(out_of_scope),
            "bytes": out.stat().st_size}


if __name__ == "__main__":
    import results  # the result pages, from the committed ledgers
    results.build()
    r = build()
    print(f"{r['formations']} formations, {r['traced']} traced, {r['drafts']} drafts, {r['left_out']} left out as not crop formations; "
          f"site/public/data/formations.json {r['bytes'] / 1e6:.1f} MB")
