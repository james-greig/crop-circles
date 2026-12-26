# Rings with straight sides (2026-12-26)

Rings whose edge has 9, 12 or 16 straight sides were drawn as perfect circles in
every trace, even from an exact overhead picture (`harder-designs-2026-12.md`).
Overlap hid it, at 0.95 to 0.99.

## In short

- **9 and 12 sides are now kept:** 39 of 40 rings in the measured layer lose the
  false circle, and 38 pass the check for their corners. Before, none did.
- **16 sides mostly are not:** 5 of 20 pass. They are close to what a ragged
  edge can hide.
- **No round edge was read as sided** in about 4,650 readings.
- **None of the 18 real formations changes,** in either layer.
- **The tidied layer does not gain.** Its averaging blurs the sides again.

## Cause

`find_circles` fits a circle to the sided edge. `choose_circles` then keeps it if
drawing it beats drawing nothing. Neither asks whether straight sides explain the
edge better. `round_outline` does ask, but only about circles already dropped.

## Fix

`drop_sided` in `src/geometry/vectorise.py` runs just after `choose_circles`. For
each circle kept, `sided_edge`:

1. Reads the map's edge every 0.5 m along the circle, up to 1 m either side of it.
   It takes only points where the crop changes the right way, so a thin ring's
   other edge is not mixed in.
2. Fits a circle, and the same circle bent by two, three or four slow waves. An
   oval or uneven ring is then compared as what it is.
3. Fits the best straight sides for each number of them up to 24. No side is
   shorter than 2 m, and equal sides get no credit.
4. Compares the two at the same price for every number used (the Bayesian
   information criterion). Sides must win by 10.

If sides win, the circle goes and the edge is traced from its outline. Other
circles found along that edge go too, so that the disc searches, the
construction circles, the thin-ring step and `round_outline` cannot bring it back.
A thin ring's round inner edge is kept, and the ring is not drawn as straight
paths across it.

### Which way doubt falls

Doubt leaves the circle. `round_outline` counts one piece of evidence every
0.5 m, the short end of how far the map's edges wander (0.4 to 2 m). Here it is
one every 2 m, the long end, so the case for sides is counted low. Made-up edges
showed why. Counted every 1 m, round edges that wander over 2 m at 0.1 m of
raggedness were read as sided in up to 100% of tries. Counted every 2 m, none were.

### How much must be seen

The edge must show along 60% of the way round, and there must be 16 m of it.
Otherwise the circle stays and `info.circles_not_judged` lists it. So a circle
under about 2.5 m in radius is never judged. At 60% shown, made-up 9-sided edges
of 10.5 m radius were still read as sided every time, up to 0.06 m of raggedness.

`info.circles_sided` lists each circle turned down: its radius, how many sides
explain it best, by how much they win, and how far the edge lies from each account.
The number of sides can be one out: it said 10 for four of the 20 nine-sided rings.

### The tidied layer

Its circles are judged on the map as seen, not on the averaged one. Averaging
repeats one bump of a ragged edge in every copy, which looks like corners.

## Figures

Base: `main` at 5cd6a12 with pull request 95 and the harder designs, on the same
machine. Seeds 1-2 were for tuning. Seeds 3-4 and suite seed 5 were run once,
after the settings were fixed.

Measured layer, the check for the ring's sides:

| Ring | Base, seeds 1-4 | Now, seeds 1-2 | Now, seeds 3-4 |
|---|---|---|---|
| 9 sides | 0 of 20 | 10 of 10 | 10 of 10 |
| 12 sides | 0 of 20 | 10 of 10 | 8 of 10 |
| 16 sides | 0 of 20 | 1 of 10 | 4 of 10 |

- The two 12-sided misses: on seed 4, hard, the sides won by only 5, so the circle
  stayed. On seed 3, typical, tracer alone, the circle went but the corners came
  out at 41% of their size, as the picture was corrected 3.7% out of round.
- One 16-sided ring lost its circle but still fails, on that same run.
- **Overlap** rises by 0.002 to 0.008 where a circle went, but for that last ring
  (0.922 to 0.919).
- **Round edges read as sided:** none, over the harder set, the suite and the
  designs built slightly out of round (`departures`). The same edge in different
  pictures counts each time. The closest lost by 3.
- **`ragged_gap`, `ring_aside`, `strip_ring`:** the same, seeds 1 to 4.
- **Default suite:** all 190 layers on seed 1 and 191 on seed 5 score the same in
  every figure.
- **The ring's round inner edge** (8.8 m) moves in by 2 to 8 mm, as it is
  now fitted as the hole of an area. In the three runs corrected 3.7% out of round
  (seed 3, typical, tracer alone) it moves by 36 to 81 mm, each time nearer the truth.

The 18 real formations: every shape is the same, in both layers, before and after.
No circle in them was turned down. No figure from them chose a setting.

## What it cannot tell apart

Made-up edges, 25 tries each, whole edge shown, share read as sided:

| Radius | Sides | 0.03 m ragged | 0.06 m | 0.10 m | 0.15 m |
|---|---|---|---|---|---|
| 5 m | 6 | 100% | 100% | 48% | 8% |
| 5 m | 9 | 36% | 0% | 0% | 0% |
| 10.5 m | 9 | 100% | 100% | 84% | 0% |
| 10.5 m | 12 | 100% | 4% | 0% | 0% |
| 10.5 m | 16 | 0% | 0% | 0% | 0% |
| 16 m | 12 | 100% | 100% | 16% | 0% |
| 16 m | 16 | 100% | 0% | 0% | 0% |

These were run before the rule that no side is shorter than 2 m. A trace that shows a
circle therefore does not prove the ring was round.

The other way about, a round edge that wanders smoothly over 4 m or more by 0.25 m
can be read as sided: about half the tries or more at a radius of 10 m and over.
Such an edge is far from round, but it is not sided. No design in the benchmark has one.

## Faults left

- **The tidied layer still loses the sides.** It was made for five of these runs, all
  on seed 3, all read as two-fold. All five fail the check, before and after. One
  that was already wrecked (overlap 0.43) also gains 2 m² of false pieces.
- **False scraps by the outer ring** change on seed 3, where the picture is
  corrected out of round: from 0.3 to 1.5 m² in one run, 5.0 to 6.1 in another,
  4.8 down to 3.2 in a third. The likely cause is the path search. It samples all
  unexplained crop at random, so a change in one place alters what it finds in another.
- **A six-sided ring under about 1 m wide** was read as straight paths before and
  still is, so its round inner edge is lost. No circle is involved. Seen on one
  made-up design.
- **Small and large discs** found by their own searches are not compared with sides,
  unless they lie on an edge already turned down.

Tests: `tests/test_sided_rings.py`.
