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
