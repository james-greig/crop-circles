# Do smaller photos trace well enough? (31 December 2026)

New formations have been traced only from overhead photos of 800 px or more on the shorter side. Among the exploration formations not yet drawn, by their largest
overhead photo:

| Shorter side, px | Formations |
|---|---|
| 800 or more | 16 |
| 700-799 | 18 |
| 600-699 | 41 |
| 500-599 | 134 |
| 400-499 | 100 |
| under 400 | 49 |

## The test

The photos already traced (the accepted formations and the drafts) are shrunk to 750, 650, 550 and 450 px on the shorter side, saved again as JPEG (quality 85), then
corrected with the same marks, scaled, and traced by main 4ec7b14. The control is the photo at full size, saved again in the same way. Each trace is laid over the saved
drawing of its formation in the photo's own pixels, so that a wrong size does not count as a wrong shape, and sizes are compared on their own.

The saved drawings were made by this tracer from the same photos at full size. So the test tells what shrinking loses, not how true a drawing is.

## The marks, set before the run

A size passes if, over the formations whose control works:

1. overlap with the saved drawing falls by no more than 0.03 in the middle (median), measured layer;
2. no more than 1 formation in 10 loses over 0.10 of overlap;
3. a size in metres comes out for at least 85% of those that have one at full size;
4. the size across is within 1% of the control's in the middle, and within 5% for at least 85%.

A real small photo may be worse than a shrunk one: older, softer, more compressed. A size that passes is worth a trial on real ones, no more.

## First run: at JPEG quality 85

26 formations have a working control (CC-2020-GB-0016's gives no size).

| Shorter side | Overlap lost, middle | Lose over 0.10 | A size comes out | Size within 5% | Marks |
|---|---|---|---|---|---|
| 750 | 0.00 | 0 of 26 | 26 of 26 | 25 of 26 | all met |
| 650 | 0.01 | 3 of 26 | 25 of 26 | 23 of 25 | **2 missed** (3 formations, 2.6 allowed) |
| 550 | 0.02 | 1 of 26 | 26 of 26 | 19 of 26 | **4 missed** |
| 450 | 0.03 | 3 of 26 | 26 of 26 | 22 of 26 | **1 and 2 missed** |

**Compression did harm of its own.** Two controls, at full size and only saved again, are far worse than the saved drawing (CC-2021-GB-0017 overlaps it by 0.60, CC-2020-GB-0009
by 0.64); traced from the original files they overlap it by 0.93 and 1.00. The originals are saved almost without loss (quality about 99, full colour).
So are the real smaller photos: of the 193 best overhead photos of 500 to 799 px, the middle one is at quality 99, one is at 85 or under and seven have halved colour.
The first run was therefore harsher than the real photos are, and its controls are no fair measure.

## Second run: at the photos' own quality

Decided after seeing the first, for that reason; the same marks. Shrunk to 750, 650 and 550 px and saved at quality 99 with full colour. The control is the original file.

All 27 controls work.

| Shorter side | Overlap lost, middle | Lose over 0.10 | A size comes out | Size off, middle | Size within 5% |
|---|---|---|---|---|---|
| 750 | 0.06 | 8 of 27 | 27 of 27 | 0.3% | 26 of 27 |
| 650 | 0.05 | 8 of 27 | 26 of 27 | 0.3% | 25 of 26 |
| 550 | 0.06 | 8 of 27 | 27 of 27 | 0.6% | 24 of 27 |

**Marks 1 and 2 are missed at every size; 3 and 4 are met at every size.**

**Marks 1 and 2 were badly set.** The saved drawing is what the tracer makes of the very file the control reads, its mistakes included, so the control overlaps it by 1.00
in the middle and any other version of the photo loses. That the loss is the same at 750 px as at 550 says that it is not size that costs it. (This was read from the
result, after the run; it does not turn a miss into a pass.)

Fourteen formations, most of the largest losses among them, were laid beside their photos, eight at 650 px and eight at 550 (two at both):

- **better than the saved drawing from the smaller photo**: CC-2020-GB-0009 (ring, discs and circle whole), CC-2023-GB-0003 (petals curved, at 650), CC-2020-GB-0021 (all thin
  arcs found, at 550), CC-2021-GB-0017 (right-hand disc whole, at 550);
- **worse**: CC-2020-GB-0030 (petals broken at 650; at 550 standing and flattened crop are taken for each other), CC-2021-GB-0009 (spiral arms half lost at 650), CC-2020-GB-0020
  at 550 (a few false lines), CC-2022-GB-0012 at 550 (ragged edge), CC-2020-GB-0011 at 650 (a false curve);
- the others about the same.

## What follows

- Real photos of 600 to 799 px are worth a trial. Sizes hold; bold shapes hold; designs of thin lines may break.
- Fine crop texture at full size seems to do harm that shrinking takes away. Tracing from a somewhat smaller copy may better some full-size drawings. Not tested as such.
- Ordinary JPEG compression (quality 85) can wreck a trace. It matters for sources that compress.
- At 550 px one formation in 27 came out inside out. Nothing in the record warned of it.

## Ten real ones

Ten of the 59 were chosen by eye before any was traced, for a mix of bold, thin and finely patterned designs, 600 to 761 px, from 1997 to 2026.
**Nine give a usable drawing**, now drafts on the site with their faults noted. CC-2015-GB-0008 has no fault that was seen; CC-2026-GB-0013 and CC-2023-GB-0013 are close to their photos.

**One fails: CC-1997-GB-0125.** The finder took one tramline of five, and the correction made from it is badly wrong (the ring 9.7 m across). The five marked by hand
gave nothing more ("no pair of wheel tracks found at this mark"). Its stated error, 789%, says that it cannot be used. It is not published.

Faults that came up more than once:

- the tidied drawing leaves out parts that the measured layer has: a whole ring in CC-2023-GB-0023, most of the thin paths in CC-2024-GB-0007;
- tractor tracks are drawn as design where they run through or beside it (CC-2013-GB-0029, CC-2017-GB-0006, the measured layer of CC-2024-GB-0007);
- the sizes of two are uncertain by 10 to 14%, and say so.

So photos of 600 px and more can be used: 49 of the 59 are left. The 134 of 500 to 599 px have not been tried.
