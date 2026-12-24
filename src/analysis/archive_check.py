"""The archive check: does a confirmed result point the same way in every archive?

docs/hypotheses.md, "Rules for every test": a confirmed result must point the
same way in every archive that holds at least 30 of the formations tested; if
it does not, it is reported as "depends on the archive" and scores at half
weight.

For each archive listing at least MIN_FORMATIONS of the formations the test
counted, the bundle is cut down to those formations and the frozen registered
script is run on it unchanged, so the code, the pinned data, the baseline and
the 10,000 draws are the registered ones. An archive "holds" a formation when
it has a source record for the member the test counted (as score.py members).

Same way: the real count is above the baseline (ratio over 1) in every such
archive. The effect threshold and p are reported but do not decide: a subset
is smaller than the sample the test was registered on. Archives share
formations, so their results are not independent.

    python3 src/analysis/archive_check.py H0008 --bundle DIR    # an exploration bundle
    python3 src/analysis/archive_check.py H0008 --holdout       # once only, needs James's approval

--holdout looks at the holdout outside `confirm.py run`: it must be approved
first and entered in the seal log of docs/analysis.md. It builds the holdout
in a temporary folder, refuses if the members no longer match the registered
run or if the check was already done, and keeps only the numbers per archive
(data/analysis/archive_checks.csv, hash-chained).
"""

import argparse
import json
import shutil
import sqlite3
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

from analysis import confirm, ledger, score, split  # noqa: E402

MIN_FORMATIONS = 30
FIELDS = ["test_id", "run_at", "status", "verdict", "n_tested", "values"]


def archives_of(bundle, members, minimum=MIN_FORMATIONS):
    """{archive: [formation id]} for archives listing at least `minimum` of the members."""
    held = defaultdict(list)
    conn = sqlite3.connect(Path(bundle) / "index.sqlite")
    for fid in members:
        for (s,) in conn.execute("SELECT DISTINCT source FROM source_records WHERE formation_id = ?", (fid,)):
            held[s].append(fid)
    conn.close()
    return {s: sorted(v) for s, v in sorted(held.items()) if len(v) >= minimum}


def cut_bundle(bundle, keep, out_dir):
    """What a test reads of a bundle (index and groups), holding only the formations in keep."""
    bundle, out_dir = Path(bundle), Path(out_dir)
    out_dir.mkdir(parents=True)
    shutil.copyfile(bundle / "index.sqlite", out_dir / "index.sqlite")
    conn = sqlite3.connect(out_dir / "index.sqlite")
    conn.execute("CREATE TEMP TABLE keep (id TEXT PRIMARY KEY)")
    conn.executemany("INSERT INTO keep VALUES (?)", [(i,) for i in keep])
    conn.execute("DELETE FROM formations WHERE id NOT IN (SELECT id FROM keep)")
    conn.commit()
    conn.close()
    shutil.copyfile(bundle / "groups.csv", out_dir / "groups.csv")


def verdict(per_archive):
    """'same way', 'depends on the archive', or 'does not apply' with no archive large enough to test."""
    ran = [v for v in per_archive.values() if not v.get("not_run")]
    if not ran:
        return "does not apply"
    return "same way" if all(v["real"] > v["baseline"] for v in ran) else "depends on the archive"


def check(bundle, test_id, script, find=None, expect_n=None):
    """(n tested, {archive: the frozen script's numbers on that archive's formations})."""
    members = [fid for fid, _ in (find or score.MEMBER_SAMPLES[test_id])(bundle)]
    if expect_n is not None and len(members) != expect_n:
        raise RuntimeError("the members found are not those of the registered run")
    out = {}
    for archive, ids in archives_of(bundle, members).items():
        with tempfile.TemporaryDirectory(prefix="cc-archive-") as tmp:
            cut_bundle(bundle, ids, Path(tmp) / "cut")
            out[archive] = confirm._run_script(script, Path(tmp) / "cut")
    return len(members), out


def holdout(layout, test_id, path=None, find=None):
    """The single holdout check of a confirmed test; records and returns only numbers per archive."""
    path = Path(path or layout.analysis / "archive_checks.csv")
    problems = confirm._check_chains(layout) + [p for p in [ledger.verify(path, FIELDS)] if p]
    if problems:
        sys.exit("refusing: " + "; ".join(problems))
    confirmed = dict(score.confirmed_results(layout))
    if test_id not in confirmed:
        sys.exit(f"refusing: {test_id} is not a confirmed result, so the archive check does not apply")
    if any(r["test_id"] == test_id and r["status"] == "ok" for r in ledger.read(path)):
        sys.exit(f"refusing: {test_id} already has its archive check")
    script = layout.registered / f"{test_id}.py"
    with tempfile.TemporaryDirectory(prefix="cc-holdout-") as tmp:
        bundle = Path(tmp) / "holdout"
        split.build_bundle(layout, "holdout", bundle)
        try:
            n, values = check(bundle, test_id, script, find, expect_n=int(confirmed[test_id]["n"]))
            row = {"status": "ok", "verdict": verdict(values), "n_tested": n,
                   "values": json.dumps(values, sort_keys=True)}
        except Exception as e:   # noqa: BLE001 - only the type is kept: a message could carry holdout values
            row = {"status": "error", "values": json.dumps({"error": type(e).__name__})}
    row.update(test_id=test_id, run_at=confirm._now())
    return ledger.append(path, FIELDS, [row])[0]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("test_id")
    where = ap.add_mutually_exclusive_group(required=True)
    where.add_argument("--bundle", type=Path, help="an exploration bundle (split.py --out)")
    where.add_argument("--holdout", action="store_true", help="the one approved look at the holdout")
    a = ap.parse_args(argv)
    layout = split.Layout()
    if a.holdout:
        print(json.dumps(holdout(layout, a.test_id), indent=1))
        return
    side = json.loads((a.bundle / "MANIFEST.json").read_text())["split"]
    if side != "explore":
        sys.exit("refusing: --bundle takes an exploration bundle only")
    n, values = check(a.bundle, a.test_id, layout.registered / f"{a.test_id}.py")
    print(f"{a.test_id}: {n} formations tested; {verdict(values)}")
    for archive, v in values.items():
        print(f"  {archive}: {json.dumps(v, sort_keys=True)}")


if __name__ == "__main__":
    main()
