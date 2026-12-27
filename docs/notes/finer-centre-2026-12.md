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

## Results

All 177 photos gave a trace, and 163 of them got a tidied layer. **Four marks are kept and one is missed.** The miss stays a miss.

| Mark | Kept? | Result |
|---|---|---|
| 1. The centre is right | Yes | Within 1 cm on all 40 clean and all 40 typical photos |
| 2. The shortfall goes | Yes | Middle: 0.020 to 0.000 (clean), 0.021 to 0.003 (typical). Mean: 0.029 to 0.011, and 0.031 to 0.017 |
| 3. Hard photos are no worse | Yes | Mean 0.001 before, -0.003 now (the tidied layer is a little better than the measured one) |
| 4. Hardly any drawing gets worse | **No** | 14 of 163 clearly worse (9%; 5% allowed), 108 clearly better. Two are lower by over 0.02; none was allowed |
| 5. Nothing else changes | Yes | No order or mirror line changed in the 163. The measured layer is identical on all 49 sampled photos |

The middle error of the centre fell from 3.7 to 0.5 cm on clean photos, from 3.8 to 0.5 cm on typical ones and from 4.0 to 1.2 cm on hard ones. On hard photos
it is not always right: 29 of 35 are within 2 cm (7 before), and the worst is 7 cm off, as before.

| Photos | Better | Same | Worse |
|---|---|---|---|
| Clean | 46 | 7 | 3 |
| Typical | 45 | 8 | 3 |
| Hard | 17 | 26 | 8 |

## The drawings that got worse

- **`four_thin`, typical: overlap 0.88 to 0.81.** The new centre is the better one (0.2 cm off, 3.4 cm before). But four thin bars, half a metre wide, are drawn
  as polygons with a doubled corner, which have no area, so they vanish. This is a fault in how an averaged thin bar is turned into a shape. It is older than this
  change: the code without the finer centre does it too, on one of 49 sampled photos (`three_and_four`). The overlap score shows the loss, but the count
  of lost shapes does not. It is not mended here.
- **`three_in_six`, hard: overlap 0.83 to 0.80.** The centre moved the wrong way, from 1.8 to 3.0 cm off, and two false arcs appeared (11 m² of invented area).
  Damage hides some of the copies there, and I think that is what pulls the centre, but I did not test it.
- **The other twelve** change by less than 0.02 in overlap. Five of them are better on one measure and worse on another. In most, a little more false area is drawn.

So hard photos gain least and lose most often: 17 better against 8 worse.

## What I suggest

*Since then: James kept the finer centre, and the thin bars are mended (`thin-bars-2026-12.md`).*

Keep the finer centre: it makes 108 drawings better and 14 worse, and the usual loss on clean and typical photos is nearly gone. But the mark was missed, so this is
for James to decide. After it, in this order:

1. **Mend the thin bars that vanish.** A shape with no area should never be drawn. That is a fault whatever the centre.
2. **Stop the false mirror lines.** They are most of what is left: on clean and typical photos `three_in_twelve`, `three_leaves` and `two_in_ten` are still about 0.10 short
   (`symmetry-rule-2026-12.md`, part 2).

Each needs its own marks, fixed first, and photos not used here.

## Limits

- Synthetic photos only. No real photo was used, and no saved trace was drawn again.
- One seed, so one photo of each design and kind. Counts are of designs made for testing, not rates to expect on real formations.
- Marks 1 to 3 look only at designs whose symmetry was read rightly.
- Where the symmetry read is a false one, a better centre does not make it true.

## Files

- `src/benchmark/finer_centre_bench.py`: the runs and the marks. `tests/test_finer_centre.py`: the tests.
- `data/benchmark/finer-centre-seed-5-2026-12-27` (`.csv` and `.md`): every run.

All 855 tests pass on this branch in the tracing environment (Python 3.11), none skipped.
