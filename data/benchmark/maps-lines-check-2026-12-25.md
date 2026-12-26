Medians over runs (designs x seeds); err and threshold err on the same pixels. Worst: the run with the largest err.

| Stage | Condition | Light | Runs | Err % | Threshold err % | Confident wrong % | ECE | Area ratio | Tracks covered % | Worst err % (run) |
|---|---|---|---|---|---|---|---|---|---|---|
| A | typical | field | 40 | 0.56 | 0.55 | 0.41 | 0.0046 | 0.9972 | 100.0 | 0.91 (standing_islands/8) |
| A | typical | local | 40 | 0.33 | 0.55 | 0.26 | 0.0028 | 1.0030 | 100.0 | 0.62 (spokes/7) |
| A | hard | field | 40 | 1.80 | 1.78 | 1.32 | 0.0152 | 0.9679 | 99.8 | 12.16 (standing_islands/8) |
| A | hard | local | 40 | 1.39 | 1.84 | 0.96 | 0.0118 | 0.9831 | 99.8 | 3.13 (flower/8) |
| A | shadow_40 | field | 40 | 0.46 | 0.46 | 0.35 | 0.0039 | 1.0023 | 100.0 | 2.58 (pictogram/8) |
| A | shadow_40 | local | 40 | 0.36 | 0.48 | 0.28 | 0.0030 | 1.0048 | 100.0 | 2.51 (pictogram/8) |
| A | faint | field | 27 | 4.07 | 3.74 | 1.41 | 0.0185 | 0.9521 | – | 19.22 (standing_islands/7) |
| A | faint | local | 40 | 3.42 | 6.03 | 1.66 | 0.0178 | 0.8962 | – | 14.83 (standing_islands/8) |
| A | pale_tracks | field | 40 | 7.32 | 7.33 | 6.99 | 0.0713 | 1.5145 | 0.0 | 8.03 (concentric_rings/8) |
| A | pale_tracks | local | 40 | 7.25 | 7.33 | 6.99 | 0.0713 | 1.5251 | 0.0 | 7.86 (hand_built_discs/8) |
| A | pale_strips | field | 40 | 10.39 | 10.39 | 10.16 | 0.1024 | 1.7481 | 0.0 | 11.40 (hand_built_discs/8) |
| A | pale_strips | local | 40 | 10.25 | 10.39 | 10.10 | 0.1016 | 1.7559 | 0.0 | 11.27 (hand_built_discs/8) |
| B | typical | field | 40 | 0.24 | 0.38 | 0.02 | 0.0006 | 0.9981 | 100.0 | 0.47 (spokes/8) |
| B | typical | local | 40 | 0.24 | 0.38 | 0.02 | 0.0006 | 0.9982 | 100.0 | 0.47 (spokes/8) |
| B | hard | field | 40 | 0.77 | 1.66 | 0.19 | 0.0027 | 0.9905 | 99.8 | 1.66 (spokes/8) |
| B | hard | local | 40 | 0.68 | 1.66 | 0.15 | 0.0023 | 1.0004 | 99.8 | 1.75 (spokes/8) |

What the map leaves out: median and worst share of the map called low contrast; how much of what was called low contrast would have been read wrongly; and the least of a design covered (flattened crop in the image, damage included).

| Stage | Condition | Light | Low contrast %, median / worst | Of it wrong % | Least covered % (run) |
|---|---|---|---|---|---|
| A | typical | field | 0.0 / 0.0 | – | 100.0 (bit_ring/7) |
| A | typical | local | 0.0 / 0.0 | – | 100.0 (bit_ring/7) |
| A | hard | field | 0.0 / 1.3 | 6.4 | 100.0 (bit_ring/7) |
| A | hard | local | 0.0 / 0.4 | 0.0 | 100.0 (bit_ring/7) |
| A | shadow_40 | field | 40.6 / 47.7 | 11.6 | 41.6 (pictogram/8) |
| A | shadow_40 | local | 40.3 / 47.5 | 11.6 | 41.7 (pictogram/8) |
| A | faint | field | 0.0 / 100.0 | 30.4 | 100.0 (bit_ring/7) |
| A | faint | local | 0.0 / 0.0 | – | 100.0 (bit_ring/7) |
| A | pale_tracks | field | 0.0 / 0.0 | – | 96.0 (pictogram/7) |
| A | pale_tracks | local | 0.0 / 0.0 | – | 96.0 (pictogram/7) |
| A | pale_strips | field | 0.0 / 0.0 | – | 100.0 (bit_ring/7) |
| A | pale_strips | local | 0.0 / 0.0 | – | 100.0 (bit_ring/7) |
| B | typical | field | 0.0 / 0.0 | – | 100.0 (bit_ring/7) |
| B | typical | local | 0.0 / 0.0 | – | 100.0 (bit_ring/7) |
| B | hard | field | 0.0 / 0.7 | 0.0 | 100.0 (bit_ring/7) |
| B | hard | local | 0.0 / 0.0 | – | 100.0 (bit_ring/7) |

