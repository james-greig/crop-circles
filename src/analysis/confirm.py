"""The only route to the holdout: log ideas, register a test, run it once on the holdout.

    python3 src/analysis/confirm.py log --idea "..." --method "..." --result "..." --decision dropped
    python3 src/analysis/confirm.py register my_test.py --idea "..." --null "..." [--alpha 0.05]
    python3 src/analysis/confirm.py run H0001
    python3 src/analysis/confirm.py report [--q 0.05]
    python3 src/analysis/confirm.py verify

log       records an idea tried on the exploration bundle, whatever happened
          (data/analysis/ideas.csv). Every idea is logged, including failures.
register  freezes a test: copies the script to src/analysis/registered/<id>.py,
          stores its sha256, the idea, the null model and alpha, and runs it on
          the exploration bundle so a broken script is caught before it can
          use its one holdout run (data/analysis/registry.csv).
run       builds the holdout bundle in a temporary folder, runs the frozen
          script once, and records only the numbers it returns
          (data/analysis/holdout_results.csv). The folder is deleted after.
          A test that already has a result is refused.
report    every holdout result with its Benjamini-Hochberg decision across
          all registered tests, plus how many ideas were tried in all.
verify    checks every hash chain and every frozen script.

What this guards against: tuning a test after seeing the holdout, running it
again until it passes, quietly editing the record, and reading holdout rows
through a test's output. What it cannot stop: someone reading data/index
directly. Run discovery sessions in a folder holding only the exploration
bundle (split.py --out), and treat any holdout access outside `run` as a
broken seal. See docs/analysis.md.
"""

import argparse
import hashlib
import importlib.util
import json
import math
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

from analysis import ledger, split  # noqa: E402

IDEA_FIELDS = ["idea_id", "logged_at", "idea", "method", "explore_result", "decision"]
REGISTRY_FIELDS = ["test_id", "registered_at", "idea", "null_model", "alpha", "script", "script_sha256",
                   "explore_p", "explore_values"]
RESULT_FIELDS = ["test_id", "run_at", "status", "p", "alpha", "below_alpha", "n_holdout", "values"]
MAX_VALUES = 12
SEED = 20261219


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _numbers(result):
    """Only numeric scalars leave a run, so a test cannot print holdout rows."""
    if not isinstance(result, dict):
        raise ValueError("run() must return a dict")
    p = result.get("p")
    if not isinstance(p, (int, float)) or isinstance(p, bool) or not 0 <= p <= 1 or math.isnan(p):
        raise ValueError("run() must return a p-value in [0, 1] as 'p'")
    out = {}
    for k, v in sorted(result.items()):
        if isinstance(v, bool):
            v = int(v)
        if isinstance(v, (int, float)) and not math.isnan(v) and len(out) < MAX_VALUES:
            out[str(k)[:40]] = round(v, 6) if isinstance(v, float) else v
    return out


def _run_script(script, bundle):
    """Import script fresh and call run(bundle); returns its numeric results."""
    import random
    random.seed(SEED)
    spec = importlib.util.spec_from_file_location(f"registered_{Path(script).stem}", script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "run"):
        raise ValueError(f"{script} has no run(bundle) function")
    return _numbers(mod.run(Path(bundle)))


def _check_chains(layout):
    problems = [ledger.verify(layout.split, split.SPLIT_FIELDS), ledger.verify(layout.ideas, IDEA_FIELDS),
                ledger.verify(layout.registry, REGISTRY_FIELDS), ledger.verify(layout.results, RESULT_FIELDS)]
    for row in ledger.read(layout.registry):
        p = layout.repo / row["script"]
        if not p.exists():
            problems.append(f"{row['test_id']}: frozen script {row['script']} is missing")
        elif _sha(p) != row["script_sha256"]:
            problems.append(f"{row['test_id']}: frozen script {row['script']} was changed after registration")
    return [p for p in problems if p]


def log_idea(layout, idea, method, result, decision):
    n = len(ledger.read(layout.ideas)) + 1
    row = {"idea_id": f"I{n:04d}", "logged_at": _now(), "idea": idea, "method": method,
           "explore_result": result, "decision": decision}
    return ledger.append(layout.ideas, IDEA_FIELDS, [row])[0]


def register(layout, script, idea, null_model, alpha=0.05):
    problems = _check_chains(layout)
    if problems:
        sys.exit("refusing: " + "; ".join(problems))
    if not idea.strip() or not null_model.strip():
        sys.exit("refusing: a registered test needs its idea and its null model in words")
    if not 0 < alpha < 1:
        sys.exit("refusing: alpha must be between 0 and 1")
    if not layout.explore.exists():
        sys.exit("no exploration bundle: run python3 src/analysis/split.py first")
    n = len(ledger.read(layout.registry)) + 1
    test_id = f"H{n:04d}"
    layout.registered.mkdir(parents=True, exist_ok=True)
    frozen = layout.registered / f"{test_id}.py"
    shutil.copyfile(script, frozen)          # freeze first, so the code checked is the code kept
    try:
        values = _run_script(frozen, layout.explore)
    except Exception as e:   # noqa: BLE001 - the script is the author's; report and stop
        frozen.unlink()
        sys.exit(f"refusing: the test failed on the exploration bundle: {type(e).__name__}: {e}")
    row = {"test_id": test_id, "registered_at": _now(), "idea": idea, "null_model": null_model, "alpha": alpha,
           "script": str(frozen.relative_to(layout.repo)), "script_sha256": _sha(frozen),
           "explore_p": values["p"], "explore_values": json.dumps(values, sort_keys=True)}
    return ledger.append(layout.registry, REGISTRY_FIELDS, [row])[0]


