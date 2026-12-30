# Outlines that leave the real edge (29 December 2026)

The note `false-lines-2026-12.md` (branch `geometry/false-lines`) put most of the false line that is left on outlines that "wobble off a real edge and come back". James asked
for that to be mended.

## What it really is

114 used rough photos (seeds 147-165), traced by main's tracer (`vectorise.py` as at `05eeecd`). Outlines have 1,241 m of line that shows on nothing.
**1,063 m of it (86%) is off in the crop map already**; making the outline simpler adds only 179 m. In close-ups it is three things:

- **Shades.** Flattened crop lies in patches of different brightness. Where a patch is dark enough, the map calls it standing, and an island is drawn in
  crop that is all flattened. The worst photos are mostly this.
- **Notches** where such a patch meets a real edge.
- **Crop that is truly ragged**, more than 0.3 m from the design. The outline is right to follow it.

This mends the first only. The older rule for specks (`_midway`) misses these: it is for pieces under 5 m2, and compares a piece with the crop near it,
which in a broad shade is shaded too.

## The mend

`only_shade` in `src/geometry/vectorise.py`. A **standing** piece (or standing hole in a flattened one) is left out when all three hold:

1. The step in colour across its edge is under half of the photo's own step between its two crops.
2. Its colour lies between the two crops', 25% to 75% of the way.
3. It is no more uneven inside than 1.25 times the flattened crop within 3 m of it.

No flattened piece is ever left out. Where each one was and its size are kept in the trace's `info["shades_dropped"]` (where there is a tidied layer too, those of the measured layer). The rule looks at the photo only, never at the design.

**The third test came from a real formation.** Without it, all 16 striped standing cells of CC-2021-GB-0017's tidied drawing went: rows of standing crop between flattened ones,
which average to a shade. They are 1.5 to 2 times as uneven as the crop round them. **No synthetic design has such cells, so the benchmark did not and cannot show this.**

The tidied layer does not use the rule: averaging over the symmetry blurs every step.

## On photos already seen (the limits were chosen on them)

| | before | after |
|---|---|---|
| 114 rough: line on nothing, m | 1,915 | 1,733 |
| 114 rough: shapes found, of 1,450 | 706 | 706 |
| 44 hard: line on nothing, m | 573 | 532 |
| 44 hard: shapes found, of 330 | 254 | 254 |

All 51 pieces that the first two tests alone picked out were at least 74% flattened crop in the field.

## The check: marks set before it is run

Seeds 231-249, never used, once: `shade_bench.py keys --seeds 231-249 --hard 231-233 --typical 231`. Each photo is traced with and without the rule.

1. Line on nothing on the rough photos falls by at least 5%.
2. Of the pieces left out, at least 95% are at least 70% flattened crop in the field.
3. Shapes found and edges found: no fewer on the rough, hard or typical photos.
4. Line on the design falls by no more than 0.5% on any of the three.
5. Line on nothing: no more on the hard or typical photos.

## The result

Run once, on the code of `f8571d2`: 194 photos, none failed. **All five marks are met.** Per photo: `data/benchmark/shades-check-2026-12-29.csv`.

| | rough (114) | hard (60) | typical (20) |
|---|---|---|---|
| 1, 5. Line on nothing, m | 1,866 -> 1,711 (-8.3%) | 388 -> 388 | 0.5 -> 0.5 |
| 3. Shapes found | 686 -> 686 of 1,450 | 391 -> 391 of 489 | 139 -> 139 of 163 |
| 3. Edges found | 1,240 -> 1,240 of 2,756 | 610 -> 610 of 765 | 215 -> 215 of 255 |
| 4. Line on the design, m | 77,111 -> 77,097 (-0.02%) | 35,899 -> 35,927 | 11,878 -> 11,878 |
| 2. Pieces left out / at least 70% flattened | 34 / 34 | 2 / 2 | 0 |

The gain is real but **small and lumped**: the rule acts on 12 photos of the 194, and 119 m of the 155 m comes from three photos of one design (the flower).
No more shapes are found because of it, and 1,711 m of line on nothing is left.

Afterwards, a report and not a check: the 14 harder designs, hard and typical photos of seed 231, come out the same in every shape.

## The 17 real formations

Fourteen come out the same as main's in both layers, the striped cells of CC-2021-GB-0017 among them. On three the measured layer changes:

| | left out | seen in the photo |
|---|---|---|
| CC-2020-GB-0023 | 3 pieces, 5.2, 7.4 and 8.3 m2 | shadow across the flattened outer ring |
| CC-2020-GB-0024 | 2 pieces, 1.0 and 2.8 m2 | darker flattened crop along a wheel track |
| CC-2021-GB-0010 | 1 piece, 1.2 m2 | a wheel track through flattened crop |

The site shows the tidied layer where there is one, so only **CC-2020-GB-0023**, which has none, would look different (width 65.73 -> 65.82 m).
No saved trace was replaced.

## Changed after the check

The record of what was left out was lost on formations with a tidied layer: the saved record is the tidied trace's. `revectorise` now carries it over, with a test.
Shapes are not touched: five formations traced before and after it are the same.

## Left as it is

Notches where a shade meets a real edge, and truly ragged crop. Not tested together with the false-trails branch
(`claude/optimistic-archimedes-2vaub1`), which changes the same file: the two merge without conflict, but must be tested before the second is merged.
Seeds 231-249 are used.

## Tested again with the main of 31 December

Main gained parts outside the ring, missed wheel tracks, sure sizes and curved paths (`4ec7b14`) after the check, so the two were tested together before merging.
These photos had been seen: a report, not a second check.

- The 12 photos where the rule acted and 16 of the others: the same 36 pieces left out, line on nothing on the rough ones 713 -> 558 m, no shape or edge lost.
- The 17 formations: as above, the rule acts on the same three.
- The ten new drafts, never tried before: it acts on four. CC-2020-GB-0009 (2 pieces), CC-2020-GB-0011 (2) and CC-2023-GB-0019 (3) lose false patches in crop the
  photo shows flattened. CC-2020-GB-0016 loses 2 in its measured layer only; one of them is a corner of a diamond of small standing tufts, which the rest of the
  drawing already shows as flattened: the tufts are too fine for the tracer, with the rule or without. No width changes.
- All 996 tests run, none fails, 2 skipped.
