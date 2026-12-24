Medians over runs (designs x seeds); err and threshold err on the same pixels. Worst: the run with the largest err.

| Stage | Condition | Light | Runs | Err % | Threshold err % | Confident wrong % | ECE | Area ratio | Tracks covered % | Worst err % (run) |
|---|---|---|---|---|---|---|---|---|---|---|
| A | clean | field | 80 | 0.23 | 0.23 | 0.19 | 0.0021 | 1.0054 | 100.0 | 0.45 (spokes/4) |
| A | clean | local | 80 | 0.23 | 0.23 | 0.19 | 0.0020 | 1.0065 | 100.0 | 0.45 (spokes/2) |
| A | typical | field | 80 | 0.50 | 0.50 | 0.37 | 0.0042 | 0.9968 | 100.0 | 0.92 (standing_islands/3) |
| A | typical | local | 80 | 0.33 | 0.50 | 0.25 | 0.0028 | 1.0016 | 100.0 | 0.66 (spokes/3) |
| A | hard | field | 80 | 1.84 | 1.81 | 1.17 | 0.0150 | 0.9703 | 100.0 | 17.26 (standing_islands/1) |
| A | hard | local | 80 | 1.29 | 1.81 | 0.80 | 0.0106 | 0.9948 | 100.0 | 4.77 (standing_islands/1) |
| A | shadow_60 | field | 80 | 0.89 | 0.89 | 0.63 | 0.0074 | 0.9894 | 100.0 | 32.63 (standing_islands/4) |
| A | shadow_60 | local | 80 | 0.71 | 0.88 | 0.50 | 0.0057 | 0.9911 | 100.0 | 32.87 (standing_islands/4) |
| A | shadow_40 | field | 80 | 0.58 | 0.57 | 0.45 | 0.0049 | 0.9963 | 100.0 | 4.16 (standing_islands/4) |
| A | shadow_40 | local | 80 | 0.38 | 0.57 | 0.28 | 0.0031 | 1.0006 | 100.0 | 4.31 (standing_islands/4) |
| A | shadow_15 | field | 80 | 0.51 | 0.51 | 0.39 | 0.0043 | 0.9967 | 100.0 | 3.61 (pictogram/3) |
| A | shadow_15 | local | 80 | 0.34 | 0.51 | 0.26 | 0.0028 | 1.0014 | 100.0 | 3.46 (pictogram/3) |
| A | faint | field | 37 | 6.32 | 5.20 | 1.42 | 0.0426 | 1.0474 | – | 20.16 (standing_islands/1) |
| A | faint | local | 80 | 12.73 | 8.19 | 2.44 | 0.1361 | 1.4800 | – | 29.36 (thin_outer_ring/2) |
| A | pale_tracks | field | 80 | 10.18 | 10.20 | 9.83 | 0.1004 | 2.0423 | 0.0 | 14.23 (pictogram/2) |
| A | pale_tracks | local | 80 | 10.20 | 10.19 | 9.98 | 0.1013 | 2.0614 | 0.0 | 14.38 (pictogram/2) |
| A | pale_strips | field | 80 | 9.90 | 9.90 | 9.72 | 0.0978 | 1.7010 | 0.0 | 19.87 (pictogram/1) |
| A | pale_strips | local | 80 | 9.80 | 9.90 | 9.67 | 0.0972 | 1.7055 | 0.0 | 19.91 (pictogram/1) |
| A | watermark | field | 40 | 1.38 | 1.39 | 1.26 | 0.0130 | 1.0619 | 100.0 | 2.75 (pictogram/1) |
| A | watermark | local | 40 | 1.27 | 1.38 | 1.14 | 0.0119 | 1.0663 | 100.0 | 2.74 (pictogram/1) |
| B | clean | field | 80 | 0.18 | 0.23 | 0.02 | 0.0004 | 0.9996 | 89.4 | 0.33 (spokes/4) |
| B | clean | local | 80 | 0.18 | 0.23 | 0.02 | 0.0004 | 0.9996 | 89.4 | 0.33 (spokes/4) |
| B | typical | field | 80 | 0.23 | 0.39 | 0.02 | 0.0007 | 0.9979 | 100.0 | 0.46 (spokes/4) |
| B | typical | local | 80 | 0.23 | 0.39 | 0.02 | 0.0007 | 0.9980 | 100.0 | 0.46 (spokes/4) |
| B | hard | field | 80 | 0.72 | 1.39 | 0.16 | 0.0023 | 0.9958 | 99.7 | 1.84 (spokes/4) |
| B | hard | local | 80 | 0.70 | 1.39 | 0.15 | 0.0019 | 1.0001 | 99.7 | 1.83 (spokes/4) |
| B | shadow_40 | field | 40 | 0.60 | 1.20 | 0.12 | 0.0037 | 0.9859 | 100.0 | 3.91 (pictogram/1) |
| B | shadow_40 | local | 40 | 0.56 | 1.22 | 0.13 | 0.0022 | 0.9908 | 100.0 | 3.98 (pictogram/1) |

