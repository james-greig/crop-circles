# A symmetry must score nearly as well as the best one (2026-12-27)

This follows `symmetry-threshold-2026-12.md`. That note suggested a rule and did not build it:

> A symmetry order must score at least 0.8 (`SYM_OVER_DIVISORS`) of the **best order of all**, not only of its own divisors.

`SYM_ACCEPT` stays 0.4. The idea came from one design, `two_in_six`, so it is tested here on designs it was not drawn from.

## What was fixed before any result

This section was committed before any of the new designs was photographed or traced. Only two things had been looked at: a drawing
of the designs, and how much of each design a turn moves, worked out from its shapes alone.

**What the rule can and cannot do.** This follows from the rule itself:

- It never tidies a design that main leaves alone, and never leaves alone one that main tidies. The best-scoring order always passes both tests.
- It never takes a higher order than main. It keeps main's order or takes a lower one that scores better.
- So the danger is one thing: a true high order lost to a lower order that scores better by luck, or because one large part has it.

**The new designs** are `new()` in `src/benchmark/symmetry_rule_bench.py`. "Laid out" is the order of the outer or main parts. "Exact" is
the order of the whole design with every part counted.

| Kind | Designs (laid out / exact) |
|---|---|
| One true order | `two_horns` (2), `three_leaves` (3), `four_sails` (4), `five_paths` (5), `six_hooks` (6), `twelve_rays` (12) |
| Nested | `two_in_six_arcs` (6/2), `two_in_ten` (10/2), `two_in_twelve` (12/2), `three_in_twelve` (12/3), `three_in_twelve_rays` (12/3), `three_in_six_wide` (6/3), `four_in_twelve` (12/4) |
| One part unlike the rest | `six_one_square` (6/1), `five_one_large` (5/1), `four_one_missing` (4/1), `three_one_turned` (3/1), `twelve_one_long` (12/1) |
| None | `five_round_a_bar`, `three_and_four`, `strewn_polygons`, `leaning_fan` |

Two earlier designs are run again beside them, `two_in_six` and `strip_ring`. By the scores saved with the earlier note they are the only ones of
its 64 where the rule changes an order on seeds 1 to 4.

**The runs.** Whole pipeline, clean, typical and hard photos, seeds 1 to 4, main's rule and the new rule on the same photo on the same
machine. Both tidied layers are drawn and scored.

**When an order is right:** it is the exact order, or the order laid out. (For a nested design the tracer can give an inner ring a lower
order of its own. For a design with one unlike part, the order laid out is the best a turn can say.) No order is right for a design whose
exact order is none. An order is **too low** if it divides the exact order. Any other order is **untrue**. This is stricter than the earlier
note, which called 3-fold on `two_in_six` "too low": no turn by a third is true of that design.

**The marks.** All must hold.

1. **No right order is lost.** No run, of any design, whose order main read rightly is read wrongly under the rule.
2. **Fewer wrong orders** in all.
3. **It mends more than the design it came from.** At least two new designs have wrong orders under main and at least half of those runs right under the rule.
4. **No tidied layer gets clearly worse.** In no run where the order changes is the tidied layer's overlap with the true design lower by over 0.005, its
   invented area higher by over 1 m², or one more shape lost.
5. **Nothing else changes.** Where the order is the same, the trace is the same. The rule's own code against main's own code, on a sample of
   runs, gives identical shapes, and the measured layer never changes.

A missed mark stays a miss.

**Part 2, the plan.** The tidied layer overlaps the true design about 0.03 less than the measured layer on clean and typical photos.
To find why, the tracer is run again on the same corrected photos with one step changed at a time: the true centre given, a finer centre,
the averaging left out, the edges put back where the photo shows them, the exact copying left out, and so on. Each change shows how much of
the gap that step makes. No tracer code changes for this part.

# Results

Everything above this line was committed before any result and has not been changed.

## Part 1: the rule

The rule is in `choose_symmetry` in `src/geometry/vectorise.py`. 24 designs, three kinds of photo, seeds 1 to 4: 288 runs, of which 287 gave a trace.

