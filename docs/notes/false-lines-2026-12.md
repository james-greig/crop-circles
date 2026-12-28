# Lines drawn where there is nothing (28 December 2026)

James asked for the false lines to be mended ("Fix the false lines"). [rough-photos-2026-12.md](rough-photos-2026-12.md) had found that today's
tracer (`src/geometry/vectorise.py`) draws 3,758 m of line on 114 rough synthetic photos where nothing changes in the crop.

## A correction first

That count, and the 6,254 m of false line in [second-look-2026-12.md](second-look-2026-12.md), include line that nobody sees. Pieces are painted one
over another: a gap in a ring is standing crop painted over a whole circle, and the circle's edge under it was counted. Counting only what shows in
the finished drawing (`fit_bench.shown`):

| Today's tracer, metres | counted before | shows |
|---|---|---|
| seeds 41-59: on nothing | 3,758 | 2,625 |
| seeds 41-59: all false | 5,970 | 4,682 |
| seeds 60-78: on nothing | 3,875 | 2,704 |
| seeds 60-78: all false | 6,254 | 4,896 |

The new layer's 659 m was not counted again this way, so the two are not to be set side by side until it is. The flag's figures move
little: on seeds 60-78 74.3% of what it flags is false instead of 69.7%, and it catches 16.0% of the false line instead of 19.6%.

## Where it comes from

What shows, seeds 41-59, in metres:

| Drawn by | true | damage | wheel track | nothing |
|---|---|---|---|---|
| outlines | 15,615 | 389 | 132 | 1,575 |
| straight and bent paths | 8,654 | 1,083 | 33 | 342 |
| **curves found last (`thin_curves`)** | **46** | 4 | **329** | **419** |
| circles and discs | 46,626 | 51 | 36 | 266 |
| rings and arcs found early | 5,476 | 0 | 1 | 16 |

- **The curves found last are the one step that is mostly wrong**: 94% false. They are long bows of 12 to 33 m beside wheel tracks, on a few crops.
- **The rest of "nothing" is mostly not lines from nowhere.** 87% of it is in stretches under 3 m, on lines that elsewhere follow a real edge: an outline
  that wobbles off by more than 0.35 m and comes back. That is a matter of accuracy, not of false lines, and is not touched here.
- **Damage is crop that really is flattened.** A line round it is an honest measurement.

## Why, and the mend

Nothing is read inside a wheel track's corridor, and a curve is carried on across what a track hides. But the rim of the corridor is itself a ridge on
rough crop. So a bow that crept along two or three corridors, mostly hidden and otherwise lying on their rims, passed as a curve 10 m long.

Away from the tracks the two kinds part cleanly. On seeds 41-78 every one of the 42 false curves had 3.9 m or less of its length further than 1.3 m from every track; every one of
the 9 true ones had 7.8 m or more. So: **a curve must run at least 4 m clear of every track** (`CURVE_CLEAR_M`, `CURVE_BESIDE_M`). Those left out are
counted in the trace's `info.curves_on_tracks`. The rule looks at tracks only, never at the design.

The limit was 5 m at first. On designs with real thin curves (below) that lost two true curves, 4.2 and 4.7 m clear, so it was lowered to 4 m before the check.
That is close to the worst false curve (3.9 m).

Two earlier forms were tried and dropped, for they lost true curves: 10 m that can be read, and no more than half the length along one track. The second lost a real
arc of CC-2021-GB-0017.

**What it costs**: a true thin curve that runs within 1.3 m of a track for nearly all its length is no longer drawn.

## On photos already seen

| | old: true / false | new: true / false |
|---|---|---|
| seeds 41-59, the 11 photos of 114 that had late curves | 46 / 752 | 25 / 0 |
| seeds 60-78, the 17 photos of 114 that had late curves | 402 / 779 | 371 / 1 |
| seeds 0-18, `thin_curves`, `loose_curves`, `linking_arcs`, 57 photos | 5,456 / 474 | 5,391 / 156 |

Metres of edge that shows, both sides of a curve. In the first two rows the true metres lost are pieces of false bows that crossed the design: no true curve was lost.
In the third, 98.8% of the true line is kept, and about one true curve is still lost (`loose_curves.rough.15`, 22 m).
Every other shape is the same on all 85 photos. Each photo of the third row: `data/benchmark/false-lines-trial-2026-12-28.csv`.

## The check: marks set before it was run

Seeds 79-97, never used, once: `rough_bench.py keys --seeds 79-97` (114 photos of designs with no thin curves but `thin_outer_ring`), and
`thin_curves` and `loose_curves` on the same 19 crops (38 photos). Old tracer (`14ee063`) and new on the same photo, by
`src/benchmark/false_lines_bench.py`; only line that shows.

1. False line in the late curves falls by at least 80%, over the 114.
2. At least 95% of the true line in the late curves is kept, over the 38.
3. Every other shape is the same, on all 152.

If the old tracer draws under 100 m of false curve on the 114, mark 1 tells nothing and is to be called so.

## What came out (seeds 79-97, run once, 152 photos)

**All three marks are met.** Metres of edge that shows:

| Mark | Old | New | |
|---|---|---|---|
| 1. False line in the late curves, 114 photos | 924 | 0 | met (at least 80% less) |
| 2. True line in the late curves, 38 photos | 4,530 | 4,457 (98.4%) | met (at least 95%) |
| 3. Every other shape the same | | 152 of 152 | met |

- **It mends one cause, not all false line.** In the whole drawing, over the 114, false line falls from 5,474 to 4,550 m, by 17%. What is left is mostly
  outlines that wobble off a real edge and paths along damage, as above.
- **The false curves are lumped**: nearly all are on three crops (CC-2023-GB-0005, CC-2022-GB-0011, CC-2021-GB-0007). On most crops the rule does nothing.
- **Some true curve is lost** on designs with thin curves: 36 m on `loose_curves.rough.86` and 23 m on `thin_curves.rough.93` are the most.
- **Some false curve is left** there: 176 m of 425.

## The 17 real formations

Traced on the Mac with the old tracer and the new, in the private cache. All 17 tidied layers are the same. The measured layers are the same but for one
false bow on CC-2021-GB-0017, now left out; its four real thin arcs stay, and so do the six curves of CC-2020-GB-0021. No saved trace was replaced.

All 1,011 tests ran: 2 skipped, none failed. Each photo's figures: `data/benchmark/false-lines-check-2026-12-28.csv`. Photos, pictures and scripts: the
private cache, `benchmark/false-lines-2026-12-28`.
