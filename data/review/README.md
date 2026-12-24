# Review queue

`candidates.csv` lists possible observations and origin claims that
`src/ingest/observe.py` found in cached report text (ICCRA report pages;
Vigay's descriptions, odd effects and notes) by keyword. Keywords miss and
mislead (one matched "not mechanically made by people" as a maker claim),
so each candidate is reviewed before anything reaches the tables.
`decisions.csv` holds the review; `src/db/build.py` loads its confirmed
rows into `observations` and `claims` (`src/ingest/review.py`).

| Column | Meaning |
|---|---|
| `table`, `kind` | Where it would go and as what (see [docs/data-model.md](../../docs/data-model.md)) |
| `cue` | The words that matched. Sentences stay in the cache, to keep archive prose out of the repo |
| `negated` | `yes` when the sentence negates the cue ("no tracks leading into the circle"): a reported absence, also evidence |
| `sentence_no` | Which sentence of the source text, for finding it in the cache |
| `status` | `confirmed`, `rejected` or `duplicate`, from `decisions.csv`; `unreviewed` for anything new |

Only 4 confirmed time windows came out of the review, so the darkness test
(T-A1) will need another source for "the field was empty the day before".

## Review (2026-12-20)

All 707 candidates were reviewed by Claude (claude-opus-5.5) at James
Greig's request, reading each sentence in the cache with its neighbours:

| Decision | Rows | Notes |
|---|---|---|
| Confirmed | 597 | 481 observations, 116 claims (5 candidates held a second fact, e.g. a time window, and gave two rows) |
| Rejected | 71 | Source credit lines, design descriptions ("compass points"), general remarks, statements about other formations |
| Duplicate | 44 | The same fact matched by two cues |

The 269 "eyewitness report only" notes are confirmed as `report_basis`
rows: they say a report had no field investigation, which bears on how
much it can weigh. In `decisions.csv`:

- `detail`, `who`, `method` and the claim fields are short notes in our own
  words; no archive prose is stored.
- `negated = 1` marks something looked for and not found ("no footprints").
- Claims gained two kinds: `not_human_made` and `not_natural`, for sources
  saying a formation was not made by people, or not by weather.
- Two pairs of ICCRA pages carry identical text (Butte, NE 1996 and
  Waverly, NE 1997; Chicora, PA 1990 and Linfield, PA 1992). Their
  candidates are rejected, since the text cannot be tied to one formation.

The review is a model's reading, not an investigator's. Any row can be
changed by editing `decisions.csv` and rebuilding; a spot check of a sample
by a person is worth doing before the claims are scored.

```bash
python3 -I src/ingest/observe.py   # refresh candidates; keeps decisions
python3 src/db/build.py            # loads confirmed decisions
```

## Sent back by scoring (2026-12-24)

Three confirmed rows need a second decision (Q9 and Q10 in the
[change log](../../docs/hypotheses.md#change-log)). Until then the two
observations wait and the claim is neutral:

| Row | What it says | To decide |
|---|---|---|
| Observation 30, `CC-1964-US-0005` | three 6-inch holes evenly spaced around a centre hole | Is this a `construction_mark`? |
| Observation 156, `CC-1989-US-0001` | investigators tried and failed to make a similar circle in the same grass | Neither `construction_mark` nor `time_window` describes it, so it may need a kind of its own |
| Claim 44, `CC-1998-US-0012` | no formation existed: a newspaper pasted a UK photo onto a local farm | Should the formation leave the index? |

## Physical evidence audit (T-D2, 2026-12-21)

Two tables audit every physical-trace observation against T-D2's frozen
criterion: reproduced by an investigator with no stake, and absent in known
man-made formations tested the same way
([docs/hypotheses.md](../../docs/hypotheses.md#who-or-what-made-it-ae)). The
result and how the criterion was read are in
[docs/analysis.md](../../docs/analysis.md#t-d2-do-physical-anomalies-hold-up).

`physical_claims.csv` has one row per anomaly claim (PA01–PA11, e.g. node
elongation, magnetic particles):

| Column | Meaning |
|---|---|
| `items_explore`, `items_holdout` | Anomaly items citing the claim, by split |
| `measured_by`, `measurer_stake` | Who measured it, and whether they have a stake in the result |
| `reproduced_without_stake`, `reproduction_evidence` | The first condition, and why |
| `tested_on_man_made`, `man_made_evidence` | The second condition, and why |
| `decision`, `reason` | `holds_up` only if both conditions are met |
| `sources` | Papers and pages relied on, `;`-separated, saying which papers were read and which were not |

`physical_evidence.csv` has one row per observation (120: the six trace
kinds plus four `other` rows that report a physical trace):

| Column | Meaning |
|---|---|
| `split` | The formation's side of the sealed split, from `data/analysis/split.csv` |
| `item_type` | `anomaly` (something reported as found), `absence` (looked for, not found), `no_result` (samples taken, no result given) |
| `claim_ids` | The claims an anomaly item reports, `;`-separated |
| `measured_by`, `measurer_stake`, `stake_note` | Who made this measurement and their stake (`yes`, `no`, `unknown`) |
| `reproduced_here` | Whether anyone repeated this measurement at this formation |
| `decision` | `does_not_hold_up`, `holds_up`, `not_an_anomaly` or `no_result`. An item holds up only if its claim does |
| `note` | Anything specific to the item |

The audit also added four rows to `decisions.csv` for findings the keyword
cues missed (West Palm Beach FL 1952; Limerick PA 1992). Their `cue_kind`
is the kind itself, since no cue matched. They are appended at the end of
the file, not sorted, so that existing observation IDs stay the same. It
also corrected the detail of one row (New Park PA 2004).

On 2026-12-24 the claims were checked against the published papers. Rows whose
text changed carry that date; no decision changed.

No archive prose is stored; `source_url` leads to the page. Like the review
above, this is a model's reading: edit a row to change a decision.
`tests/test_physical_evidence.py` checks that every trace observation has a
row and that the rows agree with `observations.csv` and `split.csv`.

## Dated claims and press reports

`dated_claims.csv` holds origin claims collected after the first review, and
`press_reports.csv` holds dated press reports. Both follow the rules in
[docs/evidence-collection.md](../../docs/evidence-collection.md), one row per
claim or report, each with its own `source_url`. `src/ingest/evidence.py` loads
them and stops the build on a row that breaks the rules. Claims load after
those in `decisions.csv`, so earlier claim ids stay the same. Edit a row to
correct it. `tests/test_evidence.py` checks both files.
