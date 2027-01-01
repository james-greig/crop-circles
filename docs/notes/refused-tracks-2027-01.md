# Wheel tracks a person marked and the finder still refused (January 2027)

Code: `src/geometry/wheeltracks.py` (version 4), `src/geometry/rectify.py` (`camera_correction`), `src/geometry/camera.py` (`NoCamera`).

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
