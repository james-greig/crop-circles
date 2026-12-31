# Light on flattened crop (31 December 2026, 1 January 2027)

**Outcome: the cause is confirmed for most of the failures. The whole mend failed its three checks, the last by one photo. Its half for light that changes across
the field never did harm in them, and that half alone was put in the tracer at James's word (last section). It has not passed a check of its own.**

The second batch of new drawings (`second-batch-2026-12.md`) left eight traces too poor to show. By eye the cause was light: flattened crop read as
standing, or standing as flattened. This tests that, and mends part of it.

## What it really is

The tracer parts the crop inside the main ring into two, by Otsu's level, and calls the lower part standing. The crop round the ring, which is standing crop
whatever the design does, was not asked. On 49 real photos (the 17 accepted, the drafts and the eight) that field shows three things:

- **The level parts light flattened crop from dark** where nearly all is flattened, or its brightness varies widely. The level then lies 0.75 or more of the
  way from the field's crop to the flattened crop: CC-1995-GB-0017, CC-1996-GB-0001, CC-1996-GB-0003, CC-2020-GB-0037, and three drafts already shown.
- **The light changes across the field**: over a third of the field itself reads as flattened. CC-2026-GB-0012 and CC-2026-GB-0020.
- **Neither.** On CC-2015-GB-0032 (blocks of colour left by JPEG) and CC-2019-GB-0020 (crops too alike) the cause is something else, not mended here.

## The mend

`field_level` in `src/geometry/vectorise.py`. The field from 1.08 to 1.35 ring radii gives the standing crop's middle, its spread, and a plane of light across it.
The light is evened out, and the level put where the two crops, each with its own spread, are equally likely. It is used **only where the field shows
the map to be wrong**: over 20% of the field called flattened, and at most a third of that left afterwards; or the level 0.7 or more of the way to the flattened crop.
Otherwise nothing changes. Where it was used is kept in the trace's `info["level_from_field"]`. It never looks at the design.

It is used on 9 of the 49 real photos, and on none of the 17 accepted ones. The limits were chosen on these photos, so that is no proof.

## The synthetic photos

`src/benchmark/light_bench.py`. A first try, with light that brightens every colour alike, did not show the fault: the tracer's colour mix cancels it. So the
light is changed along the colour that parts the crops, by amounts measured on the failed photos: **glare** (flattened crop shines by the way it was laid) and
**slant** (light changing across crops that look alike).

On photos used to choose the limits (seeds 1-3, 24 of each; rough photos of seeds 41-43): glare 0.776 -> 0.903 mean overlap with the true design,
slant 0.775 -> 0.869 (before the limit on what is left was loosened from 5% of the field to a third, which mends five more, 0.709 -> 0.905); not used on any of the 18 rough photos.

## The check: marks set before it is run

Seeds 440-442, never used, once: `light_bench.py keys --lit 440-442 --rough 440-442 --hard 440 --typical 440`. Each photo is traced with and without the rule.

1. Mean overlap rises by at least 0.05 on the glare photos, and on the slant photos.
2. Where the rule is used on those, overlap is better by over 0.01 on at least 80% of photos, and worse by over 0.05 on none.
3. Shapes found and edges found: no fewer in all, on glare and on slant.
4. Line on nothing falls by at least 25%, glare and slant together.
5. On the rough, hard and typical photos: mean overlap falls by no more than 0.001, and shapes and edges found are no fewer, on each of the three.

## The first check failed

Run once, on the code of `a5e9372`: 106 photos, one failed. Per photo: `data/benchmark/light-check-1-2026-12-31.csv`. **Marks 2 and 5 are missed.**

| | glare (24) | slant (23) | rough (18) | hard (20) | typical (20) |
|---|---|---|---|---|---|
| Rule used on | 14 | 16 | 0 | 1 | 6 |
| 1, 5. Mean overlap | 0.676 -> 0.810 | 0.727 -> 0.928 | 0.849 -> 0.849 | 0.875 -> 0.882 | **0.952 -> 0.936** |
| 3, 5. Shapes found | 55 -> 74 | 86 -> 104 | 117 -> 117 | 132 -> 132 | 139 -> 139 |
| 3, 5. Edges found | 152 -> 191 | 208 -> 241 | 216 -> 216 | 205 -> 205 | 215 -> 215 |
| Line on nothing, m | 1,808 -> 1,232 | 3,011 -> 340 | 321 -> 321 | 62 -> 43 | 1 -> 27 |

