# Is 0.4 still the right mark for a symmetry? (2026-12-26)

`SYM_ACCEPT = 0.4` in `src/geometry/vectorise.py` decides when a rotation symmetry is accepted, and so
whether a design gets a tidied layer. It was set before the tidied layer's centre was corrected.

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
