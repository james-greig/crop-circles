# Choosing the shapes (phase 3, step 5)

Code: `src/geometry/choose.py`, tests `tests/test_choose.py`, scorer `src/benchmark/choose_bench.py`.

## The marks, written before any result was seen

Committed on 2026-12-26, before `choose.py` was written.

**How each photo is scored.** A synthetic photo goes through today's whole pipeline once. The new layer gets its measured
edges, its map and its proposals, and chooses. Today's trace of the same photo, made on this machine, is read the same way.
Both are carried to the ground through the true camera.

**Words**

- *Accepted*: a circle, arc or line the choice stands by. Only these count as found.
- *Undecided*: listed, with its score, and not stood by.
- *Outline*: a measured edge no accepted shape explains. It is kept as it was measured, "flattened, origin unknown".
- *An edge is found* when one accepted shape of the right kind follows at least 80% of what can be seen of it, within
  0.30 m, facing the same way. This is the proposers' own rule for "close" (`propose_bench.py`).
- *A shape is found* when at least 80% of the length of its edges that can be seen is followed so by accepted shapes. The
  plan's score asks for 80% of its area. The new layer is made of edges and has no areas until step 7, so I use length for both
  tracers. Shapes with *every* edge found are reported beside it.

| Mark in 2.7 | How it is judged here | Clean and typical | Hard |
|---|---|---|---|
| True shapes found | as above | 99.8% | 97% |
| Missed shapes listed | at least 80% of what can be seen of each edge not found lies along something undecided, an outline, or crop marked unknown | all | all |
| Invented | metres of accepted edge along which the crop does not change, over 0.30 m from any true edge, and not on damage | 0 | no more than today's, read the same way |
| Middle radius error | true circles and arcs that both found, share of the radius | no worse than today | no worse than today |
| Radii within tolerance | whole circles found | 95% within 0.05 m or 0.5% | 95% within 0.10 m or 1% |
| Planted departures | direction included, as in step 4; not found counts as missed | 95% within 2 cm | 95% within 4 cm |
| Round edges called not round | as in step 4 | at most 5% | at most 5% |
| Neutrality: found | the part that differs, neat twin against flawed | within 2 points | within 2 points |
| Neutrality: recovered | the flaw within two of its plain errors; not found counts as missed | 95% | 95% |
| Same answer | the choice draws no random numbers, so: the proposals in another order and each moved 5 cm at random. Share of accepted shapes that come back, both ways | 95% | 95% |
| Time | everything for one photo on one core: edges, proposals and choice, open field included | 10 minutes | 10 minutes |

**Marks of my own, just as binding:**

- *Nothing there.* In a bare ring, nothing is accepted but the ring's two edges. Shapes accepted on damage are counted apart.
- *The missing spoke.* Nothing is accepted where the neat twin has the spoke.
- *Same kind.* The neat and the flawed twin's part gets the same kind of shape equally often (within 2 points).

**Reported, not judged:** shapes accepted on damage; two accepted shapes on one true edge; edges found only in pieces; near ties.

**Stop rules (2.7).** If a neutrality mark fails after one attempt to mend it, I stop there and say so. If fewer than 95% of shapes
are found on hard photos, the plan says to fall back to alternative A: I report it and go no further.

**Known before starting.** The radius mark is likely to fail on clean photos for the same reason as in step 4: short arcs, which may
not share a centre or a radius. The mark stays as it is until James decides.

**Seeds.** 1 to 6 for tuning. 9 and 10 once, at the end: the photos of step 4's check (clean on seed 9, typical on seed 10, hard on both;
twins typical on 9 and hard on 10), the nine other designs of the suite without the pictogram (typical on 9, hard on 10), and the bare ring in every
condition on both. 101 to 108 are not run.
