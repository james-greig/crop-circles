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
