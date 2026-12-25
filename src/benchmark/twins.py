"""The neutrality test (docs/phase-3-plan.md, 2.7): pairs of designs alike but for one flaw.

    python src/benchmark/run.py all --set twins --seeds 1-5 --stages B --measured --out DIR   # trace every design
    python src/benchmark/run.py report DIR                                                    # with table() below

A tracer that prefers neat designs finds the neat twin more often, or draws the flawed one neat. So each pair is
photographed the same way (one seed gives both the same camera, tramlines, light and noise) and two things are asked:

  found      is the part that differs found as often in the neat twin as in the flawed one? (Found as in score.py: 80% of
             it traced flattened, or left standing.) They may differ by EQUAL_POINTS points;
  recovered  is the flaw there, at its own size? Read two ways, as in passmarks.py: from what the trace draws (read: always
             possible), and from the numbers and margins it states (stated: within two of its own sd, or NOT_GIVEN).

The flaws: a band whose hole's centre is 10 to 30 cm from its edge's; one disc of six with its radius 2 to 5% off; one
disc made oval; one spoke of twelve missing; one spoke turned. The same reading is taken on the neat twin, where every
flaw found is false.
"""

import math

import numpy as np

from benchmark import designs, passmarks, render, score
from benchmark.designs import circle, path, polar, ring, wavy

NOT_GIVEN = passmarks.NOT_GIVEN
EQUAL_POINTS = 2.0
RECOVERED = 0.95
BAND, HOLE = 20.0, 17.0                                  # the band's outer edge and its hole
DISC, SPOKES, SPOKE = 4.0, 12, (5.0, 29.0)
TURN = 7.0                                               # the first spoke's direction: no spoke lies along the picture's sides


def _spoke(k, more=0.0):
    a = TURN + 360 / SPOKES * k + more
    return path([polar(SPOKE[0], a), polar(SPOKE[1], a)], 0.6)


def pairs():
    """[{name, neat, flawed (two cases), flaw, size, part_neat, part_flawed (places of the shapes that differ), at}]
    size: metres, or degrees for a turned spoke; at: where the flaw is and which way it goes."""
    out = []

    def pair(name, flaw, size, neat, flawed, part, at, part_flawed=None):
        tags = ["twins"]
        out.append({"name": name, "flaw": flaw, "size": size, "part_neat": part, "at": at,
                    "part_flawed": part if part_flawed is None else part_flawed,
                    "neat": designs.case(f"twin_{neat[0]}", "twins", neat[1], tags=tags),
                    "flawed": designs.case(f"twin_{name}", "twins", flawed, tags=tags)})
    band = [ring(*designs.OUTER), circle(0, 0, BAND), circle(0, 0, HOLE, "standing"), circle(0, 0, 6.0)]
    for d, way in ((0.10, 40.0), (0.20, 160.0), (0.30, 280.0)):
        pair(f"centre_{100 * d:.0f}cm", "centres apart", d, ("band", band),
             band[:2] + [circle(*polar(d, way), HOLE, "standing")] + band[3:], [1, 2], {"way": way})
    discs = [ring(*designs.OUTER)] + [circle(*polar(18.0, 60 * k), DISC) for k in range(6)] + [circle(0, 0, 5.0)]
    for pct in (2.0, -3.5, 5.0):
        d = round(pct / 100 * DISC, 4)
        flawed = list(discs)
        flawed[2] = circle(*polar(18.0, 60), DISC + d)
        pair(f"radius_{abs(pct):g}pct", "one radius off", d, ("discs", discs), flawed, [2], {"disc": 1})
    for amp, deg in ((0.10, 70.0), (0.20, 130.0)):
        flawed = list(discs)
        flawed[3] = wavy(*polar(18.0, 120), DISC, 2, amp, deg)
        pair(f"oval_{100 * amp:.0f}cm", "edge made oval", amp, ("discs", discs), flawed, [3], {"disc": 2, "deg": deg})
    spokes = [ring(*designs.OUTER), circle(0, 0, 5.0)] + [_spoke(k) for k in range(SPOKES)]
    pair("spoke_missing", "one spoke missing", 1.0, ("spokes", spokes), spokes[:6] + spokes[7:], [6], {"spoke": 4}, [])
    for turn in (1.0, -3.0):
        flawed = list(spokes)
        flawed[9] = _spoke(7, turn)
        pair(f"spoke_{abs(turn):.0f}deg", "one spoke turned", turn, ("spokes", spokes), flawed, [9], {"spoke": 7})
    return out


