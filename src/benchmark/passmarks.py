"""The scores behind the pass marks of docs/phase-3-plan.md, 2.7, that score.py does not give.

Everything is read on the ground, as in score.py: the trace is carried there through the exact chain that made it,
so a number's error has the trace's overall size taken out (that is scored by itself, as size). Two ways to read it:

  shown   what the trace draws, whatever shapes it draws it with: the edge on rays from the true centre
          (shown_edge), or the middle of a strip at stations along it (strip_middle);
  stated  the numbers the trace gives: a circle's r, a ring's r_in, a path's direction.

What a trace may say besides its shapes. Today's tracer says none of it, and is then scored NOT_GIVEN, never zero
and never a pass:

  shape["sigma"]     one standard deviation of each of the shape's numbers, the overall size left out: any of
                     cx, cy, r, r_in, r_out (metres), a0, a1 and angle, a path's direction (degrees)
  shape["sigma_m"]   the same for r, r_in, r_out as sizes in metres, the overall size's own error included
  shape["round"]     True or False: whether its edge is called round ({"r_in": ..., "r_out": ...} for a ring)
  shape["waves"]     {"r": [{"fold": 2, "amp": metres, "deg": where it peaks, "sigma": metres}, ...]}: how far an edge
                     departs from its circle (key r_in, r_out for a ring; r for a circle or a free outline)
  layer["undecided"] shapes the tracer would neither accept nor reject
  layer["unknown"]   shapes covering what the photo could not show
  layer["ratios"]    [{"a": [shape id, "r_in"], "b": [shape id, "r_out"], "value": a / b, "sigma": ...}]

(Today's polygons carry "err", how far the photo's points scatter about their edges, and a design "err_m", one number
for every position in it. Neither is a margin of error for a number, and neither is used.)
"""

import math

import cv2
import numpy as np

from benchmark import render, score

NOT_GIVEN = "not given"
TIGHT = (0.05, 0.5)          # radii within tolerance, clean and typical: metres or % of the radius, the larger
LOOSE = (0.10, 1.0)          # ... and hard
DEPARTURE_TOL_M = (0.02, 0.04)   # a planted departure is recovered within this: clean and typical, hard
KINDS = ("radii", "centres", "angles", "ratios", "metres")
SIGMAS = 2.0
SEEN = 0.5                   # an edge is read where the trace shows this share of what can be seen of it
AT_EDGE_M = 0.15             # a ray shows a true edge where the true design changes this close to it
NEAR_M = 1.0                 # a stated circle is a true edge's when its centre and radius are no further off than this
FOLDS = (2, 3, 4, 5, 6)
RAYS = np.arange(360) + 0.5  # degrees


# ---------------------------------------------------------------- what is shown

def shown_edge(m, X, Y, x, y, r, deg=RAYS, band=1.5):
    """The radius (m) at which the map m changes on each ray (degrees) from (x, y), the change nearest to r (a number,
    or one per ray) within band; nan where there is none."""
    ppm = 1 / float(X[0, 1] - X[0, 0])
    x0, y0 = float(X[0, 0]) - 0.5 / ppm, float(Y[0, 0]) + 0.5 / ppm
    deg, r = np.asarray(deg, float), np.broadcast_to(np.asarray(r, float), np.shape(deg))
    q = np.arange(-band, band, 0.2 / ppm)
    rr = r[:, None] + q
    a = np.radians(deg)[:, None]
    j = np.floor((x + rr * np.cos(a) - x0) * ppm).astype(int)
    i = np.floor((y0 - y - rr * np.sin(a)) * ppm).astype(int)
    ok = (i >= 0) & (i < m.shape[0]) & (j >= 0) & (j < m.shape[1]) & (rr > 0)
    v = np.where(ok, m[np.clip(i, 0, m.shape[0] - 1), np.clip(j, 0, m.shape[1] - 1)] > 0, False)
    change = (v[:, 1:] != v[:, :-1]) & ok[:, 1:] & ok[:, :-1]
    mid = (q[1:] + q[:-1]) / 2
    far = np.where(change, np.abs(mid), np.inf)
    k = far.argmin(1)
    return np.where(np.isfinite(far.min(1)), r + mid[k], np.nan)


