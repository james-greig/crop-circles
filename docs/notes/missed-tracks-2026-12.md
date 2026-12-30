# Wheel tracks the finder missed (December 2026)

Code: `src/geometry/wheeltracks.py` (version 2). Benchmark: `src/benchmark/track_bench.py`, with its new "-close" photos.
Seeds 280-289 were used to build this, 290-309 for the one check.

## What was wrong

In a trial of ten new formations, three had clear tractor tracks that the finder missed: CC-2020-GB-0009 (one of two
tramlines found), CC-2020-GB-0016 (none) and CC-2021-GB-0009 (one of three).

**The finder reads nothing inside the outer ring, and on these photos the ring nearly fills the picture.** It leaves out the
ring enlarged by 8%, because the design has straight lines of its own. A tramline through the formation is then only two
short stubs, one at each side. A line was scored only if at least 14% of the photo's longer side (168 px here) could be read:

| Tramline | Could be read outside | Needed | In the photo |
|---|---|---|---|
| CC-2020-GB-0009, the lower one | 162 px | 168 px | 1,123 px |
| CC-2021-GB-0009, the middle one | 124 px | 168 px | 910 px |
| CC-2020-GB-0016, the lower one | 24 px | 171 px | 1,192 px |

So the tracks were not judged too faint. They were never looked at. A mark made by hand did not help, as a mark only said
which way the tramlines run.

The third tramline of CC-2021-GB-0009 was lost as a result. It has plenty outside the ring, but with one tramline found the
finder could not tell how the lines draw together with distance, and followed it in a slightly wrong direction.

CC-2020-GB-0016 has a second trouble, which is in the photo. The two tracks of its *upper* tramline do not look alike: one is a broad dark
strip, the other a pale line with a shadow along it. Taken as a pair they are 36.5 px apart, where the lower tramline's tracks are
31.6 px apart (31.5 read by eye). That tramline is still refused, and rightly: it would have made the formation too small.

## The mend

1. A line too short to be scored outside is now looked for along its whole length, the formation included. That only says where
   to look. Both its tracks must also stand out in the crop outside the ring, where there is no design, one gauge apart. It is then
   **measured only outside**, like every other tramline.
2. Where a person marked a tramline and next to nothing of it lies outside, the mark is taken as the word that it is one, and
   its tracks are measured inside as well. Where they lie still comes from the photo. The record says so (`crossing`).
3. On a photo where 1 or 2 found something, the two tracks of every pair must look alike (`alike`, at least 0.6). On every
   other photo nothing changes at all.

## Pass marks for the one check (written before it was run)

Old finder and new on the very same photos, seeds 290-309.

1. `track_bench.py`, whole photos (ring_6_discs and star, typical and hard): no fewer tramlines right in all, in either condition.
2. No more stray tramlines (not on a true one: over a quarter of a gauge off), in any condition, close photos included.
3. Close photos: more tramlines found on a true one than before, typical and hard.
4. Close photos: the size error no worse than before, in the middle and at worst (0.1 percentage points allowed).
5. `camera_bench.py` (three designs, three conditions): the size error no worse in the middle in any condition (0.05 points allowed).
6. The 17 formations with accepted traces and the other seven of the ten: no tramline found now is lost.

## Result of the check (30 December 2026, run once)

| Photos (40 each) | Tramlines right, before → now | On a true one | Stray | Size error, middle | Worst |
|---|---|---|---|---|---|
| Typical, whole | 190 → 190 | 190 → 190 | 0 → 0 | 0.05% → 0.05% | 0.15% → 0.15% |
| Hard, whole | 326 → 326 | 326 → 326 | 0 → 0 | 0.07% → 0.07% | 0.33% → 0.33% |
| Typical, cut close | 92 → 108 | 94 → 110 | 10 → 6 | 0.29% → 0.22% | 11.8% → **26.1%** |
| Hard, cut close | 102 → 116 | 110 → 129 | 6 → 6 | 0.69% → 0.64% | 11.2% → 8.9% |

"On a true one" also counts those with some stretch over 1.5 px off; on hard close photos there are more of these than before
(8 → 13). The two designs share their tramlines, so the photos are 20 independent ones of each kind rather than 40.

