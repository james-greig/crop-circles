Medians over runs (designs x seeds); err and threshold err on the same pixels. Worst: the run with the largest err.

| Stage | Condition | Light | Runs | Err % | Threshold err % | Confident wrong % | ECE | Area ratio | Tracks covered % | Worst err % (run) |
|---|---|---|---|---|---|---|---|---|---|---|
| A | hard | field | 40 | 2.51 | 2.50 | 1.76 | 0.0209 | 0.9340 | 99.9 | 16.95 (standing_islands/5) |
| A | hard | local | 40 | 1.77 | 2.48 | 1.20 | 0.0143 | 0.9738 | 99.9 | 7.59 (standing_islands/5) |
| A | shadow_60 | field | 40 | 0.81 | 0.81 | 0.56 | 0.0067 | 0.9842 | 100.0 | 23.46 (standing_islands/5) |
| A | shadow_60 | local | 40 | 0.67 | 0.89 | 0.50 | 0.0058 | 0.9868 | 100.0 | 24.80 (standing_islands/5) |
| A | shadow_40 | field | 40 | 0.48 | 0.48 | 0.35 | 0.0040 | 0.9953 | 100.0 | 2.46 (pictogram/5) |
| A | shadow_40 | local | 40 | 0.35 | 0.49 | 0.26 | 0.0029 | 0.9990 | 100.0 | 2.47 (pictogram/5) |
| A | faint | field | 24 | 3.62 | 3.52 | 1.61 | 0.0192 | 0.9033 | – | 20.09 (standing_islands/5) |
| A | faint | local | 40 | 6.75 | 6.27 | 1.42 | 0.0499 | 1.1135 | – | 23.90 (flower/6) |
| A | pale_tracks | field | 40 | 9.85 | 9.87 | 9.50 | 0.0973 | 2.0408 | 0.0 | 14.11 (pictogram/6) |
| A | pale_tracks | local | 40 | 9.95 | 9.86 | 9.72 | 0.0986 | 2.0568 | 0.0 | 14.38 (pictogram/6) |
| B | hard | field | 40 | 0.83 | 1.66 | 0.21 | 0.0036 | 0.9820 | 99.7 | 1.69 (spokes/5) |
| B | hard | local | 40 | 0.71 | 1.66 | 0.17 | 0.0024 | 0.9992 | 99.7 | 1.73 (spokes/5) |

What the map leaves out: median and worst share of the map called low contrast; how much of what was called low contrast would have been read wrongly; and the least of a design covered (flattened crop in the image, damage included).

| Stage | Condition | Light | Low contrast %, median / worst | Of it wrong % | Least covered % (run) |
|---|---|---|---|---|---|
| A | hard | field | 0.0 / 0.5 | 2.2 | 41.2 (pictogram/6) |
| A | hard | local | 0.0 / 0.3 | 0.2 | 41.2 (pictogram/6) |
| A | shadow_60 | field | 27.7 / 37.6 | 11.8 | 40.0 (pictogram/5) |
| A | shadow_60 | local | 27.7 / 36.9 | 11.9 | 40.0 (pictogram/5) |
| A | shadow_40 | field | 30.4 / 39.6 | 11.6 | 41.6 (pictogram/5) |
| A | shadow_40 | local | 30.4 / 39.1 | 11.7 | 41.7 (pictogram/5) |
| A | faint | field | 0.0 / 100.0 | 27.2 | 86.3 (pictogram/6) |
| A | faint | local | 0.0 / 0.0 | – | 41.7 (pictogram/6) |
| A | pale_tracks | field | 0.0 / 0.0 | – | 100.0 (bit_ring/5) |
| A | pale_tracks | local | 0.0 / 0.0 | – | 100.0 (bit_ring/5) |
| B | hard | field | 0.0 / 0.1 | 0.0 | 100.0 (bit_ring/5) |
| B | hard | local | 0.0 / 0.0 | – | 100.0 (bit_ring/5) |