def fit_edge(rr, x, y, deg=RAYS):
    """(cx, cy, r) of the circle through an edge read on rays from (x, y)."""
    ok = np.isfinite(rr)
    a = np.radians(np.asarray(deg, float)[ok])
    return score.fit_circle(np.stack([x + rr[ok] * np.cos(a), y + rr[ok] * np.sin(a)], 1))


def waves(rr, deg=RAYS):
    """{fold: (amplitude m, degrees at which it peaks)} of an edge read on rays, its circle taken out."""
    ok = np.isfinite(rr)
    a = np.radians(np.asarray(deg, float)[ok])
    cols = [np.ones_like(a), np.cos(a), np.sin(a)]
    for k in FOLDS:
        cols += [np.cos(k * a), np.sin(k * a)]
    c, *_ = np.linalg.lstsq(np.stack(cols, 1), rr[ok], rcond=None)
    out = {}
    for n, k in enumerate(FOLDS):
        p, q = float(c[3 + 2 * n]), float(c[4 + 2 * n])
        out[k] = (math.hypot(p, q), math.degrees(math.atan2(q, p)) / k)
    return out


def _vector(amp, deg, fold):
    return np.array([amp * math.cos(math.radians(fold * deg)), amp * math.sin(math.radians(fold * deg))])


def strip_middle(m, X, Y, p, q, t0=0.0, t1=1.0, reach=1.5, step=0.1):
    """(t, offset m) along the line p to q (t from 0 to 1, between t0 and t1): how far to its left the middle of the
    flattened strip nearest to it lies; nan where there is none within reach."""
    ppm = 1 / float(X[0, 1] - X[0, 0])
    x0, y0 = float(X[0, 0]) - 0.5 / ppm, float(Y[0, 0]) + 0.5 / ppm
    p, q = np.array(p, float), np.array(q, float)
    L = float(np.hypot(*(q - p)))
    u = (q - p) / L
    n = np.array([-u[1], u[0]])
    t = np.arange(t0 * L + step / 2, t1 * L, step) / L
    off = np.arange(-reach, reach + 1e-9, 0.01)
    P = p + (t * L)[:, None] * u
    xx, yy = P[:, :1] + off * n[0], P[:, 1:] + off * n[1]
    i = np.clip(np.floor((y0 - yy) * ppm).astype(int), 0, m.shape[0] - 1)
    j = np.clip(np.floor((xx - x0) * ppm).astype(int), 0, m.shape[1] - 1)
    out = np.full(len(t), np.nan)
    for k, row in enumerate(m[i, j] > 0):
        d = np.diff(np.r_[0, row.astype(np.int8), 0])
        runs = [(off[a] + off[b - 1]) / 2 for a, b in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0])
                if a > 0 and b < len(row)]                      # a strip with both its edges in reach
        if runs:
            out[k] = min(runs, key=abs)
    return t, out


def read_strip(m, X, Y, p, q, t0=0.0, t1=1.0, reach=1.5):
    """{bow, turn, stray, seen} of the strip along p to q: bow, how far its middle lies to the left of its chord (m, a
    parabola's height); turn, its direction against p to q (degrees); stray, how far its middle typically is from that
    parabola (m); seen, the share of the length it is shown at."""
    t, off = strip_middle(m, X, Y, p, q, t0, t1, reach)
    ok = np.isfinite(off)
    if ok.mean() < SEEN or ok.sum() < 5:
        return {"seen": round(float(ok.mean()), 2)}
    t, off, L = t[ok], off[ok], math.dist(p, q)
    M = np.stack([np.ones_like(t), t, 4 * t * (1 - t)], 1)
    c, *_ = np.linalg.lstsq(M, off, rcond=None)
    line = np.polyfit(t * L, off, 1)
    return {"seen": round(float(ok.mean()), 2), "bow": float(c[2]), "turn": math.degrees(math.atan(line[0])),
            "stray": float(np.sqrt(np.mean((off - M @ c) ** 2)))}


# ---------------------------------------------------------------- the truth's numbers

def true_edges(case):
    """Every circular edge laid out: {shape, key, x, y, r, a0, sweep, whole}."""
    out = []
    for i, s in enumerate(case["design"]["shapes"]):
        if s["type"] not in ("circle", "ring", "arc"):
            continue
        whole = s["type"] != "arc"
        for key in ("r",) if s["type"] == "circle" else ("r_in", "r_out"):
            out.append({"shape": i, "key": key, "x": s["cx"], "y": s["cy"], "r": s[key], "whole": whole,
                        "a0": 0.0 if whole else s["a0"], "sweep": 360.0 if whole else (s["a1"] - s["a0"]) % 360})
    return out