Marks 1, 2, 3, 5 and 6 are met. **Mark 4 is missed**, on typical close photos, and stays a miss: the worst size error went from 11.8% to
26.1% (seed 290, both designs). There the old finder had kept a false tramline, a whole gauge off, and came out 2.2% wrong by
luck, with a stated error of 1.2%. The new one refuses it, has one tramline left and says 160%. The middle and the worst on hard
photos are better.

`camera_bench.py`, 180 photos: the same number of tramlines on every photo; the size error changed on 13, by at most 0.02 points.

Real photos: all 124 tramlines found before (over 27 formations, with and without marks) are still found. Tramlines were added on eight formations; by eye every
one lies on tracks that can be seen. Nothing in `data/geometry` was changed. Corrections made again now would give these sizes across the marked ring:

| Formation | Tramlines | Size, m | Stated error |
|---|---|---|---|
| CC-2020-GB-0009 | 1 → 2 | 61.7 → 54.2 | 109% → 0.4% |
| CC-2020-GB-0016, with its hand marks | 0 → 1 | none → 66.0 | none → 23% |
| CC-2021-GB-0009 | 1 → 3 | 70.2 → 64.8 | 98% → 0.2% |
| CC-2020-GB-0005 (accepted) | 2 → 3 | 64.6 → 63.4 | 0.2% → 1.5% |
| CC-2020-GB-0024 (accepted) | 4 → 5 | 73.7 → 74.4 | 1.1% → 1.6% |
| CC-2021-GB-0002 | 4 → 6 | 79.6 → 79.8 | 0.9% → 0.8% |
| CC-2021-GB-0004 (accepted) | 3 → 4 | 65.4 → 64.0 | 2.3% → 0.7% |
| CC-2021-GB-0014 (accepted), without its marks | 3 → 3 | 60.6 → 61.0 | 1.1% → 1.2% |
| CC-2021-GB-0017 (accepted) | 3 → 4 | 81.2 → 81.3 | 1.3% → 2.2% |
| CC-2022-GB-0012 (accepted) | 3 → 3 | 69.8 → 69.6 | 1.9% → 1.6% |

Both columns are this code's, before and after; saved corrections are older and can differ. The stated errors leave out the
wheel gauge itself (1.9 m assumed), which adds a few per cent to any size. With only two tramlines the stated error is known to be too small: CC-2020-GB-0005
moved by 1.9% when its third was found.

All 941 tests were run: none fails, 2 are skipped.

## Still missed

- CC-2020-GB-0016: without hand marks nothing is found. With them, one of two, so its size is rough. Its upper tramline cannot
  be measured this way, as its two tracks look different.
- Tramlines that only cross a corner of the photo, as on CC-2021-GB-0009, are still too short to be scored.
- On photos cut close a true tramline can still be missed, or lie up to a few px off at one end.

## Not certain

- `ALIKE = 0.6` was set after seeing the 27 real photos and seeds 280-289. The added pairs score 0.63 or more; the false one on
  CC-2020-GB-0016 scores 0.53. CC-2020-GB-0009's second tramline, at 0.63, is close to the limit.
- That a mark lets the finder read inside the ring is seen to work on one real photo and one drawn test only.

## Designs with parts outside the ring (checked after the merge, 30 December 2026)

The finder takes the crop outside the main ring to be bare. The `trial` set's six designs with parts out there, and its two
with light or changing tracks, seeds 260-262, typical and hard, each photo cut close round the ring (9% of its width left)
and looser (35%): 96 photos, version 1 (main at `061bfcd`) against version 2. No marks were set beforehand.

| | Version 1 | Version 2 |
|---|---|---|
| Tramlines right | 147 | 150 |
| Stray | 20 | 18 |
| No size | 7 | 8 |
| Size over 3% wrong | 32 | 29 |
| ... with a stated error under 3% | 6 | 5 |

So version 2 is no worse there; the two differ on 11 of the 96 photos. One new fault: `changing_tracks`, hard, seed 262, looser cut, went from 1.3% wrong with a stated error of 148% to 54% wrong
with a stated error of 1.3%.

**Both versions can be badly wrong and say they are sure** (5 of 96 photos here: 4.6, 5.1, 25, 39 and 54% wrong, stated
0.5-1.3%). In each a pair of lines that is not one tramline's two tracks was taken for one, or a track was followed off its
line. The stated error does not know of that. Mostly mended since: `sure-sizes-2026-12.md`.
