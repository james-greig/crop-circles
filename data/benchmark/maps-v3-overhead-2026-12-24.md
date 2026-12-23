Medians over runs (designs x seeds); err and threshold err on the same pixels. Worst: the run with the largest err.

| Stage | Condition | Light | Runs | Err % | Threshold err % | Confident wrong % | ECE | Area ratio | Tracks covered % | Worst err % (run) |
|---|---|---|---|---|---|---|---|---|---|---|
| A | hard | field | 77 | 2.15 | 2.13 | 1.50 | 0.0178 | 0.9523 | 100.0 | 13.05 (standing_islands/6) |
| A | hard | local | 77 | 1.48 | 2.11 | 1.01 | 0.0125 | 0.9821 | 100.0 | 7.03 (pictogram/6) |
| A | shadow_60 | field | 117 | 0.85 | 0.85 | 0.65 | 0.0071 | 0.9857 | 100.0 | 32.63 (standing_islands/4) |
| A | shadow_60 | local | 117 | 0.69 | 0.87 | 0.50 | 0.0057 | 0.9883 | 100.0 | 32.87 (standing_islands/4) |
| A | shadow_40 | field | 117 | 0.54 | 0.54 | 0.39 | 0.0045 | 0.9957 | 100.0 | 4.16 (standing_islands/4) |
| A | shadow_40 | local | 117 | 0.37 | 0.54 | 0.27 | 0.0030 | 0.9999 | 100.0 | 4.31 (standing_islands/4) |
| A | shadow_15 | field | 78 | 0.50 | 0.50 | 0.39 | 0.0043 | 0.9970 | 100.0 | 3.61 (pictogram/3) |
| A | shadow_15 | local | 78 | 0.33 | 0.50 | 0.25 | 0.0028 | 1.0015 | 100.0 | 3.46 (pictogram/3) |

What the map leaves out: median and worst share of the map called low contrast; how much of what was called low contrast would have been read wrongly; and the least of a design covered (flattened crop in the image, damage included).

| Stage | Condition | Light | Low contrast %, median / worst | Of it wrong % | Least covered % (run) |
|---|---|---|---|---|---|
| A | hard | field | 0.0 / 0.5 | 2.2 | 41.2 (pictogram/6) |
| A | hard | local | 0.0 / 0.3 | 0.2 | 41.2 (pictogram/6) |
| A | shadow_60 | field | 37.2 / 42.8 | 12.1 | 87.5 (pictogram/3) |
| A | shadow_60 | local | 36.4 / 42.8 | 11.9 | 87.5 (pictogram/3) |
| A | shadow_40 | field | 39.4 / 45.4 | 12.1 | 86.9 (pictogram/3) |
| A | shadow_40 | local | 39.0 / 45.5 | 12.1 | 86.9 (pictogram/3) |
| A | shadow_15 | field | 43.1 / 47.5 | 11.8 | 85.3 (pictogram/2) |
| A | shadow_15 | local | 43.1 / 47.6 | 11.9 | 86.0 (pictogram/2) |

Under a shadow, 2 m clear of its edge (medians; in brackets the runs with more than 5% wrong, of those where at least 5% was read).

| Stage | Shadow | Light | Runs | Shade: read % | Shade: wrong % | In the light: read % | In the light: wrong % |
|---|---|---|---|---|---|---|---|
| A | shadow_60 | field | 117 | 0.0 | 91.46 (13 of 15) | 97.9 | 0.46 (0 of 117) |
| A | shadow_60 | local | 117 | 0.0 | 91.57 (13 of 15) | 97.9 | 0.33 (0 of 117) |
| A | shadow_40 | field | 117 | 0.0 | 0.11 (0 of 1) | 97.8 | 0.46 (0 of 117) |
| A | shadow_40 | local | 117 | 0.0 | 0.26 (0 of 1) | 97.8 | 0.33 (0 of 117) |
| A | shadow_15 | field | 78 | 0.0 | 0.00 (0 of 1) | 94.6 | 0.49 (0 of 78) |
| A | shadow_15 | local | 78 | 0.0 | 0.00 (0 of 2) | 94.6 | 0.33 (0 of 78) |

Failed runs: 0

Local light against field, per design (median err %, all stages and conditions):

| Design | Field | Local |
|---|---|---|
| ring_5_discs | 0.53 | 0.35 |
| ring_6_discs | 0.52 | 0.38 |
| ring_8_discs | 0.59 | 0.41 |
| extra_disc | 0.49 | 0.31 |
| missing_disc | 0.44 | 0.29 |
| small_disc | 0.46 | 0.32 |
| moved_disc | 0.48 | 0.33 |
| bit_ring | 0.46 | 0.34 |
| hand_built_discs | 0.48 | 0.34 |
| out_of_round | 0.47 | 0.31 |
| concentric_rings | 0.74 | 0.52 |
| close_rings | 0.75 | 0.39 |
| thin_outer_ring | 0.50 | 0.40 |
| spokes | 0.78 | 0.70 |
| spokes_one_missing | 0.73 | 0.65 |
| pinwheel | 0.74 | 0.43 |
| star | 1.50 | 0.87 |
| standing_islands | 3.98 | 2.42 |
| flower | 1.91 | 2.11 |
| pictogram | 3.26 | 3.16 |