Under a shadow, 2 m clear of its edge (medians; in brackets the runs with more than 5% wrong, of those where at least 5% was read).

| Stage | Shadow | Light | Runs | Shade: read % | Shade: wrong % | In the light: read % | In the light: wrong % |
|---|---|---|---|---|---|---|---|
| A | shadow_60 | field | 40 | 0.0 | 87.93 (4 of 5) | 97.9 | 0.44 (0 of 39) |
| A | shadow_60 | local | 40 | 0.0 | 87.66 (4 of 5) | 97.9 | 0.32 (0 of 39) |
| A | shadow_40 | field | 40 | 0.0 | 0.56 (0 of 1) | 97.7 | 0.44 (0 of 39) |
| A | shadow_40 | local | 40 | 0.0 | 0.56 (0 of 1) | 97.7 | 0.32 (0 of 39) |

Field taken for the design (median / worst): standing crop over 3 m from any flattened crop read as flattened; the share of the map that strayed into the field; uncertain pixels (p 0.1 to 0.9); and, under a watermark, the share of its lettering read as flattened.

| Stage | Condition | Light | Open field wrong % | Map astray % | Uncertain % | Lettering read as flattened % |
|---|---|---|---|---|---|---|
| A | hard | field | 0.00 / 0.00 | 0.0 / 0.0 | 1.6 / 23.2 | – |
| A | hard | local | 0.00 / 0.00 | 0.0 / 0.0 | 1.2 / 10.4 | – |
| A | shadow_60 | field | 0.00 / 0.00 | 0.0 / 0.0 | 0.2 / 2.4 | – |
| A | shadow_60 | local | 0.00 / 0.00 | 0.0 / 0.0 | 0.2 / 2.6 | – |
| A | shadow_40 | field | 0.00 / 6.61 | 0.0 / 0.0 | 0.2 / 1.2 | – |
| A | shadow_40 | local | 0.00 / 6.18 | 0.0 / 0.0 | 0.1 / 1.5 | – |
| A | faint | field | 0.68 / 11.65 | 0.0 / 33.9 | 5.0 / 46.2 | – |
| A | faint | local | 3.70 / 39.22 | 0.0 / 34.9 | 16.6 / 68.9 | – |
| A | pale_tracks | field | 6.52 / 8.82 | 29.7 / 76.2 | 0.8 / 3.4 | – |
| A | pale_tracks | local | 6.93 / 9.20 | 30.5 / 76.3 | 0.5 / 0.6 | – |
| B | hard | field | 0.00 / 0.28 | 0.0 / 0.0 | 2.1 / 2.9 | – |
| B | hard | local | 0.00 / 0.13 | 0.0 / 0.0 | 1.9 / 3.0 | – |

Failed runs: 0

Local light against field, per design (median err %, all stages and conditions):

| Design | Field | Local |
|---|---|---|
| ring_5_discs | 0.83 | 1.14 |
| ring_6_discs | 1.08 | 1.20 |
| ring_8_discs | 2.35 | 1.84 |
| extra_disc | 0.77 | 1.06 |
| missing_disc | 0.99 | 1.04 |
| small_disc | 1.01 | 1.05 |
| moved_disc | 1.02 | 1.16 |
| bit_ring | 0.91 | 1.17 |
| hand_built_discs | 1.10 | 1.28 |
| out_of_round | 0.98 | 1.08 |
| concentric_rings | 1.40 | 1.58 |
| close_rings | 1.05 | 1.20 |
| thin_outer_ring | 1.76 | 1.66 |
| spokes | 1.69 | 1.78 |
| spokes_one_missing | 1.59 | 1.71 |
| pinwheel | 2.47 | 1.71 |
| star | 1.93 | 1.07 |
| standing_islands | 7.11 | 6.83 |
| flower | 4.51 | 4.68 |
| pictogram | 4.47 | 4.62 |
