"""Phase 4 scoring (src/analysis/score.py) on synthetic formations: every rule of the frozen Scoring section.

Run: python3 -m unittest discover tests
"""

import csv
import json
import sqlite3
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from analysis import ledger, score, split  # noqa: E402
from analysis.score import FROZEN, Item  # noqa: E402


def item(marks, strength="strong", reliability="checked", source="s1", **kw):
    return Item(formation_id=kw.pop("fid", "F"), input=kw.pop("input", f"x:{id(marks)}"), rule="test",
                marks=marks, strength=strength, reliability=reliability, source=source, **kw)


def judge(items, s=FROZEN):
    kept = score.counted(items)
    return score.verdicts(kept, s)


class Weights(unittest.TestCase):
    def test_strength_times_reliability(self):
        self.assertEqual(item({"A": 1}, "strong", "checked").weight, 3.0)
        self.assertEqual(item({"A": 1}, "moderate", "documented").weight, 1.2)
        self.assertEqual(item({"A": 1}, "weak", "reported").weight, 0.3)
        self.assertEqual(item({"A": 1}, "weak", "unsourced").weight, 0.1)

    def test_stake_halves_unless_checked(self):
        self.assertEqual(item({"A": 1}, "strong", "documented", stake=True).weight, 0.9)
        self.assertEqual(item({"A": 1}, "strong", "checked", stake=True).weight, 3.0)

    def test_half_weight(self):
        self.assertEqual(item({"M2": 1}, "moderate", "checked", factor=0.5).weight, 1.0)

    def test_unscored_items_weigh_nothing(self):
        for status in ("pending", "neutral", "waits", "exploratory"):
            self.assertEqual(item({"A": 1}, status=status).weight, 0.0)


class MakerVerdicts(unittest.TestCase):
    def test_no_items_is_no_evidence(self):
        sc, v = judge([])
        self.assertEqual(v["A"], "unexplained (no evidence)")
        self.assertEqual(v["E"], "assessed across subsets, not per formation")

    def test_neutral_pending_and_message_items_are_no_evidence(self):
        items = [item({}, status="neutral"), item({"A": 1}, status="pending", question="Q5"),
                 item({"M2": 1}, "moderate", factor=0.5)]
        self.assertEqual(judge(items)[1]["A"], "unexplained (no evidence)")

    def test_one_strong_checked_item_fits(self):
        sc, v = judge([item({"A": 1, "D": -1})])
        self.assertEqual(sc["A"], 3.0)
        self.assertEqual((v["A"], v["B"], v["C"], v["D"]), ("fits", "does not fit", "does not fit", "does not fit"))

    def test_threshold_of_3(self):
        # 2.9 does not fit even with a clear lead; exactly 3 does
        sc, v = judge([item({"A": 1}, "weak", "checked", source="s1"), item({"A": 1}, "weak", "checked", source="s2"),
                       item({"A": 1}, "weak", "documented", source="s3"), item({"A": 1}, "weak", "reported", source="s4")])
        self.assertAlmostEqual(sc["A"], 2.9)
        self.assertEqual(v["A"], "unexplained")
        sc, v = judge([item({"A": 1}, "weak", "checked", source=f"s{i}") for i in range(3)])
        self.assertEqual(sc["A"], 3.0)
        self.assertEqual(v["A"], "fits")

    def test_several_weak_items_cannot_settle_alone(self):
        # "Several weak items, or a reported item with a stake, cannot."
        sc, v = judge([item({"D": 1}, "weak", "reported", source=f"w{i}") for i in range(5)])
        self.assertEqual(v["D"], "unexplained")
        sc, v = judge([item({"A": 1}, "strong", "reported", stake=True)])
        self.assertEqual(sc["A"], 0.45)
        self.assertEqual(v["A"], "unexplained")

    def test_lead_of_2(self):
        a = item({"A": 1}, source="a")
        sc, v = judge([a, item({"B": 1}, "moderate", "documented", source="b"),
                       item({"B": 1}, "weak", "documented", source="c")])     # B = 1.8: lead 1.2
        self.assertEqual(v["A"], "unexplained")
        sc, v = judge([replace(a), item({"B": 1}, "weak", "checked", source="b")])   # B = 1: lead exactly 2
        self.assertEqual(v["A"], "fits")

    def test_lead_counts_against_every_other_maker_hypothesis(self):
        sc, v = judge([item({"A": 1, "B": 1}), item({"A": 1}, source="t")])
        self.assertEqual(sc["A"], 6.0)
        self.assertEqual(sc["B"], 3.0)
        self.assertEqual((v["A"], v["B"]), ("fits", "does not fit"))    # B reaches 3 but A leads it by 3

    def test_a_weakening_item_of_weight_2_blocks(self):
        sup = [item({"A": 1}, source="a"), item({"A": 1}, source="b")]
        sc, v = judge(sup + [item({"A": -1}, "moderate", "checked", source="c")])   # weight 2
        self.assertEqual(sc["A"], 4.0)
        self.assertEqual(v["A"], "unexplained")
        sc, v = judge([replace(i) for i in sup] + [item({"A": -1}, "moderate", "documented", source="c")])  # 1.2
        self.assertEqual(v["A"], "fits")

    def test_message_items_do_not_change_maker_scores(self):
        sc, v = judge([item({"A": 1}), item({"M2": 1}, "moderate", factor=0.5, source="H0008")])
        self.assertEqual(sc["A"], 3.0)
        self.assertEqual(sc["M2"], 1.0)
        self.assertEqual(v["A"], "fits")


