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

No flattened piece is ever left out. Where each one was and its size are kept in the trace's `info["shades_dropped"]`. The rule looks at the photo only, never at the design.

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
