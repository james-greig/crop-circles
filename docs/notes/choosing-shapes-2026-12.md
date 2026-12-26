# Choosing the shapes (phase 3, step 5)

**Where this stands (2026-12-26).** Built, tested and checked once on seeds 9 and 10. It is well ahead of today's tracer on almost every count, but it
does not pass. Two of the plan's stop rules are met on hard photos, so work stops here and it goes back to James. Results and what fails: below the marks.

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

## Results: the check on seeds 9 and 10

100 photos, run once on 2026-12-26, code frozen beforehand (b630aa9). Today's tracer, run on the same photos and machine, is in brackets. Full tables:
`data/benchmark/choosing-shapes-check-2026-12-26.md`. Tuning, 239 photos of seeds 1 to 6: `data/benchmark/choosing-shapes-tuning-2026-12-26.md`.

| Mark | Clean | Typical | Hard |
|---|---|---|---|
| True shapes found | 100% (82.0) ✓ | 100% (93.2) ✓ | **90.9% (85.5) ✗** |
| Missed edges listed | **0 of 3 ✗** | 1 of 1 ✓ | **67 of 72 ✗** |
| Invented, m | 0 (180) ✓ | 0 (258) ✓ | 0.5 (1,053) ✓ |
| Middle radius error, % | **0.023 (0.015) ✗** | 0.018 (0.046) ✓ | 0.044 (0.281) ✓ |
| Circles within tolerance | 100% (95.0) ✓ | 100% (97.5) ✓ | 100% (98.4) ✓ |
| Planted departures recovered | 11 of 11 (0) ✓ | 11 of 11 (0) ✓ | **20 of 22 (1) ✗** |
| Round edges called not round | 0 of 73 ✓ | 0 of 223 ✓ | 5 of 241 ✓ |
| Neutral: neat and flawed found alike | – | 11 of 11, 10 of 10 ✓ | 11 of 11, 10 of 10 ✓ |
| Neutral: same kind of shape | – | 15 of 15, 15 of 15 ✓ | 15 of 15, 15 of 15 ✓ |
| Neutral: flaw within two of its errors | – | 10 of 10 ✓ | **9 of 10 ✗** |
| Nothing where the spoke is missing | – | ✓ | ✓ |
| Bare ring: nothing but its two edges | ✓ | ✓ | ✓ (3 shapes on damage) |
| Same answer | 100% ✓ | 100% ✓ | 99.9% ✓ |
| Longest photo, minutes | 1.0 ✓ | 1.2 ✓ | 1.4 ✓ |

**Radius and drawn edge, both reported.** The radius mark is as it was first written.

| | Clean | Typical | Hard |
|---|---|---|---|
| Whole circles, radius error, % | 0.010 (0.022) | 0.011 (0.037) | 0.031 (0.235) |
| Arcs, radius error, % | 0.334 (0.006) | 0.322 (0.163) | 0.709 (0.777) |
| Arcs, drawn edge from the true one, mm | 2.0 (2.0) | 2.1 (11.4) | 6.1 (44.4) |
| Every edge found, drawn edge from the true one, mm | 1.7 (5.0) | 1.6 (8.4) | 5.1 (24.7) |

## What fails

1. **Neutrality, one mark, hard photos. My own fault, from part A.** A disc built 10 cm oval was found and fitted, but its ovalness was held back by a rule
   meant for long gaps. The gap here was 47 degrees. The neat disc in the same place had its waves held back too. The rule was mended once (see
   the joint-fit note, fault 6). On seeds 1 to 6 this mark was 20 of 20 before the mending and is 20 of 20 after it. So those seeds do not show that the
   mending works, and **no fresh seed was left to check it on**. The rule no longer fires in a gap that short, and the oval had been read as 14.9 cm,
   give or take 5.0, where 10 is true. The mark stands as failed until it is run on photos not yet used.
