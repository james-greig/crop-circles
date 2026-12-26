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

## Out of scope (`scope.csv`)

Records an archive lists as a formation that are not one, loaded into the
`scope` table (`verdict = not_crop_formation`). They stay in the index;
analyses leave them out by joining on `scope`. The rule and the `kind` values
are in [data-model.md](../../docs/data-model.md#scope).

On 2026-12-24 all 5,531 formations were screened: page text by keyword, with
hits read in context, and up to two photos each of the 3,675 with photos, by
eye. Candidates were then checked against their full text and more photos.

| Kind | Records |
|---|---|
| `not_in_plants` | 26 |
| `no_formation_pictured` | 17 |
| `commentary_page` | 4 |
| `mistaken_report` | 3 |

What this could not see: an odd photo beyond the first two of a record, and
anything wrong with a record that has no photo and no cached page.

**Left in, for James to decide:**

| Formation | Question |
|---|---|
| `CC-2006-GB-0028` Little Frith | The source titles it "NOT a Crop Circle": a design in wheat beside a sculpture show. It is a mark in a crop |
| `CC-2013-GB-0009` Silbury Hill | The only photo is a close-up of barley ears |
| `CC-1994-GB-0014` Kent | The whole entry reads "Not necessarily a formation" |
| `CC-2001-US-0001` Churchville | Joins an ice ring (Vigay) with flattened patches (ICCRA); needs splitting, then the ice ring marked |
| `CC-1996-US-0016` Delta | Ring in "nearly bare, dry soil", crop "Dirt & Weeds" |
| `CC-1974-US-0003` Meeker County | Circles in pasture amid melted snow |
| `CC-2000-MY-0001` Kampung Gobek | Y-shaped depression in a marsh |
| `CC-1965-US-0001`, `CC-1965-US-0004`, `CC-1969-CA-0002` | Scorched or marked ground; plants not mentioned |
| `CC-1991-US-0012`, `CC-2000-CA-0001`, `CC-2001-US-0002`, `CC-2001-US-0015`, `CC-2004-US-0004`, `CC-2004-US-0026` | Discoloured rings in grass that the source says are, or may be, fungus rings |
| `CC-1847-US-0001` | A Native American legend, not a dated report |

## Dated claims and press reports

`dated_claims.csv` holds origin claims collected after the first review, and
`press_reports.csv` holds dated press reports. Both follow the rules in
[docs/evidence-collection.md](../../docs/evidence-collection.md), one row per
claim or report, each with its own `source_url`. `src/ingest/evidence.py` loads
them and stops the build on a row that breaks the rules. Claims load after
those in `decisions.csv`, so earlier claim ids stay the same. Edit a row to
correct it. `tests/test_evidence.py` checks both files.

## Encoded-content candidates (`encoded_candidates.csv`)

Formations whose design has the shape of something that could carry content: a
grid, a ring of cells or a diagram. They were found on the exploration side by
the rules in [docs/encoded-content.md](../../docs/encoded-content.md), and what came out is in
[docs/notes/encoded-content-candidates.md](../../docs/notes/encoded-content-candidates.md).
One row per formation and kind.

| Column | Meaning |
|---|---|
| `kind`, `diagram_type` | `grid`, `ring`, `diagram` (`orbits`, `stars`, `phases`, `other`), or `other` for a design that is only on the list because a source claims it holds something |
| `cells`, `cells_how` | How many cells or marks, and whether they were counted or estimated. Empty when they could not be |
| `repeats` | For grids and rings: `yes` when the pattern repeats or mirrors itself, as decoration does |
| `certainty` | `clear` or `doubtful`: whether the design fits the rules, not whether it means anything |
| `photo`, `photo_url`, `picture` | How well the best cached picture can be read, where it is, and whether it is a photo or a drawing |
| `found_by` | `photo`, `words` or `both` |
| `t_m1e` | Marked for the sky test, from the shape alone |
| `claimed_reading`, `claimed_by`, `claim_url` | What somebody else says it means. Not checked |

Nothing here is loaded into the index. `tests/test_encoded.py` checks the file.