Mark 2: better by over 0.01 on 29 of the 30 where used, but **worse by 0.063 on one** (`concentric_rings.glare.440`). Mark 4 is met (-67%).

On all six typical photos where it was used it did harm. The cause is the **wheel tracks**: in the colour mix they are as pale as flattened crop. Counted as flattened, they
made that crop look duller than it is, so a sound level was judged too high, and the new one was put so low that the tracks filled in.

## The second version

Crop within 1.7 m of a marked tramline's middle is left out of everything the rule reads. On real photos it is now used on 8 of the 49 (CC-1996-GB-0003, which it did not
help, is no longer one), and still on none of the 17 accepted. The photo that failed had met an older fault, before the rule is reached: a path with no width
(`to_design` in `trace.py`), mended.

On the same photos, now used: glare 0.676 -> 0.861, slant 0.715 -> 0.917; not used on any of the 20 typical ones.

**A weakness left**: thin rings under glare are drawn too wide. `concentric_rings` loses 0.069 and 0.065 of overlap on two of three seeds, though more of its rings are found
(1 -> 3 and 0 -> 2). A level kept from going under 0.3 or 0.4 of the way was tried on five photos: the rings gain 0.04 to 0.06, the whole disc loses 0.17 to 0.22. Not taken.

## The second check: marks set before it is run

Seeds 443-445, never used, once: `light_bench.py keys --lit 443-445 --rough 443-445 --hard 443 --typical 443-444` (twice as many typical photos, where the first version failed).

Marks 1, 3, 4 and 5 as in the first check. **Mark 2 is looser than before, because of the weakness above, which was known when it was set:** where the rule is
used on glare and slant, overlap is better by over 0.01 on at least 80% of photos, worse by over 0.05 on at most 10%, and worse by over 0.1 on none.

## The second check failed

Run once, on the code of `8b0c25a`: 126 photos, none failed to run. Per photo: `data/benchmark/light-check-2-2026-12-31.csv`. Marks 1 to 4 are met; **mark 5 is missed on hard and rough photos.**

| | glare (24) | slant (24) | rough (18) | hard (20) | typical (40) |
|---|---|---|---|---|---|
| Rule used on | 15 | 7 | 4 | 4 | 2 |
| 1, 5. Mean overlap | 0.793 -> 0.931 | 0.811 -> 0.880 | **0.811 -> 0.802** | **0.850 -> 0.833** | 0.949 -> 0.953 |
| 3, 5. Shapes found | 88 -> 109 | 102 -> 112 | 87 -> 89 | **124 -> 118** | 281 -> 281 |
| 3, 5. Edges found | 211 -> 256 | 252 -> 264 | 170 -> 171 | **200 -> 189** | 437 -> 437 |
| Line on nothing, m | 1,245 -> 187 | 1,908 -> 1,189 | **572 -> 794** | **156 -> 387** | 31 -> 7 |

Mark 2: better on all 22 where used, worse on none. Mark 4: -56%.

## The third version

All 14 uses because the light changes did good, on this check's photos and the first's. The harm on hard and rough photos is all in uses because the level is too near flattened
crop, at 0.72 to 0.82 of the way; on three of the photos a tenth of the field was still called flattened afterwards. So that reason now needs 0.84 (was 0.7), and at most 6% of the field left
(was 10%, or twice what the map had). On all these photos, worked out from the saved results: rough and hard are no longer made worse, and glare still goes from 0.735 to about 0.85.
On real photos it is used on 7 of the 49 (CC-2015-GB-0025 is no longer one), none of them accepted.

**The limits are fitted to the photos of two failed checks**, and CC-2020-GB-0037 and CC-1995-GB-0017 lie only just past the new one (0.85). `light_bench.py` can say how often it helps
on photos like these, not that 0.84 is the right place on real ones.

## The third check: marks set before it is run

Seeds 446-451, never used, once: `light_bench.py keys --lit 446-448 --rough 446-451 --hard 446-447 --typical 446` (twice as many rough and hard photos).
Marks as in the second check. **It is the last: if it is missed, the rule is not put in.**