What the map leaves out: median and worst share of the map called low contrast; how much of what was called low contrast would have been read wrongly; and the least of a design covered (flattened crop in the image, damage included).

| Stage | Condition | Light | Low contrast %, median / worst | Of it wrong % | Least covered % (run) |
|---|---|---|---|---|---|
| A | clean | field | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |
| A | clean | local | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |
| A | typical | field | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |
| A | typical | local | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |
| A | hard | field | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |
| A | hard | local | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |
| A | shadow_60 | field | 38.7 / 42.8 | 12.1 | 40.0 (pictogram/1) |
| A | shadow_60 | local | 38.8 / 42.8 | 11.9 | 40.0 (pictogram/1) |
| A | shadow_40 | field | 41.2 / 45.4 | 12.1 | 42.0 (pictogram/1) |
| A | shadow_40 | local | 41.2 / 45.5 | 12.1 | 42.0 (pictogram/1) |
| A | shadow_15 | field | 43.0 / 47.5 | 11.8 | 40.0 (pictogram/1) |
| A | shadow_15 | local | 43.1 / 47.6 | 11.9 | 40.0 (pictogram/1) |
| A | faint | field | 100.0 / 100.0 | 30.3 | 88.0 (pictogram/4) |
| A | faint | local | 0.0 / 0.0 | – | 86.9 (pictogram/4) |
| A | pale_tracks | field | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |
| A | pale_tracks | local | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |
| A | pale_strips | field | 0.0 / 0.0 | – | 40.0 (pictogram/2) |
| A | pale_strips | local | 0.0 / 0.0 | – | 40.0 (pictogram/2) |
| A | watermark | field | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |
| A | watermark | local | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |
| B | clean | field | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |
| B | clean | local | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |
| B | typical | field | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |
| B | typical | local | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |
| B | hard | field | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |
| B | hard | local | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |
| B | shadow_40 | field | 0.0 / 4.0 | 0.0 | 94.1 (pictogram/1) |
| B | shadow_40 | local | 0.0 / 3.0 | 0.0 | 94.2 (pictogram/1) |

Under a shadow, 2 m clear of its edge (medians; in brackets the runs with more than 5% wrong, of those where at least 5% was read).

| Stage | Shadow | Light | Runs | Shade: read % | Shade: wrong % | In the light: read % | In the light: wrong % |
|---|---|---|---|---|---|---|---|
| A | shadow_60 | field | 80 | 0.2 | 91.46 (9 of 13) | 97.9 | 0.48 (0 of 78) |
| A | shadow_60 | local | 80 | 0.2 | 91.57 (9 of 13) | 97.9 | 0.33 (0 of 78) |
| A | shadow_40 | field | 80 | 0.0 | 0.50 (0 of 3) | 97.8 | 0.49 (0 of 78) |
| A | shadow_40 | local | 80 | 0.0 | 0.50 (0 of 3) | 97.8 | 0.33 (0 of 78) |
| A | shadow_15 | field | 80 | 0.0 | 1.45 (0 of 3) | 94.6 | 0.49 (0 of 78) |
| A | shadow_15 | local | 80 | 0.0 | 0.74 (0 of 4) | 94.6 | 0.33 (0 of 78) |
| B | shadow_40 | field | 40 | 97.5 | 0.90 (1 of 39) | 97.8 | 0.27 (0 of 39) |
| B | shadow_40 | local | 40 | 97.5 | 0.75 (0 of 39) | 97.8 | 0.29 (0 of 39) |

Field taken for the design (median / worst): standing crop over 3 m from any flattened crop read as flattened; the share of the map that strayed into the field; uncertain pixels (p 0.1 to 0.9); and, under a watermark, the share of its lettering read as flattened.