class SourcesAndFacts(unittest.TestCase):
    def test_one_source_adds_at_most_3(self):
        sc, v = judge([item({"A": 1}, source="s"), item({"A": 1}, source="s")])
        self.assertEqual(sc["A"], 3.0)
        sc, v = judge([item({"A": 1}, source="s"), item({"A": 1}, source="t")])
        self.assertEqual(sc["A"], 6.0)

    def test_cap_applies_both_ways(self):
        sc, _ = judge([item({"D": -1}, source="s"), item({"D": -1}, source="s")])
        self.assertEqual(sc["D"], -3.0)

    def test_cap_is_per_hypothesis(self):
        sc, _ = judge([item({"A": 1, "D": -1}, source="s"), item({"A": 1}, source="s")])
        self.assertEqual((sc["A"], sc["D"]), (3.0, -3.0))

    def test_one_fact_once_at_its_best_source(self):
        best = item({"A": 1}, "moderate", "documented", source="s", fact="F:marks")
        worse = item({"A": 1}, "moderate", "unsourced", source="t", fact="F:marks")
        items = [worse, best]
        sc, _ = judge(items)
        self.assertEqual(sc["A"], 1.2)
        self.assertEqual(worse.status, "same_fact")

    def test_halving_the_cap_stops_one_strong_item(self):
        sc, v = judge([item({"A": 1})], replace(FROZEN, cap=1.5))
        self.assertEqual(v["A"], "unexplained")


class MessageVerdicts(unittest.TestCase):
    def test_thresholds(self):
        sc, v = judge([item({"M1": 1})])
        self.assertEqual(v["M1"], "evidence of a message")
        sc, v = judge([item({"M1": -1})])
        self.assertEqual(v["M1"], "evidence against")
        sc, v = judge([item({"M1": 1}, "moderate")])
        self.assertEqual(v["M1"], "not settled")
        self.assertEqual(v["M2"], "not settled")

    def test_weakening_item_blocks_a_message(self):
        sc, v = judge([item({"M3": 1}, source="a"), item({"M3": 1}, source="b"),
                       item({"M3": -1}, "moderate", source="c")])
        self.assertEqual(sc["M3"], 4.0)
        self.assertEqual(v["M3"], "not settled")

    def test_half_weight_result_cannot_settle_alone(self):
        h = score.from_result("H0008", "F")
        self.assertEqual((h.marks, h.strength, h.reliability, h.factor, h.weight), ({"M2": 1}, "moderate", "checked", 0.5, 1.0))
        sc, v = judge([h])
        self.assertEqual(v["M2"], "not settled")
        self.assertEqual(v["A"], "unexplained (no evidence)")

    def test_message_and_maker_results_without_copying_baseline(self):
        self.assertEqual(score.from_result("H0005", "F").factor, 1.0)   # a maker test needs no copying baseline
        self.assertEqual(score.from_result("H0001", "F").factor, 0.5)

    def test_depends_on_the_archive_halves(self):
        old = dict(score.ARCHIVE_CHECK)
        try:
            score.ARCHIVE_CHECK["H0005"] = "depends on the archive"
            self.assertEqual(score.from_result("H0005", "F").weight, 1.0)
        finally:
            score.ARCHIVE_CHECK.clear()
            score.ARCHIVE_CHECK.update(old)