def visible(edge, dm, X, Y):
    """The rays (True or False) on which the true design shows an edge: not where another shape covers it."""
    rr = shown_edge(dm, X, Y, edge["x"], edge["y"], edge["r"])
    ok = np.abs(rr - edge["r"]) <= AT_EDGE_M
    return ok & ((RAYS - edge["a0"]) % 360 <= edge["sweep"])


# ---------------------------------------------------------------- the numbers stated

def stated_edges(shapes, to_trace):
    """Every circular edge the trace states, on the ground: {shape, key, x, y, r (m on the ground), r_m (as stated),
    middle (an arc's, degrees; None for a whole circle), sigma: {x, y, r}, sigma_m}. sigma None where not given."""
    out = []
    for i, s in enumerate(shapes):
        if s["type"] not in ("circle", "ring", "arc"):
            continue
        a0, sw = (s["a0"], (s["a1"] - s["a0"]) % 360 or 360) if s["type"] == "arc" else (0.0, 360.0)
        a = np.radians(a0 + sw * np.arange(72) / 72)
        for key in ("r",) if s["type"] == "circle" else ("r_in", "r_out"):
            if s[key] <= 0:
                continue
            G = score.to_ground(to_trace, np.stack([s["cx"] + s[key] * np.cos(a), s["cy"] + s[key] * np.sin(a)], 1))
            x, y, r = score.fit_circle(G)
            sd = s.get("sigma") or {}
            out.append({"shape": i, "key": key, "x": x, "y": y, "r": r, "r_m": s[key],
                        "middle": _direction((x, y), G[36]) if s["type"] == "arc" else None,
                        "sigma": {"x": sd.get("cx"), "y": sd.get("cy"), "r": sd.get(key)},
                        "sigma_m": (s.get("sigma_m") or {}).get(key)})
    return out


def match(true, stated):
    """{place in true: place in stated}: each true edge's own stated one, nearest first, none used twice. Of an arc, the
    stated one's middle must lie within its sweep, and the nearer to its middle the better."""
    near = []
    for i, t in enumerate(true):
        for j, s in enumerate(stated):
            off, dr = math.hypot(t["x"] - s["x"], t["y"] - s["y"]), abs(t["r"] - s["r"])
            along = 0.0
            if not t.get("whole", True) and s["middle"] is not None:
                along = abs(_turned(s["middle"], t["a0"] + t["sweep"] / 2, False))
                if along > t["sweep"] / 2:
                    continue
            if off <= NEAR_M and dr <= NEAR_M:
                near.append((math.hypot(off, dr) + math.radians(along) * t["r"], i, j))
    near.sort()
    got, used = {}, set()
    for _, i, j in near:
        if i not in got and j not in used:
            got[i] = j
            used.add(j)
    return got


def _turned(a, b, half):
    """a - b in degrees, whole turns (half: half turns) left out."""
    k = 180 if half else 360
    return (a - b + k / 2) % k - k / 2


def _direction(p, q):
    return math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))


def stated_path(shapes, to_trace, p, q, fill="flat"):
    """(degrees off, sigma or None) of the direction the trace states for the path p to q (ground), or None: its longest
    path whose middle lies within NEAR_M of that line, no more than 15 degrees off it."""
    p, q = np.array(p, float), np.array(q, float)
    u, L = (q - p) / math.dist(p, q), math.dist(p, q)
    best = None
    for s in shapes:
        if s["type"] != "path" or s.get("fill", "flat") != fill:
            continue
        a, b = score.to_ground(to_trace, [s["points"][0], s["points"][-1]])
        mid = (a + b) / 2 - p
        off = _turned(_direction(a, b), _direction(p, q), True)
        if abs(mid @ [-u[1], u[0]]) <= NEAR_M and 0 <= mid @ u <= L and abs(off) < 15 \
                and (best is None or math.dist(a, b) > best[0]):
            best = (math.dist(a, b), off, (s.get("sigma") or {}).get("angle"))
    return best and best[1:]


