"""What a trace has inside and outside the main ring, scored apart: parts found, parts missed and false shapes (the trial set, trial.py).

score.py looks no further than 3 m beyond the design's own reach, so a false shape further out in the bare field is not seen by it. Here the whole of
the ground is looked at. All is read on the ground, as in score.py. The main ring is the marked circle (render.outer_edge); the ring itself counts as
inside.

  parts        each shape of the design, as far as other shapes leave it to be seen. One that crosses the ring is two parts, one on each side, unless
               under SPLIT of it lies on one of them. A part not in the photo to at least IN_VIEW is not counted ("cut").
  found        the trace covers score.FOUND of the part's middle (leaves it standing, for a standing part), and has not swallowed it: of the crop
               close round it that ought to differ, no more than SWALLOWED is drawn as if it were part of it
  false shape  a piece of trace of FALSE_M2 or more that lies further than score.TOL_M from the design's flattened crop and reaches further than
               FRINGE_M from it. By what is under most of it: "nothing", "track" (a wheel track) or "trampled" (visitors' trails and patches: flattened
               crop, but not design)
  fringe_m2    the same, but reaching no further than FRINGE_M: a true shape drawn too wide or with a ragged edge
  iou, edge_med_m   overlap with the design, and the middle distance of a drawn edge from the nearest true edge, on that side (outside: only edges
               RIM_M or more beyond the ring, whose own rim would be read otherwise)
"""

import cv2
import numpy as np

from benchmark import light, render, score

SPLIT, IN_VIEW, SWALLOWED = 0.2, 0.8, 0.5
FALSE_M2, FRINGE_M = 0.25, 1.0
RIM_M = 0.5
ROUND_M = (0.3, 0.8)               # the crop "close round" a part: from here to here off it
UNDER = ("nothing", "track", "trampled")
SIDES = ("inside", "outside")


def _far(m, ppm):
    """Metres from every pixel to the nearest one of m."""
    if not m.any():
        return np.full(m.shape, np.inf, np.float32)
    return cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5) / ppm


def in_view(sc, X, Y):
    """True where the ground is in the photo."""
    u, v = sc["to_photo"](X, Y)
    w, h = render.PHOTO_SIZE
    return (u >= 0) & (u <= w - 1) & (v >= 0) & (v <= h - 1)


def _middle(vis, ppm):
    """The part of a shape that a sound trace of it must cover: all but score.TOL_M along its edges, or the middle half of a thinner one."""
    d = cv2.distanceTransform(np.pad(vis.astype(np.uint8), 1), cv2.DIST_L2, 5)[1:-1, 1:-1] / ppm
    core = d > score.TOL_M
    return core if core.sum() >= 0.2 * vis.sum() else d >= d.max() / 2


def parts(sc, elems=None):
    """[{shape, side, fill, m2, core, round, cut}]"""
    case, ppm = sc["case"], sc["gppm"]
    X, Y = render.ground_xy(ppm, sc["half"])
    x, y, r = render.outer_edge(case)
    beyond, view = np.hypot(X - x, Y - y) > r, in_view(sc, X, Y)
    design, damage = sc["design_mask"].astype(bool), sc["damage_mask"].astype(bool)
    tufts = None if sc.get("tufts") is None else sc["tufts"] > 0        # small tufts in a part are counted apart (light.tuft_marks)
    out = []
    for i, fill, vis in score.elements(case, ppm, sc["half"], case["build"]) if elems is None else elems:
        share = beyond[vis].mean()
        sides = SIDES if SPLIT <= share <= 1 - SPLIT else (SIDES[int(share > 0.5)],)
        for side in sides:
            own = vis if len(sides) == 1 else vis & (beyond == (side == "outside"))
            i0, i1, j0, j1 = _box(own, int(ppm * 1.5))
            o = own[i0:i1, j0:j1]
            d = _far(o, ppm)
            near = (d > ROUND_M[0]) & (d <= ROUND_M[1]) & (design[i0:i1, j0:j1] != (fill == "flat")) & ~damage[i0:i1, j0:j1]
            core = _middle(o, ppm)
            if tufts is not None:
                core, near = core & ~tufts[i0:i1, j0:j1], near & ~tufts[i0:i1, j0:j1]
            out.append({"shape": i, "side": side, "fill": fill, "m2": round(float(own.sum()) / ppm ** 2, 2), "box": (i0, i1, j0, j1),
                        "core": core, "round": near, "cut": bool(view[own].mean() < IN_VIEW)})
    return out


