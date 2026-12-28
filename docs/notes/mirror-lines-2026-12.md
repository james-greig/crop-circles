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

## Results

All 153 photos gave a trace, and 149 got a tidied layer. A mirror line was refused on 56 of them. Four marks are kept and one is missed. The missed one turned out to be a fault in how I set
the check, not in the tracer, but it stays a miss.

| Mark | Kept? | Result |
|---|---|---|
| 1. False lines go | Yes | The old way gave the seven leaning designs a false mirror line on 39 of 42 photos. Now none has one |
| 2. True lines stay | **No** | Two of 67 lost the line they had: `four_steps` hard 8 and `two_long_bars` typical 8 |
| 3. Clean and typical photos | Yes | 39 better, none worse, of 99 |
| 4. Hard photos | Yes | 16 better, 1 worse, of 50 |
| 5. Nothing else changes | Yes | Same orders, and every tidied layer kept. The measured layer, order and centre are identical on the 49 photos sampled (seeds 1 to 4) |

On the 39 photos of leaning designs that lost a false line (middle overlap with the true design; mean invented area):

| Photos | Runs | Measured layer | Tidied, old | Tidied, new | Invented, old | Invented, new |
|---|---|---|---|---|---|---|
| Clean | 14 | 0.995 | 0.925 | 0.994 | 30.7 m² | 0.0 m² |
| Typical | 14 | 0.986 | 0.921 | 0.985 | 30.7 m² | 0.0 m² |
| Hard | 11 | 0.925 | 0.899 | 0.959 | 22.2 m² | 2.9 m² |

**The miss on mark 2.** The check called both designs mirrored, and they are not. I looked at their exact shapes afterwards. At its best line, `four_steps` still differs from its mirror
image by a strip of 2.1 m² (a step of 0.4 m in one side of each box), and `two_long_bars` by a patch of 2.0 m² (its bars reach further at one end). The bench calls a design mirrored if
under 2% of its area is out of place (`has_mirror`), and both fall under that. The tracer refused their lines on patches of 1.2 and 1.8 m², and both drawings came out better
(0.945 to 0.963, and 0.945 to 0.962). So the tracer was right and the label was wrong. No design whose mirror line is exact lost it. I found this only after seeing the result, so the mark is
not changed.

**The one that is worse.** `three_thin_swirl` hard 8: 2.3 m² more invented area (12.7 to 15.0 m²). Its overlap is better, 0.895 to 0.912.

**The two that hardly lean.** All 12 photos of `six_blades_4_degrees` and `eight_with_a_speck` had a false line the old way, and none has now.

## Limits

- Synthetic photos only, one or two seeds. No real photo was used, and no saved trace was drawn again. A saved trace with a mirror line may lose it when it is traced again.
- A lean smaller than a patch of 1 m² cannot be refused, so a small one can still be mirrored away. `hand_built_discs` and `six_one_square` differ from their mirror images in one part
  only, which is not in every copy: that is left to the turns, as before.
- Where the order itself is false, or one copy is unlike the rest, the mirror line is not refused. Four drawings in the check are like that: `three_and_four`, `three_one_turned`, `extra_disc`
  and `moved_disc`.
- Without a mirror line fewer copies are averaged, so less damage is taken out. In the trial that cost `two_horns` 0.03 on one hard photo.

## Files

- `src/benchmark/mirror_bench.py`: the designs, the runs and the marks. `tests/test_mirror_lines.py`: the tests.
- `data/benchmark/mirror-lines-seeds-8-9-2026-12-28` (`.csv` and `.md`): every run.

All 879 tests pass on this branch, which holds main as of pull request 110, in the tracing environment (Python 3.11), none skipped.
