"""Phase 4 scoring: items, per-formation scores and verdicts, as frozen in docs/hypotheses.md (Scoring).

Every input row (a claim, an observation, a confirmed dataset result) becomes
one item. An item is marked, for each hypothesis, as supporting (+1),
weakening (-1) or neutral (0), and weighs strength x reliability (halved for
a stake unless "Checked", halved again where the frozen rules say half
weight). Items are summed per formation and hypothesis, with one fact counted
once and at most 3 from any one source, and turned into verdicts:

- who or what made it (A-D): "fits <X>" at a score of at least 3 that leads
  every other of A-D by at least 2, with no single item weakening it at weight
  2 or more; otherwise "unexplained", or "unexplained (no evidence)" when no
  item bears on A-D at all;
- does it carry a message (M1-M4), each on its own: "evidence of a message"
  (score >= 3, no weakening item of weight 2 or more), "evidence against"
  (score <= -3), otherwise "not settled";
- E is assessed across subsets at the end, not per formation.

Only what the frozen text states is scored. An input whose mapping the text
does not settle (its strength, its direction, or how to grade its
reliability) becomes a *pending* item carrying a question ID from QUESTIONS,
and adds nothing until the question is answered and the answer is logged in
the change log of docs/hypotheses.md. Pending items are listed in
data/analysis/score_items.csv so nothing is lost.

    python3 src/analysis/score.py members   # which formations each confirmed result includes (needs the cache)
    python3 src/analysis/score.py run       # items -> data/analysis/score_items.csv, data/index/hypothesis_scores.csv
    python3 src/analysis/score.py report    # verdict counts and the halved/doubled sensitivity, as markdown

`members` reads the holdout formations' coordinates to rebuild a confirmed
test's sample (logged in the seal log of docs/analysis.md); it runs no test.
"""

import argparse
import csv
import json
import re
import sqlite3
import sys
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from analysis import confirm, ledger, split  # noqa: E402

REPO = SRC.parent
INDEX = REPO / "data" / "index"
ANALYSIS = REPO / "data" / "analysis"
REVIEW = REPO / "data" / "review"
SCORES = INDEX / "hypothesis_scores.csv"
ITEMS = ANALYSIS / "score_items.csv"
MEMBERS = ANALYSIS / "result_members.csv"

MAKER = ("A", "B", "C", "D")
MESSAGE = ("M1", "M2", "M3", "M4")
HYPOTHESES = ("A", "B", "C", "D", "E", "M1", "M2", "M3", "M4")

STRENGTH = {"strong": 3, "moderate": 2, "weak": 1}
RELIABILITY = {"checked": 1.0, "documented": 0.6, "reported": 0.3, "unsourced": 0.1}

SCORE_FIELDS = ["formation_id", "hypothesis", "score", "verdict", "supporting", "weakening", "scored_at"]
ITEM_FIELDS = ["formation_id", "split", "input", "rule", "test", "status", "question", "marks", "strength",
               "reliability", "stake", "factor", "weight", "source", "fact", "reason"]
MEMBER_FIELDS = ["test_id", "formation_id", "group_key", "split"]


@dataclass(frozen=True)
class Settings:
    """The frozen numbers ("Why these numbers"); the report halves and doubles each one."""
    fit: float = 3.0          # a maker fits at a score of at least this ...
    lead: float = 2.0         # ... leading every other of A-D by at least this ...
    block: float = 2.0        # ... with no single item weakening it at this weight or more
    cap: float = 3.0          # one source adds at most this to a formation's score for a hypothesis
    message: float = 3.0      # evidence of a message at >= this; evidence against at <= -this


FROZEN = Settings()


# --- questions: inputs the frozen text does not map, left unscored until answered --------------

