# Flattened crop that shines unevenly (2 January 2027)

Flattened crop shines by the way it was laid, so one disc can be bright on two sides and dull on the other two. The tracer's level between the crops is read inside the
ring only, and then parts bright flattened crop from dull, calling the dull standing. `light-on-laid-crop-2026-12.md` found this, and a mend for it failed three checks: with the one low
level it used, the blurred edges of bright crop were drawn too wide, thin rings worst.

## The mend

`shine_level` and `shine_map` in `src/geometry/vectorise.py`.

- **Which crop is which** is asked of the low level, set from the field round the ring as in the earlier rule.
- **Where the edge lies** is asked of the crop beside it: within 3 px of an edge, crop is flattened only where it is half way or more from the standing crop to the flattened crop
  within about 1 m, bright or dull. Further in nothing is dropped, so bright strands do not cut up the duller crop between them.

It is used only where the map's own level lies 0.70 or more of the way from the field's crop to the middle of the flattened crop, the low level calls at most 6% of the field flattened, the low level is itself at most 0.4 of the way, and at least 2% of the
flattened crop 3 px or more from any edge is called standing by the map (added after the check, below).
Otherwise nothing changes. Where it was used is kept in the trace's `info["level_from_shine"]`. It never looks at the design.

## A fault in the test photos

`light_bench.py` made standing crop inside a flattened disc shine too (272 m2 of it in `standing_islands`), and a hair round every edge. Only flattened crop shines now.
The glare figures of the three checks in the earlier note were made with that fault; the other photos are not touched by it.

## How the limits were chosen

On photos of the earlier checks (seeds 440 and 443-448), made again, and on 49 real ones, with the rule let loose at 0.6 of the way and 15% of the field. All the large harm was on `hard` photos where
the low level still called about a tenth of the field flattened; on every photo it clearly helped that was 6% or less. On the real photos it is used on five, none of the 17 accepted (the nearest is at 0.67).
The limit of 0.4 was added last, for one seed of rough photos (443), where the rule did as much harm as good; it also leaves out CC-1995-GB-0017, too poor with the rule or without.

With these limits, on the same photos (so this describes them and proves nothing): glare 0.731 -> 0.913 mean overlap, used on 36 of 48 and better on all 36; used on one of 20 hard photos
(0.524 -> 0.890), one of 12 rough, and none of 20 typical.

## The check: marks set before it is run

Seeds 462-465, never used, once: `light_bench.py keys --lit 462-464 --rough 462-465 --hard 462-463 --typical 462`. Each photo is traced with and without the rule.

1. Mean overlap rises by at least 0.05 on the glare photos, and does not fall on the slant photos.
2. Where the rule is used on those, overlap is better by over 0.01 on at least 80% of photos, worse by over 0.05 on at most 10%, and worse by over 0.1 on none.
3. Shapes found and edges found: no fewer in all, on glare and on slant.
4. Line on nothing falls by at least 25% on the glare photos.
5. On the rough, hard and typical photos: mean overlap falls by no more than 0.001, and shapes and edges found are no fewer, on each of the three.

**If it is missed, the rule is not put in without James's word.**

## The check passed

Run once, on the code of `d313213`: 132 photos, none failed to run. Per photo: `data/benchmark/shine-check-2027-01-02.csv`. All five marks are met.

| | glare (24) | slant (24) | rough (24) | hard (40) | typical (20) |
|---|---|---|---|---|---|
| Rule used on | 14 | 10 | 1 | 1 | 0 |
| 1, 5. Mean overlap | 0.787 -> 0.937 | 0.802 -> 0.900 | 0.838 -> 0.837 | 0.862 -> 0.867 | 0.938 -> 0.938 |
| 3, 5. Shapes found | 87 -> 113 | 90 -> 110 | 130 -> 131 | 256 -> 256 | 141 -> 141 |
| 3, 5. Edges found | 216 -> 261 | 220 -> 253 | 249 -> 251 | 406 -> 406 | 219 -> 219 |
| Line on nothing, m | 1,108 -> 787 | 1,408 -> 620 | 420 -> 432 | 359 -> 336 | 20 -> 20 |

Mark 2: better on all 24 where used, by 0.08 or more. Mark 4: -29%. The one rough photo it was used on lost 0.017 (`departing_edges.rough.462`), 0.0007 on the mean of the 24.
Line along wheel tracks rose on the glare photos, 79 -> 118 m. Seeds 462-465 are used.

The glare is made by one formula, its strength measured on real photos that failed. So the check says the rule mends shine of that kind, not how often real photos have it.

## One condition added after the check

The full tests then showed a fault the check had not. In `test_thin_crop.py`, a very clean photo of thin lines with no shine at all, the rule was used (0.73 of the way, a low level at 0.04) and **closed a real gap
in a thin ring**: blurred edges of thin lines had passed for dull flattened crop. So dull crop must now be seen well inside a flattened area, where blur does not reach. On that photo 0.5% of it is dull; on every photo
the rule helped, 3.9% or more (38 synthetic ones and 5 real).

The condition can only stop the rule being used. All 26 uses in the check still pass it (least 4.5%, the rough photo; otherwise 10% or more), so the figures above are also those of the final code. The limit was chosen knowing
the photos used to build the rule, and no fresh photo of thin lines without shine has tested it beyond those of the check.

## The real formations

| | |
|---|---|
| Not usable before, now drafts | CC-1996-GB-0001 (with false bars near the middle), CC-2020-GB-0037 (a plain disc) |
| Drafts shown, better with it | CC-2012-GB-0039, CC-2015-GB-0025, CC-2023-GB-0008: redrawn but not replaced, for James to decide |
| Not used | the 17 accepted traces, and every other draft asked |

Judged by eye beside the photos. Flattened crop that looks exactly like standing crop where it is dullest cannot be told by any level: that part stays missing. Nor does this touch crops of one
colour throughout, as CC-2017-GB-0033.

All 1,021 tests were run on the final code: none fails, 2 are skipped.
