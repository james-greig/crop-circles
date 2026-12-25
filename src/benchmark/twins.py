"""The scores of phase 3's step 1 (docs/phase-3-plan.md, 2.7 and 2.9): is the tracer neutral between neat and
flawed designs, does it see what was built out of true, does it call round edges round, are its margins of error
honest, and what does it find in an empty field?

    python src/benchmark/run.py all --set new --stages B --seeds 1-3 --jobs 3 --out DIR    # the runs
    python src/benchmark/twins.py report DIR [DIR ...] [--csv FILE] [--md FILE]           # the scores
    python src/benchmark/twins.py pictures [--condition typical] [--src OTHER/src]         # are the photos true to size?

The designs are designs.twins(), planted() and empty_fields(); the numbers come from score.readings(), kept in each
run's JSON. report also reads runs of the ordinary suite (run.py all), for the marks of 2.7 that are set on it.

Settings are tuned on seeds 1 to 10 only. Seeds 101 to 108 are for the one final score (2.7): do not run them.
"""

import argparse
import csv
import json
import math
import statistics
import sys
from pathlib import Path

CONDITIONS = ("clean", "typical", "hard")
FLAWS = ("hole off centre", "ring off centre", "one radius off", "one edge oval", "one spoke missing", "one spoke turned")
KINDS = ("radius", "centre", "angle", "ratio", "metres")
UNITS = {"radius": ("cm", 100), "centre": ("cm", 100), "angle": ("°", 1), "ratio": ("%", 100), "metres": ("cm", 100)}
# the pass marks of docs/phase-3-plan.md, 2.7: fixed before building, not to be changed here
WITHIN_M = {"clean": 0.02, "typical": 0.02, "hard": 0.04}                       # a planted departure recovered
RADIUS_OK = {"clean": (0.05, 0.005), "typical": (0.05, 0.005), "hard": (0.10, 0.01)}      # metres, or share of it
POINTS = 2.0                                                                    # neat and flawed found equally often


def load(dirs):
    """Every run's JSON in the folders, stage B, and stage A for the empty fields."""
    out = [json.loads(p.read_text()) for d in dirs for p in sorted(Path(d).glob("*.json"))]
    if any(100 < r["seed"] < 109 for r in out):
        raise SystemExit("seeds 101-108 are kept for the final score (docs/phase-3-plan.md, 2.7)")
    return [r for r in out if r["stage"] == "B" or "empty" in r["tags"]]


def _read(r):
    return r["layers"]["measured"]["readings"] if r["ok"] else None


def _share(n, of):
    return f"{n} of {of}" + (f" ({100 * n / of:.0f}%)" if of else "")


def _med(v, nd=1, times=1.0):
    return f"{times * statistics.median(v):.{nd}f}" if v else "–"


def _p95(v):
    return sorted(v)[max(0, math.ceil(0.95 * len(v)) - 1)] if v else None


def pairs(results, cond, kind):
    """[(neat run, flawed run, the flaw as read in each)] for one flaw, twins of the same seed; a run that failed
    has read nothing and found nothing."""
    by = {(r["case"], r["seed"]): r for r in results if r["condition"] == cond and r["stage"] == "B"}
    from benchmark import designs
    out = []
    for c in designs.twins():
        for t in c["twin"]:
            if t["flaw"] != kind or not t["size"]:
                continue
            for (name, seed), r in sorted(by.items()):
                neat = by.get((t["neat"], seed))
                if name == c["name"] and neat:
                    pick = lambda q: next((f for f in (_read(q) or {"flaws": []})["flaws"] if f["flaw"] == kind),  # noqa: E731
                                          {"found": False})
                    out.append((neat, r, pick(neat), dict(pick(r), size=t["size"])))
    return out


def shapes_found(runs):
    """(found, of) over the runs' true shapes; a failed run finds none of its design's."""
    from benchmark import designs
    lib = designs.by_name()
    found = of = 0
    for r in runs:
        if r["ok"]:
            m = r["layers"]["measured"]
            found, of = found + round(m["recall"] * m["elements"]), of + m["elements"]
        else:
            of += len(lib[r["case"]]["design"]["shapes"])
    return found, of