QUESTIONS = {
    "Q1": "Witness accounts of lights: the strength table names them as weak items that lean one way, "
          "but no hypothesis says which way. Proposed: +1 for C and D (each names an agent other than "
          "people that witnesses could see as light), 0 for A and B.",
    "Q2": "Witness sounds and animal behaviour: named nowhere in the hypotheses or the strength table. "
          "Proposed: neutral for every hypothesis.",
    "Q3": "Construction marks looked for and not found: C and D predict 'no construction marks', A that "
          "marks are 'commonly found', but no strength is given for an absence. Proposed: weak (1), "
          "+1 for C and D, -1 for A.",
    "Q4": "Physical-trace items that fail T-D2 (and ICCRA's lab-test claims on the same traces): D lists "
          "'physical anomalies that could not be reproduced' as counting against it, with no strength. "
          "Proposed: weak (1), -1 for D only, Checked (the audit table is public), source 'T-D2' so at "
          "most 3 per formation; absences and samples with no result neutral.",
    "Q5": "Maker, commission and hoax claims without checkable evidence dated before the formation: T-B2 "
          "says each claim is scored on its own, but Scoring gives no strength or direction. Proposed: "
          "weak (1); +1 for A; +1 for B when the claim came after press coverage with evidence_dated_"
          "before_formation = no (B's prediction), else 0; 0 for C and D; reliability from the claimant "
          "(named: Reported, unnamed: Unsourced), halved for a maker or debunker.",
    "Q6": "Formations made openly or to order, dated before the formation but with no plans or footage "
          "offered (made for TV, for research, as an advert, as a test): is that 'a maker's plan dated "
          "before the formation' (strong)? Proposed: strong (3), marked as the dated-plan rule, at the "
          "reliability of whoever reports it, since the evidence itself is not offered.",
    "Q7": "Court convictions: proposed strong (3), marked as the dated-plan rule, Checked (a court record "
          "anyone can check), once the record is found.",
    "Q8": "Claims that a formation is non-human, not human-made, natural or not natural: not named in the "
          "hypotheses, though Scoring's stake rule implies they are items. Proposed: weak (1); natural +1 "
          "C, non_human +1 D, not_human_made -1 A, not_natural -1 C; reliability from the claimant with "
          "the stake rule.",
    "Q9": "Observations of kind 'other' outside T-D2 (holes around a centre hole; a failed attempt to "
          "duplicate a formation): proposed to be re-filed by the review queue as construction_mark or "
          "time_window evidence before scoring.",
    "Q10": "Claims of kind 'other' (makers denying involvement) and claims that the formation never "
           "existed: proposed neutral, and the second sent to the review queue.",
    "Q11": "T-D2 items that hold up: the per-item test has no stated strength. None passes today. "
           "Proposed: strong (3), +1 for D, -1 for A, Checked.",
}

# Readings the scorer applies now, where the frozen text needed a reading to be computable at all.
# Each is listed in the PR for James to confirm; none of them was chosen by looking at verdicts.
READINGS = {
    "R1": "A hypothesis whose text neither predicts nor counts against an item is marked 0 for it "
          "(construction marks: B; a maker's dated evidence: C).",
    "R2": "Observation reliability from its fields: Checked if confirmed_by is filled; Unsourced if "
          "reported_by is anonymous or generic; Reported if the method is an eyewitness account or "
          "unknown; otherwise Documented. Observations record no stake, so none is halved.",
    "R3": "One fact: the same rule at the same formation (two reports of construction marks at one "
          "formation count once, at the better one's weight).",
    "R4": "The per-source cap of 3 applies in both directions (a source adds at most +3 or -3).",
    "R5": "'Unexplained (no evidence)' means no scored item marks any of A-D (an item neutral for every "
          "one of them, or a pending item, is not evidence).",
    "R6": "A confirmed dataset result includes the formations of its holdout sample: for T-M2a(ii), "
          "each split group's best-located member, as the test counted them.",
    "R7": "H0008 scores at half weight because no copying baseline exists. Its archive check was not "
          "run (it needs per-archive counts from the single holdout run); the two halvings are not "
          "stacked until James decides.",
    "R8": "A weakening item 'of weight 2 or more' is judged on the item's own weight, before the "
          "per-source cap.",
}


