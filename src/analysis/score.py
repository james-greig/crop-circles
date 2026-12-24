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

Only what the frozen text or its change log states is scored. The frozen text
left eleven kinds of input open; the change-log entry of 2026-12-24 settles
them (QUESTIONS). An input of a kind nothing covers is *pending*, and one whose
rule needs something we do not have yet (a court record, a review decision, a
test that is not run) *waits*. Both score nothing, and both are listed in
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


# --- how inputs the frozen text left open map to items (change log 2026-12-24) --------------------

QUESTIONS = {
    "Q1": "Witness accounts of lights: weak, +1 for C and D.",
    "Q2": "Witness sounds and animal behaviour: neutral for every hypothesis.",
    "Q3": "Construction marks looked for and not found: weak, +1 for C and D, -1 for A.",
    "Q4": "Physical-trace anomalies that fail T-D2, and claims resting on lab tests of the same traces: "
          "weak, -1 for D, Checked, source 'T-D2' (at most 3 per formation). Absences and samples with "
          "no result: neutral.",
    "Q5": "Maker, commission and hoax claims with no checkable evidence dated before the formation: weak, "
          "+1 for A; +1 for B only when the claim came after press coverage and evidence_dated_before_"
          "formation = no. Named claimant: Reported; unnamed: Unsourced; halved for a maker or debunker.",
    "Q6": "Made openly or to order, dated before the formation, no plans or footage offered: strong, marked "
          "as a maker's dated plan, at the reliability of whoever reports it.",
    "Q7": "Court convictions: strong, marked as a maker's dated plan, Checked, once the court record is "
          "found. Until then they wait.",
    "Q8": "Claims about origin: weak; natural +1 C, non_human +1 D, not_human_made -1 A, not_natural -1 C; "
          "reliability from the claimant, with the stake rule.",
    "Q9": "Observations of kind 'other' outside T-D2: back to the review queue; they wait until re-filed.",
    "Q10": "Claims of kind 'other', and claims that no formation existed: neutral (the second also go to "
           "the review queue).",
    "Q11": "A T-D2 item that holds up: strong, +1 for D, -1 for A, Checked. None does today.",
}