| Mark | Kept? | What was found |
|---|---|---|
| 1. No right order lost | **Yes** | Main reads 251 runs rightly. The rule reads all of them rightly too. |
| 2. Fewer wrong orders | **Yes** | 36 wrong under main, 12 under the rule. |
| 3. Mends at least two new designs | **NO, a miss** | Only one: `three_in_twelve_rays`. |
| 4. No tidied layer clearly worse | **NO, a miss** | One run of 25: `strip_ring`, hard photo, seed 3. |
| 5. Nothing else changes | **Yes** | Main's own code and the rule's own code were run on the same 49 photos. The measured layer is identical on all 49. The order changes on 5, all listed runs; on the other 44 the tidied layer is identical too. |

**What it mends.** Two designs, on all 12 runs each. The figures are averages over the 12.

| Design | Order, main | Order, rule | True | Overlap, main | Overlap, rule | Invented, main | Invented, rule | Shapes lost, main | Shapes lost, rule |
|---|---|---|---|---|---|---|---|---|---|
| `two_in_six` | 3 | 2 | 2 | 0.910 | 0.968 | 43 m² | 0 m² | 2 | 0 |
| `three_in_twelve_rays` | 4 | 3 | 3 | 0.752 | 0.919 | 183 m² | 21 m² | 0 | 0 |

`two_in_six` is where the idea came from, so it is no fresh evidence. `three_in_twelve_rays` is. Its tidied layer is still a good deal worse than the
measured one (0.99 on clean and typical photos), and still invents about 20 m².

**The miss on mark 3.** Main already reads 19 of the 22 new designs rightly every time. Two more, `three_and_four` and `five_round_a_bar`, are wrong
for another reason (below). So only one new design shows the fault at all. I expected the nested designs to show the fault more often than they
do. So the rule is right where it acts, but the fresh evidence for it is one design, not two.

**The miss on mark 4.** `strip_ring` is truly 10-fold. On this one photo main read 5-fold and the rule reads 2-fold. Both are too low. The overlap is better under
the rule (0.942 against 0.923), but it invents 3.4 m² where main invents none, and it passes 4 of the design's 5 planted checks where main passes all 5.
A 2-fold tidying averages two copies, a 5-fold one five, so marks from damage are probably voted out less well. That was not tested.

**What it does not mend.** Twelve wrong orders stay wrong.

- `three_and_four` has no symmetry and is read as 4-fold on 10 of 12 runs, at scores of 0.40 to 0.47. This is about `SYM_ACCEPT`, not about this rule.
- `five_round_a_bar` has none and is read as 5-fold on one clean photo, at a score of 0.40.
- The `strip_ring` run above.

**How near the rule comes to doing harm.** The danger is a true high order refused because a lower one scores better. The closest is `strip_ring` on a
hard photo: 10-fold scores 0.87 of 2-fold. The limit is 0.8. All the 14 closest runs are on hard photos, and in all of them the better one is 2-fold.

**My view.** Keep the rule. It mended 24 runs, spoiled the marks on one, and lost no right order. But the two misses stand, and whether to merge is for
James to decide.

**One run failed.** `four_one_missing`, hard, seed 1, stops with an error in `src/geometry/trace.py` (`to_design`: a path with no width). The symmetry rule
has no part in it. It was not mended here.

## Part 2: why the tidied layer fits less well

**The answer.** Two things cause nearly all of it. The centre is found only to the nearest 10 cm, and some designs are given a mirror line they do
not have. Averaging the copies, and making them exact, cost almost nothing.

**How it was found.** 36 designs, clean and typical photos, seeds 1 and 2. On 108 of the 144 photos the design has a true symmetry and it was read rightly.
The rest are left out, as there the tidied layer is wrong for another reason. The tracer (with the new rule) was run again on each photo
with one step changed at a time.

How far each drawing lies below the measured layer, in overlap with the true design (54 photos of 27 designs in each column):

| Drawing | Clean, middle | Clean, mean | Typical, middle | Typical, mean |
|---|---|---|---|---|
| Tidied layer today | 0.039 | 0.050 | 0.029 | 0.041 |
| Given the true centre | 0.001 | 0.017 | 0.004 | 0.019 |
| No false mirror line | 0.038 | 0.037 | 0.027 | 0.028 |
| Both | 0.000 | 0.002 | 0.002 | 0.005 |
| Both, copies not averaged | 0.000 | 0.005 | 0.002 | 0.004 |
| Both, not made exact | 0.001 | 0.003 | 0.002 | 0.005 |

**How much each cause accounts for**, as a share of the mean:

