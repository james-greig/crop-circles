# Harder designs for the tracing benchmark (2026-12-25)

The benchmark could not show the gain from the December fix to the tidied layer,
because none of its 20 designs had the faults that fix was for ("Parts lost by
the tidying", `docs/benchmark.md`). This adds a separate set of 14 designs that
do have them, and says how today's tracer does on it.

"Measured" is the trace as read from the photo. "Tidied" is the idealised layer,
which the tracer makes from it when it finds a symmetry. "Today" is `main` at
`7557b6b`. "Before the fix" is the tracer at `f03c520`, the parent of `da9a166`.

## In short

- **The set does its job.** It tells the tracer before the fix from today's on
  five of the 14 designs. On four of them today's is clearly better.
- **Nothing old has changed.** The default suite gives the same result before and
  after, to the byte.
- **The measured layer mostly holds up:** overlap with the true design 0.95 to
  1.00 on clean and typical photos. It has three faults: rings with 9, 12 or 16
  sides are drawn as circles, every time; a thin curve is broken where it runs
  along a wheel track; and a ragged round edge often gets straight sides.
- **The tidied layer does not.** It adds arcs where no crop is flattened, paints
  out triangles, loses thin curves, and is always about 14 cm off centre.

Nothing in the tracer was changed here. The shift and the false arcs have since
been fixed on another branch, checked on this set in "The centre fix" below.

## The designs

All are invented, about 60 m across, and in `harder()` in
`src/benchmark/designs.py`. Run them with `--set harder`. The default suite does
not include them.

| Design | What it is | The fault it is for |
|---|---|---|
| `covered_disc` | Centre disc in a standing gap with a ragged edge | An area drawn over the disc and its gap |
| `gapped_rings` | Centre disc, two inner rings, standing gaps between | The same, over the gaps |
| `two_in_six` | Two triangles inside a six-fold design | Parts with their own symmetry copied round or lost |
| `three_in_six` | Three triangles inside a six-fold design | The same |
| `two_in_eight` | Two triangles inside an eight-fold design | The same |
| `loose_curves` | Six curves 0.35 m wide, up to 0.45 m out of place | Averaging copies that do not overlap |
| `ring_aside` | Thin ring centred 0.8 m from the design's centre | The ring averaged away |
| `strip_ring` | Thin flattened ring between a round standing edge and ten triangles' bases | The strip lost, or its edge given corners |
| `ragged_and_9_sides`, `_12_`, `_16_` | A ragged round ring beside one with 9, 12 or 16 straight sides | Round edges made sided, or sided edges made round |
| `ragged_gap` | A ragged round edge beside a narrow standing gap | The edge given corners, or the gap filled |
| `linking_arcs` | Five discs joined by arcs 0.45 m wide | Arcs lost or cut short |
| `no_linking_arcs` | The same discs, no arcs | False arcs |

`two_in_eight` and `ragged_gap` were added after the first results: the other
twelve did not reach two parts of the December fix. So they were chosen to tell
the two tracers apart, and their doing so is no surprise. The others were
settled before any run.

Each design has probes: small yes-or-no checks of the part that went wrong.
Their code is `src/benchmark/faults.py`. They ask whether a ring or gap is there,
whether a circle is the right size and in the right place, whether 80% of a
curve is traced, whether a sided ring keeps its corners, whether a round edge
has none, and whether over 1 m² is traced where no crop is flattened.

`tests/test_harder_designs.py` checks that the scorer gives every design's own
truth no error, and that each kind of probe fails on a hand-made trace with its
fault.

## Before the fix against today

Both ran on the same machine with the same designs, photos and scorer: 140 runs
each, seeds 1 and 2. The older one also lacks two later fixes to round edges
(`c203eaa`, `f945eef`), so a difference can come from any of the three.

| Design | Layer | Overlap, before | Overlap, today | What went wrong before |
|---|---|---|---|---|
| `gapped_rings` | measured | 0.901 | 0.975 | A gap painted over (about 61 m²), all 10 runs |
| `gapped_rings` | tidied | 0.848 | 0.906 | The same |
| `ring_aside` | tidied | 0.681 | 0.893 | Thin ring lost or broken, all 10 runs |
| `two_in_eight` | tidied | 0.809 | 0.860 | Triangles lost, or two false ones added, all 8 clean and typical runs |
| `ragged_gap` | both | – | – | Gap filled (98.7 m²) in 2 of 20 traces; a third was worse for another reason |
| `loose_curves` | tidied | 0.737 | 0.741 | Mixed: see below |

Overlap is the mean over the ten runs.

- **`loose_curves` is not a clear gain.** On hard photos today's tracer keeps
  three or four more curves. On typical ones it loses two or three more in three
  of the four runs. Both tracers do badly.
- **Nine designs give the same trace before and after:** `covered_disc`,
  `two_in_six`, `three_in_six`, `strip_ring`, the three sided ones,
  `linking_arcs` and `no_linking_arcs`. They are kept as fair tests. Today's
  tracer fails six of them on the very fault they are for (below). The other three
  (`covered_disc`, `three_in_six`, `strip_ring`) guard faults that could come back.
- `covered_disc` was meant to show the painted-over centre disc of
  CC-2020-GB-0005. Neither tracer paints over it, even with a rougher edge in
  trials, so that exact fault is covered only by `gapped_rings` and the unit
  tests in `tests/test_tidied_parts.py`.

## Where today's tracer fails

280 runs: 14 designs, seeds 1 to 4, the tracer alone (stage A: clean, typical)
and the whole pipeline (stage B: clean, typical, hard). Each cell is the middle
overlap with the true design, then probes passed, whole pipeline.

| Design | Measured: clean | typical | hard | Tidied: clean | typical | hard |
|---|---|---|---|---|---|---|
| `covered_disc` | 0.99, 16/16 | 0.97, 16/16 | 0.91, 16/16 | 0.87, 12/16 | 0.84, 9/16 | 0.80, 10/16 |
| `gapped_rings` | 0.99, 28/28 | 0.98, 28/28 | 0.94, 28/28 | 0.90, 28/28 | 0.89, 27/28 | 0.91, 27/28 |
| `two_in_six` | 1.00, 20/20 | 0.99, 20/20 | 0.94, 19/20 | 0.86, 8/20 | 0.80, 8/20 | 0.84, 8/20 |
| `three_in_six` | 0.98, 27/28 | 0.97, 28/28 | 0.90, 28/28 | 0.86, 28/28 | 0.73, 23/28 | 0.84, 22/28 |
| `two_in_eight` | 0.99, 20/20 | 0.98, 20/20 | 0.92, 20/20 | 0.85, 16/20 | 0.85, 16/20 | 0.79, 16/20 |
| `loose_curves` | 0.96, 26/28 | 0.95, 27/28 | 0.88, 26/28 | 0.73, 11/28 | 0.72, 6/28 | 0.71, 7/28 |
| `ring_aside` | 0.99, 16/16 | 0.97, 16/16 | 0.90, 16/16 | 0.90, 16/16 | 0.87, 15/16 | 0.86, 12/16 |
| `strip_ring` | 1.00, 20/20 | 0.99, 20/20 | 0.96, 20/20 | 0.93, 16/20 | 0.93, 16/20 | 0.92, 15/20 |
| `ragged_and_9_sides` | 0.98, 16/20 | 0.98, 16/20 | 0.95, 16/20 | none | none | 0.91, 2/5 |
| `ragged_and_12_sides` | 0.99, 16/20 | 0.98, 16/20 | 0.95, 16/20 | none | none | 0.89, 2/5 |
| `ragged_and_16_sides` | 0.99, 16/20 | 0.98, 16/20 | 0.95, 16/20 | none | none | 0.90, 3/5 |
| `ragged_gap` | 0.99, 17/20 | 0.98, 17/20 | 0.95, 13/20 | 0.92, 12/20 | 0.92, 12/20 | 0.92, 10/20 |
| `linking_arcs` | 0.99, 23/24 | 0.97, 23/24 | 0.89, 22/24 | 0.80, 21/24 | 0.75, 18/24 | 0.72, 14/24 |
| `no_linking_arcs` | 0.99, 12/12 | 0.97, 12/12 | 0.89, 12/12 | 0.85, 12/12 | 0.80, 10/12 | 0.84, 10/12 |

### In the measured layer

1. **Sided rings are drawn as perfect circles.** All 60 traces of the 9-, 12- and
   16-sided rings, even from a perfect overhead picture. The 9-sided ring's
   corners stand 0.6 m proud of its sides, so this is not a matter of grain. It is
   the kind of silent perfecting the project rules out, and the usual scores
   hide it: overlap stays at 0.95 to 0.99. `docs/benchmark.md` says 9 and 12
   sides are kept. That is true of the one step it describes
   (`round_outline`), but here the ring is already a circle by the end. The
   earlier circle search looks the likely cause; that has not been confirmed.
2. **A thin curve that runs along a wheel track is broken there.** One arc of
   `linking_arcs` on seed 4 and one curve of `loose_curves` on seed 2 lose a
   quarter to three quarters of their length, in all five conditions. Those are the two with a long
   stretch (12 m and 7 m) within half a metre of a track. On the other seeds,
   where they only cross tracks, the same two are traced whole. One other curve
   was cut short in one clean run and another in one hard run, not explained.
3. **A ragged round edge is given straight sides** in `ragged_gap`: 13 of 20
   traces, with a fifth to nine-tenths of the edge straight. The ragged edges of
   the three sided designs have no narrow gap beside them, and stay round in all 60.

### In the tidied layer

4. **Arcs are added on bare standing crop.** Counting only the designs with no
   other reason to fail, over 1 m² was added in 3 of 32 clean, 14 of 32 typical
   and 24 of 35 hard whole-pipeline traces; the measured layer did so in 2 of
   132. The worst is 143 m², on `three_in_six`. Most are false arcs, copied round
   by the symmetry. A separate piece of work is on this fault. Compare it on
   `no_linking_arcs`, `three_in_six` and `covered_disc`.
5. **Everything is shifted by about 14 cm.** On every design where this was
   checked, the tidied centre comes out 0.10 m off both across and up the page, even
   from a perfect picture. Through the whole pipeline the shift is about 0.2 m. The cause is half a pixel: `_disc_map` puts the centre
   at the middle of its 256-pixel copy, and `_turn` turns that copy about a point
   half a pixel away. Correcting it in a scratch copy brought the centre back
   to zero on the two designs tried. The shift grows with the design's size. It seems to be most of why a clean trace's overlap
   falls from about 0.99 to 0.90 once tidied, and it fails several circle probes, which allow 0.15 m or so.
   Real formations were shifted too. Another session checked 14 with a tidied
   layer: with the shift fixed, 13 fit the crop map better, by up to 0.038 in
   overlap, and the other is 0.0008 lower
   (`docs/notes/real-photo-checks-2026-12-25.md`, section 8, on branch
   `geometry/real-checks-2026-12-25`).
6. **The two triangles of `two_in_six` are painted out** in all 20 traces. The design
   is read as three-fold (19 of 20), which neither the six discs nor the two
   triangles are. `two_in_eight` is read as eight-, four- or two-fold depending on
   the photo, and keeps its triangles.
7. **Loose thin curves are lost or misplaced:** 37 of 140 probes pass, against
   133 of 140 in the measured layer.
8. **Linking arcs are cut short** in some runs of every condition, most on hard
   photos (14 of 24 probes pass, counting the one for false arcs).
9. **A false two-fold symmetry can wreck a trace.** On seed 3, typical, tracer alone, the
   12- and 16-sided designs were read as two-fold and their overlap fell from
   about 0.98 to 0.44 and 0.41. It happened once for each.

## The centre fix

The shift (fault 5) was fixed by another session on `geometry/tidy-centre`
(`743106c`). The false-arc branch, `claude/zen-bardeen-04srg5`, includes that fix
as well as its own work on fault 4. Neither was on `main` when this was written.

All 14 designs were run through the whole pipeline on seed 1, on one machine, with
`main` at `98b42b7`, with `main` plus the centre fix, and with the false-arc branch at
`21b52bf`. Eleven designs get a tidied layer on this seed (the three sided ones do
not), so each cell is over 11 traces.

| Tidied layer | Photos | `main` | Centre fix | Centre fix and false-arc work |
|---|---|---|---|---|
| Mean overlap with the true design | clean | 0.862 | 0.935 | 0.935 |
| | typical | 0.812 | 0.877 | 0.931 |
| | hard | 0.818 | 0.854 | 0.924 |
| Probes passed, of 58 | clean | 48 | 50 | 52 |
| | typical | 34 | 38 | 46 |
| | hard | 38 | 40 | 48 |
| Traces with over 1 m² added on standing crop | clean | 2 | 2 | 1 |
| | typical | 9 | 8 | 1 |
| | hard | 9 | 10 | 3 |

- **The shift is gone.** The symmetry centre was (0.1, -0.1) m on every design
  looked at and is now (0, 0). On the three designs with a disc or edge to
  measure it by, the tidied layer was 0.15 to 0.21 m off and is now 0.01 to 0.08 m off.
  Most of what is left on clean and typical photos is the centre search's own step:
  it looks every 0.1 m, so it can be up to 0.05 m out each way.
- **The measured layer does not change** with the centre fix: all 42 are identical.
  With the false-arc work two of the 42 change, both on hard photos (`ring_aside` and
  `two_in_eight`), each 0.003 lower in overlap with a little more damage traced.
- **The two belong together.** With both, all 33 tidied traces overlap the truth
  better than on `main`, by 0.03 to 0.26. The centre fix alone makes two hard ones
  worse (`loose_curves` by 0.039, `no_linking_arcs` by 0.003).
- **Still wrong with both:** `two_in_six` loses its triangles every time, which is the
  one added-area failure left on clean and typical photos and one of the three on
  hard. Most loose thin curves are cut short. On the typical photo of `linking_arcs`
  two arcs that `main` kept are cut to 36% and 57% of their length; this comes in with
  the centre fix. The sided rings (fault 1) are still circles.

This is one seed, so small differences mean little. Reports: `harder-main-`,
`harder-centre-fix-` and `harder-centre-and-arcs-`, all `2026-12-26`.

## The default suite is unchanged

The default suite was run on seed 1 at every condition, with the benchmark code
from before this work and with the new code: 100 runs each, same machine, same
tracer. All 100 match in every number and every shape, and the two reports are
the same file, byte for byte (`suite-check-2026-12-25`). The other sets
(`thin`, `departures`, `empty`) are also unchanged. The pass marks were not touched.

## The twins, five seeds

Eleven pairs of designs, alike but for one flaw, whole pipeline, measured layer.
Seeds 4 and 5 are new. Seeds 1 to 3 were run again here and give all 99 pairs
exactly as in the saved report (`twins-2026-12-25.csv`), so the five are
comparable. That makes 55 pairs in each condition.

| | Clean | Typical | Hard | All 165 |
|---|---|---|---|---|
| Part found in the neat twin | 100% | 100% | 98.2% | 99.4% |
| Part found in the flawed twin | 100% | 100% | 96.4% | 98.8% |
| Difference (pass: within 2 points) | 0.0, passes | 0.0, passes | 1.8, passes | 0.6, passes |
| Flaw kept in the trace | 29 of 55 | 29 of 55 | 27 of 55 | 85 of 165 |

- **The "within 2 points" rule is met in every condition, on hard photos only
  just.** There one neat part and two flawed ones were missed, all spokes. One
  more missed flawed part would make it 3.6 points and a fail. With 55 pairs the
  rule can now be applied, but one pair still decides it.
- **Passing it does not mean the tracer is neutral.** It keeps about half the
  flaws. All 45 radius flaws and all 15 missing spokes are kept. None of the 30
  ovals is, nor any of the 30 centres 10 or 20 cm apart. Of the centres 30 cm apart,
  5 of 15 are kept, and of the spokes turned by 1 degree, 5 of 15. This is what seeds
  1 to 3 already showed.
- On hard photos, true shapes found over all 14 twin designs falls to 96.9%, just under
  the 97% mark (seeds 1 to 3 alone gave 98.4%). On seeds 4 and 5 most of the disc
  designs lose one shape.

## How it was run

- One cloud machine, Python 3.11, OpenCV reading the photos. Figures from other
  machines should not be compared with these.
- The older tracer is `vectorise.py` from `f03c520` in today's code. On three
  runs, using the whole older `src/geometry` gave the same result exactly.
- Seeds 101 to 108 were not run. No real photo or formation was used.
- Reports in `data/benchmark/`: `harder-`, `harder-before-fix-`, `suite-check-` and
  `twins-five-seeds-`, all `2026-12-25`.

```bash
~/research/crop-circles-env/bin/python src/benchmark/run.py all --set harder --seeds 1-4 --out <dir>
```

## Limits

- Four seeds, and two for the older tracer. Counts here are small.
- The designs are clean inventions. They hold the faults seen so far, not those
  still to be found.
- The "angles" line in the `harder` report means nothing on this set: the
  arcs' ends lie inside discs, where no trace can show them.
- "Invented m²" in the reports counts only pieces more than 0.6 m wide, so most
  false arcs do not show there. Read the "nothing traced on standing crop" probe.
