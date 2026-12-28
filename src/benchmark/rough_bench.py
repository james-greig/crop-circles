#!/usr/bin/env python3
"""The chooser and today's tracer side by side on photos with real crop's roughness (rough.py; docs/notes/rough-photos-2026-12.md).

    rough_bench.py keys --seeds 41-59       the photos: for each seed (one real photo's crop) three designs of paths that meet and three of step 5's
    rough_bench.py one KEY --out DIR
    rough_bench.py report DIR [--csv FILE]
"""

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmark import choose_bench, meeting, range_bench, rough, score  # noqa: E402
from benchmark import fit_bench as fb  # noqa: E402

MEET = ("neat", "bend_3", "step_20cm")
PLAIN = range_bench.PLAIN


def keys(seeds):
    out = []
    for k, s in enumerate(seeds):
        out += [f"meeting_{n}.rough.{s}" for n in MEET] + [f"{PLAIN[(3 * k + j) % len(PLAIN)]}.rough.{s}" for j in range(3)]
    return out


def one(key, folder):
    folder = Path(folder)
    name, cond, seed = key.rsplit(".", 2)
    path = folder / "photos" / f"{key}.npz"
    if not path.exists():
        fb.prepare_one(name, cond, int(seed), folder / "photos")
    choose_bench.FIELD = folder / "field"
    raw = choose_bench.choices(path, again=False)
    r = dict(choose_bench.read(path, raw), photo=raw["doc"]["photo"], crop=rough.crop(int(seed))["id"])
    r["shapes"], r["shapes_today"] = ([bool(a) for a, _ in choose_bench.shapes_found(r, k)] for k in ("found", "found_today"))
    if name.startswith("meeting"):
        q = meeting.score_one(folder, key)
        r["meet"], r["meet_today"] = q["rows"], q["today"]
    (folder / "scores").mkdir(exist_ok=True)
    (folder / "scores" / f"{key}.json").write_text(json.dumps(score.plain(r)))


def tally(rs):
    """{what: (chooser, today)} over these photos: (right, of) or one number."""
    pair = lambda f: (f("", "found"), f("_today", "found_today"))  # noqa: E731
    es = [e for r in rs for e in r["edges"]]
    far = [(q["apart"], r["today"]["edges"][str(q["edge"])]["apart"]) for r in rs for q in r["runs"][0]["rows"]
           if "apart" in q and str(q["edge"]) in r["today"]["edges"] and not q["off_true"]]
    dr = [(abs(q["dr"]), abs(r["today"]["edges"][str(q["edge"])]["dr"])) for r in rs for q in r["runs"][0]["rows"]
          if q["kind"] == "circle" and "dr" in q and "dr" in r["today"]["edges"].get(str(q["edge"]), {}) and not q["off_true"]]
    lost = lambda k: (sum(u[k] for r in rs for u in [a["under"] for a in r["accepted"]]), sum(u[k] for r in rs for u in r["under_today"]))  # noqa: E731
    bad = lambda k, f: [q for r in rs for q in r.get(k, []) if f(q)]  # noqa: E731
    z = [v for r in rs for q in r["runs"][0]["rows"] if not q["off_true"] for k, v in (q.get("z") or {}).items() if k.endswith("_own")]
    flaw, neat = (lambda q: bool(q["size"])), (lambda q: not q["size"])
    n = lambda qs, k="ok": (sum(bool(q.get(k)) for q in qs), len(qs))  # noqa: E731
    mid = lambda v: tuple(1000 * float(x) for x in np.median(v, 0)) if v else (None, None)  # noqa: E731
    return {"true shapes found": pair(lambda s, _: (sum(x for r in rs for x in r["shapes" + s]), sum(len(r["shapes" + s]) for r in rs))),
            "edges found": pair(lambda _, k: (sum(e[k] for e in es), len(es))),
            "drawn edge from true edge, middle, mm": mid(far), "edges both found": (len(far), len(far)), "circles' radius error, middle, mm": mid(dr),
            "drawn where nothing changes, m": lost("nothing"), "drawn along wheel tracks, m": lost("wheel track"),
            "places, sizes and angles within two stated errors": ((sum(abs(e) <= 2 * s for e, s in z), len(z)), None),
            "steps and 3 degree turns read": (n(bad("meet", flaw)), n(bad("meet_today", flaw))), "... or said to be open": (n(bad("meet", flaw), "told"), None),
            "in line, and read so": (n(bad("meet", neat)), n(bad("meet_today", neat)))}


def cell(v):
    if v is None:
        return "–"
    if isinstance(v, tuple):
        return f"{v[0]} of {v[1]}" + (f" ({100 * v[0] / v[1]:.1f}%)" if v[1] else "")
    return f"{v:.1f}" if isinstance(v, float) else str(v)


def report(rs):
    t = tally(rs)
    out = [f"{len(rs)} photos, crops of {len({r['crop'] for r in rs})} real ones, {sum(r['photo']['in_range'] for r in rs)} in range by choose.kind_of.", "", "| | Chooser | Today's tracer |", "|---|---|---|"]
    out += [f"| {k} | {cell(a)} | {cell(b)} |" for k, (a, b) in t.items()]
    out += ["", "| Crop of | Shapes found: chooser | today | Edge, mm: chooser | today | Drawn on nothing, m: chooser | today | Flaws read: chooser | today | Price | Error, mm |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in sorted({r["crop"] for r in rs}):
        q = [r for r in rs if r["crop"] == c]
        t = tally(q)
        out.append(f"| {c} | " + " | ".join(cell(x) for k in ("true shapes found", "drawn edge from true edge, middle, mm", "drawn where nothing changes, m", "steps and 3 degree turns read") for x in t[k])
                   + f" | {np.median([r['photo']['price'] for r in q]):.2f} | {1000 * np.median([r['photo']['edge_error_m'] or np.nan for r in q]):.0f} |")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("one")
    o.add_argument("key")
    o.add_argument("--out", required=True)
    k = sub.add_parser("keys")
    k.add_argument("--seeds", required=True)
    r = sub.add_parser("report")
    r.add_argument("dir")
    r.add_argument("--csv")
    a = ap.parse_args()
    if a.cmd == "one":
        return one(a.key, a.out)
    if a.cmd == "keys":
        lo, hi = map(int, a.seeds.split("-"))
        return print("\n".join(keys(range(lo, hi + 1))))
    rs = [json.loads(p.read_text()) for p in sorted((Path(a.dir) / "scores").glob("*.json")) if "crop" in json.loads(p.read_text())]
    print("\n".join(report(rs)))
    if a.csv:
        with open(a.csv, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["photo", "crop", "price", "edge_error_m"] + [f"{n}: {who}" for n in tally(rs) for who in ("chooser", "today")])
            for r in rs:
                w.writerow([r["key"], r["crop"], r["photo"]["price"], r["photo"]["edge_error_m"]] + ["" if v is None or v == (0, 0) else f"{v[0]} of {v[1]}" if isinstance(v, tuple) else v for p in tally([r]).values() for v in p])


if __name__ == "__main__":
    main()