class Mapping(unittest.TestCase):
    def obs(self, kind, negated=0, who="Jane Doe", method="visual inspection", confirmed=""):
        return {"obs_id": "1", "formation_id": "F", "kind": kind, "negated": str(negated), "reported_by": who,
                "method": method, "confirmed_by": confirmed}

    def claim(self, kind, ev="none", before="unknown", stake="maker", who="Team X"):
        return {"claim_id": "1", "formation_id": "F", "claim": kind, "claimant": who, "claimant_stake": stake,
                "evidence_offered": ev, "evidence_dated_before_formation": before}

    def test_construction_mark(self):
        it = score.from_observation(self.obs("construction_mark"))
        self.assertEqual((it.status, it.marks, it.strength, it.reliability), ("scored", {"A": 1, "C": -1, "D": -1}, "moderate", "documented"))
        self.assertNotIn("B", it.marks)    # R1

    def check(self, it, rule, q, status, marks, weight):
        self.assertEqual((it.rule, it.question, it.status, it.marks, it.weight), (rule, q, status, marks, weight))

    def test_q1_witness_lights(self):
        it = score.from_observation(self.obs("witness_light", method="eyewitness"))
        self.check(it, "witness_light", "Q1", "scored", {"C": 1, "D": 1}, 0.3)

    def test_q2_sounds_and_animals_are_neutral(self):
        for kind in ("witness_sound", "animal_behaviour"):
            self.check(score.from_observation(self.obs(kind)), kind, "Q2", "neutral", {}, 0.0)

    def test_q3_absence_of_marks(self):
        it = score.from_observation(self.obs("construction_mark", 1))
        self.check(it, "no_construction_mark", "Q3", "scored", {"A": -1, "C": 1, "D": 1}, 0.6)

    def test_q4_failed_traces(self):
        it = score.from_observation(self.obs("other"), {"decision": "does_not_hold_up", "claim_ids": "PA03"})
        self.check(it, "physical_trace_fails", "Q4", "scored", {"D": -1}, 1.0)
        self.assertEqual(it.source, "T-D2")
        for decision in ("not_an_anomaly", "no_result"):
            it = score.from_observation(self.obs("radiation"), {"decision": decision})
            self.check(it, "physical_trace_none", "Q4", "neutral", {}, 0.0)
        it = score.from_claim(self.claim("not_human_made", "lab_tests", "no", "researcher"))
        self.check(it, "physical_trace_claim", "Q4", "scored", {"D": -1}, 1.0)

    def test_q4_traces_add_at_most_3(self):
        items = [score.from_observation({**self.obs("magnetic"), "obs_id": str(i)},
                                        {"decision": "does_not_hold_up"}) for i in range(5)]
        score.link_traces(items, {f"obs:{i}": [f"PA{i}"] for i in range(5)}, {})
        self.assertEqual(judge(items)[0]["D"], -3.0)

    def test_q11_a_trace_that_holds_up(self):
        it = score.from_observation(self.obs("radiation"), {"decision": "holds_up"})
        self.check(it, "physical_trace_holds_up", "Q11", "scored", {"D": 1, "A": -1}, 3.0)
        self.assertEqual(judge([it])[1]["D"], "fits")

    def test_same_anomaly_is_one_fact(self):    # R10
        items = [score.from_observation({**self.obs("node_changes"), "obs_id": str(i)},
                                        {"decision": "does_not_hold_up"}) for i in range(4)]
        lab = score.from_claim(self.claim("not_human_made", "lab_tests", "no", "researcher"))
        # 0 and 1 are different anomalies until 2 reports both; 3 is another anomaly
        score.link_traces(items + [lab], {"obs:0": ["PA01"], "obs:1": ["PA02"], "obs:2": ["PA01", "PA02"],
                                          "obs:3": ["PA05"]}, {"obs:0": "node_changes"})
        self.assertEqual(len({i.fact for i in items[:3]}), 1)
        self.assertNotEqual(items[3].fact, items[0].fact)
        self.assertEqual(lab.fact, items[0].fact)
        self.assertEqual(judge(items + [lab])[0]["D"], -2.0)

    def test_unaudited_trace_and_unknown_kinds_are_pending(self):
        for it in (score.from_observation(self.obs("magnetic")), score.from_observation(self.obs("new_kind")),
                   score.from_claim(self.claim("government"))):
            self.assertEqual((it.status, it.weight), ("pending", 0.0))

    def test_q9_other_observations_wait(self):
        self.check(score.from_observation(self.obs("other")), "observation_other", "Q9", "waits", {}, 0.0)

    def test_neutral_and_waiting_observations(self):
        self.assertEqual(score.from_observation(self.obs("report_basis")).status, "neutral")
        it = score.from_observation(self.obs("time_window"))
        self.assertEqual((it.status, it.test), ("waits", "T-A1"))

    def test_named(self):    # R12
        for who in ("Jane Doe", "Mr. Keys (eyewitness)", "New York State Police", "Daily Mail", "Vigay database",
                    "Gene Lange (landowner)", "three scouts (Ruffing, Stevens, Rowan)"):
            self.assertTrue(score.named(who), who)
        for who in ("", None, "farmer", "landowner's son", "police officers", "two boys (eyewitnesses)", "rumour",
                    "ICCRA source", "Mrs. DJ (name withheld)", "a local radio station", "law enforcement"):
            self.assertFalse(score.named(who), who)

    def test_observation_reliability(self):
        r = score.observation_reliability
        self.assertEqual(r(self.obs("x", confirmed="someone")), "checked")
        self.assertEqual(r(self.obs("x", who="ICCRA source")), "unsourced")
        self.assertEqual(r(self.obs("x", who="witness (unnamed)")), "unsourced")
        self.assertEqual(r(self.obs("x", method="eyewitness report")), "reported")
        self.assertEqual(r(self.obs("x", method="")), "reported")
        self.assertEqual(r(self.obs("x", method="Geiger counter")), "documented")

    def test_maker_evidence_dated_before(self):
        it = score.from_claim(self.claim("made_by_named_team", "footage", "yes"))
        self.assertEqual((it.status, it.marks, it.strength, it.reliability, it.weight),
                         ("scored", {"A": 1, "B": -1, "D": -1}, "strong", "checked", 3.0))
        self.assertTrue(it.stake)      # a maker, but Checked: not halved

    def test_q5_people_claims(self):
        it = score.from_claim(self.claim("made_by_named_team"))                     # named maker: 0.3 halved
        self.check(it, "people_claim", "Q5", "scored", {"A": 1}, 0.15)
        self.assertEqual(score.from_claim(self.claim("hoax", stake="researcher")).weight, 0.3)
        self.assertEqual(score.from_claim(self.claim("hoax", stake="debunker")).weight, 0.15)
        self.assertEqual(score.from_claim(self.claim("hoax", stake="landowner", who="farmer")).weight, 0.1)
        self.assertEqual(score.from_claim(self.claim("made_by_named_team", "footage", "no")).rule, "people_claim")

    def test_q5_b_needs_a_press_date(self):
        it = score.from_claim(self.claim("hoax", before="no"))
        self.assertNotIn("B", it.marks)
        self.assertIn("press-coverage date", it.reason)

    def test_people_claims_at_one_formation_are_one_fact(self):    # R11
        a = score.from_claim({**self.claim("commissioned", stake="press"), "claim_id": "1"})
        b = score.from_claim({**self.claim("hoax", who="rumour", stake="unknown"), "claim_id": "2"})
        self.assertEqual(judge([a, b])[0]["A"], 0.3)

    def test_q6_made_openly(self):
        it = score.from_claim(self.claim("commissioned", before="yes", stake="researcher"))
        self.check(it, "made_openly", "Q6", "scored", {"A": 1, "B": -1, "D": -1}, 0.9)
        self.assertEqual(judge([it])[1]["A"], "unexplained")

    def test_q7_convictions_wait_for_the_record(self):
        it = score.from_claim(self.claim("hoax", "court_conviction", stake="government"))
        self.check(it, "court_conviction", "Q7", "waits", {}, 0.0)

    def test_q8_origin_claims(self):
        for kind, marks in (("natural", {"C": 1}), ("non_human", {"D": 1}), ("not_human_made", {"A": -1}),
                            ("not_natural", {"C": -1})):
            self.check(score.from_claim(self.claim(kind, stake="other")), f"{kind}_claim", "Q8", "scored", marks, 0.3)
        self.assertEqual(score.from_claim(self.claim("non_human", stake="believer_group")).weight, 0.15)

    def test_q10_neutral_claims(self):
        self.check(score.from_claim(self.claim("other")), "other_claim", "Q10", "neutral", {}, 0.0)
        c = {**self.claim("hoax", "photos", "no"), "detail": "no formation: a pasted photo"}
        self.check(score.from_claim(c), "no_formation_claim", "Q10", "neutral", {}, 0.0)

    def test_every_question_is_written_down(self):
        for q in ("Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8", "Q9", "Q10", "Q11"):
            self.assertIn(q, score.QUESTIONS)


