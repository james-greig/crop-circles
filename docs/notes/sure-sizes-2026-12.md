# Sizes that were wrong and stated as sure (December 2026)

Code: `src/geometry/wheeltracks.py` (version 3), `src/geometry/camera.py` (version 2).

## What was wrong

Every size comes from the distance between a tractor's two wheel tracks. On photos cut close round the ring about 1 in 20 synthetic ones gave a size 5 to 54% wrong with a
stated error of about 1% (`missed-tracks-2026-12.md`). 136 synthetic photos already used (seeds 260-262 and 280-299) were looked at again, with the 27 real ones. There are three causes:

1. **A pair of lines that is not one tramline's two tracks.** The errors of 20% and more. The two lines look nothing alike: the finder already measured that (`alike`), but acted on it only where a
   tramline had been found through the formation. Most of these pairs score 0.15 or less; nearly all true ones 0.6 or more.
2. **Two tramlines cannot check each other.** The fit has just enough free numbers to make any two gauges equal: it takes up a wrong one as perspective. So the fit is perfect,
   and the stated error counts only how sharply the tracks are placed. The errors of 2 to 9% are of this kind: a true pair, seen for a short stretch, measured a few per cent too wide or narrow.
   With three or more tramlines the stated error held: all 56 such photos were within twice of it.
3. **Nobody asked whether a camera could take the photo so.** A tilted camera squeezes the ring and draws the tramlines together, both by one tilt. A false pair breaks that link.

## The mend

1. `UNLIKE = 0.25`: a pair whose two tracks look less alike than this is refused on every photo. (It is not 0.6 everywhere: a real tramline on CC-2020-GB-0022, one track pale and one dark, scores 0.38.)
2. `GAUGE_OFF = 0.02`: with only two tramlines, each one's gauge is allowed to be 2% off, and what that does to the size is added to the stated error.
3. `impossible`: the fit is made once more, held to a camera that can be, and the distance between the two sizes is added to the stated error. With two tramlines, so is half of what their gauges still disagree by under that camera. Over 5%, the notes say so.

The size itself is not changed by 2 or 3. Only a refused pair changes it. A single tramline's size stays as it was, with its very wide stated error.

## Pass marks for the one check (written before it was run)

Seeds 380-392, not used before: the `trial` set's eight designs with parts outside the ring or with light or changing tracks (380-382, typical and hard, cut close with 9% and with 35% left), and ring_6_discs (383-392, typical
and hard, 9%): 116 photos. The finder and the camera of main (`1b3d344`) against the new ones on the very same photos.

1. Sizes *wrong and sure* (over 3% wrong, and by more than three stated errors): fewer than before, and at most 1 of the photos.
2. Two tramlines: at least 85% of the photos within twice the stated error.
3. Three tramlines or more: at least 95% within twice of it, and the stated error in the middle at most 1.25 times what it was.
4. Of the pairs that lie on a true tramline's tracks with the gauge within 3%, at most 1 in 100 refused.
5. Where no pair is refused the size is the same as before, to 0.01%.
6. The 27 real photos: no tramline refused that lies on tracks that can be seen.

## Result of the check (30 December 2026, run once, on `574d013`)

116 photos, none failed. **Mark 1 is missed: 2 photos are still wrong and sure, and 1 was allowed. The other five are met.**

| | Before | Now |
|---|---|---|
| Wrong and sure (over 3% wrong and by more than three stated errors) | 16 | **2** |
| Two tramlines: within twice the stated error | 17 of 36 (47%) | 28 of 32 (88%) |
| ... stated error in the middle | 0.5% | 2.0% |
| Three or more: within twice the stated error | 47 of 50 (94%) | 46 of 47 (98%) |
| ... stated error in the middle | 0.45% | 0.45% |
| ... worst size error | 49% | 3.3% |
| Good pairs (gauge within 3%) | 205 | 205 |
| Pairs off the tracks and over 3% out in gauge | 19 | 8 |
| No size at all | 8 | 9 |

- Where no pair was refused the size is exactly the same.
- On the 27 real photos no tramline is refused, so no size changes. The stated error goes from 0.4-0.8% to about 2% on the three with two tramlines (CC-2020-GB-0009, 0022, 0023), and
  from 1.3% to 26% on CC-2023-GB-0019: there three tramlines were found, one was left out as odd, and the two left make a camera that cannot be. Each two of the three give 64 to 67 m across the ring, so its size is
  probably not far wrong; the stated error is too wide rather than too small. With three or more tramlines it rises by at most 0.3 points.

**The two that remain**: `changing_tracks` typical 380 (18% wrong, 1.9% stated) and `outer_discs` hard 380 (16%, 4.8%). In both one of two tramlines is out by 10 to 24% in gauge, its tracks look half alike (0.40 and 0.55),
and the camera it makes happens to be a possible one. A stricter likeness would catch both, but also refuse the real tramline on CC-2020-GB-0022 (0.38). Nothing was changed after the check.

**This makes the stated error honest, not the size better.** 33 of the 116 sizes are still over 3% wrong (34 before); nearly all now say so. With a single tramline the stated error (about 100%) is far
wider than the real one (8% in the middle, 26% at worst). On the used photos a fit held to a possible camera came closer in most of those cases; that is not built.

All 974 tests were run on the checked code: none fails, 2 are skipped.
