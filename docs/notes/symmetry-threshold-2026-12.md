# Is 0.4 still the right mark for a symmetry? (2026-12-26)

*Later, 2026-12-27: the rule suggested here (0.8 of the best order of all) is now built and tested in `symmetry-rule-2026-12.md`. Two of its five marks were missed.*

`SYM_ACCEPT = 0.4` in `src/geometry/vectorise.py` decides when a rotation symmetry is accepted, and so
whether a design gets a tidied layer. It was set before the tidied layer's centre was corrected.

## Answer

**Keep 0.4, for every order. Do not give two-fold a mark of its own.**

- No other single mark passed the rules set beforehand. Seeds 5 and 6, run once, agree.
- Chance does not reach 0.4. Of 400 designs strewn at random the highest scored 0.36.
- At 0.4, 36 of 1,152 runs took a false symmetry. 17 are the pictogram, which the pipeline cannot trace yet. 18 are
  `unlike_pair`, two unlike halves made to fool the test. One is a nearly round ring on a hard photo.
- The mistakes left are not ones a mark can mend. A second rule, below, would mend one of them. It needs its own test.

Tested: tracer at b9aac8c, synthetic photos only. Pull request 105 was merged to main during the runs. It changes
which thin curves are kept, not how a symmetry is chosen, so overlap and invented area may differ a little on
today's main.

## What would count as better (written before any result)

This section was committed before the runs. Only four trial runs, made to see how long a run takes, had
been looked at: `ring_6_discs` was read as 6-fold, the neat spokes twin as 12-fold, `two_in_six` as 3-fold
and `ragged_and_12_sides` (seed 3, tracer alone) as 2-fold. The last two were already in
`harder-designs-2026-12.md`.

**The truth.** Each design has two orders. *Layout* is the order it was laid out with. *Exact* is the order
it really has, with every part counted. They differ where a design has a flaw, or an inner part that
repeats less often.

| Kind | Layout and exact | Example |
|---|---|---|
| symmetric | the same, over 1 | `star` (5) |
| mixed | both over 1, exact divides layout | `two_in_six` (6 and 2) |
| flawed | layout over 1, exact 1 | `missing_disc` (6 and 1) |
| none | both 1 | `pictogram` |
| round | every order is true | `close_rings` |

**The outcome of a run**, from the order the tracer takes:

- **Right:** the layout order, or the exact order of a mixed design. On a design with none, no order.
- **Refused:** no order taken, on a design that has one.
- **Low:** a divisor of the layout order that is neither of the above. It is true but too low.
- **False:** an order that does not divide the layout order, or any order on a design with none.

A flawed design read at its layout order is counted apart ("flaw averaged away"). No mark can cure it: five
discs of six look much like six. Refusing a flawed design is not counted as a fault. Round designs are counted
apart too, as every order is true of them.

The three designs with a 9-, 12- or 16-sided ring are close to round: any turn moves almost none of their area. They count by
their sides, but the result is also given without them.

**The cost of a mark** is 3 for each false symmetry, 1 for each refused, 1 for each low. A false symmetry draws
crop that was never there; a refused one leaves the measured trace, which is still a good drawing. So false
ones weigh more. The weight is a judgement. The result is also given for weights 1 and 10.

**The drawing.** At each mark, take the layer that would be drawn: the tidied one where a symmetry is
accepted, else the measured one. Its scores are overlap with the true design (`iou`), invented area
(`stray_m2`, thin pieces included) and lost shapes (parts of the design not found, by `recall`).

**A new mark is recommended only if, on seeds 1 to 4, all of these hold:**

1. its cost is lower than that of 0.4 by at least 6 points and at least 10%;
2. it is no worse than 0.4 on any one of the four seeds;
3. the gain comes from at least three different designs;
4. the drawing is no worse: mean overlap not lower by over 0.002, total invented area not higher by over 5%, lost
   shapes not more;
5. seeds 5 and 6, run once afterwards, do not cost more than with 0.4.

If several marks tie, the middle of the longest run of tied marks is taken. If no mark passes, 0.4 stays.

**A separate mark for two-fold** is recommended only if it beats the best single mark by the same rules.
It may only be stricter than the mark for the rest, as a two-fold score rests on a single turn, and a score from fewer
turns swings more by chance.

**Marks tried:** 0.20 to 0.80 in steps of 0.02.

## The choice, fixed before seeds 5 and 6 were run

