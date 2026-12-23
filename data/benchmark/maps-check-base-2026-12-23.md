Medians over runs (designs x seeds); err and threshold err on the same pixels. Worst: the run with the largest err.

| Stage | Condition | Light | Runs | Err % | Threshold err % | Confident wrong % | ECE | Area ratio | Tracks covered % | Worst err % (run) |
|---|---|---|---|---|---|---|---|---|---|---|
| A | hard | field | 40 | 2.50 | 2.47 | 1.68 | 0.0208 | 0.9269 | 99.9 | 26.09 (pictogram/5) |
| A | hard | local | 40 | 1.76 | 2.47 | 1.19 | 0.0141 | 0.9666 | 99.9 | 28.39 (pictogram/5) |
| A | shadow_60 | field | 28 | 4.37 | 4.38 | 3.31 | 0.0373 | 0.7404 | 100.0 | 58.18 (pictogram/6) |
| A | shadow_60 | local | 40 | 2.22 | 5.31 | 0.98 | 0.0205 | 0.9242 | 100.0 | 58.61 (pictogram/6) |
| A | shadow_40 | field | 14 | 58.52 | 58.48 | 54.91 | 0.5565 | 5.0557 | 100.0 | 65.34 (concentric_rings/6) |
| A | shadow_40 | local | 40 | 13.75 | 59.15 | 2.44 | 0.2734 | 1.6705 | 100.0 | 61.61 (pictogram/6) |
| B | hard | field | 39 | 1.93 | 1.95 | 1.15 | 0.0143 | 1.0442 | 99.5 | 4.61 (concentric_rings/5) |
| B | hard | local | 39 | 1.95 | 1.95 | 1.12 | 0.0153 | 1.0670 | 99.5 | 4.58 (concentric_rings/5) |

What the map leaves out: median and worst share of the map called low contrast; how much of what was called low contrast would have been read wrongly; and the least of a design covered (flattened crop in the image, damage included).

| Stage | Condition | Light | Low contrast %, median / worst | Of it wrong % | Least covered % (run) |
|---|---|---|---|---|---|
| A | hard | field | 0.0 / 0.0 | – | – |
| A | hard | local | 0.0 / 0.0 | – | – |
| A | shadow_60 | field | 0.0 / 94.3 | – | 40.0 (pictogram/5) |
| A | shadow_60 | local | 0.0 / 0.0 | – | 40.0 (pictogram/5) |
| A | shadow_40 | field | 93.9 / 94.3 | – | 40.0 (pictogram/5) |
| A | shadow_40 | local | 0.0 / 0.0 | – | 40.0 (pictogram/5) |
| B | hard | field | 0.0 / 0.0 | – | – |
| B | hard | local | 0.0 / 0.0 | – | – |

Under a shadow, 2 m clear of its edge (medians; in brackets the runs with more than 5% wrong, of those where at least 5% was read).

| Stage | Shadow | Light | Runs | Shade: read % | Shade: wrong % | In the light: read % | In the light: wrong % |
|---|---|---|---|---|---|---|---|
| A | shadow_60 | field | 40 | 97.6 | 13.92 (27 of 28) | 97.7 | 0.49 (0 of 27) |
| A | shadow_60 | local | 40 | 97.8 | 3.64 (10 of 40) | 97.9 | 0.40 (12 of 39) |
| A | shadow_40 | field | 40 | 0.0 | 10.62 (13 of 14) | 0.0 | 87.55 (9 of 13) |
| A | shadow_40 | local | 40 | 97.7 | 7.38 (34 of 40) | 97.9 | 14.56 (34 of 39) |

Failed runs: 1
- pictogram/hard/B/5: SystemExit: CC-0000-BM-0005: no ring in the draft

Local light against field, per design (median err %, all stages and conditions):

| Design | Field | Local |
|---|---|---|
| ring_5_discs | 2.24 | 1.95 |
| ring_6_discs | 2.48 | 1.99 |
| ring_8_discs | 3.06 | 2.31 |
| extra_disc | 2.06 | 1.73 |
| missing_disc | 1.95 | 1.74 |
| small_disc | 1.88 | 1.75 |
| moved_disc | 2.02 | 1.80 |
| bit_ring | 2.43 | 1.98 |
| hand_built_discs | 2.27 | 1.87 |
| out_of_round | 2.04 | 2.22 |
| concentric_rings | 3.97 | 8.10 |
| close_rings | 3.36 | 2.17 |
| thin_outer_ring | 2.94 | 2.86 |
| spokes | 3.61 | 3.74 |
| spokes_one_missing | 3.58 | 3.60 |
| pinwheel | 4.08 | 2.35 |
| star | 2.21 | 1.65 |
| standing_islands | 17.96 | 8.34 |
| flower | 4.55 | 4.39 |
| pictogram | 24.18 | 26.96 |
