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