# --- items ---------------------------------------------------------------------------------------

@dataclass
class Item:
    formation_id: str
    input: str                    # claim:<id>, obs:<id>, or a holdout test ID
    rule: str
    marks: dict = field(default_factory=dict)    # hypothesis -> +1 / -1 (0 left out)
    strength: str = ""
    reliability: str = ""
    source: str = ""
    reason: str = ""
    status: str = "scored"        # scored | neutral | pending | waits | exploratory | same_fact
    question: str = ""
    test: str = ""                # the per-item or dataset test the item comes from, if any
    stake: bool = False           # its source has a stake in the item's direction
    factor: float = 1.0           # 0.5 where the frozen rules say half weight
    fact: str = ""                # items with the same fact count once
    split: str = ""

    @property
    def weight(self):
        if self.status != "scored":
            return 0.0
        r = RELIABILITY[self.reliability]
        if self.stake and self.reliability != "checked":
            r /= 2
        return round(STRENGTH[self.strength] * r * self.factor, 4)

    def marks_text(self):
        return " ".join(f"{h}{'+' if s > 0 else '-'}" for h, s in sorted(self.marks.items()) if s)


# Per-item tests and which side of the split counts (change log 2026-12-21, point 2).
PER_ITEM_SIDES = {"T-D1": "both", "T-D2": "both", "T-M4b": "both",
                  "T-A1": "holdout", "T-M1c": "holdout", "T-M1e": "holdout"}


def per_item_counts(test, side):
    """Whether a per-item test's item on this side of the split can score (else it is exploratory)."""
    rule = PER_ITEM_SIDES[test]
    return rule == "both" or side == rule


ANON = re.compile(r"unnamed|withheld|anonymous|unknown|contributor|^iccra source$|^(a )?witness(es)?\b"
                  r"|^(field )?investigators\b|^(nearby |local )?residents$|^neighbours?$|^rumour$",
                  re.IGNORECASE)


def observation_reliability(o):
    """R2."""
    if (o.get("confirmed_by") or "").strip():
        return "checked"
    who = (o.get("reported_by") or "").strip()
    if not who or ANON.search(who):
        return "unsourced"
    method = (o.get("method") or "").strip().lower()
    if not method or method == "unknown" or method.startswith("eyewitness"):
        return "reported"
    return "documented"


DATED_EVIDENCE = {"plans", "drafts", "footage"}
MAKER_CLAIMS = {"made_by_named_team", "commissioned"}
PRO_HUMAN_STAKES = {"maker", "debunker"}
TRACE_KINDS = {"magnetic", "radiation", "node_changes", "soil_sample", "equipment_failure", "stem_bending"}


def from_observation(o, audit=None, side=""):
    """One observation -> one item. audit: its row in data/review/physical_evidence.csv (T-D2), if any."""
    fid, kind, neg = o["formation_id"], o["kind"], str(o["negated"]) == "1"
    base = dict(formation_id=fid, input=f"obs:{o['obs_id']}", source=(o.get("reported_by") or "").strip(),
                split=side, reliability=observation_reliability(o))
    if audit is not None or kind in TRACE_KINDS:
        decision = (audit or {}).get("decision", "")
        return Item(rule="physical_trace", test="T-D2", status="pending",
                    question="Q11" if decision == "holds_up" else "Q4", **base,
                    reason=f"T-D2: {decision or 'not audited'}")
    if kind == "construction_mark" and not neg:
        return Item(rule="construction_mark", marks={"A": +1, "C": -1, "D": -1}, strength="moderate",
                    fact=f"{fid}:construction_mark", **base,
                    reason="construction marks: A predicts them commonly found; C and D predict none "
                           "(strength table: moderate)")
    if kind == "construction_mark":
        return Item(rule="no_construction_mark", status="pending", question="Q3", **base,
                    reason="looked for construction marks and found none")
    if kind == "witness_light":
        return Item(rule="witness_light", status="pending", question="Q1", **base,
                    reason="witness account of lights (weak; direction not stated)")
    if kind in ("witness_sound", "animal_behaviour"):
        return Item(rule=kind, status="pending", question="Q2", **base, reason="not named in any hypothesis")
    if kind == "time_window":
        return Item(rule="time_window", status="waits", test="T-A1", **base,
                    reason="bears on A only through T-A1 (build time against the night), which is not run")
    if kind == "report_basis":
        return Item(rule="report_basis", status="neutral", **base,
                    reason="says only how the record was made; every hypothesis predicts it equally")
    return Item(rule=f"observation_{kind}", status="pending", question="Q9", **base,
                reason="kind 'other' outside T-D2")