def numbers(case, shapes, to_trace, ratios=None):
    """{kind: [(error, sigma or None)]}: the numbers the trace states about edges that are in the design. Errors are in
    metres and degrees on the ground, in the trace's own directions; metres is the radius as stated, size and all."""
    out = {k: [] for k in KINDS}
    if case["build"] is not None:                    # laid out as circles, built as ovals: no radius to compare with
        return out
    J = score.jacobian(to_trace)
    J = J / math.sqrt(abs(np.linalg.det(J)))         # the trace's directions, its size left out
    true, stated = true_edges(case), stated_edges(shapes, to_trace)
    got = match(true, stated)
    for i, j in got.items():
        t, s = true[i], stated[j]
        out["radii"].append((s["r"] - t["r"], s["sigma"]["r"]))
        out["metres"].append((s["r_m"] - t["r"], s["sigma_m"]))
        ex, ey = J @ [s["x"] - t["x"], s["y"] - t["y"]]
        out["centres"] += [(float(ex), s["sigma"]["x"]), (float(ey), s["sigma"]["y"])]
    # angles: a path's direction, and where an arc begins and ends
    for t in case["design"]["shapes"]:
        if t["type"] == "path":
            got_path = stated_path(shapes, to_trace, t["points"][0], t["points"][-1], t.get("fill", "flat"))
            if got_path:
                out["angles"].append(got_path)
    for i, j in got.items():
        t, s = true[i], shapes[stated[j]["shape"]]
        if t["whole"] or s["type"] != "arc" or t["key"] != "r_out":
            continue
        for key, want in (("a0", t["a0"]), ("a1", t["a0"] + t["sweep"])):
            a = math.radians(s[key])
            g = score.to_ground(to_trace, [[s["cx"] + s["r_out"] * math.cos(a), s["cy"] + s["r_out"] * math.sin(a)]])[0]
            off = _turned(_direction((stated[j]["x"], stated[j]["y"]), g), want, False)
            out["angles"].append((off, (s.get("sigma") or {}).get(key)))
    # ratios: as given; where none are, each radius over the largest, so that their errors are on record
    where = {(shapes[stated[j]["shape"]].get("id"), stated[j]["key"]): i for i, j in got.items()}
    if ratios:
        for q in ratios:
            a, b = where.get(tuple(q["a"])), where.get(tuple(q["b"]))
            if a is not None and b is not None:
                out["ratios"].append((q["value"] - true[a]["r"] / true[b]["r"], q.get("sigma")))
    elif got:
        big = max(got, key=lambda i: true[i]["r"])
        for i in got:
            if i != big:
                out["ratios"].append((stated[got[i]]["r_m"] / stated[got[big]]["r_m"] - true[i]["r"] / true[big]["r"], None))
    return out


def margins(ns):
    """How well the margins of error hold, for one kind of number [(error, sigma or None)]:
    n, given; within, the share inside SIGMAS sd; width, how many times wider the margins are than the errors call for
    (1 is right; medians, so that one large miss cannot hide padding)."""
    z = [abs(e) / s for e, s in ns if s]
    out = {"n": len(ns), "given": len(z), "err_med": float(np.median([abs(e) for e, _ in ns])) if ns else None,
           "within": NOT_GIVEN, "width": NOT_GIVEN}
    if z:
        out["within"] = float(np.mean([v <= SIGMAS for v in z]))
        out["width"] = 1 / max(1.4826 * float(np.median(z)), 1e-9)
    return out


# ---------------------------------------------------------------- one trace

def radii(case, tm, dm, X, Y):
    """[{r, err, off, shown}] for every whole circular edge of which at least half can be seen: the error (m) of the
    circle the trace shows there, and how far its centre is off. err None: under half of it is shown."""
    out = []
    if case["build"] is not None:
        return out
    for t in true_edges(case):
        see = visible(t, dm, X, Y)
        if not t["whole"] or see.mean() < SEEN:
            continue
        rr = np.where(see, shown_edge(tm, X, Y, t["x"], t["y"], t["r"]), np.nan)
        share = float(np.isfinite(rr).sum() / see.sum())
        q = {"r": t["r"], "shown": round(share, 2), "err": None, "off": None}
        if share >= SEEN:
            x, y, r = fit_edge(rr, t["x"], t["y"])
            q.update(err=round(r - t["r"], 4), off=round(math.hypot(x - t["x"], y - t["y"]), 4))
        out.append(q)
    return out