## The third check failed, narrowly: the rule is not put in

Run once, on the code of `44e06d5`: 144 photos, none failed to run. Per photo: `data/benchmark/light-check-3-2026-12-31.csv`. **Mark 2 is missed by one photo**; the others are met.

| | glare (24) | slant (24) | rough (36) | hard (40) | typical (20) |
|---|---|---|---|---|---|
| Rule used on | 10 | 15 | 0 | 1 | 0 |
| 1, 5. Mean overlap | 0.709 -> 0.780 | 0.673 -> 0.886 | 0.830 -> 0.830 | 0.878 -> 0.882 | 0.954 -> 0.954 |
| 3, 5. Shapes found | 56 -> 73 | 83 -> 108 | 228 -> 228 | 266 -> 267 | 141 -> 141 |
| 3, 5. Edges found | 158 -> 188 | 211 -> 258 | 406 -> 406 | 416 -> 417 | 219 -> 219 |

Mark 2: better on 23 of the 25 where used (92%), worse by over 0.05 on one (4%), but that one, `concentric_rings.glare.448`, by **0.119** (0.712 -> 0.593; no more than 0.1 was allowed).
It is the known weakness: thin rings under glare drawn too wide. Mark 4: -64%.

The whole rule was not put in; commit `44e06d5` holds it.

## The two reasons apart

Worked out after the checks, so chosen by looking at them; not a check of its own:

| Uses, all photos | Light changes across the field | Level too near flattened crop |
|---|---|---|
| First check | 11 better, 0 worse | 19 better, 7 worse |
| Second | 2 better, 0 worse | 23 better, 6 worse |
| Third | 12 better, 0 worse | 12 better, 2 worse |

The first reason, with the limits it had in the second and third checks, never did harm on their fresh photos (14 uses). All the harm is the second's.

## The real formations, by eye, with the rule

| | |
|---|---|
| Too poor before, usable with it | CC-2026-GB-0012 (light changes); CC-1996-GB-0001 and CC-2020-GB-0037 (level too near flattened crop) |
| Drafts shown now, better with it | CC-2023-GB-0008, slightly CC-2012-GB-0039 (level) |
| Still too poor | CC-1995-GB-0017 (level), CC-2026-GB-0020 (light) |
| Not helped, or not used | CC-1996-GB-0003, CC-2015-GB-0032, CC-2019-GB-0020 |

These were drawn with the second version, which treats them all the same way as the third: they differ only in when the rule is used. None was saved in the repository or shown then.

Seeds 440-451 are used.

## What was put in: the half for light that changes across the field

On 1 January 2027 James, shown the two reasons apart, said "Put that half in". `field_level` now does something only where over 20% of the field is called flattened and its own level
leaves at most a third of that. Everything about the level being too near flattened crop is out, with its limits 0.84 and 6%.

**This half was chosen after seeing all three checks, so the figures below describe it; they do not prove it.** Worked out from the saved results of the three checks, counting only its uses (in
the first check they were made by the first version, before wheel tracks were left out):

| Slant photos | First check (23) | Second (24) | Third (24) |
|---|---|---|---|
| Used on | 11 | 2 | 12 |
| Mean overlap | 0.727 -> 0.859 | 0.811 -> 0.825 | 0.673 -> 0.822 |
| Shapes found | 86 -> 96 | 102 -> 105 | 83 -> 105 |
| Line on nothing, m | 3,011 -> 1,285 | 1,908 -> 1,767 | 4,048 -> 1,739 |

Better on all 25, by 0.05 to 0.60 of overlap. It is used on none of the 72 glare photos and none of the 232 rough, hard and typical ones: those are as before, so **light that shines unevenly on
flattened crop is still not mended**, and slanting light is mended less often than by the whole rule (0.822, not 0.886, in the third check).

Of the 49 real photos it is used on two, CC-2026-GB-0012 and CC-2026-GB-0020, and on none of the 17 accepted. CC-2026-GB-0012 is now a draft, with its thin rings partly drawn
and curved tractor tracks drawn as design; CC-2026-GB-0020 is still too poor. CC-1996-GB-0001 and CC-2020-GB-0037 needed the other half and stay out.