2. **Shapes found on hard photos: 90.9%, where 97% was asked.** The tuning gave 95.1%. Of the 36 missed, 19 are in one design, `pinwheel`, whose bands end in edges 4 m long.
   Leaving it out, 349 of 366 are found (95.4%), still short.
   - *The price.* On hard photos the open field offers trampled edges, about 6 m long, that are as good as a short piece of design. The price must
     beat them, so it rises from 3 to between 4.9 and 5.9. A 4 m band end cannot pay that. 34 pinwheel edges are listed as undecided for this reason.
     **Today's tracer draws 42 of the 48 band ends; this accepts 6.** Today's also finds more of the edges of rings under 0.8 m wide (16 of 16 against 11) and
     of bowed paths (16 of 16 against 13).
   - *Rings that the readable crop shows broken.* Accepted as two arcs, or listed whole as undecided. The crop map shows no edge there for over a metre.
   - *Spokes in pieces*, or found over less than 80% of their length.
   - *Too little measured.* About 19 edges, 17 of them in the pinwheel: no shape could be made from what the map gave. What there is, is kept as outlines.
3. **Missed edges not listed.** All three on clean photos are ends of bands and are in part accepted. The map did not measure their last metre or so, so the
   accepted line stops there, and nothing is listed for the rest. On hard photos 5 of 72, for the same reason: discs in part hidden, two band ends.
   Nothing that was measured is dropped: whatever no shape explains is kept as an outline. But a stretch that the map calls standing where an edge truly runs
   is not "unknown" to it, and cannot be listed.
4. **Middle radius error on clean photos.** Short arcs, as in step 4. Judged by the drawn edge they are as good as today's on clean photos and
   5 to 7 times nearer on the others.
5. **Planted departures on hard photos: 20 of 22.** Both misses are bowed paths in one photo that were not found.

## Where it stops

- **The neutrality rule** (2.7): one attempt at mending was made. I cannot show that it passes, so I stop and say so.
- **Under 95% of shapes found on hard photos** (2.7): the plan says to fall back to alternative A, mending today's tracer. I have not started on that, nor on
  step 6. It is James's to decide.

What may weigh in it: today's tracer finds fewer (85.5%) on the same hard photos, though 2.7 took it to be at 96.6%. That figure was scored
by area and on the older pictures. Its invented edge is 1,053 m on hard photos and 258 m on typical ones. It recovers 1 of 44 planted departures.

## What is unsettled

- **No real photo has been tried.** Synthetic edges are sharper than real ones, and the open field cleaner. The price could behave differently.
- **The map.** All of this rests on map version 6, which enlarges false specks on grainy real photos. On a new map everything must be scored again (how: below).
- **What sets the price.** I left trampled crop in the open field, as the plan says. Leaving it out might bring back much of the pinwheel, and might
  let more damage in as shapes. I did not try it: it would be choosing the rule by its score.
- **Damage taken for design.** On hard photos 46 accepted shapes, 258 m, lie on visitors' damage (today 2,692 m). The photo cannot tell them apart, as the plan says.
  They are not counted as invented.
- **Lines along wheel tracks** are always undecided. A true spoke laid along a track is listed and not accepted.
- **Rings broken in the readable crop** are never closed. If the map is wrong there, a whole ring comes out as arcs. The whole ring is listed beside them.
- **The mended wave rule** needs photos not yet used. Seeds 1 to 10 are now all used, and 101 to 108 are for the final score.
- **Today's tracer here** is the one at main 98b42b7. Main has changed since (false arcs, centre of the tidied layer), so today's figures may be better now.

## Short arcs judged by their drawn edge (2026-12-27)

James decided this on 2026-12-26. The rule and its figures are in `docs/phase-3-plan.md`, 2.7, written after the check on seeds 9 and 10 and before
any photo of seeds 11 or 12 had been scored for this step. The scorer now follows it when it writes a report, so results already saved can be reported again
without running anything twice. The old radius mark, circles and all arcs together, is still printed, as "not one now".

**Seeds 9 and 10 read again.** This is a report, not a check: the rule came after these results. The table above stands as it was. Worked out
from the saved table, `choosing-shapes-check-2026-12-26.csv`; the same working gives back the old radius mark's figures exactly as printed above.

| | Clean | Typical | Hard |
|---|---|---|---|
| Middle radius error, circles only, % | 0.010 (0.022) ✓ | 0.011 (0.037) ✓ | 0.031 (0.235) ✓ |
| Short arcs, middle distance of the drawn edge, mm | **2.01 (1.98) ✗** | 2.1 (11.4) ✓ | 6.1 (44.4) ✓ |
| Short arcs found that lie within 5 cm (10 cm on hard) | 24 of 24 ✓ | 24 of 24 ✓ | 39 of 39 ✓ |
| Short arcs, radius error, % (not a mark) | 0.292 (0.007) | 0.334 (0.237) | 0.848 (0.672) |