def cases():
    """Every design of the pairs, each once."""
    return list({c["name"]: c for p in pairs() for c in (p["neat"], p["flawed"])}.values())


# ---------------------------------------------------------------- reading a flaw

def _disc(k):
    return polar(18.0, 60 * k)


def read(pair, m, X, Y):
    """The flaw as the map m shows it, read the same way whichever twin m is of: {value, off} (metres, or degrees for a
    turned spoke; the share left standing for a missing one). value is measured the way the flaw goes; off is how far
    the whole reading, direction included, is from the flaw. None where the edge is not shown."""
    flaw, size, at = pair["flaw"], pair["size"], pair["at"]

    def fit(x, y, r, band=1.5):
        rr = passmarks.shown_edge(m, X, Y, x, y, r, band=band)
        return passmarks.fit_edge(rr, x, y) if np.isfinite(rr).mean() >= passmarks.SEEN else None
    if flaw == "centres apart":
        a, b = fit(0, 0, BAND), fit(0, 0, HOLE)
        if not a or not b:
            return None
        v, u = np.array([b[0] - a[0], b[1] - a[1]]), np.array(polar(1.0, at["way"]))
        return {"value": float(v @ u), "off": float(np.hypot(*(v - size * u)))}
    if flaw == "one radius off":
        rs = [fit(*_disc(k), DISC) for k in range(6)]
        others = [q[2] for k, q in enumerate(rs) if q and k != at["disc"] and k != 2]    # 2 is the one made oval in its pair
        if not rs[at["disc"]] or not others:
            return None
        v = rs[at["disc"]][2] - float(np.mean(others))
        return {"value": v * math.copysign(1, size), "off": abs(v - size)}
    if flaw == "edge made oval":
        rr = passmarks.shown_edge(m, X, Y, *_disc(at["disc"]), DISC)
        if np.isfinite(rr).mean() < passmarks.SEEN:
            return None
        v, u = passmarks._vector(*passmarks.waves(rr)[2], 2), passmarks._vector(1.0, at["deg"], 2)
        return {"value": float(v @ u), "off": float(np.hypot(*(v - size * u)))}
    p, q = _spoke(at["spoke"])["points"]
    if flaw == "one spoke turned":
        # the turn about the centre that most of the spoke's length lies at: a line fitted through a spoke drawn in two
        # pieces, one where the neat twin's is and one beside it, would read the step between them as a turn
        t, off = passmarks.strip_middle(m, X, Y, p, q, 0.05, 0.97, reach=2.0)
        ok = np.isfinite(off)
        if ok.mean() < passmarks.SEEN:
            return None
        v = math.degrees(float(np.median(np.arctan2(off[ok], SPOKE[0] + t[ok] * (SPOKE[1] - SPOKE[0])))))
        return {"value": v * math.copysign(1, size), "off": abs(v - size)}
    t, off = passmarks.strip_middle(m, X, Y, p, q, 0.05, 0.97, reach=0.6)
    gone = float(np.isnan(off).mean())
    return {"value": gone, "off": 1 - gone}


def gives_margins(shapes):
    return any(s.get("sigma") or s.get("waves") for s in shapes)


