# Candidates for encoded content (2026-12-25)

The list T-M1c, T-M1e and T-D1 need: 217 rows for 211 formations in
[`data/review/encoded_candidates.csv`](../../data/review/encoded_candidates.csv),
found by the rules in [encoded-content.md](../encoded-content.md). A row says a
design has a certain shape. It does not say it means anything.

Nothing was decoded, no test was run and no sky position was looked up.
`data/index/encoded_content.csv` is still empty.

## How many each test would have

Exploration side only. One formation can have two rows. "Split groups" are the
units the holdout was drawn by.

| Test | Rows | Formations | Split groups | Clearly fit the rules | Readable picture | Both |
|---|---|---|---|---|---|---|
| T-M1c, grids | 35 | 35 | 32 | 16 | 25 | 11 |
| T-M1c, rings | 46 | 46 | 45 | 13 | 39 | 13 |
| **T-M1c in all** | **81** | **81** | **77** | **29** | **64** | **24** |
| T-M1e, orbits | 26 | 26 | 26 | 14 | 21 | 13 |
| T-M1e, scattered marks | 56 | 56 | 55 | 12 | 39 | 11 |
| T-M1e, phases | 17 | 17 | 17 | 6 | 16 | 6 |
| **T-M1e in all** | **99** | **97** | **96** | **32** | **76** | **30** |
| **T-D1** (all grids, rings and diagrams) | **206** | **200** | **193** | **64** | **159** | **57** |

- **None of these can count for T-M1c or T-M1e.** Only holdout items do. These
  are for working out how to read a design and which ones qualify. T-D1 may
  use both sides.
- 24 of the pictures used are drawings, somebody's reading of the design: 5 in
  T-M1c and 15 in T-M1e. With photos alone, 59 and 61 rows are readable.
- 18 grids and rings repeat or mirror themselves (`repeats = yes`), so they look
  like decoration. They stay in because the frozen test does not leave them out.
- "Readable" is a judgement from the cached picture by eye. Nobody has tried to
  read the cells yet.
- 24 rows are noted as showing the same design as another row. Some are likely
  the same event recorded twice, so the counts will fall when the duplicate
  review lands.
- 11 more rows are claims only (kind `other`): a source says the design holds a
  text, number, code or date, but it is not a grid, ring or diagram. They
  are in no test.

## How the search went

- **Photos.** The exploration side has 3,979 formations, 2,673 of them with a
  cached photo. 2,607 are in scope with a usable one and were all looked at, as
  thumbnails first. 231 formations were then looked at full size.
- **Words.** 5,108 cached pages and records gave 1,444 sentences from 1,209
  formations. Most are map references. The photo list was committed first
  (`687b8dc`). The words added 13 rows, and 12 rows were found both ways.
- **What it misses.** One sheet in eight was read twice. Of 32 listed formations
  on those sheets, both readers flagged 28 and only one flagged 4, so
  a single reading misses about 1 in 15. The word search
  also turned up one design the photo search had passed over
  (`CC-2001-GB-0067`). Formations without a cached photo, about a third, can
  only be found by words.
- **Well-known cases.** The search found Chilbolton 2001 (`CC-2001-GB-0091`,
  `-0092`, `-0147`, and two more records, `-0178` and `-0180`), Crabwood 2002
  (`CC-2002-GB-0086`) and Barbury Castle 2008 (`CC-2008-GB-0006`). It did not
  find three other records of Barbury Castle 2008 in
  [prior-work.md](../prior-work.md): `CC-2008-GB-0083` has no cached photo, and
  `-0122` and `-0214` are no longer in the index. By rule 4 they were not added.

## Things to know before using it

- **The T-M1e marks are not fully blind.** They were made from the shape alone and
  before any page was read. But some cached pictures are other people's
  slides, with planet names or dates on them, and these were seen during the
  photo search. The rows say so where it was noticed.
- **A few pictures show other formations**, for example in slides that compare
  designs. Some of those may be in the holdout. Nothing about them was written
  down or used, and no holdout page, photo record or file was opened.
- **Claims are not checked.** 38 rows carry one, in our words, with who made it
  and where. 17 come from slides, not pages. More claims are likely to
  exist on pages about several formations, which were not read (rule 3).
- **Doubtful rows are the majority** (151 of 217). Rule 17 puts doubt in, not out.
  Scattered marks are the weakest group: many are loose groups of
  circles that look like a map only if one wants them to.
- Some designs hold plain writing or sign-like marks but fit no kind, and no source
  claims a content. They are not listed.

## What is left

1. **The holdout has to be searched by the same rules** before T-M1c or T-M1e
   can have any scored item. That needs James Greig's go-ahead and a seal-log
   entry first. The rules should not change after that.
2. James reviews this list, above all rule 7 (cells must differ), which
   leaves out the most designs.
3. When the duplicate review is merged, rows whose formation ids have merged
   need updating.
4. Reading the cells, twice and independently, is a later step.
