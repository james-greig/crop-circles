"""Find formations that different sources list separately, and merge them.

Two formations from different sources are the same if all of these hold:
  - same country (or one unknown);
  - dates agree: within DAY_TOLERANCE days when both are day-precise, the
    same month when either is month-precise; year-only dates never match;
  - places agree: within DISTANCE_M when both have coordinates, otherwise
    place names share most of their words.

Each formation is merged with at most one partner per pass (its best
match); a candidate with two equally good partners is left alone and
listed as ambiguous. Passes repeat until nothing more merges (a merged
formation can match something neither half matched alone), so a fresh
build and a rebuild reach the same index.

Every decision is written to data/index/matches.csv for review. A rebuild
loads earlier merges straight into one formation through id_map.csv, so it
never sees them again: their rows are carried over from the previous
matches.csv as long as their records are still one formation.
split() runs before loading and undoes a join that an override marks
"different" (see its docstring).
data/index/match_overrides.csv (source_a, ref_a, source_b, ref_b,
decision = same | different | unsure, note, reviewer, reviewed_on) overrides the rules; it may
name any record of either formation. "unsure" means reviewed without enough
evidence either way: the pair stays apart, like "different", and both are
listed in matches.csv under their decision.
"""

import csv
import json
import math
import re
from datetime import date
from pathlib import Path

from db.ids import RETIRED
from db.merge import fill, formation_values

DAY_TOLERANCE = 3
DISTANCE_M = 1500
NAME_MIN = 0.5
STOP = {"nr", "near", "the", "at", "of", "on", "in", "and", "crop", "circle", "circles",
        "formation", "field", "farm", "uk", "england", "wiltshire", "hampshire", "county",
        "a", "de", "da", "di", "bei", "u", "st", "saint",
        # generic landscape words: shared by different sites, so they prove nothing
        "hill", "hills", "down", "downs", "castle", "wood", "woods", "lane", "road", "white",
        "horse", "barrow", "long", "common", "ridge", "way", "valley", "east", "west", "north",
        "south", "upper", "lower", "great", "little", "new", "old", "church", "cross", "green",
        "park", "house", "bridge", "top", "end", "camp", "fort", "manor", "lodge", "village",
        "monument", "barn", "copse", "estate",
        # counties and countries, which names often carry
        "kent", "sussex", "surrey", "dorset", "somerset", "devon", "cornwall", "berkshire",
        "oxfordshire", "gloucestershire", "buckinghamshire", "hertfordshire", "bedfordshire",
        "cambridgeshire", "norfolk", "suffolk", "essex", "yorkshire", "lincolnshire",
        "warwickshire", "worcestershire", "herefordshire", "shropshire", "staffordshire",
        "derbyshire", "nottinghamshire", "leicestershire", "northamptonshire", "cheshire",
        "lancashire", "cumbria", "durham", "northumberland", "isle", "wight", "scotland",
        "wales", "ireland", "germany", "netherlands", "holland", "italy", "france", "usa",
        "canada", "switzerland", "belgium", "poland", "czech", "republic"}


def tokens(*names):
    words = set()
    for n in names:
        words |= set(re.findall(r"[a-z]{2,}", (n or "").lower().replace("st.", "saint ")))
    return words - STOP