class Holdout(unittest.TestCase):
    def test_per_item_sides(self):
        for test in ("T-D1", "T-D2", "T-M4b"):
            self.assertTrue(score.per_item_counts(test, "explore"))
            self.assertTrue(score.per_item_counts(test, "holdout"))
        for test in ("T-A1", "T-M1c", "T-M1e"):
            self.assertFalse(score.per_item_counts(test, "explore"))
            self.assertTrue(score.per_item_counts(test, "holdout"))

    def layout(self, tmp, results):
        lay = split.Layout(tmp)
        lay.analysis.mkdir(parents=True)
        reg_fields = ["test_id", "registered_at", "idea", "null_model", "alpha", "script", "script_sha256",
                      "explore_p", "explore_values"]
        res_fields = ["test_id", "run_at", "status", "p", "alpha", "below_alpha", "n_holdout", "values"]
        ledger.append(lay.registry, reg_fields, [{"test_id": t, "alpha": 0.05} for t, _, _ in results])
        ledger.append(lay.results, res_fields, [{"test_id": t, "status": "ok", "p": p, "values": json.dumps(v)}
                                                for t, p, v in results])
        return lay

    def test_confirmed_needs_bh_and_effect(self):
        with tempfile.TemporaryDirectory() as tmp:
            lay = self.layout(Path(tmp), [("H0005", 0.001, {"meets_effect": 0, "n": 50}),
                                          ("H0008", 0.0001, {"meets_effect": 1, "n": 2}),
                                          ("H0009", 0.04, {"meets_effect": 1, "n": 2}),
                                          ("H0001", 0.9, {"ratio": 1.0})])
            # H0009: p 0.04 is below 0.05 but above BH's 0.05 * 3/4; H0005: real but too small to matter
            self.assertEqual([t for t, _ in score.confirmed_results(lay)], ["H0008"])

    def test_every_registered_test_is_known(self):
        """A registered test missing from RESULTS would stop scoring as soon as it has a holdout result."""
        registered = {r["test_id"] for r in ledger.read(split.Layout().registry)}
        self.assertLessEqual(registered, set(score.RESULTS))

    def test_unknown_test_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            lay = self.layout(Path(tmp), [("H0099", 0.5, {})])
            with self.assertRaises(KeyError):
                score.confirmed_results(lay)

    def test_confirmed_result_needs_its_members(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            lay = self.layout(tmp, [("H0008", 0.0001, {"meets_effect": 1, "n": 2})])
            idx, rev = tmp / "index", tmp / "review"
            idx.mkdir()
            rev.mkdir()
            write(idx / "formations.csv", ["id"], [["F1"], ["F2"], ["F3"]])
            write(idx / "observations.csv", ["obs_id", "formation_id", "kind", "negated", "reported_by", "method",
                                             "confirmed_by"], [["1", "F1", "construction_mark", "0", "Jo", "visual", ""]])
            write(idx / "claims.csv", ["claim_id", "formation_id", "claim"], [])
            members = tmp / "members.csv"
            write(members, score.MEMBER_FIELDS, [])
            with self.assertRaises(KeyError):
                score.collect(idx, rev, members, lay)
            write(members, score.MEMBER_FIELDS, [["H0008", "F2", "g", "holdout"], ["H0008", "F3", "g3", "holdout"]])
            items, formations = score.collect(idx, rev, members, lay)
            result = score.score_all(items, formations)
            self.assertEqual(result["F1"][1]["A"], 1.2)
            self.assertEqual(result["F2"][1]["M2"], 1.0)
            self.assertEqual(result["F2"][2]["A"], "unexplained (no evidence)")
            self.assertEqual(result["F1"][2]["A"], "unexplained")

            # written, then loaded into the schema, exports the same rows
            scores_path, items_path = tmp / "scores.csv", tmp / "items.csv"
            score.write(items, result, "2026-12-21", scores_path, items_path)
            conn = sqlite3.connect(":memory:")
            conn.executescript((ROOT / "src" / "db" / "schema.sql").read_text())
            conn.executemany("INSERT INTO formations (id) VALUES (?)", [(f,) for f in ("F1", "F2")])
            self.assertEqual(score.load(conn, scores_path), (18, 9))
            row = conn.execute("SELECT score, verdict, supporting FROM hypothesis_scores "
                               "WHERE formation_id = 'F2' AND hypothesis = 'M2'").fetchone()
            self.assertEqual(row[:2], (1.0, "not settled"))
            self.assertEqual(json.loads(row[2])[0]["item"], "H0008")


class Committed(unittest.TestCase):
    def test_committed_scores_match_the_inputs(self):
        """data/index/hypothesis_scores.csv is what score.py gives from the committed tables (rerun `score.py run`)."""
        items, formations = score.collect()
        rows = score.score_rows(score.score_all(items, formations), "-")
        with score.SCORES.open(newline="") as f:
            committed = [r[:-1] for r in list(csv.reader(f))[1:]]
        self.assertEqual(committed, [[str(x) for x in r[:-1]] for r in rows])


def write(path, fields, rows):
    with Path(path).open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(fields)
        w.writerows(rows)


if __name__ == "__main__":
    unittest.main()
