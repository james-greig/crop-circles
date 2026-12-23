Medians over runs (designs x seeds); err and threshold err on the same pixels. Worst: the run with the largest err.

| Stage | Condition | Light | Runs | Err % | Threshold err % | Confident wrong % | ECE | Area ratio | Tracks covered % | Worst err % (run) |
|---|---|---|---|---|---|---|---|---|---|---|
| A | hard | field | 40 | 2.30 | 2.28 | 1.73 | 0.0195 | 0.9357 | 99.9 | 16.95 (standing_islands/5) |
| A | hard | local | 40 | 1.89 | 2.55 | 1.29 | 0.0152 | 0.9682 | 99.9 | 7.59 (standing_islands/5) |
| A | shadow_60 | field | 40 | 0.81 | 0.81 | 0.56 | 0.0068 | 0.9841 | 100.0 | 22.94 (standing_islands/5) |
| A | shadow_60 | local | 40 | 0.67 | 0.89 | 0.50 | 0.0058 | 0.9868 | 100.0 | 24.79 (standing_islands/5) |
| A | shadow_40 | field | 40 | 0.48 | 0.48 | 0.36 | 0.0040 | 0.9953 | 100.0 | 2.46 (pictogram/5) |
| A | shadow_40 | local | 40 | 0.35 | 0.49 | 0.26 | 0.0029 | 0.9990 | 100.0 | 2.47 (pictogram/5) |
| B | hard | field | 40 | 0.85 | 1.98 | 0.23 | 0.0034 | 0.9890 | 99.5 | 1.71 (spokes/5) |
| B | hard | local | 40 | 0.79 | 2.00 | 0.23 | 0.0027 | 1.0088 | 99.0 | 1.63 (spokes/5) |

What the map leaves out: median and worst share of the map called low contrast; how much of what was called low contrast would have been read wrongly; and the least of a design covered (flattened crop in the image, damage included).

| Stage | Condition | Light | Low contrast %, median / worst | Of it wrong % | Least covered % (run) |
|---|---|---|---|---|---|
| A | hard | field | 4.0 / 6.6 | 5.4 | 41.2 (pictogram/6) |
| A | hard | local | 1.6 / 3.9 | 1.2 | 41.2 (pictogram/6) |
| A | shadow_60 | field | 27.9 / 37.6 | 11.4 | 40.0 (pictogram/5) |
| A | shadow_60 | local | 27.8 / 36.9 | 11.9 | 40.0 (pictogram/5) |
| A | shadow_40 | field | 30.5 / 39.6 | 11.6 | 41.6 (pictogram/5) |
| A | shadow_40 | local | 30.5 / 39.1 | 11.7 | 41.7 (pictogram/5) |
| B | hard | field | 0.2 / 2.6 | 1.6 | 100.0 (bit_ring/5) |
| B | hard | local | 0.0 / 2.4 | 3.9 | 100.0 (bit_ring/5) |

Under a shadow, 2 m clear of its edge (medians; in brackets the runs with more than 5% wrong, of those where at least 5% was read).

| Stage | Shadow | Light | Runs | Shade: read % | Shade: wrong % | In the light: read % | In the light: wrong % |
|---|---|---|---|---|---|---|---|
| A | shadow_60 | field | 40 | 0.0 | 92.58 (4 of 5) | 97.9 | 0.44 (0 of 39) |
| A | shadow_60 | local | 40 | 0.0 | 92.58 (4 of 5) | 97.9 | 0.32 (0 of 39) |
| A | shadow_40 | field | 40 | 0.0 | 0.56 (0 of 1) | 97.7 | 0.44 (0 of 39) |
| A | shadow_40 | local | 40 | 0.0 | 0.56 (0 of 1) | 97.7 | 0.32 (0 of 39) |

Failed runs: 0

Local light against field, per design (median err %, all stages and conditions):

| Design | Field | Local |
|---|---|---|
| ring_5_discs | 0.69 | 0.66 |
| ring_6_discs | 0.86 | 0.83 |
| ring_8_discs | 0.96 | 0.85 |
| extra_disc | 0.63 | 0.62 |
| missing_disc | 0.74 | 0.75 |
| small_disc | 0.77 | 0.77 |
| moved_disc | 0.81 | 0.72 |
| bit_ring | 0.74 | 0.68 |
| hand_built_discs | 0.84 | 0.76 |
| out_of_round | 0.79 | 0.78 |
| concentric_rings | 0.99 | 0.75 |
| close_rings | 0.72 | 0.62 |
| thin_outer_ring | 1.51 | 1.39 |
| spokes | 1.26 | 1.17 |
| spokes_one_missing | 1.22 | 1.12 |
| pinwheel | 1.00 | 0.90 |
| star | 1.07 | 0.60 |
| standing_islands | 7.84 | 2.77 |
| flower | 1.90 | 1.81 |
| pictogram | 1.74 | 1.73 |