def _box(m, pad):
    i, j = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]
    return max(i[0] - pad, 0), min(i[-1] + pad + 1, m.shape[0]), max(j[0] - pad, 0), min(j[-1] + pad + 1, m.shape[1])


def marks(sc, shapes, to_trace, elems=None):
    """{"parts": [...], "false": [...], "inside": {...}, "outside": {...}} for one layer of a trace."""
    case, ppm = sc["case"], sc["gppm"]
    X, Y = render.ground_xy(ppm, sc["half"])
    x, y, r = render.outer_edge(case)
    beyond = np.hypot(X - x, Y - y) > r
    t = score.trace_mask(shapes, X, Y, to_trace) > 0
    design, damage = sc["design_mask"].astype(bool), sc["damage_mask"].astype(bool)
    seen = []
    for p in parts(sc, elems):
        i0, i1, j0, j1 = p["box"]
        like = t[i0:i1, j0:j1] == (p["fill"] == "flat")
        share = float(like[p["core"]].mean())
        spill = float(like[p["round"]].mean()) if p["round"].any() else 0.0
        seen.append({k: p[k] for k in ("shape", "side", "fill", "m2", "cut")}
                    | {"share": round(share, 3), "spill": round(spill, 3), "found": share >= score.FOUND and spill <= SWALLOWED})
    far = _far(design, ppm)
    track = render.track_mask(sc["tramlines"], ppm, sc["half"])
    n, lab, st, _ = cv2.connectedComponentsWithStats((t & (far > score.TOL_M)).astype(np.uint8), connectivity=8)
    false, fringe = [], dict.fromkeys(SIDES, 0.0)
    for k in range(1, n):
        j0, i0, w, h, a = st[k]
        if a / ppm ** 2 < FALSE_M2:
            continue
        at = (slice(i0, i0 + h), slice(j0, j0 + w))
        m = lab[at] == k
        side = SIDES[int(beyond[at][m].mean() > 0.5)]
        if far[at][m].max() <= FRINGE_M:
            fringe[side] += a / ppm ** 2
            continue
        on = {"trampled": damage[at][m].mean(), "track": (track[at] & ~damage[at])[m].mean()}
        under = max(on, key=on.get)
        ii, jj = np.nonzero(m)
        false.append({"side": side, "under": under if on[under] > 0.5 else "nothing", "m2": round(float(a) / ppm ** 2, 2),
                      "x": round(float(X[at][ii, jj].mean()), 1), "y": round(float(Y[at][ii, jj].mean()), 1)})
    out = {"parts": seen, "false": false}
    te, off = score._edges(t), _far(score._edges(design), ppm)
    for side in SIDES:
        here = beyond == (side == "outside")
        ps, fs = [p for p in seen if p["side"] == side and not p["cut"]], [f for f in false if f["side"] == side]
        edge, union = te & here & ((side == "inside") | (np.hypot(X - x, Y - y) > r + RIM_M)), (t | design) & here
        some = bool((design & here).sum() / ppm ** 2 >= score.PIECE_M2 and ps)
        out[side] = {"parts": len(ps), "found": sum(p["found"] for p in ps), "missed": sum(not p["found"] for p in ps),
                     "missed_m2": round(sum(p["m2"] for p in ps if not p["found"]), 1),
                     "cut": sum(p["cut"] for p in seen if p["side"] == side),
                     "false": len(fs), "false_m2": round(sum(f["m2"] for f in fs), 1),
                     **{f"false_on_{u}": sum(f["under"] == u for f in fs) for u in UNDER},
                     "fringe_m2": round(fringe[side], 1),
                     "iou": round(float((t & design & here).sum() / union.sum()), 4) if some else None,
                     "edge_med_m": round(float(np.median(off[edge])), 3) if some and edge.any() else None}
    if sc["case"].get("tufts"):
        out["tufts"] = light.tuft_marks(sc, t)
    return score.plain(out)