# Readings the scorer applies where the rules needed one to be computable at all. None was chosen by
# looking at verdicts. Confirmed by James Greig on 2026-12-24 (change log); a new one needs the same.
READINGS = {
    "R1": "A hypothesis whose text neither predicts nor counts against an item is marked 0 for it "
          "(construction marks: B; a maker's dated evidence: C).",
    "R2": "Observation reliability from its fields: Checked if confirmed_by is filled; Unsourced if "
          "reported_by is unnamed (R12); Reported if the method is an eyewitness account or "
          "unknown; otherwise Documented. Observations record no stake, so none is halved.",
    "R3": "One fact: the same rule at the same formation (two reports of construction marks at one "
          "formation count once, at the better one's weight).",
    "R4": "The per-source cap of 3 applies in both directions (a source adds at most +3 or -3).",
    "R5": "'Unexplained (no evidence)' means no scored item marks any of A-D (an item neutral for every "
          "one of them, or one that is pending or waits, is not evidence).",
    "R6": "A confirmed dataset result includes the formations of its holdout sample: for T-M2a(ii), "
          "each split group's best-located member, as the test counted them.",
    "R7": "H0008 scores at half weight because no copying baseline exists. Its archive check was not "
          "done (it needs per-archive counts the single holdout run did not return), and no second "
          "halving is applied for that.",
    "R8": "A weakening item 'of weight 2 or more' is judged on the item's own weight, before the "
          "per-source cap.",
    "R9": "A maker's dated evidence is marked -1 for B, whose text counts claims that 'routinely' come with "
          "it against B: one claim is read as one instance of that pattern.",
    "R10": "Physical traces: reports of the same anomaly claim (PA01, ...) at one formation are one fact, "
           "and different claims are different facts. An observation reporting two claims joins them. A "
           "lab-test claim is the same fact as a node_changes anomaly there.",
    "R11": "Every Q5 claim at one formation is one fact ('someone said people made it'), whoever says it.",
    "R12": "'Named' means a person's name, or a named organisation, publication or public office. A role "
           "alone ('farmer', 'police officers', 'two boys') is unnamed.",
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
    status: str = "scored"        # scored | neutral | waits | pending | exploratory | same_fact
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


# R12: who counts as unnamed. The words always mean it; the exact strings are roles without a name,
# read from every reporter and claimant in the index on 2026-12-24.
UNNAMED_WORDS = re.compile(r"unnamed|withheld|anonymous|unknown|unidentified|contributor|rumour|^iccra source$|"
                           r"^(a |the |two |three |four |six |several |multiple |some )?"
                           r"((eye)?witness(es)?|visitors?|landowners?|farmers?|residents?|neighbours?|villagers|"
                           r"investigators|police officers?|law enforcement)\b", re.IGNORECASE)
UNNAMED = {
    "a local 14-year-old boy", "a local newspaper", "a local radio station",
    "a national weather service veteran of 17 years", "caretaker (eyewitness)", "farm residents",
    "field investigators", "four local residents (per iccra)", "german researchers (annual communication experiment)",
    "lab (per iccra)", "lab (per project blue book)", "local government employee (eyewitness)", "local hunter",
    "local residents", "local talk", "man walking his dog (eyewitness)", "nearby residents",
    "neighbouring villagers", "pilot", "prominent hoaxing teams", "some local people (per the hawk eye)",
    "students (per local newspaper)", "three hunters (eyewitnesses)", "two boys (eyewitnesses)",
    "woman (eyewitness)", "woman driver (eyewitness)", "family of five (eyewitnesses)",
}


def named(who):
    who = (who or "").strip()
    return bool(who) and who.lower() not in UNNAMED and not UNNAMED_WORDS.search(who)


def observation_reliability(o):
    """R2."""
    if (o.get("confirmed_by") or "").strip():
        return "checked"
    if not named(o.get("reported_by")):
        return "unsourced"
    method = (o.get("method") or "").strip().lower()
    if not method or method == "unknown" or method.startswith("eyewitness"):
        return "reported"
    return "documented"


DATED_EVIDENCE = {"plans", "drafts", "footage"}
MAKER_CLAIMS = {"made_by_named_team", "commissioned"}
PEOPLE_CLAIMS = MAKER_CLAIMS | {"hoax"}
ORIGIN_CLAIMS = {"natural": {"C": +1}, "non_human": {"D": +1}, "not_human_made": {"A": -1}, "not_natural": {"C": -1}}
DATED_PLAN = {"A": +1, "B": -1, "D": -1}     # a maker's plan dated before the formation (R9 for B)
PRO_HUMAN_STAKES = {"maker", "debunker"}
PRO_NON_HUMAN_STAKES = {"believer_group"}
TRACE_KINDS = {"magnetic", "radiation", "node_changes", "soil_sample", "equipment_failure", "stem_bending"}


def from_observation(o, audit=None, side=""):
    """One observation -> one item. audit: its row in data/review/physical_evidence.csv (T-D2), if any."""
    fid, kind, neg = o["formation_id"], o["kind"], str(o["negated"]) == "1"
    base = dict(formation_id=fid, input=f"obs:{o['obs_id']}", source=(o.get("reported_by") or "").strip(),
                split=side, reliability=observation_reliability(o))
    if audit is not None or kind in TRACE_KINDS:
        decision = (audit or {}).get("decision", "")
        trace = {**base, "source": "T-D2", "reliability": "checked"}
        if decision == "holds_up":
            it = Item(rule="physical_trace_holds_up", test="T-D2", question="Q11", marks={"D": +1, "A": -1},
                      strength="strong", **trace, reason="T-D2: holds up")
        elif decision == "does_not_hold_up":
            it = Item(rule="physical_trace_fails", test="T-D2", question="Q4", marks={"D": -1}, strength="weak",
                      **trace, reason=f"T-D2: does not hold up ({audit.get('claim_ids', '')}); D counts "
                                      "anomalies that could not be reproduced against it")
        elif decision in ("not_an_anomaly", "no_result"):
            return Item(rule="physical_trace_none", test="T-D2", status="neutral", question="Q4", **base,
                        reason=f"T-D2: {decision}")
        else:
            return Item(rule="physical_trace", test="T-D2", status="pending", **base, reason="T-D2: not audited")
        if not per_item_counts("T-D2", side):
            it.status = "exploratory"
        return it
    if kind == "construction_mark" and not neg:
        return Item(rule="construction_mark", marks={"A": +1, "C": -1, "D": -1}, strength="moderate",
                    fact=f"{fid}:construction_mark", **base,
                    reason="construction marks: A predicts them commonly found; C and D predict none "
                           "(strength table: moderate)")
    if kind == "construction_mark":
        return Item(rule="no_construction_mark", question="Q3", marks={"A": -1, "C": +1, "D": +1}, strength="weak",
                    fact=f"{fid}:no_construction_mark", **base,
                    reason="looked for construction marks and found none: C and D predict none; A predicts them "
                           "commonly found")
    if kind == "witness_light":
        return Item(rule="witness_light", question="Q1", marks={"C": +1, "D": +1}, strength="weak",
                    fact=f"{fid}:witness_light", **base, reason="witness account of lights")
    if kind in ("witness_sound", "animal_behaviour"):
        return Item(rule=kind, status="neutral", question="Q2", **base, reason="not named in any hypothesis")
    if kind == "time_window":
        return Item(rule="time_window", status="waits", test="T-A1", **base,
                    reason="bears on A only through T-A1 (build time against the night), which is not run")
    if kind == "report_basis":
        return Item(rule="report_basis", status="neutral", **base,
                    reason="says only how the record was made; every hypothesis predicts it equally")
    if kind == "other":
        return Item(rule="observation_other", status="waits", question="Q9", **base,
                    reason="kind 'other' outside T-D2: waits for the review queue to re-file it")
    return Item(rule=f"observation_{kind}", status="pending", **base, reason=f"no rule for kind '{kind}'")


def claimant_reliability(c):
    return "reported" if named(c.get("claimant")) else "unsourced"


def from_claim(c, side=""):
    """One claim -> one item."""
    fid, kind = c["formation_id"], c["claim"]
    ev, before = c.get("evidence_offered") or "", c.get("evidence_dated_before_formation") or ""
    stake = c.get("claimant_stake") or ""
    base = dict(formation_id=fid, input=f"claim:{c['claim_id']}", source=(c.get("claimant") or "").strip(),
                split=side, reliability=claimant_reliability(c))
    if kind in MAKER_CLAIMS and ev in DATED_EVIDENCE and before == "yes":
        b = {**base, "reliability": "checked"}
        return Item(rule="maker_dated_evidence", marks=dict(DATED_PLAN), strength="strong",
                    stake=stake in PRO_HUMAN_STAKES, fact=f"{fid}:maker_dated_evidence", **b,
                    reason=f"maker's {ev} dated before the formation (strength table: strong; Checked: "
                           "evidence anyone can check). A predicts it; it is the opposite of B's predicted "
                           "claims with no earlier plans or footage; D predicts no maker claim that holds up")
    if (c.get("detail") or "").lower().startswith("no formation:"):
        return Item(rule="no_formation_claim", status="neutral", question="Q10", **base,
                    reason="says no formation existed; for the review queue")
    if ev == "court_conviction":
        return Item(rule="court_conviction", status="waits", question="Q7", **base,
                    reason="court conviction: waits until the court record is found")
    if ev == "lab_tests":
        return Item(rule="physical_trace_claim", question="Q4", test="T-D2", marks={"D": -1}, strength="weak",
                    **{**base, "source": "T-D2", "reliability": "checked"},
                    reason="claim resting on lab tests of traces that fail T-D2")
    if kind in PEOPLE_CLAIMS and before == "yes":
        return Item(rule="made_openly", question="Q6", marks=dict(DATED_PLAN), strength="strong",
                    stake=stake in PRO_HUMAN_STAKES, fact=f"{fid}:maker_dated_evidence", **base,
                    reason=f"{kind}, made openly or to order, dated before the formation; plans or footage not "
                           "offered, so graded by who reports it")
    if kind in PEOPLE_CLAIMS:
        # B would also be +1 if the claim came after press coverage with no earlier evidence; the index holds
        # no dates of press coverage, so that condition is never shown to be met.
        return Item(rule="people_claim", question="Q5", marks={"A": +1}, strength="weak",
                    stake=stake in PRO_HUMAN_STAKES, fact=f"{fid}:people_claim", **base,
                    reason=f"{kind} claim, evidence {ev or 'none'}, dated before: {before or 'unknown'}"
                           + ("; B not marked: no press-coverage date to compare" if before == "no" else ""))
    if kind in ORIGIN_CLAIMS:
        marks = dict(ORIGIN_CLAIMS[kind])
        return Item(rule=f"{kind}_claim", question="Q8", marks=marks, strength="weak",
                    stake=kind != "natural" and stake in PRO_NON_HUMAN_STAKES, fact=f"{fid}:{kind}_claim", **base,
                    reason=f"{kind} claim")
    if kind == "other":
        return Item(rule="other_claim", status="neutral", question="Q10", **base, reason="claim of kind 'other'")
    return Item(rule=f"{kind}_claim", status="pending", **base, reason=f"no rule for claim kind '{kind}'")


def link_traces(items, audit, kinds):
    """R10: give one formation's failed trace items a shared fact where they report the same anomaly claim.

    audit: {input: set of anomaly claim IDs}; kinds: {input: observation kind}."""
    groups = []      # [(claim IDs, [items])], merged whenever two share a claim
    for it in items:
        if it.rule != "physical_trace_fails":
            continue
        ids, members = set(audit.get(it.input, ())), [it]
        apart = []
        for g_ids, g_items in groups:
            if g_ids & ids:
                ids, members = ids | g_ids, g_items + members
            else:
                apart.append((g_ids, g_items))
        groups = apart + [(ids, members)]
    for ids, members in groups:
        for it in members:
            it.fact = f"{it.formation_id}:T-D2:{'+'.join(sorted(ids)) or it.input}"
    nodes = next((i.fact for i in items if i.rule == "physical_trace_fails" and kinds.get(i.input) == "node_changes"),
                 None)
    for it in items:
        if it.rule == "physical_trace_claim":
            it.fact = nodes or f"{it.formation_id}:T-D2:lab_tests"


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
    claim_ids = {f"obs:{k}": [c for c in r["claim_ids"].split(";") if c] for k, r in audit.items()}
    kinds = {f"obs:{o['obs_id']}": o["kind"] for o in obs}
    for its in items.values():
        link_traces(its, claim_ids, kinds)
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


def _t_c1_members(bundle):
    """The formations T-C1 counted (members() refuses if the run left any out for want of weather)."""
    from analysis import weather
    rows, _ = weather.sample(bundle)
    return [(r["id"], r["group"]) for r in rows]


MEMBER_SAMPLES = {"H0008": _t_m2a_members, "H0010": _t_c1_members}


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
                       and any(i.status in ("pending", "waits") for i in items.get(fid, [])))
    any_item = sum(1 for fid in formations if items.get(fid))
    status = Counter(i.status for v in items.values() for i in v)
    open_ = Counter((i.rule, i.question) for v in items.values() for i in v if i.status in ("pending", "waits"))
    lines = [f"Formations: {n}. Inputs: {sum(status.values())} "
             f"({', '.join(f'{k} {v}' for k, v in sorted(status.items()))}).", "",
             "| Who or what made it | Formations |", "|---|---|"]
    for k in ("fits A", "fits B", "fits C", "fits D", "unexplained", "unexplained (no evidence)"):
        lines.append(f"| {k} | {maker.get(k, 0)} |")
    lines += ["", f"Of the 'no evidence' formations, {pending_only} have inputs that wait or are pending. "
              f"Read literally ('no items at all', counting neutral and waiting inputs as items), "
              f"{n - any_item} formations have no items.", "",
              "| Message | evidence of a message | evidence against | not settled | of which with no scored item |",
              "|---|---|---|---|---|"]
    for h in MESSAGE:
        empty = sum(1 for fid in formations if not any(i.marks.get(h) for i in result[fid][0]))
        c = message[h]
        lines.append(f"| {h} | {c.get('evidence of a message', 0)} | {c.get('evidence against', 0)} | "
                     f"{c.get('not settled', 0)} | {empty} |")
    lines += ["", "Waiting or pending inputs: " + (", ".join(
                  f"{r}{f' ({q})' if q else ''} {n_}" for (r, q), n_ in sorted(open_.items())) or "none"),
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