def claimant_reliability(c):
    who = (c.get("claimant") or "").strip()
    return "unsourced" if not who or ANON.search(who) else "reported"


def from_claim(c, side=""):
    """One claim -> one item."""
    fid, kind = c["formation_id"], c["claim"]
    ev, before = c.get("evidence_offered") or "", c.get("evidence_dated_before_formation") or ""
    stake = c.get("claimant_stake") or ""
    base = dict(formation_id=fid, input=f"claim:{c['claim_id']}", source=(c.get("claimant") or "").strip(),
                split=side, reliability=claimant_reliability(c))
    if kind in MAKER_CLAIMS and ev in DATED_EVIDENCE and before == "yes":
        b = {**base, "reliability": "checked"}
        return Item(rule="maker_dated_evidence", marks={"A": +1, "B": -1, "D": -1}, strength="strong",
                    stake=stake in PRO_HUMAN_STAKES, fact=f"{fid}:maker_dated_evidence", **b,
                    reason=f"maker's {ev} dated before the formation (strength table: strong; Checked: "
                           "evidence anyone can check). A predicts it; it is the opposite of B's predicted "
                           "claims with no earlier plans or footage; D predicts no maker claim that holds up")
    if ev == "court_conviction":
        return Item(rule="court_conviction", status="pending", question="Q7", **base, reason="court conviction")
    if ev == "lab_tests" or (kind == "not_human_made" and ev == "physical_traces"):
        return Item(rule="physical_trace_claim", status="pending", question="Q4", test="T-D2", **base,
                    reason="claim resting on physical-trace tests (T-D2 sample)")
    if kind in MAKER_CLAIMS | {"hoax"} and before == "yes":
        return Item(rule="made_openly", status="pending", question="Q6", **base,
                    reason=f"{kind}, dated before the formation, evidence offered: {ev or 'none'}")
    if kind in MAKER_CLAIMS | {"hoax"}:
        return Item(rule=f"{kind}_claim", status="pending", question="Q5", **base,
                    reason=f"{kind}, evidence {ev or 'none'}, dated before: {before or 'unknown'}")
    if kind in ("non_human", "not_human_made", "natural", "not_natural", "government"):
        return Item(rule=f"{kind}_claim", status="pending", question="Q8", **base, reason=f"{kind} claim")
    return Item(rule=f"{kind}_claim", status="pending", question="Q10", **base, reason=f"{kind} claim")


# Holdout tests: what each measures and which hypotheses a confirmed result marks.
RESULTS = {
    "H0001": ("T-M3a", {"M3": +1}), "H0002": ("T-M3a", {"M3": +1}), "H0003": ("T-M3a", {"M3": +1}),
    "H0004": ("T-M3a", {"M3": +1}),
    "H0005": ("T-A3", {"A": +1, "C": -1}),   # A predicts clustering near roads; C counts it against
    "H0006": ("T-B3", {"B": +1}),
    "H0007": ("T-M2a(i)", {"M2": +1}), "H0008": ("T-M2a(ii)", {"M2": +1}), "H0009": ("T-M2b", {"M2": +1}),
    "H0010": ("T-C1", {"C": +1}),            # C predicts links to weather
}
COPYING_BASELINE = set()     # M tests with a copying baseline available (none: fewer than 30 known-team formations)
ARCHIVE_CHECK = {}           # test -> "same way" | "depends on the archive"; not run for any test yet (R7)