| Stage | Condition | Light | Open field wrong % | Map astray % | Uncertain % | Lettering read as flattened % |
|---|---|---|---|---|---|---|
| A | clean | field | 0.00 / 0.00 | 0.0 / 0.0 | 0.1 / 0.2 | – |
| A | clean | local | 0.00 / 0.00 | 0.0 / 0.0 | 0.1 / 0.2 | – |
| A | typical | field | 0.00 / 0.00 | 0.0 / 0.0 | 0.3 / 3.1 | – |
| A | typical | local | 0.00 / 0.00 | 0.0 / 0.0 | 0.2 / 0.4 | – |
| A | hard | field | 0.00 / 0.00 | 0.0 / 0.0 | 1.2 / 27.2 | – |
| A | hard | local | 0.00 / 0.00 | 0.0 / 0.0 | 1.1 / 11.2 | – |
| A | shadow_60 | field | 0.00 / 0.00 | 0.0 / 0.0 | 0.2 / 3.9 | – |
| A | shadow_60 | local | 0.00 / 0.00 | 0.0 / 0.0 | 0.2 / 15.2 | – |
| A | shadow_40 | field | 0.00 / 12.77 | 0.0 / 0.0 | 0.2 / 3.5 | – |
| A | shadow_40 | local | 0.00 / 12.62 | 0.0 / 0.0 | 0.1 / 1.9 | – |
| A | shadow_15 | field | 0.00 / 0.00 | 0.0 / 0.0 | 0.1 / 4.3 | – |
| A | shadow_15 | local | 0.00 / 0.00 | 0.0 / 0.0 | 0.1 / 5.2 | – |
| A | faint | field | 2.73 / 13.50 | 0.0 / 35.4 | 0.0 / 50.9 | – |
| A | faint | local | 10.07 / 39.32 | 0.1 / 39.5 | 31.1 / 69.4 | – |
| A | pale_tracks | field | 6.78 / 9.16 | 32.5 / 72.7 | 0.8 / 2.4 | – |
| A | pale_tracks | local | 7.07 / 9.42 | 32.6 / 72.7 | 0.5 / 0.6 | – |
| A | pale_strips | field | 7.08 / 16.66 | 0.0 / 67.8 | 0.5 / 6.9 | – |
| A | pale_strips | local | 7.09 / 16.73 | 0.0 / 67.9 | 0.3 / 8.5 | – |
| A | watermark | field | 0.69 / 5.45 | 0.0 / 3.5 | 0.3 / 1.1 | 96 / 98 |
| A | watermark | local | 0.68 / 5.49 | 0.0 / 4.0 | 0.2 / 0.6 | 95 / 98 |
| B | clean | field | 0.00 / 0.00 | 0.0 / 0.0 | 0.6 / 1.2 | – |
| B | clean | local | 0.00 / 0.00 | 0.0 / 0.0 | 0.6 / 1.2 | – |
| B | typical | field | 0.00 / 0.00 | 0.0 / 0.0 | 0.8 / 1.5 | – |
| B | typical | local | 0.00 / 0.01 | 0.0 / 0.0 | 0.8 / 1.5 | – |
| B | hard | field | 0.00 / 0.10 | 0.0 / 0.0 | 1.9 / 3.0 | – |
| B | hard | local | 0.00 / 0.11 | 0.0 / 0.3 | 1.8 / 2.9 | – |
| B | shadow_40 | field | 0.03 / 11.17 | 0.0 / 0.0 | 1.9 / 13.2 | – |
| B | shadow_40 | local | 0.05 / 11.06 | 0.0 / 0.0 | 1.6 / 3.0 | – |

Failed runs: 0

Local light against field, per design (median err %, all stages and conditions):

| Design | Field | Local |
|---|---|---|
| ring_5_discs | 0.57 | 0.49 |
| ring_6_discs | 0.53 | 0.42 |
| ring_8_discs | 0.59 | 0.47 |
| extra_disc | 0.53 | 0.48 |
| missing_disc | 0.49 | 0.38 |
| small_disc | 0.51 | 0.38 |
| moved_disc | 0.52 | 0.43 |
| bit_ring | 0.50 | 0.41 |
| hand_built_discs | 0.49 | 0.35 |
| out_of_round | 0.53 | 0.39 |
| concentric_rings | 0.80 | 0.53 |
| close_rings | 0.76 | 0.60 |
| thin_outer_ring | 0.61 | 0.49 |
| spokes | 0.81 | 0.73 |
| spokes_one_missing | 0.78 | 0.68 |
| pinwheel | 0.73 | 0.64 |
| star | 0.98 | 0.54 |
| standing_islands | 1.24 | 0.81 |
| flower | 0.77 | 0.77 |
| pictogram | 1.24 | 1.26 |
