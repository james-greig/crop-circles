# A finer centre for the tidied layer (2026-12-27)

`symmetry-rule-2026-12.md`, part 2, found why the tidied layer fits the true design less well than the measured one: mostly because the
centre is found only to the nearest 10 cm. James asked for the cure to be built. This is it.

## What was fixed before any result

This section was committed before any photo of the check was made.

**The change.** `finer_centre` in `src/geometry/vectorise.py`. The search for the centre, the symmetry order and the mirror line are all settled exactly as
before. Only then, if an order was taken, is the centre followed on in steps of 5, 2 and 1 cm to where that order's turns match best. It may move
15 cm at most.

**Why the order is settled first.** On the photos already used for part 2 (seeds 1 and 2) I tried it the other way round, with the order chosen again
about the finer centre. Copies match a little better there, so scores rise. `five_round_a_bar` has no symmetry, but its score went from just under 0.40 to
0.41, and it would have been tidied as 5-fold. The mark of 0.4 was set without the finer centre. So the finer centre is not allowed
to decide whether there is a symmetry, only where it turns. In those trials it cut the middle error of the centre from 6.6 cm to under 1 cm on
clean and typical photos. On hard photos the old centre was already within about 1 cm, by luck of where the photos are framed, and the new one was no better.

**The fair test.** All the benchmark's photos are framed alike, so the true centre always falls at nearly the same place between the 10 cm steps:
a bad place on clean photos, a lucky one on hard ones. Real photos fall anywhere. So in this check the search starts from a place moved by chance, up to 15 cm
each way, the same for the old and the new tracer.

**The runs.** Whole pipeline, clean, typical and hard photos, seed 5, which none of this work has used. 59 designs: every one that turns or is laid out to turn, without
the "twins" (small changes of a few designs), and the two with no symmetry that have been read as having one. The old and the new tidied layer are drawn from
the same photo on the same machine (`src/benchmark/finer_centre_bench.py`).

**The marks.** All must hold. "Shortfall" is how far the tidied layer's overlap with the true design lies below the measured layer's, over
designs with a true symmetry read rightly.

1. **The centre is right.** Within 2 cm of the true one on at least 95% of clean photos, and of typical photos.
2. **The shortfall goes.** On clean and on typical photos the middle shortfall is at most 0.010, and the mean is lower than before by at least 0.010.
3. **Hard photos are no worse** in mean shortfall.
4. **Hardly any drawing gets worse.** Of all runs with a tidied layer, at most 5% are clearly worse (overlap lower by over 0.005, over 1 m² more invented, or a shape
   lost), at least five times as many are clearly better, and none is lower by over 0.02 in overlap.
5. **Nothing else changes.** No order and no mirror line changes, and the measured layer is identical on a sample of photos.

A missed mark stays a miss.
