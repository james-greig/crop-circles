# Wheel tracks a person marked and the finder still refused (January 2027)

Code: `src/geometry/wheeltracks.py` (version 4), `src/geometry/rectify.py` (`camera_correction`), `src/geometry/camera.py` (`NoCamera`).

## What was wrong

On several photos a person sees tractor tracks plainly, marks them, and the finder still refuses them. Twelve formations with marks were looked at.

1. **The tracks were never looked at.** The finder reads the whole field in one direction, within 7.5 degrees, and scores a line only if enough of it lies outside the formation. In a photo taken low, tramlines
   run tens of degrees apart (CC-2016-GB-0013: 58). A tramline through the formation has short ends only (CC-2016-GB-0009, CC-2017-GB-0033), however strong they are.
2. **A mark did not help**, as it only said which way the tramlines run.
3. **One false pair found without a mark spoiled the rest**: the gauges then disagreed and the camera was refused.
4. A fit could shrink to no size at all, and the program crashed (CC-2018-GB-0012).

## The mend

1. A mark with no tramline found at it is looked along by itself, in its own direction. The tracks must stand out more than elsewhere (6.5 against 5), be the clearest lines there and look alike. The pair may not
   cross another tramline, nor be wider or narrower than the marked ones on both sides of it allow. Where two pairs of different widths show equally well, neither is used. Where the tracks lie still comes from the photo.
2. Where the gauges of all tramlines disagree, those a person marked are tried alone, and the record says so.
3. A fit with no size is refused with its reason.

Nothing changes on a photo without marks.

## Pass marks for the one check (written before it was run)

40 synthetic photos, seeds 452-461, not used before: the star (even seeds) and ring_6_discs (odd), each typical, hard and low (tilted 50 degrees)
cut close round the ring, and low whole. Every true tramline is marked roughly (each end up to 6 px of 1,200 off), and a second run adds a false mark half way
between each two neighbours. The code of main (`03ab1e3`) against the new on the same photos.

1. More of the marked tramlines found right than before.
2. No more stray tramlines than before, and at most 1 in 100 false marks taken for a tramline.
3. Sizes *wrong and sure* (over 3% wrong and by more than three stated errors): no more than before.
4. The size error in the middle no worse by over 0.1 percentage points, and no photo that was within 3% now outside it.
5. No crash.
6. Real photos: every saved correction's tramlines found again exactly as before where none was added, and every one added lies on tracks that can be seen.

## Result of the check (1 January 2027)

| 40 photos, 152 marked tramlines | Before | Now |
|---|---|---|
| Tramlines found right | 131 | 140 |
| Stray tramlines | 4 | 5 |
| False marks taken for a tramline (of 112) | 0 | 0 |
| Size error, middle | 0.13% | 0.12% |
| Size error, worst | 3.3% | 1.4% |
| Sizes over 3% wrong | 2 | 0 |
| Wrong and sure | 0 | 0 |
| Crashes | 1 | 0 |

Marks 1, 3, 4 and 5 are met. **Mark 2 is missed as counted, 5 stray tramlines against 4**: the extra one is on the photo where the old code crashed, so nothing was counted for it there. One of the 140 right ones is from that photo too.

**Mark 6 was missed at first, and the code was changed after the check.** A guard against the crash had moved one tramline of CC-2021-GB-0004 very slightly, and a faint pair a third too narrow was added on
CC-2020-GB-0014. Both were mended (the rule about the marked tramlines on both sides came from this), and everything was run again on the same photos, with the same totals on the synthetic ones. So the last rule
has not had a check on photos it had not seen. Now 19 of the 20 saved corrections give exactly the same tramlines, and CC-2021-GB-0007 gains one that lies on tracks that can be seen.

On real photos, 175 marks put on purpose where no tramline was marked: none is accepted. (With the limit at 5 it was 6 of 157, which is why it is 6.5: it was set on these photos.)

## What it does for the twelve

| Formation | Tramlines used | Marked circle across | Stated error |
|---|---|---|---|
| CC-2016-GB-0009 | 2 -> 3 | 89.6 -> 52.2 m | 82% -> 6.5% |
| CC-2017-GB-0033 | 1 -> 2 | 27.0 -> 24.2 m | 133% -> 2.5% |
| CC-2017-GB-0019 | 2 -> 3 | 6.7 m, the same | 2.1% -> 1.5% |
| CC-2018-GB-0012 | crash -> 2 | 94.1 m | 14%: rough |

Still no trusted size: CC-2016-GB-0013 and CC-2020-GB-0033 (the gauges disagree, and it says so), CC-1995-GB-0013 and CC-2013-GB-0026 (no pair clear enough), CC-2023-GB-0024 (two pairs, 398%; the marks themselves are off the tracks).
CC-1998-GB-0051 gains nothing: its other pairs are too faint, and letting them in let false marks in too. CC-2015-GB-0013 and CC-2020-GB-0037 are unchanged. CC-2026-GB-0001 was looked at without marks only, and has none.

Also tried: leaving out the whole outlined design rather than the marked circle. It brought no true tramline and one false one, so it is not in.

All 1,015 tests were run on the final code: none fails, 2 are skipped. No saved correction, trace or drawing was changed.

## The two traced (2 January 2027)

The two that gained a usable size were traced by main 6e21f2d on the same marks; both sizes came out as in the table above.

- **CC-2016-GB-0009: a draft, with faults, shown as measured.** Evening out took the six-fold design for two-fold (score 0.48) and made the middle disc oval; the marked ring is round to 0.3% after the
  correction, so the correction is not the cause. Most of the thin outer ring and three of the six thin outer arcs are missing, so the width of the drawing (45.9 m) is less than the ring's 52.2 m.
- **CC-2017-GB-0033: not usable, not saved.** Nine scraps are drawn, mostly shadow along the edges of the laid crop; the floor itself, nearly the colour of the standing crop, is missed.
  The causes are read by eye, not tested. Its path also runs off the top of the photo.