def name_similarity(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


def distance_m(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


def to_date(s):
    try:
        return date.fromisoformat(s)
    except (TypeError, ValueError):
        return None


def dates_agree(a, b):
    """Return a score 0..1 for date agreement, or None if they do not agree."""
    pa, pb = a["date_found_precision"], b["date_found_precision"]
    da, db = a["date_found"] or "", b["date_found"] or ""
    if "year" in (pa, pb) or "unknown" in (pa, pb) or not da or not db:
        return None
    if pa == "day" and pb == "day":
        x, y = to_date(da), to_date(db)
        if not x or not y:
            return None
        gap = abs((x - y).days)
        return 1 - gap / (DAY_TOLERANCE + 1) if gap <= DAY_TOLERANCE else None
    return 0.5 if da[:7] == db[:7] else None


def places_agree(a, b):
    """Return (score, reason) or None."""
    if a["lat"] is not None and b["lat"] is not None:
        d = distance_m(a["lat"], a["lon"], b["lat"], b["lon"])
        return (1 - d / DISTANCE_M, f"{d:.0f} m apart") if d <= DISTANCE_M else None
    sim = name_similarity(tokens(a["place"], a["name"]), tokens(b["place"], b["name"]))
    return (sim, f"names {sim:.2f}") if sim >= NAME_MIN else None


ORDINAL = re.compile(r"\((\d{1,2})\)")
SLUG_ORDINAL = re.compile(r"-(\d{1,2})-(?!and-)")


def ordinals(conn):
    """formation id -> the '(2)'-style numbers its sources give it.

    Two formations at one place on one day are numbered (1), (2) by most
    archives; differing numbers mean different formations. 'Milk Hill (1 and 2)'
    style names give no number."""
    out = {}
    for fid, ref, raw in conn.execute("SELECT formation_id, source_ref, raw FROM source_records"):
        nums = set()
        try:
            d = json.loads(raw or "{}")
        except ValueError:
            d = {}
        for k in ("place", "name", "link_text", "title", "location"):
            v = d.get(k)
            if isinstance(v, str) and " and " not in v:
                nums |= {int(x) for x in ORDINAL.findall(v)}
        if not re.search(r"\d-and-\d", ref or ""):
            nums |= {int(x) for x in SLUG_ORDINAL.findall(ref or "")}
        out.setdefault(fid, set()).update(nums)
    return out


def load_overrides(path):
    out = {}
    if Path(path).exists():
        with open(path, newline="") as f:
            for r in csv.DictReader(f):
                k = frozenset([(r["source_a"], r["ref_a"]), (r["source_b"], r["ref_b"])])
                out[k] = r["decision"].strip().lower()
    return out


def override_for(overrides, refs_a, refs_b):
    """The override for two formations, whichever of their records it names.

    A merged formation has several records, so an override may name any of
    them. If overrides disagree, "different" wins, then "same" (one record
    proven the same outweighs another left unsure), then "unsure".
    """
    found = {overrides.get(frozenset([ra, rb])) for ra in refs_a for rb in refs_b}
    return next((d for d in ("different", "same", "unsure") if d in found), None)


# reviewed decisions that keep a pair apart: "different", or "unsure" (not enough evidence to merge)
APART = ("different", "unsure")


def row(a, b, A, B, score, reason, decision):
    return {"formation_a": a, "formation_b": b, "score": score, "reason": reason, "decision": decision,
            "refs_a": ";".join(f"{s}:{r}" for s, r in A["refs"]),
            "refs_b": ";".join(f"{s}:{r}" for s, r in B["refs"])}


MAX_PASSES = 10
FIELDS = ["formation_a", "formation_b", "score", "reason", "decision", "refs_a", "refs_b"]


def _refs(text):
    return [tuple(x.split(":", 1)) for x in (text or "").split(";") if ":" in x]


def earlier_merges(path, registry):
    """Merged rows of a previous matches.csv whose records are all still one formation."""
    if not Path(path).exists():
        return []
    out = []
    with Path(path).open(newline="") as f:
        for r in csv.DictReader(f):
            if r["decision"] != "merged":
                continue
            ids = {registry.resolve(registry.get(s, ref) or "") for s, ref in
                   _refs(r["refs_a"]) + _refs(r["refs_b"])}
            if len(ids) == 1 and "" not in ids:
                out.append(r)
    return out


def split(registry, index_dir, load_order, log=print):
    """Undo joins that review found wrong, before the sources are loaded.

    A "different" override whose two records are one formation splits it:
    - if a de-duplication merge joined them (a merged row of matches.csv has
      one record on each side), the merged-away side's records get their
      old ID back;
    - otherwise a loader joined them by a shared ID (Crop Decoder's Lucy
      Pringle code), and the record from the source loaded later gets a new
      ID of its own.
    The override then keeps them apart. Returns the number of splits.
    """
    overrides = load_overrides(Path(index_dir) / "match_overrides.csv")
    path = Path(index_dir) / "matches.csv"
    merges = []
    if path.exists():
        with path.open(newline="") as f:
            merges = [r for r in csv.DictReader(f) if r["decision"] == "merged"]

    def current(ref):
        fid = registry.get(*ref)
        return registry.resolve(fid) if fid else None

    n = 0
    for key, decision in sorted(overrides.items(), key=lambda kv: sorted(kv[0])):
        if decision != "different" or len(key) != 2:
            continue
        r1, r2 = sorted(key)
        fid = current(r1)
        if not fid or fid != current(r2):
            continue
        row = next((m for m in merges if {r1, r2} <= set(_refs(m["refs_a"]) + _refs(m["refs_b"]))
                    and (r1 in _refs(m["refs_a"])) != (r2 in _refs(m["refs_a"]))), None)
        if row:
            sides = [(row["formation_a"], _refs(row["refs_a"])), (row["formation_b"], _refs(row["refs_b"]))]
            back_id, refs = next((s for s in sides if s[0] != fid), sides[1])
            registry.unretire(back_id)
            for ref in refs:
                if current(ref) == fid:
                    registry.reassign(*ref, back_id)
            log(f"split: {r1[0]}:{r1[1]} / {r2[0]}:{r2[1]}: {back_id} restored from {fid}")
        else:
            move = max((r1, r2), key=lambda r: load_order.index(r[0]) if r[0] in load_order else len(load_order))
            members = [(x["source"], x["source_ref"]) for x in registry.rows
                       if x["source"] != RETIRED and registry.resolve(x["formation_id"]) == fid]
            retired = [x["source_ref"] for x in registry.rows
                       if x["source"] == RETIRED and x["formation_id"] == fid]
            if len(members) == 2 and len(retired) == 1:
                # an early merge, from before matches.csv kept its history: just these two
                # records and one retired ID, which can only have been the moved record's
                new = retired[0]
                registry.unretire(new)
                registry.reassign(*move, new)
            else:
                m = re.fullmatch(r"CC-(\w{4})-(\w{2})-\d{4}", fid)
                registry.forget(*move)
                new = registry.assign(*move, m.group(1), m.group(2))
            log(f"split: {move[0]}:{move[1]} moved from {fid} to {new}")
        n += 1
    return n


def run(conn, registry, index_dir, log=print):
    """Merge passes until none merges; write every decision to matches.csv. Returns merges made."""
    path = Path(index_dir) / "matches.csv"
    history = earlier_merges(path, registry)
    merged, last = [], []
    for _ in range(MAX_PASSES):
        last = _pass(conn, registry, index_dir)
        new = [d for d in last if d["decision"] == "merged"]
        merged += new
        if not new:
            break
    seen = {frozenset([d["refs_a"], d["refs_b"]]) for d in merged}
    kept = [d for d in history if frozenset([d["refs_a"], d["refs_b"]]) not in seen]
    rows = kept + merged + [d for d in last if d["decision"] != "merged"]
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(sorted(rows, key=lambda d: (d["formation_a"], d["formation_b"], d["refs_a"])))
    n_amb = sum(1 for d in last if d["decision"] == "ambiguous")
    n_apart = sum(1 for d in last if d["decision"] in APART)
    log(f"dedupe: {len(merged)} merged now, {len(kept)} earlier merges kept, "
        f"{n_amb} ambiguous and {n_apart} reviewed apart (see data/index/matches.csv)")
    return len(merged)


def _pass(conn, registry, index_dir):
    """One pass: find candidate pairs, merge each formation's best, return the decisions."""
    rows = conn.execute("""
        SELECT f.id, group_concat(sr.source || '|' || sr.source_ref, ';')
        FROM formations f JOIN source_records sr ON sr.formation_id = f.id GROUP BY f.id""").fetchall()
    recs = {}
    for fid, refs in rows:
        v = formation_values(conn, fid)
        v["refs"] = [tuple(x.split("|", 1)) for x in refs.split(";")]
        v["sources"] = {s for s, _ in v["refs"]}
        recs[fid] = v
    overrides = load_overrides(Path(index_dir) / "match_overrides.csv")
    nums = ordinals(conn)

    # candidates: bucket by country and month to keep comparisons small
    buckets = {}
    for fid, v in recs.items():
        if v["date_found"] and len(v["date_found"]) >= 7:
            buckets.setdefault(v["date_found"][:7], []).append(fid)
    pairs, reviewed = [], []
    # reviewed "same": taken straight from the overrides, whatever the dates, and even two
    # records of one source (an archive that lists one formation twice)
    where = {ref: fid for fid, v in recs.items() for ref in v["refs"]}
    for key, decision in overrides.items():
        if decision != "same" or len(key) != 2:
            continue
        a, b = sorted(where.get(ref) for ref in key) if all(ref in where for ref in key) else (None, None)
        if a and a != b and override_for(overrides, recs[a]["refs"], recs[b]["refs"]) == "same":
            na, nb = nums.get(a, set()), nums.get(b, set())
            reason = "override" + (f", both numbered ({min(na & nb)})" if na & nb else "")
            pairs.append((2.0, a, b, reason, True))
    for month, ids in buckets.items():
        y, m = int(month[:4]), int(month[5:7])
        nxt = f"{y + (m == 12):04d}-{m % 12 + 1:02d}"
        others = ids + buckets.get(nxt, [])
        for i, a in enumerate(ids):
            for b in others[i + 1:]:
                A, B = recs[a], recs[b]
                if A["sources"] & B["sources"]:
                    continue                    # never merge two records of one source
                if "XX" not in (A["country"], B["country"]) and A["country"] != B["country"]:
                    continue
                forced = override_for(overrides, A["refs"], B["refs"])
                if forced == "same":
                    continue                    # already a pair, above
                if forced in APART:
                    if dates_agree(A, B) is not None and places_agree(A, B) is not None:
                        reviewed.append(row(a, b, A, B, "", f"reviewed: {forced}", forced))
                    continue
                na, nb = nums.get(a, set()), nums.get(b, set())
                if na and nb and not na & nb:
                    continue                    # Huish (1) is not Huish (2)
                ds = dates_agree(A, B)
                ps = places_agree(A, B)
                if ds is not None and ps is not None:
                    bonus = 0.25 if na & nb else 0.0
                    reason = f"dates {A['date_found']}/{B['date_found']}, {ps[1]}"
                    if bonus:
                        reason += f", both numbered ({min(na & nb)})"
                    pairs.append((ds + ps[0] + bonus, a, b, reason, False))

    pairs.sort(key=lambda p: (not p[4], -p[0]))     # reviewed "same" first, then best score
    best = {}
    for score, a, b, _, _ in pairs:
        for x in (a, b):
            best.setdefault(x, []).append(score)
    merged_into = {}
    decisions = []
    for score, a, b, reason, forced in pairs:
        a, b = merged_into.get(a, a), merged_into.get(b, b)
        if a == b:
            continue
        ambiguous = any(len([s for s in best[x] if abs(s - score) < 1e-9]) > 1 for x in (a, b))
        A, B = recs.get(a), recs.get(b)
        if A is None or B is None or (A["sources"] & B["sources"] and not forced):
            continue
        decision = "ambiguous" if ambiguous and not forced else "merged"
        decisions.append(row(a, b, A, B, f"{score:.2f}", reason, decision))
        if decision != "merged":
            continue
        keep, drop = sorted([a, b])     # keep the lower ID: stable across rebuilds
        fill(conn, keep, {k: v for k, v in recs[drop].items()
                          if k not in ("refs", "sources")})
        conn.execute("UPDATE source_records SET formation_id = ? WHERE formation_id = ?", (keep, drop))
        conn.execute("DELETE FROM formations WHERE id = ?", (drop,))
        registry.merge(drop, keep)
        recs[keep]["refs"] += recs[drop]["refs"]
        recs[keep]["sources"] |= recs[drop]["sources"]
        del recs[drop]
        merged_into[drop] = keep
        for k, v in list(merged_into.items()):
            if v == drop:
                merged_into[k] = keep

    return decisions + reviewed