def confirmed_results(layout):
    """[(test_id, values)] of primary tests confirmed on the holdout: a Benjamini-Hochberg discovery
    across every holdout result that also meets its effect size ('real but too small to matter' scores
    neutral)."""
    reg = ledger.read(layout.registry)
    done = {r["test_id"]: r for r in ledger.read(layout.results) if r["status"] == "ok"}
    tested = [r["test_id"] for r in reg if r["test_id"] in done]
    found = confirm.benjamini_hochberg([float(done[t]["p"]) for t in tested])
    out = []
    for t, ok in zip(tested, found):
        if t not in RESULTS:
            raise KeyError(f"{t} is registered but score.RESULTS does not say what it tests")
        values = json.loads(done[t]["values"])
        if ok and "meets_effect" not in values:
            raise KeyError(f"{t} is a discovery but records no meets_effect; decide its effect size first")
        if ok and int(values["meets_effect"]):
            out.append((t, values))
    return out


def from_result(test_id, formation_id, side=""):
    test, marks = RESULTS[test_id]
    message = any(h in MESSAGE for h in marks)
    half = (message and test_id not in COPYING_BASELINE) or ARCHIVE_CHECK.get(test_id) == "depends on the archive"
    why = []
    if message and test_id not in COPYING_BASELINE:
        why.append("no copying baseline: half weight")
    if test_id not in ARCHIVE_CHECK:
        why.append("archive check not run (R7)")
    return Item(formation_id=formation_id, input=test_id, rule="dataset_result", test=test, marks=dict(marks),
                strength="moderate", reliability="checked", source=test_id, factor=0.5 if half else 1.0,
                fact=f"{formation_id}:{test_id}", split=side,
                reason=f"{test_id} ({test}) confirmed on the holdout and includes this formation"
                       + (f"; {'; '.join(why)}" if why else ""))


# --- from items to a verdict ---------------------------------------------------------------------

def counted(items):
    """Scored items after 'one fact, once' (best weight kept); marks the others as same_fact."""
    best = {}
    for it in items:
        if it.status != "scored":
            continue
        k = it.fact or it.input
        if k not in best or it.weight > best[k].weight:
            best[k] = it
    keep = {id(i) for i in best.values()}
    for it in items:
        if it.status == "scored" and id(it) not in keep:
            it.status = "same_fact"
    return [i for i in items if id(i) in keep]


def scores(items, s=FROZEN):
    """{hypothesis: score} over counted items, at most s.cap from one source either way."""
    out = {}
    for h in MAKER + MESSAGE:
        by_source = defaultdict(float)
        for it in items:
            if it.marks.get(h):
                by_source[it.source] += it.marks[h] * it.weight
        out[h] = round(sum(max(-s.cap, min(s.cap, v)) for v in by_source.values()), 4)
    return out


def blocked(items, h, s=FROZEN):
    return any(it.marks.get(h, 0) < 0 and it.weight >= s.block for it in items)


def maker_verdict(items, sc, s=FROZEN):
    if not any(it.marks.get(h) for it in items for h in MAKER):
        return "unexplained (no evidence)"
    for h in MAKER:
        if (sc[h] >= s.fit and all(sc[h] - sc[o] >= s.lead for o in MAKER if o != h)
                and not blocked(items, h, s)):
            return f"fits {h}"
    return "unexplained"


def message_verdict(items, sc, h, s=FROZEN):
    if sc[h] >= s.message and not blocked(items, h, s):
        return "evidence of a message"
    if sc[h] <= -s.message:
        return "evidence against"
    return "not settled"