def run(layout, test_id):
    problems = _check_chains(layout)
    if problems:
        sys.exit("refusing: " + "; ".join(problems))
    reg = {r["test_id"]: r for r in ledger.read(layout.registry)}.get(test_id)
    if reg is None:
        sys.exit(f"refusing: {test_id} is not registered")
    if any(r["test_id"] == test_id and r["status"] == "ok" for r in ledger.read(layout.results)):
        sys.exit(f"refusing: {test_id} already has its holdout result; a test runs once")
    with tempfile.TemporaryDirectory(prefix="cc-holdout-") as tmp:
        bundle = Path(tmp) / "holdout"
        n = split.build_bundle(layout, "holdout", bundle)
        try:
            values = _run_script(layout.repo / reg["script"], bundle)
            status, error = "ok", None
        except Exception as e:   # noqa: BLE001
            # only the error type is kept: a message could carry holdout values
            values, status, error = {}, "error", type(e).__name__
    alpha = float(reg["alpha"])
    row = {"test_id": test_id, "run_at": _now(), "status": status, "p": values.get("p", ""), "alpha": alpha,
           "below_alpha": int(values["p"] <= alpha) if status == "ok" else "", "n_holdout": n,
           "values": json.dumps(values if status == "ok" else {"error": error}, sort_keys=True)}
    return ledger.append(layout.results, RESULT_FIELDS, [row])[0]


def benjamini_hochberg(pvalues, q=0.05):
    """Which p-values are discoveries at false discovery rate q (same order as given)."""
    m = len(pvalues)
    order = sorted(range(m), key=lambda i: pvalues[i])
    cutoff = -1
    for rank, i in enumerate(order, start=1):
        if pvalues[i] <= q * rank / m:
            cutoff = rank
    keep = set(order[:cutoff]) if cutoff > 0 else set()
    return [i in keep for i in range(m)]


def report(layout, q=0.05):
    reg = ledger.read(layout.registry)
    done = {r["test_id"]: r for r in ledger.read(layout.results) if r["status"] == "ok"}
    errors = sum(r["status"] == "error" for r in ledger.read(layout.results))
    tested = [r for r in reg if r["test_id"] in done]
    found = benjamini_hochberg([float(done[r["test_id"]]["p"]) for r in tested], q)
    lines = [f"ideas logged: {len(ledger.read(layout.ideas))}; tests registered: {len(reg)}; "
             f"run on holdout: {len(tested)}; failed runs: {errors}",
             f"confirmed at FDR q={q} (Benjamini-Hochberg across every holdout result):"]
    for r, ok in zip(tested, found):
        d = done[r["test_id"]]
        lines.append(f"  {r['test_id']}  {'CONFIRMED' if ok else 'not confirmed':13}  "
                     f"explore p={float(r['explore_p']):.4g}  holdout p={float(d['p']):.4g}  {r['idea']}")
    pending = [r["test_id"] for r in reg if r["test_id"] not in done]
    if pending:
        lines.append(f"registered, not yet run: {', '.join(pending)} (they count once run)")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("log")
    p.add_argument("--idea", required=True)
    p.add_argument("--method", required=True)
    p.add_argument("--result", required=True)
    p.add_argument("--decision", required=True, choices=["dropped", "registered", "open"])
    p = sub.add_parser("register")
    p.add_argument("script", type=Path)
    p.add_argument("--idea", required=True)
    p.add_argument("--null", required=True)
    p.add_argument("--alpha", type=float, default=0.05)
    p = sub.add_parser("run")
    p.add_argument("test_id")
    p = sub.add_parser("report")
    p.add_argument("--q", type=float, default=0.05)
    sub.add_parser("verify")
    args = ap.parse_args(argv)
    layout = split.Layout()

    if args.cmd == "log":
        print(log_idea(layout, args.idea, args.method, args.result, args.decision)["idea_id"])
    elif args.cmd == "register":
        r = register(layout, args.script, args.idea, args.null, args.alpha)
        print(f"{r['test_id']} registered: frozen as {r['script']}; exploration p={r['explore_p']}")
    elif args.cmd == "run":
        r = run(layout, args.test_id)
        if r["status"] == "ok":
            print(f"{r['test_id']}: holdout p={r['p']} (alpha {r['alpha']}), n={r['n_holdout']}, {r['values']}")
        else:
            print(f"{r['test_id']}: the test failed on the holdout ({r['values']}); recorded")
    elif args.cmd == "report":
        print(report(layout, args.q))
    else:
        problems = _check_chains(layout)
        print("\n".join(problems) if problems else "all chains and frozen scripts intact")
        sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