def neutrality(results, cond, kind):
    """One row of the neutrality score: how often each twin is found, and how well the flaw is read."""
    from benchmark import score
    ps = pairs(results, cond, kind)
    if not ps:
        return None
    n = len(ps)
    neat, flawed = sum(a["found"] for _, _, a, _ in ps), sum(b["found"] for _, _, _, b in ps)
    (fa, na), (fb, nb) = shapes_found([p[0] for p in ps]), shapes_found([p[1] for p in ps])
    err = [b["error"] for *_, b in ps if "error" in b]
    tol = 0.0 if kind == "one spoke missing" else WITHIN_M[cond]     # its place is left standing, or it is not
    m = score.margins(err, [b.get("sd") for *_, b in ps if "error" in b])
    gap = 100 * max(abs(neat - flawed) / n, abs(fa / na - fb / nb))
    return {"condition": cond, "flaw": kind, "pairs": n, "neat_found": neat, "flawed_found": flawed,
            "neat_shapes_pct": 100 * fa / na, "flawed_shapes_pct": 100 * fb / nb, "apart_points": gap,
            "equally_often": gap <= POINTS, "read": len(err), "recovered": sum(e <= tol for e in err),
            "error_med": statistics.median(err) if err else None,
            "false_flaw_med": statistics.median([abs(a["read"]) for _, _, a, _ in ps if "read" in a] or [math.nan]),
            "margins": m}