Seeds 1 to 4: 64 designs, three kinds of photo, 768 runs, tracer b9aac8c.

- **One mark: keep 0.4.** The lowest cost is at 0.70 (123, against 130 at 0.4). That is 7 points, under the 10% asked for, and
  worse on seed 1. No other single mark passes the rules either.
- **A stricter mark for two-fold: not recommended.** The lowest cost is at 0.52 with 0.70 for two-fold (96), but it loses
  three shapes more, so it fails rule 4. Its neighbour, 0.56 with 0.70, costs 98 and passes rules 1 to 4 against 0.4. It does not pass
  them against 0.70 for all, the single mark with the lowest cost (more invented area).
- **Rule 3 turned out too weak.** It asks for a gain on three designs, but not how much on each. 0.56 with 0.70 gains 32
  points in all, but `unlike_pair` alone gives 36: a design made for this job to fool the test. Without it that pair of
  marks costs 4 points *more* than 0.4. So I would not recommend it even had it passed.

Checked on seeds 5 and 6: one mark at 0.70, and 0.40 or 0.56 with 0.70 for two-fold, each against 0.4. Also checked: a
suggested rule that an order must score at least 0.8 of the best order of all, not only of its own divisors.
It was thought of after seeing `two_in_six` on seeds 1 to 4.

## Results

Whole pipeline, 64 designs, clean, typical and hard photos. Every run gave a trace. The cost is 3 for a false symmetry and 1 for one
refused or too low. Overlap and invented area are of the layer that would be drawn.

| Mark | Seeds | Cost | False | Refused | Low | Overlap | Invented m² | Lost shapes |
|---|---|---|---|---|---|---|---|---|
| 0.20 | 1–4 | 148 | 33 | 29 | 20 | 0.916 | 2687 | 333 |
| 0.30 | 1–4 | 124 | 25 | 32 | 17 | 0.921 | 2604 | 285 |
| **0.40** | 1–4 | **130** | 25 | 39 | 16 | 0.922 | 2579 | 285 |
| 0.50 | 1–4 | 135 | 23 | 48 | 18 | 0.922 | 2567 | 290 |
| 0.60 | 1–4 | 140 | 18 | 64 | 22 | 0.924 | 1704 | 287 |
| 0.70 | 1–4 | 123 | 6 | 83 | 22 | 0.925 | 914 | 235 |
| 0.80 | 1–4 | 225 | 6 | 161 | 46 | 0.931 | 518 | 202 |
| **0.40** | 5–6 | **67** | 11 | 23 | 11 | 0.910 | 1341 | 150 |
| 0.70 | 5–6 | 80 | 1 | 56 | 21 | 0.915 | 734 | 113 |
| 0.56, two-fold 0.70 | 1–4 | 98 | | | | 0.924 | 1824 | 281 |
| 0.56, two-fold 0.70 | 5–6 | 53 | | | | 0.913 | 938 | 136 |

With weight 10 for a false one, 0.70 wins on both sets of seeds (165 against 305, 87 against 144). With weight 1 it loses on both (111
against 80, 78 against 45). So the answer rests partly on what a false symmetry is worth, and on the two designs below.

**Without the pictogram and `unlike_pair`**, 0.4 costs 58 on seeds 1 to 4 and 34 on seeds 5 and 6. 0.70 costs 105 and 77.
0.56 with 0.70 for two-fold costs 71 and 47.

**Lower than 0.4?** From 0.24 to 0.36 the cost is 3 to 6 points lower. Nearly all of it is one design, `two_small_in_rings`, which
scores 0.37 to 0.51. That is too little to pass the rules, and it brings the mark down to where chance can reach.

### Chance

- 400 designs strewn at random, on their own maps, no photo. The best score of any order is 0.05 in the middle, 0.19 at 95% and
  0.36 at most. Four pass 0.30; none passes 0.40.
- Only two-fold and three-fold ever pass 0.18 by chance. They rest on one or two turns.
- Seven of the nine designs with no symmetry never score over 0.21 through the whole pipeline.

### Flawed designs and twins

At 0.4 all 306 runs of designs with a broken or changed part were read at the order they were laid out with. The flaw is averaged
away in the tidied layer every time. A higher mark is no cure: at 0.70 it still happens in 193 of 306.
The measured layer keeps the flaw, so flaws must be read there.

### Two-fold

One mark cannot part true two-fold from false.