def within(q, rule):
    """Whether a radius from radii() is within a rule (TIGHT, LOOSE). One that is not shown is not."""
    return q["err"] is not None and abs(q["err"]) <= max(rule[0], rule[1] / 100 * q["r"])


def departures(case, tm, dm, X, Y):
    """[{name, kind, true, read, err}] for each planted departure (case["planted"]), metres: read is how large it is in
    the trace, err how far that is from the truth, direction included, and never less than how far a path strays from
    the bow read off it (two straight pieces with a step between them are not a bow). None: not shown."""
    out = []
    for p in case.get("planted", []):
        q = {"name": p["name"], "kind": p["kind"], "true": p["amp"], "read": None, "err": None}
        if p["kind"] == "wave":
            r = p["r"] + p["amp"] * np.cos(p["fold"] * np.radians(RAYS - p["deg"]))
            see = np.abs(shown_edge(dm, X, Y, p["x"], p["y"], r) - r) <= AT_EDGE_M         # not where a path joins it
            rr = np.where(see, shown_edge(tm, X, Y, p["x"], p["y"], r), np.nan)
            if np.isfinite(rr).sum() >= SEEN * see.sum():
                amp, deg = waves(rr)[p["fold"]]
                q["read"] = round(amp, 4)
                q["err"] = round(float(np.hypot(*(_vector(amp, deg, p["fold"]) - _vector(p["amp"], p["deg"], p["fold"])))), 4)
        else:
            s = read_strip(tm, X, Y, *p["line"], p["t0"], p["t1"])
            if "bow" in s:
                q.update(read=round(s["bow"], 4), err=round(max(abs(s["bow"] - p["amp"]), s["stray"]), 4))
        out.append(q)
    return out


def carrier(shapes, to_trace, x, y, r, see):
    """The shape that draws an edge, or None: the last one whose outline runs within TOL_M of it along at least half of
    what can be seen."""
    a = np.radians(RAYS[see][::3])
    P = np.stack([x + r * np.cos(a), y + r * np.sin(a)], 1)
    best = None
    for s in shapes:
        near = np.zeros(len(P), bool)
        for Q, _ in render.outlines([s]):
            G = score.to_ground(to_trace, score._dense(Q, 0.25))
            if not ((G.min(0) <= P.max(0) + 1) & (G.max(0) >= P.min(0) - 1)).all():
                continue
            for k in range(0, len(G), 2000):
                g = G[k:k + 2000]
                near |= (np.hypot(P[:, :1] - g[:, 0], P[:, 1:] - g[:, 1]) <= score.TOL_M).any(1)
        if len(P) and near.mean() >= SEEN:
            best = s
    return best


def _called(s, r):
    """A shape's own word on whether the edge of radius r is round: True, False or None."""
    v = (s or {}).get("round")
    if isinstance(v, dict):
        key = min(v, key=lambda k: abs(s[k] - r)) if v else None
        return v.get(key)
    return v


def round_edges(case, shapes, to_trace, tm, dm, X, Y):
    """[{r, called, drawn, apparent}] for every truly round whole edge at least half in sight: what the trace calls it
    (True round, False not, None: it does not say), the type of shape that draws it, and its largest 2- to 6-fold wave in
    the trace (m), which is all false."""
    out = []
    if case["build"] is not None:
        return out
    for t in true_edges(case):
        see = visible(t, dm, X, Y)
        if not t["whole"] or see.mean() < SEEN:
            continue
        s = carrier(shapes, to_trace, t["x"], t["y"], t["r"], see)
        rr = np.where(see, shown_edge(tm, X, Y, t["x"], t["y"], t["r"]), np.nan)
        wave = max(a for a, _ in waves(rr).values()) if np.isfinite(rr).mean() >= 0.8 else None
        out.append({"r": t["r"], "called": _called(s, t["r"]), "drawn": s["type"] if s else None,
                    "apparent": None if wave is None else round(wave, 4)})
    return out


def accounted(missed, t, said, X, Y, to_trace):
    """How many missed elements [(fill, core mask)] the trace owns up to: at least score.FOUND of each is traced right,
    listed as undecided or marked unknown. NOT_GIVEN when the trace has neither list."""
    lists = [said.get(k) for k in ("undecided", "unknown")]
    if all(v is None for v in lists):
        return NOT_GIVEN
    owned = np.zeros(t.shape, bool)
    for s in [s for v in lists for s in v or []]:
        owned |= score.trace_mask([dict(s, fill="flat")], X, Y, to_trace) > 0
    return sum(float(((t if fill == "flat" else ~t) | owned)[core].mean()) >= score.FOUND for fill, core in missed)