def neutrality_md(results):
    out = ["| Photos | Flaw | Pairs | Neat found | Flawed found | All shapes, neat / flawed | Within 2 points | Flaw recovered "
           "| Middle error | Read in the neat twin | Within its margin |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for cond in CONDITIONS:
        for kind in FLAWS:
            q = neutrality(results, cond, kind)
            if q:
                cm = kind != "one spoke missing"
                m = q["margins"]
                out.append(f"| {cond} | {kind} | {q['pairs']} | {q['neat_found']} | {q['flawed_found']} | "
                           f"{q['neat_shapes_pct']:.1f}% / {q['flawed_shapes_pct']:.1f}% | "
                           f"{'yes' if q['equally_often'] else 'no'} | {_share(q['recovered'], q['pairs'])} | "
                           + (f"{100 * q['error_med']:.1f} cm" if cm and q["error_med"] is not None else "–") + " | "
                           + (f"{100 * q['false_flaw_med']:.1f} cm" if cm else "–")
                           + f" | {'none given' if not m['stated'] else _share(round(m['within'] * m['stated']), m['stated'])} |")
    return out + ["", "Found: the shape that carries the flaw is traced over 80% of itself or more (for a missing spoke, its place "
                  "is left standing). All shapes: every shape of the two designs. Within 2 points: on both. Flaw recovered: read "
                  "within 2 cm (hard: 4 cm) of the truth, in size and direction, whatever margin is stated; a run that did not "
                  "read it counts against.", ""]


def dose_md(results):
    """What was read for each size of flaw planted: a tracer that tidies reads nothing."""
    out = ["| Flaw | Planted | " + " | ".join(f"{c}: read" for c in CONDITIONS) + " |", "|---|---|" + "---|" * len(CONDITIONS)]
    for kind in FLAWS:
        if kind == "one spoke missing":
            continue
        got = {}
        for cond in CONDITIONS:
            for *_, b in pairs(results, cond, kind):
                got.setdefault(b["size"], {}).setdefault(cond, []).append(b)
        for size in sorted(got):
            true = next((b["true"] for bs in got[size].values() for b in bs if "true" in b), None)
            cells = []
            for cond in CONDITIONS:
                v = [100 * b["read"] for b in got[size].get(cond, []) if "read" in b]
                cells.append(f"{statistics.median(v):+.1f} ({min(v):+.1f} to {max(v):+.1f})" if v else "–")
            out.append(f"| {kind} | {'–' if true is None else f'{100 * true:+.1f}'} | " + " | ".join(cells) + " |")
    return out + ["", "Centimetres, middle value and range over the seeds. A turned spoke: how far its middle moved.", ""]


def planted_rows(results, cond):
    return [p for r in results if r["condition"] == cond and r["ok"] and r["stage"] == "B" for p in _read(r)["planted"]]


def planted_md(results):
    out = ["| Photos | Departure built | Edges | Seen | Recovered | Middle error | Called not round |", "|---|---|---|---|---|---|---|"]
    for cond in CONDITIONS:
        ps = planted_rows(results, cond)
        for h in sorted({p["h"] for p in ps}):
            q = [p for p in ps if p["h"] == h]
            err = [p["error"] for p in q if "error" in p]
            out.append(f"| {cond} | {100 * h:.0f} cm | {len(q)} | {len(err)} | "
                       f"{_share(sum(e <= WITHIN_M[cond] for e in err), len(q))} | {_med(err, 1, 100)} cm | "
                       f"{sum(p.get('called') == 'not round' for p in q)} |")
    return out + ["", "Recovered: the wave read lies within 2 cm (hard: 4 cm) of the wave built, in size and direction.", ""]


def round_rows(results, cond):
    return [e for r in results if r["condition"] == cond and r["ok"] and r["stage"] == "B" for e in _read(r)["round"]]


def round_md(results):
    out = ["| Photos | Truly round edges | Seen | Called not round | Departure read: middle | 95% under | largest |",
           "|---|---|---|---|---|---|---|"]
    for cond in CONDITIONS:
        es = round_rows(results, cond)
        got = [e for e in es if "called" in e]
        if got:
            w = [100 * e["wave"] for e in got if e["wave"] is not None] or [math.nan]
            out.append(f"| {cond} | {len(es)} | {len(got)} | {_share(sum(e['called'] == 'not round' for e in got), len(got))} | "
                       f"{_med(w)} cm | {_p95(w):.1f} cm | {max(w):.1f} cm |")
    return out + ["", "Called not round: the trace says so (a shape's \"round\"), or, as today's says nothing, draws the edge as a "
                  "free outline and not as a circle, ring or arc. Departure read: the largest of the 2 to 6 waves "
                  "that the traced part of the edge can hold down.", ""]


def numbers(results, cond, kind=None):
    return [n for r in results if r["condition"] == cond and r["ok"] and r["stage"] == "B" for n in _read(r)["numbers"]
            if kind in (None, n["kind"])]


def margins_md(results):
    from benchmark import score
    out = ["| Photos | Number | Read | Margins stated | Truth within 2 sd | Margin over real error | Real error: middle | 95% under |",
           "|---|---|---|---|---|---|---|---|"]
    for cond in CONDITIONS:
        for kind in KINDS:
            ns = numbers(results, cond, kind)
            if not ns:
                continue
            err = [abs(n["read"] - n["true"]) for n in ns]
            m, (unit, k) = score.margins(err, [n["sd"] for n in ns]), UNITS[kind]
            given = [f"{m['within']:.0%}", f"{m['padding']:.1f} times"] if m["stated"] else ["none given"] * 2
            out.append(f"| {cond} | {kind} | {len(ns)} | {m['stated'] or 'none given'} | {given[0]} | {given[1]} | "
                       f"{k * statistics.median(err):.2f} {unit} | {k * _p95(err):.2f} {unit} |")
    return out + ["", "Radius, centre: the overall size taken out. Ratio: to the outer ring's radius. Metres: the radius in the trace's "
                  "own metres. Angle: straight paths.", ""]


def empty_md(results):
    out = ["| Field | Stage | Photos | Runs | Refused | Something invented | Shapes | m² | Worst m² | Damage traced m² |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for name in ("empty_field", "only_a_ring"):
        for st in ("A", "B"):
            for cond in CONDITIONS:
                rs = [r for r in results if (r["case"], r["stage"], r["condition"]) == (name, st, cond)]
                if not rs:
                    continue
                inv = [(_read(r)["invented"], r["layers"]["measured"]["stray_m2"]) for r in rs if r["ok"]]
                dmg = sum(r["layers"]["measured"]["damage_traced_m2"] for r in rs if r["ok"])
                out.append(f"| {name} | {st} | {cond} | {len(rs)} | {len(rs) - len(inv)} | {sum(n > 0 or m2 > 0 for n, m2 in inv)} | "
                           f"{sum(n for n, _ in inv)} | {sum(m2 for _, m2 in inv):.1f} | "
                           f"{max([m2 for _, m2 in inv], default=0):.1f} | {dmg:.1f} |")
    why = sorted({r["error"][:110] for r in results if "empty" in r["tags"] and not r["ok"]})
    return out + ["", "Refused: no trace was made, which in an empty field is right. Shapes: those mostly on standing crop. m²: "
                  "trace more than 0.3 m from any flattened crop."] + [f"Refused with: `{w}`" for w in why] + [""]


def marks(results):
    """[(measure, {condition: (value, met: True, False or None)})] against the marks of the plan's 2.7."""
    from benchmark import score
    rows = []

    def row(name, f):
        rows.append((name, {c: f(c) for c in CONDITIONS}))
    suite = lambda c: [r for r in results if r["condition"] == c and r["stage"] == "B" and "unsupported" not in r["tags"]  # noqa: E731
                       and not {"twin", "planted", "empty"} & set(r["tags"])]
    done = lambda c, k: [r["layers"]["measured"][k] for r in suite(c) if r["ok"] and r["layers"]["measured"][k] is not None]  # noqa: E731

    def found(c):
        v = [r["layers"]["measured"]["recall"] if r["ok"] else 0.0 for r in suite(c)]
        return (f"{100 * statistics.mean(v):.1f}%", 100 * statistics.mean(v) >= (97 if c == "hard" else 99.8)) if v else ("–", None)
    row("True shapes found (suite)", found)
    row("Invented area, mean a run (suite)", lambda c: (lambda v: (
        f"{statistics.mean(v):.2f} m²", None if c == "hard" else sum(v) == 0) if v else ("–", None))(done(c, "invented_m2")))
    row("Middle radius error (suite)", lambda c: (lambda v: (f"{statistics.median(v):.2f}%", None) if v else ("–", None))(
        done(c, "radius_err_med_pct")))

    def within(c):
        v = [abs(n["read"] - n["true"]) <= max(RADIUS_OK[c][0], RADIUS_OK[c][1] * n["r"]) for n in numbers(results, c, "radius")]
        return (_share(sum(v), len(v)), sum(v) >= 0.95 * len(v)) if v else ("–", None)
    row("Radii within tolerance", within)

    def margin(c):
        ms = [score.margins([n["read"] - n["true"] for n in q], [n["sd"] for n in q])
              for q in (numbers(results, c, k) for k in KINDS) if q]
        if not any(m["stated"] for m in ms):
            return "none given", False
        return (f"{min(m['within'] or 0 for m in ms):.0%} at worst", all((m["within"] or 0) >= 0.93 for m in ms))
    row("Truth within the two-sigma margin", margin)

    def padded(c):
        ms = [score.margins([n["read"] - n["true"] for n in q], [n["sd"] for n in q])
              for q in (numbers(results, c, k) for k in KINDS) if q]
        if not any(m["stated"] for m in ms):
            return "none given", False
        worst = max(m["padding"] or math.inf for m in ms)
        return f"{worst:.1f} times at worst", worst <= 2.5
    row("Margins not padded", padded)

    def planted(c):
        v = [p.get("error", math.inf) <= WITHIN_M[c] for p in planted_rows(results, c)]
        return (_share(sum(v), len(v)), all(v)) if v else ("–", None)
    row("Planted departures of 5–20 cm recovered", planted)

    def called(c):
        v = [e["called"] == "not round" for e in round_rows(results, c) if "called" in e]
        return (_share(sum(v), len(v)), sum(v) <= 0.05 * len(v)) if v else ("–", None)
    row("Truly round edges called not round", called)
    row("Size in metres, middle lean (suite)", lambda c: (lambda v: (
        f"{statistics.median(v):+.2f}%", abs(statistics.median(v)) <= 0.2) if v else ("–", None))(done(c, "scale_err_pct")))

    def neutral(c):
        q = [x for x in (neutrality(results, c, k) for k in FLAWS) if x]
        return (f"{sum(x['equally_often'] for x in q)} of {len(q)} flaws", all(x["equally_often"] for x in q)) if q else ("–", None)
    row("Neutral: twins found equally often", neutral)

    def recovered(c):
        q = [x for x in (neutrality(results, c, k) for k in FLAWS) if x]
        if not q:
            return "–", None
        if not any(x["margins"]["stated"] for x in q):
            return "none given", False
        ok = [x["margins"]["within"] is not None and x["margins"]["within"] >= 0.95 for x in q if x["flaw"] != "one spoke missing"]
        return f"{sum(ok)} of {len(ok)} flaws", all(ok)
    row("Neutral: flaw within its margin", recovered)
    return rows


def marks_md(results):
    out = ["| Measure (plan, 2.7) | " + " | ".join(CONDITIONS) + " |", "|---|" + "---|" * len(CONDITIONS)]
    sign = {True: " ✓", False: " ✗", None: ""}
    return out + [f"| {name} | " + " | ".join(v + sign[met] for v, met in (cells[c] for c in CONDITIONS)) + " |"
                  for name, cells in marks(results)] + [
        "", "✓ and ✗: the mark of section 2.7 met or not; none where the plan compares with today's own score, which this is.", ""]


def summary_md(results):
    failed = [r for r in results if not r["ok"] and "empty" not in r["tags"]]
    seeds = sorted({r["seed"] for r in results})
    out = [f"{len(results)} runs, seeds {seeds[0]} to {seeds[-1]}; measured layer.", "", "## Against the pass marks", ""] + marks_md(results)
    for title, part in (("Neutrality: neat and flawed twins", neutrality_md), ("Each size of flaw, as read", dose_md),
                        ("Planted departures from round", planted_md), ("Truly round edges", round_md),
                        ("Margins of error", margins_md), ("Empty fields", empty_md)):
        out += [f"## {title}", ""] + part(results)
    if failed:
        out += ["## Failed runs", "", "| Run | Error |", "|---|---|"]
        out += [f"| {r['case']} {r['condition']} seed {r['seed']} | {r['error'][:140].replace('|', '/')} |" for r in failed]
    return "\n".join(out) + "\n"


FIELDS = ("case", "condition", "stage", "seed", "score", "what", "size", "seen", "found", "called", "true", "read", "error", "sd")


def rows(results):
    """Every reading, one a row, for the CSV."""
    for r in results:
        base = {k: r[k] for k in ("case", "condition", "stage", "seed")}
        if not r["ok"]:
            yield dict(base, score="failed", what=r["error"][:140])
            continue
        q = _read(r)
        for f in q["flaws"]:
            yield dict(base, score="flaw", what=f["flaw"], **{k: f.get(k) for k in ("size", "found", "true", "read", "error", "sd")})
        for p in q["planted"]:
            yield dict(base, score="planted", what=f"{p['k']} waves", size=p["h"], **{k: p.get(k) for k in ("seen", "called", "read", "error")})
        for e in q["round"]:
            yield dict(base, score="round", what="largest wave", size=e["r"], seen=e["seen"], called=e.get("called"), read=e.get("wave"))
        for n in q["numbers"]:
            yield dict(base, score="number", what=n["kind"], size=n.get("r"), true=n["true"], read=n["read"],
                       error=abs(n["read"] - n["true"]), sd=n["sd"])
        yield dict(base, score="invented", what="shapes", size=q["invented"], read=r["layers"]["measured"]["stray_m2"])


# ---------------------------------------------------------------- the pictures: are they true to size?

def edges_in_photo(render, designs, cond, name="ring_6_discs", seed=1):
    """[(what, r, mm)]: how far outside its true place each round edge lies in the synthetic photo itself: where the
    brightness, averaged round the edge, is half-way between the crop 0.3 to 0.4 m inside it and that outside."""
    import cv2
    import numpy as np
    case = designs.by_name()[name]
    ph = render.photo(render.scene(case, cond, seed))
    grey = cv2.cvtColor(ph["image"], cv2.COLOR_BGR2GRAY).astype(np.float32)
    a, off, out = np.linspace(0, 2 * np.pi, 720, endpoint=False), np.arange(-0.4, 0.4001, 0.01), []
    for s in case["design"]["shapes"]:
        for what, r in (("disc", s["r"]),) if s["type"] == "circle" else (("ring", s["r_out"]), ("hole", s["r_in"])):
            u, v = render.ground_to_photo(ph["camera"], s["cx"] + (r + off[:, None]) * np.cos(a), s["cy"] + (r + off[:, None]) * np.sin(a))
            ok = ((u > 1) & (u < ph["size"][0] - 2) & (v > 1) & (v < ph["size"][1] - 2)).all(0)
            if ok.sum() < 360:
                continue
            p = cv2.remap(grey, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR)[:, ok].mean(1)
            half = (p[:10].mean() + p[-10:].mean()) / 2
            k = np.nonzero(np.diff(np.sign(p - half)))[0]
            k = k[np.argmin(np.abs(off[k]))]
            out.append((what, r, 1000 * float(off[k] + (half - p[k]) / (p[k + 1] - p[k]) * 0.01)))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    rp = sub.add_parser("report")
    rp.add_argument("dirs", nargs="+")
    rp.add_argument("--csv")
    rp.add_argument("--md")
    pc = sub.add_parser("pictures")
    pc.add_argument("--condition", choices=CONDITIONS, default="typical")
    pc.add_argument("--src", help="another checkout's src/, to measure the photos it makes")
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.src).resolve() if a.command == "pictures" and a.src else Path(__file__).resolve().parents[1]))
    if a.command == "pictures":
        from benchmark import designs, render
        for what, r, mm in edges_in_photo(render, designs, a.condition):
            print(f"{a.condition} {what} r {r:g} m: {mm:+.1f} mm")
        return
    results = load(a.dirs)
    if a.csv:
        with open(a.csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            for row in rows(results):
                w.writerow({k: round(v, 5) if isinstance(v, float) else v for k, v in row.items()})
    md = summary_md(results)
    if a.md:
        Path(a.md).write_text(md)
    print(md)


if __name__ == "__main__":
    main()