| Design | Truth | Two-fold score, all six seeds |
|---|---|---|
| `bar_and_discs`, `two_and_two`, `two_arms` | two-fold | 0.84 to 0.92; hard photos 0.66 to 0.83 |
| `two_thin` | two-fold | 0.67 to 0.80; hard photos 0.47 to 0.54 |
| `two_small_in_rings` | two-fold | 0.37 to 0.51 |
| `unlike_pair` | none | 0.59 to 0.69 |

A mark of 0.70 refuses `unlike_pair`, and with it true designs with thin or small parts. The score weighs area. A large part that nearly
matches hides a small one that does not. What is needed there is another test, not another mark: does each separate part have
its partner?

### The false two-fold on seed 3

The mark is not the cause. With the tracer alone, on `ragged_and_12_sides` and `ragged_and_16_sides` (typical, seed 3), the step that makes the outer
ring round stretched the map by 3.7%, where other seeds have 0.2 to 0.3%. The map was then truly two-fold and scored 0.82 and 0.81.
No sensible mark refuses that. It no longer wrecks the trace: the tidied overlap is 0.91 and 0.92, where it was 0.44 and
0.41. Through the whole pipeline it still shows on the hard photo of seed 3 (0.45 to 0.58, and 0.79 on `ragged_gap`). Why the ring is misjudged there was
not looked into.

### What no mark changes

- The rings with 9, 12 and 16 sides score 0.00 to 0.17 for their own order. They are nearly round. Refusing them does
  no harm: the measured trace is drawn.
- **The tidied layer is often the worse drawing, even with the right symmetry.** At 0.4 its overlap is lower than the measured layer's in all
  but 2 of 328 such runs on clean and typical photos, by about 0.03 in the middle. On hard photos it is higher in 119 of 158. This is also why
  the overlap rises with the mark. The reason was not looked into. It matters more to the drawings than the mark does.

## A rule to suggest

1. Keep `SYM_ACCEPT = 0.4`.
2. Ask that an order score at least 0.8 (`SYM_OVER_DIVISORS`) of the **best order of all**, not only of its own divisors. Today `two_in_six` is read as 3-fold
   (0.64) though 2-fold scores 0.92: 6-fold is refused for scoring too far under 2-fold, and nothing holds 3-fold to the same test. The rule reads
   all 18 runs as 2-fold, which is true. It changes 3 other runs, all already too low, to 2-fold. It makes no run worse. It was worked
   out from the scores alone. The new tidied layers were not drawn or scored, and the idea came from this same design. So test it on new designs first.
3. Later, for two-fold between 0.4 and 0.7: check part by part that each has its partner before drawing a tidied layer. Not tried here.

## What real photos would still need to show

None were used here. On the Mac, with the corrected centre:

- The scores of every traced formation. How many lie between 0.3 and 0.7, where the mark matters? If none do, the question is
  closed.
- CC-2020-GB-0005 (12-fold, thin paths) scored 0.44 with the old centre, and real designs with no rotation 0.06 to 0.22. Does the gap still
  hold with the new one?
- Every real design taken as two-fold under 0.7: is it two-fold by eye, part by part?
- Two photos of one formation: do they give the same order?
- Whether the tidied layer is also the worse fit on real photos.

## Limits

- Each design counts for 12 runs on seeds 1 to 4, but they are nearly the same run 12 times. Two designs decide the false symmetries. More designs would tell more than
  more seeds.
- 16 of the 64 designs were made for this job. Real formations have another mix, so the costs are not rates to expect.
- Where a pair of marks was tried, two-fold refused means no symmetry at all.
- On seeds 5 and 6 a pair of 0.48 and 0.70 has the lowest cost (51). It was not chosen beforehand, and it too gains only from `unlike_pair` and the pictogram.

## Files

- `src/benchmark/symmetry_bench.py`: the runs, the chance test and the report. `tests/test_symmetry_bench.py` shows that it moves the mark in both places the
  tracer reads it, and that setting the constant alone would not.
- `data/benchmark/symmetry-threshold-seeds-1-4-2026-12-26` and `-seeds-5-6-2026-12-26` (`.csv`: one row a run; `.md`: every mark).

```bash
python src/benchmark/symmetry_bench.py all --seeds 1-4 --out DIR      # 8 to 9 hours on 4 cores; it resumes
python src/benchmark/symmetry_bench.py chance --count 400 --out chance.json
python src/benchmark/symmetry_bench.py report DIR --chance chance.json
```

## Tests

All 795 tests pass on this branch in the tracing environment (Python 3.11), none skipped.