def size(case, tm, X, Y, to_trace):
    """The outer edge's diameter in the trace's own metres less the true one (m): None when not shown."""
    if case["build"] is not None:
        return None
    x, y, r = render.outer_edge(case)
    rr = shown_edge(tm, X, Y, x, y, r, band=2.0)
    if np.isfinite(rr).mean() < SEEN:
        return None
    a = np.radians(RAYS[np.isfinite(rr)])
    u, v = to_trace(x + rr[np.isfinite(rr)] * np.cos(a), y + rr[np.isfinite(rr)] * np.sin(a))
    return round(2 * (score.fit_circle(np.stack([u, v], 1))[2] - r), 3)


def marks(sc, shapes, to_trace, elems=None, said=None):
    """Everything above for one layer of a trace. said: what it says besides its shapes ({undecided, unknown, ratios})."""
    case, said = sc["case"], said or {}
    X, Y = render.ground_xy(sc["gppm"], sc["half"])
    tm, dm = score.trace_mask(shapes, X, Y, to_trace), sc["design_mask"]
    t = tm > 0
    elems = score.elements(case, sc["gppm"], sc["half"], case["build"]) if elems is None else elems
    missed = [(fill, core) for (_, fill, _), (ok, core) in zip(elems, score.found(t, elems, sc["gppm"])) if not ok]
    ns = numbers(case, shapes, to_trace, said.get("ratios"))
    return score.plain({
        "radii": radii(case, tm, dm, X, Y),
        "missed": {"n": len(missed), "accounted": accounted(missed, t, said, X, Y, to_trace)},
        "margins": {k: dict(margins(v), z=[round(e / s, 3) for e, s in v if s], errs=[round(e, 5) for e, _ in v])
                    for k, v in ns.items()},
        "departures": departures(case, tm, dm, X, Y),
        "round": round_edges(case, shapes, to_trace, tm, dm, X, Y),
        "size_err_m": size(case, tm, X, Y, to_trace)})


# ---------------------------------------------------------------- fields with nothing in them

def empty(sc, shapes, to_trace):
    """What the trace has where nothing was flattened, in a field with no formation or with a bare ring only. Every piece
    counts, however small; what lies within TOL_M of flattened crop, the ring's or damage, does not. invented_m2, of it
    on_tracks_m2 (wheel tracks), and share_pct, its share of the empty ground looked at; damage_m2, trace on visitors' damage
    or that close to it (it is flattened crop)."""
    gppm = sc["gppm"]
    X, Y = render.ground_xy(gppm, sc["half"])
    x, y, r = render.outer_edge(sc["case"])
    look = np.hypot(X - x, Y - y) <= r + 3.0
    t = (score.trace_mask(shapes, X, Y, to_trace) > 0) & look
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(round(score.TOL_M * gppm)) + 1,) * 2)
    near, damage = (cv2.dilate(sc[m], k) > 0 for m in ("design_mask", "damage_mask"))
    bare = look & ~near & ~damage
    inv = t & bare
    n, _, st, _ = cv2.connectedComponentsWithStats(inv.astype(np.uint8), connectivity=8)
    m2 = lambda m: round(float(m.sum()) / gppm ** 2, 2)  # noqa: E731
    return score.plain({"shapes": len(shapes), "invented_m2": m2(inv), "pieces": n - 1,
                        "largest_m2": round(float(st[1:, cv2.CC_STAT_AREA].max()) / gppm ** 2, 2) if n > 1 else 0.0,
                        "on_tracks_m2": m2(inv & render.track_mask(sc["tramlines"], gppm, sc["half"])),
                        "damage_m2": m2(t & damage & ~near), "share_pct": round(100 * float(inv.sum() / bare.sum()), 2)})


# ---------------------------------------------------------------- over many traces

def _pct(k, n):
    return "–" if not n else f"{100 * k / n:.1f}%"