- On clean photos the short arcs miss by 0.04 mm. "No worse than today" was written without a margin, and none is added now that the result is known.
- The short arcs' radius errors differ a little from the table above. That one divided one middle figure by another; this one
  takes each arc's own share of its radius first.
- No design has an arc of half a circle or more, so the radius mark is over whole circles alone.

## A second check, on seeds 11 and 12

At James's word ("Check on seeds 11 and 12"), 2026-12-26. Written and committed before any of these photos was made.

- **Photos:** the same 100 as in the first check, with seed 11 in place of 9 and 12 in place of 10.
- **Code:** frozen at this commit: `fit.py` version 3 (the mended wave rule), `choose.py` and the scorer unchanged since the first check. Run once.
- **Marks:** those above, unchanged. The first check's results stand as they are and are not replaced.
- **What it decides.** *Neutrality:* if every neutrality mark passes, the mending is shown to work and that stop rule is lifted. If any fails, the one
  attempt has been spent, and the rule stands. *Hard photos:* under 95% of shapes found, that stop rule stands too.

## How it works

Written on 2026-12-26, after tuning on seeds 1 to 4 and before any photo of seeds 5, 6, 9 or 10 was scored.

1. **What a shape is worth.** An edge nobody laid out could run anywhere near a shape. So a shape earns, for every half metre of edge it explains, how
   much nearer the points lie to it than such an edge would: the log of a likelihood ratio.
2. **What it pays.** The same price for every number: 3 for a circle, 4 for a line, 5 for an arc. Where an edge departs from its shape, a wave may be
   taken in for two more numbers and a bend for one, at the same price. So an oval is not worth less for being oval; it pays for the two numbers.
   It pays also where it says there is an edge and the readable crop shows none.
3. **The price.** The same search is run on the open field around the formation. The price is 1.05 times what the best thing found there could bear, and
   never under 3. Wheel tracks in the field are left out of this, as their cause is known. Trampled crop is left in.
4. **The search.** The proposals, and shapes made from whatever edge they leave over, are fitted, cut to what is seen, and added, removed and
   exchanged until nothing helps. Pieces and wholes, lines and arcs, arcs and circles stand side by side, so this is also splitting, merging and changing kind.
   No random numbers are drawn.
5. **Where one shape stops.** At a metre or more of readable crop with no edge. A stretch flattened on both sides, as where a path crosses, hides the edge and does
   not end it. But two pieces in line either side of more than 5 m that nobody can see stay two. That they may be one is listed as undecided.
6. **What comes out.** Accepted shapes with their score, how much worse the next best list is, and near ties. Undecided shapes with the
   reason: too little for this photo's price, along a wheel track, a near tie, or one shape through a stretch not seen. Everything else measured is
   kept as outlines, "flattened, origin unknown".

**Not used anywhere:** symmetry, shared centres, equal radii, even spacing, round numbers, corners that meet, or how many other shapes were found.

**Settings that were chosen by looking at tuning photos** (seeds 1 to 4): the 5 m, the cut at 1 m, a line called "along a wheel track" within 1.5 m and 2 degrees
of one (one hard photo has its tramline marked about 4 degrees off), and the way empty crop is told from hidden crop.

**Frozen** on 2026-12-26 after a rehearsal on seeds 5 and 6, which changed nothing. `choose.py`, `fit.py` and the scorer are not touched between this commit and
the check on seeds 9 and 10.

## Scoring it again on a new map

`cropmap.py` was not touched. When the map changes:

    python src/benchmark/fit_bench.py remake <prepared photos>           # map, edges and proposals again; photo and today's trace kept
    python src/benchmark/choose_bench.py score --seeds 1-6 --jobs 4 --out DIR
    python src/benchmark/choose_bench.py report DIR --md REPORT.md --csv REPORT.csv

The open field is made again by itself. The scorer stops with an error if the map does not match the edges. A photo is prepared once with
`fit_bench.py prepare-one` (2 to 5 minutes each).

**Tests.** All 822 tests of the repository pass on the final code (54 files, Python 3.11, 2026-12-26).

**Tests.** All 826 tests pass with the short-arc marks in the scorer (Python 3.11, 2026-12-27).