def verdicts(items, s=FROZEN):
    """(scores, {hypothesis: verdict}) for one formation's counted items."""
    sc = scores(items, s)
    mv = maker_verdict(items, sc, s)
    out = {}
    for h in MAKER:
        out[h] = ("fits" if mv == f"fits {h}" else "does not fit") if mv.startswith("fits") else mv
    out["E"] = "assessed across subsets, not per formation"
    for h in MESSAGE:
        out[h] = message_verdict(items, sc, h, s)
    return sc, out


# --- inputs and outputs --------------------------------------------------------------------------

def read(path):
    path = Path(path)
    if not path.exists():
        return []
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def collect(index=INDEX, review=REVIEW, members_path=MEMBERS, layout=None, confirmed=None):
    """({formation_id: [Item]}, [formation_id]) from the committed tables."""
    layout = layout or split.Layout()
    side = {r["formation_id"]: r["split"] for r in ledger.read(layout.split)}
    formations = [r["id"] for r in read(Path(index) / "formations.csv")]
    known = set(formations)
    obs = read(Path(index) / "observations.csv")
    by_obs = {o["obs_id"]: o for o in obs}
    audit = {}
    for r in read(Path(review) / "physical_evidence.csv"):
        o = by_obs.get(r["obs_id"])
        if o is None or o["formation_id"] != r["formation_id"]:
            raise ValueError(f"physical_evidence.csv obs {r['obs_id']} does not match observations.csv")
        audit[r["obs_id"]] = r
    items = defaultdict(list)
    for o in obs:
        items[o["formation_id"]].append(from_observation(o, audit.get(o["obs_id"]), side.get(o["formation_id"], "")))
    for c in read(Path(index) / "claims.csv"):
        items[c["formation_id"]].append(from_claim(c, side.get(c["formation_id"], "")))
    confirmed = confirmed_results(layout) if confirmed is None else confirmed
    members = defaultdict(list)
    for r in read(members_path):
        members[r["test_id"]].append(r["formation_id"])
    for test_id, _ in confirmed:
        if not members.get(test_id):
            raise KeyError(f"{test_id} is confirmed but {Path(members_path).name} lists none of its formations; "
                           "run `score.py members`")
        for fid in members[test_id]:
            if fid in known:
                items[fid].append(from_result(test_id, fid, side.get(fid, "")))
    unknown = set(items) - known
    if unknown:
        raise ValueError(f"items for formations not in the index: {sorted(unknown)[:5]}")
    return items, formations


def score_all(items, formations, s=FROZEN):
    """{formation_id: (counted items, scores, verdicts)}."""
    out = {}
    for fid in formations:
        kept = counted(items.get(fid, []))
        sc, v = verdicts(kept, s)
        out[fid] = (kept, sc, v)
    return out


def _item_json(it, h):
    return {"item": it.input, "rule": it.rule, "weight": it.weight, "source": it.source, "reason": it.reason}


def score_rows(result, scored_at):
    rows = []
    for fid in sorted(result):
        kept, sc, v = result[fid]
        for h in HYPOTHESES:
            if h == "E":
                rows.append([fid, h, "", v[h], "", "", scored_at])
                continue
            sup = [_item_json(i, h) for i in kept if i.marks.get(h, 0) > 0]
            wk = [_item_json(i, h) for i in kept if i.marks.get(h, 0) < 0]
            rows.append([fid, h, float(sc[h]), v[h], json.dumps(sup) if sup else "",
                         json.dumps(wk) if wk else "", scored_at])
    return rows


def write(items, result, scored_at=None, scores_path=SCORES, items_path=ITEMS):
    scored_at = scored_at or date.today().isoformat()
    with Path(scores_path).open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(SCORE_FIELDS)
        w.writerows(score_rows(result, scored_at))
    with Path(items_path).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ITEM_FIELDS)
        w.writeheader()
        for fid in sorted(items):
            for it in items[fid]:
                w.writerow({"formation_id": fid, "split": it.split, "input": it.input, "rule": it.rule,
                            "test": it.test, "status": it.status, "question": it.question,
                            "marks": it.marks_text(), "strength": it.strength, "reliability": it.reliability,
                            "stake": int(it.stake), "factor": it.factor, "weight": it.weight,
                            "source": it.source, "fact": it.fact, "reason": it.reason})