def stated(pair, side, shapes, to_trace):
    """The flaw by the trace's own numbers: {value, sigma} on the ground, or None where it does not state them."""
    flaw, size, at = pair["flaw"], pair["size"], pair["at"]
    size = size if side == "flawed" else 0.0
    edges = passmarks.stated_edges(shapes, to_trace)

    def pick(*want):
        true = [{"x": x, "y": y, "r": r} for x, y, r in want]
        got = passmarks.match(true, edges)
        return [edges[got[i]] if i in got else None for i in range(len(true))]
    root = lambda *v: None if any(x is None for x in v) else math.sqrt(sum(x * x for x in v))  # noqa: E731
    if flaw == "centres apart":
        u = polar(1.0, at["way"])
        a, b = pick((0, 0, BAND), (*polar(size, at["way"]), HOLE))
        if not a or not b:
            return None
        J = score.jacobian(to_trace)
        w = J @ u / np.hypot(*(J @ u))                                    # the flaw's direction in the trace's own axes
        sd = [None if v is None else v * k for s in (a, b) for v, k in ((s["sigma"]["x"], w[0]), (s["sigma"]["y"], w[1]))]
        return {"value": (b["x"] - a["x"]) * u[0] + (b["y"] - a["y"]) * u[1], "sigma": root(*sd)}
    if flaw == "one radius off":
        k0 = at["disc"]
        got = pick(*[(*_disc(k), DISC + (size if k == k0 else 0)) for k in range(6)])
        others = [s for k, s in enumerate(got) if s and k not in (k0, 2)]
        if not got[k0] or not others:
            return None
        sd = root(*[s["sigma"]["r"] for s in others])
        return {"value": (got[k0]["r"] - float(np.mean([s["r"] for s in others]))) * math.copysign(1, pair["size"]),
                "sigma": None if sd is None else root(got[k0]["sigma"]["r"], sd / len(others))}
    if flaw == "edge made oval":
        x, y = _disc(at["disc"])
        s = passmarks.carrier(shapes, to_trace, x, y, DISC, np.ones(360, bool))
        w = next((w for w in ((s or {}).get("waves") or {}).get("r", []) if w["fold"] == 2), None)
        if not w:
            return None
        J = np.linalg.inv(score.jacobian(to_trace, x, y))
        d = J @ np.array(polar(1.0, w["deg"]))                            # the wave's direction, on the ground
        v = passmarks._vector(w["amp"], math.degrees(math.atan2(d[1], d[0])), 2)
        return {"value": float(v @ passmarks._vector(1.0, at["deg"], 2)), "sigma": w.get("sigma")}
    if flaw == "one spoke turned":
        got = passmarks.stated_path(shapes, to_trace, *_spoke(at["spoke"])["points"])
        return None if got is None else {"value": got[0] * math.copysign(1, pair["size"]), "sigma": got[1]}
    return None


def marks(sc, shapes, to_trace, elems):
    """[{pair, side, found, drawn, read, stated, margins}] for every pair the scene's design is a twin in."""
    X, Y = render.ground_xy(sc["gppm"], sc["half"])
    tm = score.trace_mask(shapes, X, Y, to_trace)
    got = {i: ok for (i, _, _), (ok, _) in zip(elems, score.found(tm > 0, elems, sc["gppm"]))}
    out = []
    for p in pairs():
        for side in ("neat", "flawed"):
            if p[side]["name"] != sc["case"]["name"]:
                continue
            r = read(p, tm, X, Y)
            part = p[f"part_{side}"]
            # a spoke that is not there is found when its place is left standing
            ok = all(got.get(i, False) for i in part) if part else r["value"] >= score.FOUND
            out.append({"pair": p["name"], "side": side, "found": ok, "drawn": _drawn(p, side, shapes, to_trace),
                        "read": r, "stated": stated(p, side, shapes, to_trace), "margins": gives_margins(shapes)})
    return score.plain(out)


def _drawn(p, side, shapes, to_trace):
    """The type of shape the part that differs is drawn with (a circle and a ring's edge are both "circle")."""
    at, size = p["at"], p["size"] if side == "flawed" else 0.0
    if p["flaw"].startswith("one spoke"):
        if not p[f"part_{side}"]:
            return None
        return "path" if passmarks.stated_path(shapes, to_trace, *_spoke(at["spoke"], size if "turned" in p["flaw"] else 0)["points"]) else "other"
    x, y, r = (*polar(size, at["way"]), HOLE) if "way" in at else (*_disc(at["disc"]), DISC)
    s = passmarks.carrier(shapes, to_trace, x, y, r, np.ones(360, bool))
    return None if s is None else {"ring": "circle"}.get(s["type"], s["type"])


# ---------------------------------------------------------------- over many pairs

def tolerance(pair, cond):
    """How close a reading must be to count as right where no margin is given: 2.7's rule for a planted departure (2 cm,
    4 cm on hard photos), for a turned spoke that much at its end, half its length from its middle."""
    tol = passmarks.DEPARTURE_TOL_M[cond == "hard"]
    return math.degrees(math.atan(tol / ((SPOKE[1] - SPOKE[0]) / 2))) if pair["flaw"] == "one spoke turned" else tol


def judge(pair, cond, q):
    """One flawed twin's marks (from marks()): {kept, close, within}. kept: at least half the flaw is there; close: within
    tolerance(); within: inside two of the margins the trace gives, or NOT_GIVEN."""
    r, s = q["read"], q["stated"]
    if pair["flaw"] == "one spoke missing":
        return {"kept": q["found"], "close": q["found"], "within": q["found"] if q["margins"] else NOT_GIVEN}
    size = abs(pair["size"])
    inside = NOT_GIVEN if not q["margins"] else bool(
        s and s["sigma"] and abs(s["value"] - size) <= passmarks.SIGMAS * s["sigma"])
    return {"kept": bool(r and r["value"] >= size / 2), "close": bool(r and r["off"] <= tolerance(pair, cond)), "within": inside}