def pool(layers):
    """The pass-mark rows for a list of scored layers (score.score's, each with its "marks"), as numbers."""
    ms = [x["marks"] for x in layers if x.get("marks")]
    rad = [q for m in ms for q in m["radii"]]
    dep = [q for m in ms for q in m["departures"]]
    rnd = [q for m in ms for q in m["round"]]
    miss = [m["missed"] for m in ms]
    told = [m for m in miss if m["accounted"] != NOT_GIVEN]
    called = [q for q in rnd if q["called"] is not None]
    med = lambda v: float(np.median(v)) if v else None  # noqa: E731
    out = {
        "runs": len(layers), "found": float(np.mean([x["recall"] for x in layers])) if layers else None,
        "missed": sum(m["n"] for m in miss),
        "missed_told": sum(m["accounted"] for m in told) if told else NOT_GIVEN,
        "invented_m2": float(np.mean([x["invented_m2"] for x in layers])) if layers else None,
        "radius_err_med_pct": med([x["radius_err_med_pct"] for x in layers if x["radius_err_med_pct"] is not None]),
        "radii": len(rad), "tight": sum(within(q, TIGHT) for q in rad), "loose": sum(within(q, LOOSE) for q in rad),
        "unshown": sum(q["err"] is None for q in rad), "radius_lean_m": med([q["err"] for q in rad if q["err"] is not None]),
        "departures": len(dep), "dep_shown": sum(q["err"] is not None for q in dep),
        "dep": [sum(q["err"] is not None and q["err"] <= t for q in dep) for t in DEPARTURE_TOL_M],
        "dep_err_med": med([q["err"] for q in dep if q["err"] is not None]),
        "round": len(rnd), "round_called": len(called),
        "called_not_round": sum(q["called"] is False for q in called) if called else NOT_GIVEN,
        "drawn_round": sum(q["drawn"] in ("circle", "ring") for q in rnd),
        "apparent_med": med([q["apparent"] for q in rnd if q["apparent"] is not None]),
        "apparent_max": max([q["apparent"] for q in rnd if q["apparent"] is not None], default=None),
        "size_pct": med([x["scale_err_pct"] for x in layers]), "size_m": med([m["size_err_m"] for m in ms if m["size_err_m"] is not None]),
        "size_told": sum(x.get("size_sd_pct") is not None for x in layers),
        "size_within": sum(abs(x["scale_err_pct"]) <= SIGMAS * x["size_sd_pct"] for x in layers if x.get("size_sd_pct") is not None),
        "margins": {}}
    for k in KINDS:
        got = [m["margins"][k] for m in ms]
        z, errs = [abs(v) for g in got for v in g["z"]], [abs(v) for g in got for v in g["errs"]]
        out["margins"][k] = {"n": len(errs), "given": len(z), "err_med": med(errs),
                             "within": float(np.mean([v <= SIGMAS for v in z])) if z else NOT_GIVEN,
                             "width": 1 / max(1.4826 * med(z), 1e-9) if z else NOT_GIVEN}
    return out