def load(conn, path=SCORES):
    """Load the committed scores into index.sqlite (src/db/build.py); rows for formations no longer in the
    index are skipped. Returns (rows loaded, skipped)."""
    known = {r[0] for r in conn.execute("SELECT id FROM formations")}
    n = skipped = 0
    for r in read(path):
        if r["formation_id"] not in known:
            skipped += 1
            continue
        conn.execute(f"INSERT INTO hypothesis_scores ({', '.join(SCORE_FIELDS)}) VALUES ({', '.join('?' * 7)})",
                     [r["formation_id"], r["hypothesis"], float(r["score"]) if r["score"] != "" else None,
                      r["verdict"], r["supporting"], r["weakening"], r["scored_at"]])
        n += 1
    return n, skipped


# --- which formations a confirmed result includes (R6) -------------------------------------------

def _t_m2a_members(bundle):
    """The formations T-M2a(ii) counted: each group's best-located member, as alignments.sample picks it."""
    from analysis import alignments, proximity
    from geo import osgrid
    gb = proximity.GreatBritain()
    rows, _ = alignments.sample(bundle, in_gb=gb)
    errors = proximity.location_errors()
    conn = sqlite3.connect(Path(bundle) / "index.sqlite")
    cand = conn.execute(
        "SELECT id, lat, lon, location_precision_m FROM formations WHERE country = 'GB' AND lat IS NOT NULL "
        "AND lon IS NOT NULL AND location_precision_m IS NOT NULL AND location_precision_m <= ?",
        (alignments.MAX_PRECISION_M,)).fetchall()
    conn.close()
    group_of = {r["formation_id"]: r["group_key"] for r in read(Path(bundle) / "groups.csv")}
    best = {}
    for fid, lat, lon, prec in cand:
        if fid in errors or not gb(*osgrid.wgs84_to_en(lat, lon)):
            continue
        g = group_of.get(fid, fid)
        if g not in best or (prec, fid) < best[g]:
            best[g] = (prec, fid)
    if set(best) != {r["group"] for r in rows}:
        raise RuntimeError("the members found differ from alignments.sample's groups")
    return [(best[g][1], g) for g in sorted(best)]


MEMBER_SAMPLES = {"H0008": _t_m2a_members}


def members(layout=None, path=MEMBERS):
    """Write result_members.csv for every confirmed result; returns {test_id: (n, per-archive counts)}."""
    layout = layout or split.Layout()
    out_rows, info = [], {}
    with tempfile.TemporaryDirectory(prefix="cc-members-") as tmp:
        bundle = Path(tmp) / "holdout"
        split.build_bundle(layout, "holdout", bundle)
        conn = sqlite3.connect(bundle / "index.sqlite")
        for test_id, values in confirmed_results(layout):
            found = MEMBER_SAMPLES[test_id](bundle)
            if len(found) != int(values["n"]):
                raise RuntimeError(f"{test_id}: {len(found)} members found, but the run counted {values['n']}")
            archives = Counter()
            for fid, g in found:
                out_rows.append({"test_id": test_id, "formation_id": fid, "group_key": g, "split": "holdout"})
                for (s,) in conn.execute("SELECT DISTINCT source FROM source_records WHERE formation_id = ?", (fid,)):
                    archives[s] += 1
            info[test_id] = (len(found), dict(archives))
        conn.close()
    with Path(path).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=MEMBER_FIELDS)
        w.writeheader()
        w.writerows(out_rows)
    return info


# --- report --------------------------------------------------------------------------------------