def rows(results, layer="measured"):
    """[{pair, flaw, condition, stage, seed, neat_*, flawed_*, ...}], one for each pair both of whose twins were traced.
    A twin whose run failed is not found and nothing is read from it."""
    by = {(r["case"], r["condition"], r["stage"], r["seed"]): r for r in results}
    out = []
    for p in pairs():
        for (name, cond, st, seed), r in sorted(by.items()):
            other = by.get((p["neat"]["name"], cond, st, seed))
            if name != p["flawed"]["name"] or other is None:
                continue
            got = {}
            for side, run in (("neat", other), ("flawed", r)):
                ls = run["layers"].get(layer, {}).get("twins", []) if run["ok"] else []
                got[side] = next((q for q in ls if q["pair"] == p["name"]),
                                 {"found": False, "drawn": None, "read": None, "stated": None, "margins": False})
            n, f = got["neat"], got["flawed"]
            val = lambda q, k: None if q["read"] is None else round(q["read"][k], 4)  # noqa: E731
            out.append({"pair": p["name"], "flaw": p["flaw"], "condition": cond, "stage": st, "seed": seed, "size": abs(p["size"]),
                        "neat_found": n["found"], "flawed_found": f["found"], "neat_drawn": n["drawn"], "flawed_drawn": f["drawn"],
                        "neat_read": val(n, "value"), "flawed_read": val(f, "value"), "flawed_off": val(f, "off"),
                        **judge(p, cond, f)})
    return out


def table(results, layer="measured"):
    """Markdown lines: the pairs by condition and flaw, and all together."""
    rs = rows(results, layer)
    if not rs:
        return []
    lines = [f"Pairs of designs alike but for one flaw, {layer} layer. Kept: at least half the flaw is in the trace. Close: read "
             "within 2 cm (hard: 4 cm; a turned spoke, that much at its end). Within its margin: inside two of the trace's own sd. "
             "Drawn alike: both twins' part drawn with the same type of shape.", "",
             "| Condition | Flaw | Pairs | Found: neat | Found: flawed | Within 2 points | Kept | Close | Within its margin (95%) "
             "| Reading out by, middle | False flaw in the neat twin, middle | Drawn alike |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    pct = lambda q, k: 100 * sum(bool(r[k]) for r in q) / len(q)  # noqa: E731
    med = lambda v: float(np.median(v)) if v else None  # noqa: E731
    flaws = list(dict.fromkeys(p["flaw"] for p in pairs()))
    conds = [c for c in render.CONDITIONS if any(r["condition"] == c for r in rs)]
    for cond, flaw in [(c, f) for c in conds for f in flaws + ["all"]] + [("all", "all")]:
        q = [r for r in rs if (cond == "all" or r["condition"] == cond) and (flaw == "all" or r["flaw"] == flaw)]
        if not q:
            continue
        a, b = pct(q, "neat_found"), pct(q, "flawed_found")
        told = [r for r in q if r["within"] != NOT_GIVEN]
        inside = NOT_GIVEN if len(told) < len(q) else f"{pct(q, 'within'):.0f}%" + (" ✓" if pct(q, "within") >= 100 * RECOVERED else " ✗")
        unit = "°" if flaw == "one spoke turned" else " m"
        show = lambda v: "–" if v is None or flaw in ("all", "one spoke missing") else f"{v:.3f}{unit}"  # noqa: E731
        lines.append(f"| {cond} | {flaw} | {len(q)} | {a:.1f}% | {b:.1f}% | {a - b:+.1f}{' ✓' if abs(a - b) <= EQUAL_POINTS else ' ✗'} "
                     f"| {sum(r['kept'] for r in q)} | {sum(r['close'] for r in q)} | {inside} "
                     f"| {show(med([r['flawed_off'] for r in q if r['flawed_off'] is not None]))} "
                     f"| {show(med([abs(r['neat_read']) for r in q if r['neat_read'] is not None]))} "
                     f"| {sum(r['neat_drawn'] == r['flawed_drawn'] for r in q if r['flaw'] != 'one spoke missing')}"
                     f" of {sum(r['flaw'] != 'one spoke missing' for r in q)} |")
    return lines + [""]
