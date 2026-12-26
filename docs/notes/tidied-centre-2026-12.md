# The tidied layer's centre (2026-12-26)

The tidied (idealised) layer was drawn about a point slightly off the design's own centre. This
says what was wrong, what the fix does on the benchmark, and which saved traces are affected.

## In short

- **Fixed.** The tidied layer sat about 0.14 m off, to the right and down, on a design 60 m across.
  The fix is `743106c`, on `main` since pull request 102.
- **The measured layer does not change:** identical in all 170 benchmark runs.
- **The tidied layer overlaps the true design better** in 135 of 145 traces and worse in 5.
- **All 14 saved tidied layers are probably shifted**, by 0.1 to 0.3 m. None has been changed.

## The fault

To find the centre, the tracer shrinks its map to a small copy and turns the copy about its middle.
`_disc_map` put the design's centre half a pixel from the point `_turn` turns about. The centre
search made up for that by picking a point half a pixel off. One pixel of the copy stands for a
bigger distance on a bigger design, so the shift grew with size:

| Design across | Old centre off by | New |
|---|---|---|
| 30 m | 0.14 m (the search goes in 0.1 m steps) | 0 |
| 60 m | 0.14 m | 0 |
| 120 m | 0.42 m | 0 |

Each was tried 5- and 6-fold, on and off the middle of the picture.

`_turn`, the disc mask and the ring masks were right. `symmetry_centre`, `symmetry_scores`,
`_band_score`, `band_centres` and `band_symmetries` took the error only from `_disc_map`, so
the one change mends them all. The full-size averaging (`symmetrise`) turns about the point it is given and was right.

`CentreOfTheTurns` in `tests/test_tidied_parts.py` checks it: four tests, all of which fail on the old code.

## Old against new

Seed 1, whole suites, both on one cloud machine. The old code is `main` at `5cd6a12`; the new is the same
with only the centre fix, without the false-arc work now on `main`. Every run:
`data/benchmark/centre-fix-2026-12-26.csv`.

| Tidied layer | Default set (90 traces) | Harder set (55 traces) |
|---|---|---|
| Mean overlap with the true design | 0.822 to 0.889 | 0.854 to 0.914 |
| Better / worse by over 0.002 | 83 / 2 | 52 / 3 |
| Probes passed | 117 to 137 of 225 | 214 to 221 of 290 |
| Invented area, total | 470 to 461 m² | 374 to 395 m² |

- **Four of the five that got worse** lost under 0.015. The other is `loose_curves` on a hard photo: 0.728 to 0.690.
- **Fifteen probes that passed now fail**, all in the harder set: eight thin curves of `loose_curves` and two arcs of
  `linking_arcs` cut short, two traces of `ragged_gap` with crop invented, and three false triangles in one trace of
  `three_in_six`. More were gained than lost. `harder-designs-2026-12.md` ("The centre fix")
  has the harder set, whole pipeline, with the false-arc work too: that cures most of the invented area, but
  not the cut curves.
- **Six more traces now get a tidied layer**, all with the tracer alone. Matches score higher about the right centre,
  so weak symmetries can now pass the mark (`SYM_ACCEPT`).
  They are plain rings (`close_rings` twice, `concentric_rings`) and `ragged_and_12_sides` twice, `ragged_and_16_sides`
  once. The mark was set with the old centre and has not been looked at again.

One seed, so small differences mean little.

## The saved traces

Of the 17 accepted traces, 14 have a tidied layer. The photos are not in the repository, so the check used only the
saved files, in two ways:

1. **Centre.** Each measured layer was painted as a map and its centre found with the old code and the new.
   The old code gives exactly the saved centre on 11 of 14, and is within 0.1 m on the rest.
   The new code puts it further left and up on all 14.
2. **Position.** The tidied drawing was slid over the measured one to find where it fits best, to about 0.1 m.

Metres; x is to the right, y is up.

| Formation | Saved centre less new centre (x, y) | Tidied drawing sits off by (x, y) |
|---|---|---|
| CC-2020-GB-0005 | 0.2, -0.1 | 0.2, -0.1 |
| CC-2020-GB-0007 | 0.1, -0.1 | 0.1, -0.1 |
| CC-2020-GB-0014 | 0.1, -0.1 | 0.1, -0.2 |
| CC-2020-GB-0021 | 0.2, -0.1 | 0.2, -0.1 |
| CC-2020-GB-0023 | 0.1, -0.2 | 0.1, -0.1 |
| CC-2020-GB-0024 | 0.1, -0.2 | 0.2, 0 |
| CC-2021-GB-0004 | 0.1, -0.1 | 0, -0.2 |
| CC-2021-GB-0010 | 0.1, -0.2 | 0.1, -0.2 |
| CC-2021-GB-0015 | 0.2, -0.2 | 0, 0 |
| CC-2021-GB-0017 | 0.2, -0.1 | 0, 0 |
| CC-2021-GB-0021 | 0.1, -0.1 | 0.1, 0 |
| CC-2022-GB-0004 | 0.1, -0.1 | 0, -0.1 |
| CC-2022-GB-0011 | 0.2, -0.2 | 0.2, -0.2 |
| CC-2023-XX-0002 | 0.1, -0.1 | 0, -0.1 |

- **The two checks agree on 12 of 14.** On CC-2021-GB-0015 and CC-2021-GB-0017 the drawing as a whole shows no shift; why was
  not looked into.
- CC-2020-GB-0023 is the trace saved last (pull request 98). Its outer ring size was given to the check by hand, as its
  measured layer has no round outer ring.
- CC-2021-GB-0007, CC-2021-GB-0014 and CC-2022-GB-0012 have no tidied layer. The accepted drafts hold the same
  shapes as the accepted traces, so they are shifted too; the three rejected drafts have no tidied layer.
- **The analyses read only the measured layer**, so this fault does not touch them. The site draws the tidied layer, so its drawings are affected.
- Sliding the saved drawings would not mend them, as averaging about the wrong point also blurs and distorts
  shapes. They would have to be traced again, and shown to James before any is replaced.