def formation_verdict(v):
    """The who-made-it verdict of one formation, from its per-hypothesis verdicts."""
    return next((f"fits {h}" for h in MAKER if v[h] == "fits"), v["A"])


def counts(result):
    maker = Counter(formation_verdict(v) for _, _, v in result.values())
    message = {h: Counter(v[h] for _, _, v in result.values()) for h in MESSAGE}
    return maker, message


def sensitivity(items, formations):
    """Verdict counts with each frozen number halved and doubled, one at a time."""
    out = []
    for name in ("fit", "lead", "block", "cap", "message"):
        for mult in (0.5, 1.0, 2.0):
            if mult == 1.0 and name != "fit":
                continue
            s = replace(FROZEN, **{name: getattr(FROZEN, name) * mult})
            res = score_all({k: [replace(i) for i in v] for k, v in items.items()}, formations, s)
            out.append((name, getattr(s, name), *counts(res)))
    return out


def report(items, formations, result):
    maker, message = counts(result)
    n = len(formations)
    pending_only = sum(1 for fid in formations if result[fid][2]["A"] == "unexplained (no evidence)"
                       and any(i.status == "pending" for i in items.get(fid, [])))
    any_item = sum(1 for fid in formations if items.get(fid))
    status = Counter(i.status for v in items.values() for i in v)
    by_q = Counter(i.question for v in items.values() for i in v if i.status == "pending")
    lines = [f"Formations: {n}. Inputs: {sum(status.values())} "
             f"({', '.join(f'{k} {v}' for k, v in sorted(status.items()))}).", "",
             "| Who or what made it | Formations |", "|---|---|"]
    for k in ("fits A", "fits B", "fits C", "fits D", "unexplained", "unexplained (no evidence)"):
        lines.append(f"| {k} | {maker.get(k, 0)} |")
    lines += ["", f"Of the 'no evidence' formations, {pending_only} have inputs waiting on a mapping question. "
              f"Read literally ('no items at all', counting neutral and pending inputs as items), "
              f"{n - any_item} formations have no items.", "",
              "| Message | evidence of a message | evidence against | not settled | of which with no scored item |",
              "|---|---|---|---|---|"]
    for h in MESSAGE:
        empty = sum(1 for fid in formations if not any(i.marks.get(h) for i in result[fid][0]))
        c = message[h]
        lines.append(f"| {h} | {c.get('evidence of a message', 0)} | {c.get('evidence against', 0)} | "
                     f"{c.get('not settled', 0)} | {empty} |")
    lines += ["", "Pending inputs by question: " + ", ".join(f"{q} {by_q[q]}" for q in sorted(by_q, key=lambda q: int(q[1:]))),
              "", "| Setting | Value | fits A | fits B | fits C | fits D | unexplained | no evidence | "
              "M evidence of a message | M evidence against |", "|---|---|---|---|---|---|---|---|---|---|"]
    for name, val, mk, ms in sensitivity(items, formations):
        pos = sum(ms[h].get("evidence of a message", 0) for h in MESSAGE)
        neg = sum(ms[h].get("evidence against", 0) for h in MESSAGE)
        lines.append(f"| {name} | {val:g} | {mk.get('fits A', 0)} | {mk.get('fits B', 0)} | {mk.get('fits C', 0)} | "
                     f"{mk.get('fits D', 0)} | {mk.get('unexplained', 0)} | {mk.get('unexplained (no evidence)', 0)} | "
                     f"{pos} | {neg} |")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["members", "run", "report"])
    ap.add_argument("--scored-at", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "members":
        for t, (n, archives) in members().items():
            print(f"{t}: {n} formations; per archive: {archives}")
        return
    items, formations = collect()
    result = score_all(items, formations)
    if a.cmd == "run":
        write(items, result, a.scored_at)
        print(f"{len(formations)} formations scored -> {SCORES.relative_to(REPO)}, items -> {ITEMS.relative_to(REPO)}")
    print(report(items, formations, result))


if __name__ == "__main__":
    main()