def table(by_condition):
    """The pass-mark table as Markdown lines. by_condition: {condition: [scored layers]}, in order."""
    ps = {c: pool(v) for c, v in by_condition.items() if v}
    hard = lambda c: c == "hard"  # noqa: E731
    none = lambda v: v == NOT_GIVEN  # noqa: E731

    def row(name, want, cell):
        return f"| {name} | " + " | ".join(cell(p, hard(c)) for c, p in ps.items()) + f" | {want} |"
    mark = lambda ok: " ✓" if ok else " ✗"  # noqa: E731
    f = lambda v, nd=2: "–" if v is None else f"{v:.{nd}f}"  # noqa: E731
    lines = ["| Measure | " + " | ".join(f"{c} ({p['runs']})" for c, p in ps.items()) + " | Pass: clean and typical / hard |",
             "|---|" + "---|" * len(ps) + "---|"]
    lines.append(row("True shapes found", "99.8% / 97%", lambda p, h: f"{100 * p['found']:.1f}%" + mark(round(p["found"], 3) >= (0.97 if h else 0.998))))
    lines.append(row("Missed shapes listed as undecided or unknown", "all",
                     lambda p, h: f"{p['missed']} missed, " + (NOT_GIVEN if none(p["missed_told"]) else
                                                               f"{p['missed_told']} listed" + mark(p["missed_told"] == p["missed"]))))
    lines.append(row("Invented area, mean", "0 / no more than today", lambda p, h: f"{f(p['invented_m2'])} m²" + ("" if h else mark(round(p["invented_m2"], 2) == 0))))
    lines.append(row("Middle radius error", "no worse than today", lambda p, h: f"{f(p['radius_err_med_pct'])}%"))
    lines.append(row("Radii within 0.05 m or 0.5%", "95% / –", lambda p, h: f"{_pct(p['tight'], p['radii'])} of {p['radii']}"
                     + ("" if h or not p["radii"] else mark(p["tight"] >= 0.95 * p["radii"]))))
    lines.append(row("Radii within 0.10 m or 1%", "– / 95%", lambda p, h: f"{_pct(p['loose'], p['radii'])} of {p['radii']}"
                     + (mark(p["loose"] >= 0.95 * p["radii"]) if h and p["radii"] else "")))
    for k in KINDS:
        unit = {"angles": "°", "ratios": ""}.get(k, " m")
        nd = 4 if k == "ratios" else 3
        lines.append(row(f"Truth within the margin: {k}", "93%", lambda p, h: (
            f"{NOT_GIVEN} ({p['margins'][k]['n']} stated, typically {f(p['margins'][k]['err_med'], nd)}{unit} out)" if none(p["margins"][k]["within"])
            else f"{100 * p['margins'][k]['within']:.0f}% of {p['margins'][k]['given']}, {p['margins'][k]['n'] - p['margins'][k]['given']} without one"
                 + mark(p["margins"][k]["within"] >= 0.93 and p["margins"][k]["given"] == p["margins"][k]["n"]))))
    lines.append(row("Margins against real error, widest kind", "at most 2.5 times", lambda p, h: (lambda w: NOT_GIVEN if not w
                     else f"{max(w):.1f} times" + mark(max(w) <= 2.5))([m["width"] for m in p["margins"].values() if not none(m["width"])])))
    lines.append(row("Planted departures recovered", "within 2 cm / 4 cm", lambda p, h: "–" if not p["departures"] else
                     f"{p['dep'][h]} of {p['departures']} (typically {f(p['dep_err_med'], 3)} m out)" + mark(p["dep"][h] == p["departures"])))
    lines.append(row("Truly round edges called not round", "at most 5%", lambda p, h: (
        f"{NOT_GIVEN} ({p['round'] - p['drawn_round']} of {p['round']} not drawn as a circle)" if none(p["called_not_round"])
        else f"{p['called_not_round']} of {p['round_called']}" + mark(p["called_not_round"] <= 0.05 * p["round_called"]))))
    lines.append(row("False departure read on them, middle (largest)", "–", lambda p, h: f"{f(p['apparent_med'], 3)} ({f(p['apparent_max'], 2)}) m"))
    lines.append(row("Size, middle lean", "within 0.2%", lambda p, h: f"{p['size_pct']:+.2f}%" + mark(abs(p["size_pct"]) <= 0.2)
                     + (f", {p['size_m']:+.3f} m across" if p["size_m"] is not None else "")))
    lines.append(row("Size within two of the camera's stated sd", "–", lambda p, h: f"{p['size_within']} of {p['size_told']}" if p["size_told"] else NOT_GIVEN))
    return lines


def columns(layer):
    """One layer's pass-mark scores, flat, for the CSV."""
    p = pool([layer])
    out = {"missed_n": p["missed"], "missed_told": p["missed_told"], "radii_n": p["radii"], "radii_unshown": p["unshown"],
           "radii_tight": p["tight"], "radii_loose": p["loose"],
           "radius_lean_m": None if p["radius_lean_m"] is None else round(p["radius_lean_m"], 4), "size_err_m": p["size_m"],
           "departures_n": p["departures"], "departures_2cm": p["dep"][0], "departures_4cm": p["dep"][1],
           "round_n": p["round"], "round_called_not": p["called_not_round"], "round_drawn_circle": p["drawn_round"],
           "round_apparent_max_m": p["apparent_max"]}
    for k in KINDS:
        m = p["margins"][k]
        r = lambda v, nd: v if v is None or v == NOT_GIVEN else round(v, nd)  # noqa: E731
        out.update({f"{k}_n": m["n"], f"{k}_err_med": r(m["err_med"], 5), f"{k}_within": r(m["within"], 3), f"{k}_width": r(m["width"], 2)})
    return out
