# Mirror lines a design does not have (2026-12-27)

`symmetry-rule-2026-12.md`, part 2, found that the tidied layer gives some designs a mirror line they do not have. Their copies are then averaged with their own mirror
images, and a shape that leans comes out bent. This breaks the project's rule: it adds a symmetry that is not there. James asked for it to be mended.

## The cause

A mirror line was judged by one score for the whole disc. If the ring and the large discs of a design have a mirror line, the score is high, even
when the blades between them all lean one way. The blades are a small part of the area, so they are outvoted.

## What was fixed before any result

This section was committed before any photo of the check was made.

**The change** (`mirror_denied` and `true_mirror` in `src/geometry/vectorise.py`). A mirror line must still score 0.6. Then it is put to a second test:

1. The map is averaged over the design's turns alone. Damage is in one copy, so it is outvoted. A lean is in every copy, so it stays.
2. The average is compared with its own mirror image. If the mirror line is real, the two are the same.
3. The line is refused if one patch of 1 m² or more is surely flattened in one and surely standing in the other. "Surely" means three quarters of the turns agree.
   Differences under 0.3 m wide are left out, as those are edges a little out of place.

A refused line is recorded with the size of the patch (`mirror_refused`). The turns are still used. A ring with an order of its own is put to the same test.
The order, the centre and the measured layer are not touched.

**What the numbers rest on.** 335 photos already used on this branch (seeds 1 to 4). Of the 224 with a mirror line, the largest patch for any true line was 0.55 m². The smallest for a false
line on a design whose order was right was 3.5 m². The limit of 1 m² lies between, and small changes to the other settings do not close the gap. I first tried the
cure suggested earlier, a mirror score of at least 0.8 of the turns' score. It cannot tell all of them apart: on hard photos true and false lines overlap.

**What the trial showed.** On nine photos of seed 1 where a false line was refused, eight drawings are better, on clean photos from 0.88 to 0.98 of overlap up to over 0.99. One is worse: `two_horns` on
a hard photo, 0.94 to 0.91. My reading, not tested: with only two copies, the mirror images also helped to average damage away. So on hard photos some designs may lose
overlap when a false symmetry is taken out. I still think it should go, as a false symmetry is a false finding. So marks 3 and 4 treat hard photos apart. That was
decided from this trial, before the check.

**The runs** (`src/benchmark/mirror_bench.py`), whole pipeline, both ways from the same photo on the same machine, 153 photos:

- 14 new designs, on clean, typical and hard photos, seeds 8 and 9. Seven lean but have large parts that do not. Five have real mirror lines. Two lean so little that
  it may not be seen (`six_blades_4_degrees`, `eight_with_a_speck`): these are reported and are not part of mark 1.
- 69 older designs, seed 8, each on one kind of photo taken in turn. These are to show harm, if there is any.

**The marks.**

1. **False lines go.** Of the seven leaning designs, where the order is read rightly, none keeps a mirror line on clean and typical photos, and at most 1 in 10 on hard ones.
2. **True lines stay.** No design that has a mirror line, with its order read rightly, loses one it was given before.
3. **Clean and typical photos.** More drawings are clearly better than clearly worse (overlap by over 0.005, over 1 m² of invented area, or a shape lost). At most 2% are clearly
   worse, and none is lower by over 0.02 in overlap.
4. **Hard photos.** More are clearly better than clearly worse. Every one that is worse is listed.
5. **Nothing else changes.** No order changes, no design loses its tidied layer, and the measured layer is identical on a sample of photos.

If the old way gives false lines to fewer than three of the seven leaning designs, the check says little about the cure, and this note will say so. A missed mark stays a miss.