Under a shadow, 2 m clear of its edge (medians; in brackets the runs with more than 5% wrong, of those where at least 5% was read).

| Stage | Shadow | Light | Runs | Shade: read % | Shade: wrong % | In the light: read % | In the light: wrong % |
|---|---|---|---|---|---|---|---|
| A | shadow_40 | field | 40 | 0.0 | 50.35 (1 of 2) | 95.4 | 0.45 (0 of 39) |
| A | shadow_40 | local | 40 | 0.0 | 50.27 (1 of 2) | 95.9 | 0.33 (0 of 39) |

Field taken for the design (median / worst): standing crop over 3 m from any flattened crop read as flattened; the share of the map that strayed into the field; uncertain pixels (p 0.1 to 0.9); and, under a watermark, the share of its lettering read as flattened.

| Stage | Condition | Light | Open field wrong % | Map astray % | Uncertain % | Lettering read as flattened % |
|---|---|---|---|---|---|---|
| A | typical | field | 0.00 / 0.00 | 0.0 / 0.0 | 0.3 / 5.0 | – |
| A | typical | local | 0.00 / 0.00 | 0.0 / 0.0 | 0.2 / 0.4 | – |
| A | hard | field | 0.00 / 0.00 | 0.0 / 0.0 | 1.1 / 23.0 | – |
| A | hard | local | 0.00 / 0.00 | 0.0 / 0.0 | 0.9 / 6.7 | – |
| A | shadow_40 | field | 0.00 / 8.34 | 0.0 / 0.0 | 0.1 / 2.4 | – |
| A | shadow_40 | local | 0.00 / 7.43 | 0.0 / 0.0 | 0.1 / 2.2 | – |
| A | faint | field | 1.13 / 13.56 | 0.0 / 50.8 | 6.8 / 51.6 | – |
| A | faint | local | 0.71 / 1.79 | 0.0 / 0.0 | 5.0 / 23.4 | – |
| A | pale_tracks | field | 3.95 / 5.94 | 0.0 / 0.0 | 0.8 / 6.3 | – |
| A | pale_tracks | local | 4.01 / 5.99 | 0.0 / 0.0 | 0.5 / 1.0 | – |
| A | pale_strips | field | 7.51 / 12.57 | 0.0 / 0.0 | 0.5 / 5.8 | – |
| A | pale_strips | local | 7.51 / 12.62 | 0.0 / 0.0 | 0.3 / 0.6 | – |
| B | typical | field | 0.00 / 0.00 | 0.0 / 0.0 | 0.8 / 1.4 | – |
| B | typical | local | 0.00 / 0.00 | 0.0 / 0.0 | 0.8 / 1.4 | – |
| B | hard | field | 0.00 / 0.29 | 0.0 / 0.0 | 1.9 / 2.9 | – |
| B | hard | local | 0.00 / 0.41 | 0.0 / 0.0 | 1.8 / 2.9 | – |

Failed runs: 0

Local light against field, per design (median err %, all stages and conditions):

| Design | Field | Local |
|---|---|---|
| ring_5_discs | 1.10 | 0.88 |
| ring_6_discs | 1.23 | 0.97 |
| ring_8_discs | 0.90 | 1.09 |
| extra_disc | 0.76 | 0.85 |
| missing_disc | 0.84 | 0.92 |
| small_disc | 0.82 | 0.91 |
| moved_disc | 1.19 | 0.93 |
| bit_ring | 0.79 | 0.85 |
| hand_built_discs | 1.19 | 0.95 |
| out_of_round | 0.86 | 0.94 |
| concentric_rings | 1.08 | 1.18 |
| close_rings | 1.43 | 0.88 |
| thin_outer_ring | 1.35 | 1.45 |
| spokes | 1.66 | 1.81 |
| spokes_one_missing | 1.55 | 1.72 |
| pinwheel | 0.82 | 0.86 |
| star | 1.39 | 0.81 |
| standing_islands | 2.11 | 1.35 |
| flower | 0.68 | 1.44 |
| pictogram | 2.33 | 2.55 |