| Cause | Clean | Typical |
|---|---|---|
| Centre out of place | 0.033 (67%) | 0.022 (54%) |
| False mirror line | 0.014 (29%) | 0.014 (34%) |
| All the rest: averaging, exact copying, edges, dropped shapes | 0.002 (4%) | 0.005 (12%) |

The centre is mended first here. With the mirror first, the mirror's share is 0.013 on clean photos and 0.012 on typical ones, so the order hardly matters.

**The centre.** `symmetry_centre` tries places 10 cm apart, and stops there. On these photos the centre it finds is off by about 6.5 cm in the middle and 7.5 cm
at most. The tidied layer then turns every part about the wrong point and puts every ring round it, so the whole design is shifted. A check with no tracer
in it: the true design itself, drawn about the centre the tracer found, comes out 0.033 below the measured layer on clean photos and 0.025 on typical ones.
Thin paths and rings suffer most, since a shift of 6 cm is a large part of their width.

**The mirror line.** A mirror line is taken when it scores 0.6 (`SYM_MIRROR`), however well the turns score. Five of the 27 designs have
none and were given one on every photo: `three_leaves`, `two_horns`, `three_in_twelve`, `three_in_twelve_rays` and `two_in_ten`. Each then has its copies averaged with
their own mirror images, which bends a leaning shape towards one that does not lean. On these the tidied layer is 0.11 (clean) and 0.10 (typical) below the measured one;
without the false mirror, 0.04 and 0.03. This breaks the project's own rule: it adds a symmetry that is not there.

**What is left.** `linking_arcs` is still about 0.05 to 0.06 low with both mended. Its cause was not looked into. Without that design the mean left over is
0.000 on clean photos and 0.003 on typical ones. Dropped shapes and
edges taken from the wrong layer were not tested one by one; together they can be no more than what is left.

**A suggested cure. Not built.**

1. **Refine the centre.** After the 10 cm steps, go on in steps of 5, 2 and 1 cm to where the order found scores best. Tried here: the centre is then off by under
   1 cm (1 cm at most), and the middle shortfall falls from 0.039 to 0.002 (clean) and from 0.029 to 0.004 (typical). It is nearly as good as being given the true centre.
2. **Hold a mirror line to the turns' own score.** Take it only if it scores at least 0.8 of what the turns score, as the new rule does for orders. Tried here with
   the finer centre, it mends three of the five designs. The mean shortfall is then 0.006 (clean) and 0.008 (typical), against 0.050 and 0.041 today.
   It does not mend `two_horns` and `three_in_twelve_rays`, whose false mirrors score 0.91 to 0.99 of the turns. In these runs every true mirror scored at least as well
   as the turns, so a firmer limit looks possible. But that was read from these same designs, so it must be tested on new ones, and on hard photos.

The centre comes first: it is the larger part, and it touches every design. Both change what the tidied layer draws, so each needs its own marks, fixed beforehand.

The finer centre has since been built and checked: `finer-centre-2026-12.md`. The false mirror lines too, by another test than the one suggested here: `mirror-lines-2026-12.md`.

## Limits

- All of this is on synthetic photos. No real photo was used.
- The new designs were made for this job, so the counts are not rates to expect on real formations. Four seeds of one design are nearly the same run four times:
  count the designs, not the runs.
- **The share due to the centre depends on where the true centre falls between the 10 cm steps.** All these photos are framed alike, and in all of them it falls close to
  the worst place, in the middle of a square. If it fell anywhere by chance the error would be about 4 cm on average, not 6.5. So expect a smaller loss
  on real photos, differing from one to the next.
- Part 2 has no hard photos. There the tidied layer was already better than the measured one by about 0.02 in the middle, as averaging takes out damage.
- Part 2 uses seeds 1 and 2 only, and there was no second set to check the cures on.

## Files

- `src/benchmark/symmetry_rule_bench.py`: the designs, the runs of both rules and the marks. `src/benchmark/tidied_gap_bench.py`: part 2.
- `tests/test_symmetry_rule.py`, `tests/test_tidied_gap.py`.
- `data/benchmark/symmetry-rule-seeds-1-4-2026-12-27` and `data/benchmark/tidied-gap-2026-12-27` (`.csv` and `.md`): every run.

## Tests

All 846 tests pass on this branch in the tracing environment (Python 3.11), none skipped.
