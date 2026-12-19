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