# ---------------------------------------------------------------- over many runs

def columns(m):
    """The numbers of marks() as columns of the results table: in_parts, out_parts, in_found ..."""
    return {f"{'in' if side == 'inside' else 'out'}_{k}": v for side in SIDES for k, v in m[side].items()} | (
        {f"tuft_{k}": v for k, v in m["tufts"].items()} if m.get("tufts") else {})


def _row(ms, side):
    q = [m[side] for m in ms]
    total = lambda k: sum(x[k] for x in q)  # noqa: E731
    n = total("parts")
    mid = [x["iou"] for x in q if x["iou"] is not None]
    return (f"{total('found')} of {n} ({100 * total('found') / n:.0f}%)" if n else "–") + (
        f" | {total('missed')} | {total('false')} | " + " / ".join(str(total(f"false_on_{u}")) for u in UNDER)
        + f" | {total('false_m2'):.1f} | {total('fringe_m2'):.1f} | " + (f"{np.median(mid):.3f}" if mid else "–"))


def table(results, conditions):
    """Markdown: inside and outside apart, by stage and condition, then outside by design (measured layer)."""
    rs = [r for r in results if r["ok"] and any("sides" in x for x in r["layers"].values())]
    if not rs:
        return []
    head = "Found | Missed | False shapes | ... on nothing / wheel tracks / trampled | False m² | Ragged or wide edges m² | Overlap, middle |"
    lines = ["Inside and outside the main ring, apart (outside.py). A shape crossing the ring is a part on each side.", "",
             f"| Stage | Condition | Layer | Runs | Side | {head}", "|" + "---|" * 12]
    for st, c in conditions:
        for layer in ("measured", "idealised"):
            ms = [r["layers"][layer]["sides"] for r in rs if (r["stage"], r["condition"]) == (st, c) and layer in r["layers"]]
            lines += [f"| {st} | {c} | {layer} | {len(ms)} | {side} | {_row(ms, side)} |" for side in SIDES if ms]
    lines += ["", "By design, measured layer, all conditions:", "", f"| Design | Runs | Side | {head}", "|" + "---|" * 10]
    for name in dict.fromkeys(r["case"] for r in rs):
        ms = [r["layers"]["measured"]["sides"] for r in rs if r["case"] == name]
        lines += [f"| {name} | {len(ms)} | {side} | {_row(ms, side)} |" for side in SIDES]
    return lines + [""] + tuft_table(rs, conditions)


def tuft_table(results, conditions):
    """Markdown: cells filled with small standing tufts (light.py), by stage and condition."""
    lines = ["Cells filled with small standing tufts. Shown: the trace is standing at the tuft's middle, so a cell left standing whole shows all of its "
             "tufts: read it with the last column, the flattened crop round them that is left standing.", "",
             "| Design | Stage | Condition | Layer | Runs | Tufts shown | Crop round them left standing, middle (worst) |", "|---|---|---|---|---|---|---|"]
    for name in dict.fromkeys(r["case"] for r in results):
        for st, c in conditions:
            for layer in ("measured", "idealised"):
                ms = [r["layers"][layer]["sides"]["tufts"] for r in results if (r["case"], r["stage"], r["condition"]) == (name, st, c)
                      and "tufts" in r["layers"].get(layer, {}).get("sides", {})]
                if ms:
                    shares = [100 * m["standing_share"] for m in ms]
                    lines.append(f"| {name} | {st} | {c} | {layer} | {len(ms)} | {sum(m['shown'] for m in ms)} of {sum(m['tufts'] for m in ms)} | "
                                 f"{np.median(shares):.0f}% ({max(shares):.0f}%) |")
    return lines + [""] if len(lines) > 4 else []
