Medians over runs (designs x seeds); err and threshold err on the same pixels. Worst: the run with the largest err.

| Stage | Condition | Light | Runs | Err % | Threshold err % | Confident wrong % | ECE | Area ratio | Tracks covered % | Worst err % (run) |
|---|---|---|---|---|---|---|---|---|---|---|
| A | hard | field | 40 | 2.51 | 2.50 | 1.76 | 0.0209 | 0.9340 | 99.9 | 16.95 (standing_islands/5) |
| A | hard | local | 40 | 1.75 | 2.48 | 1.19 | 0.0145 | 0.9719 | 99.9 | 7.28 (pictogram/6) |
| A | shadow_60 | field | 40 | 0.81 | 0.81 | 0.56 | 0.0067 | 0.9842 | 100.0 | 23.46 (standing_islands/5) |
| A | shadow_60 | local | 40 | 0.67 | 0.89 | 0.49 | 0.0059 | 0.9866 | 100.0 | 25.09 (standing_islands/5) |
| A | shadow_40 | field | 40 | 0.48 | 0.48 | 0.35 | 0.0040 | 0.9953 | 100.0 | 2.46 (pictogram/5) |
| A | shadow_40 | local | 40 | 0.35 | 0.49 | 0.25 | 0.0028 | 0.9996 | 100.0 | 2.52 (pictogram/5) |
| A | faint | field | 24 | 3.62 | 3.52 | 1.61 | 0.0192 | 0.9033 | – | 20.09 (standing_islands/5) |
| A | faint | local | 40 | 3.31 | 6.22 | 1.63 | 0.0181 | 0.8942 | – | 13.03 (standing_islands/5) |
| A | pale_tracks | field | 40 | 6.99 | 6.99 | 6.64 | 0.0677 | 1.4805 | 0.0 | 7.67 (concentric_rings/5) |
| A | pale_tracks | local | 40 | 6.81 | 6.99 | 6.58 | 0.0670 | 1.4918 | 0.0 | 7.52 (spokes/5) |
| B | hard | field | 40 | 0.83 | 1.66 | 0.21 | 0.0037 | 0.9820 | 99.7 | 1.69 (spokes/5) |
| B | hard | local | 40 | 0.69 | 1.66 | 0.16 | 0.0023 | 0.9973 | 99.7 | 1.74 (spokes/5) |

What the map leaves out: median and worst share of the map called low contrast; how much of what was called low contrast would have been read wrongly; and the least of a design covered (flattened crop in the image, damage included).

| Stage | Condition | Light | Low contrast %, median / worst | Of it wrong % | Least covered % (run) |
|---|---|---|---|---|---|
| A | hard | field | 0.0 / 0.5 | 2.2 | 41.2 (pictogram/6) |
| A | hard | local | 0.0 / 0.6 | 0.0 | 41.2 (pictogram/6) |
| A | shadow_60 | field | 27.7 / 37.6 | 11.8 | 40.0 (pictogram/5) |
| A | shadow_60 | local | 27.7 / 36.8 | 11.9 | 40.0 (pictogram/5) |
| A | shadow_40 | field | 30.4 / 39.6 | 11.6 | 41.6 (pictogram/5) |
| A | shadow_40 | local | 30.4 / 39.0 | 11.7 | 41.7 (pictogram/5) |
| A | faint | field | 0.0 / 100.0 | 27.2 | 86.3 (pictogram/6) |
| A | faint | local | 0.0 / 0.0 | – | 86.3 (pictogram/6) |
| A | pale_tracks | field | 0.0 / 0.0 | – | 100.0 (bit_ring/5) |
| A | pale_tracks | local | 0.0 / 0.0 | – | 100.0 (bit_ring/5) |
| B | hard | field | 0.0 / 0.1 | 0.0 | 95.1 (pictogram/5) |
| B | hard | local | 0.0 / 0.0 | – | 95.1 (pictogram/5) |

Under a shadow, 2 m clear of its edge (medians; in brackets the runs with more than 5% wrong, of those where at least 5% was read).

| Stage | Shadow | Light | Runs | Shade: read % | Shade: wrong % | In the light: read % | In the light: wrong % |
|---|---|---|---|---|---|---|---|
| A | shadow_60 | field | 40 | 0.0 | 87.93 (4 of 5) | 97.9 | 0.44 (0 of 39) |
| A | shadow_60 | local | 40 | 0.0 | 87.23 (4 of 5) | 97.9 | 0.32 (0 of 39) |
| A | shadow_40 | field | 40 | 0.0 | 0.56 (0 of 1) | 97.7 | 0.44 (0 of 39) |
| A | shadow_40 | local | 40 | 0.0 | 0.56 (0 of 1) | 97.7 | 0.32 (0 of 39) |

Field taken for the design (median / worst): standing crop over 3 m from any flattened crop read as flattened; the share of the map that strayed into the field; uncertain pixels (p 0.1 to 0.9); and, under a watermark, the share of its lettering read as flattened.

| Stage | Condition | Light | Open field wrong % | Map astray % | Uncertain % | Lettering read as flattened % |
|---|---|---|---|---|---|---|
| A | hard | field | 0.00 / 0.00 | 0.0 / 0.0 | 1.6 / 23.2 | – |
| A | hard | local | 0.00 / 0.00 | 0.0 / 0.0 | 1.2 / 10.3 | – |
| A | shadow_60 | field | 0.00 / 0.00 | 0.0 / 0.0 | 0.2 / 2.4 | – |
| A | shadow_60 | local | 0.00 / 0.00 | 0.0 / 0.0 | 0.2 / 2.4 | – |
| A | shadow_40 | field | 0.00 / 6.61 | 0.0 / 0.0 | 0.2 / 1.2 | – |
| A | shadow_40 | local | 0.00 / 6.14 | 0.0 / 0.0 | 0.1 / 1.5 | – |
| A | faint | field | 0.68 / 11.65 | 0.0 / 33.9 | 5.0 / 46.2 | – |
| A | faint | local | 0.58 / 1.51 | 0.0 / 0.0 | 4.6 / 21.8 | – |
| A | pale_tracks | field | 3.76 / 5.38 | 0.0 / 0.0 | 0.7 / 5.7 | – |
| A | pale_tracks | local | 3.89 / 5.23 | 0.0 / 0.0 | 0.5 / 0.7 | – |
| B | hard | field | 0.00 / 0.28 | 0.0 / 0.0 | 2.1 / 3.3 | – |
| B | hard | local | 0.00 / 0.10 | 0.0 / 0.0 | 1.9 / 3.6 | – |

Failed runs: 0

Local light against field, per design (median err %, all stages and conditions):

| Design | Field | Local |
|---|---|---|
| ring_5_discs | 0.83 | 1.14 |
| ring_6_discs | 1.08 | 1.19 |
| ring_8_discs | 2.35 | 1.83 |
| extra_disc | 0.77 | 1.05 |
| missing_disc | 0.99 | 1.03 |
| small_disc | 1.01 | 1.03 |
| moved_disc | 1.02 | 1.14 |
| bit_ring | 0.91 | 1.16 |
| hand_built_discs | 1.10 | 1.27 |
| out_of_round | 0.98 | 1.04 |
| concentric_rings | 1.40 | 1.54 |
| close_rings | 1.05 | 1.18 |
| thin_outer_ring | 1.76 | 1.63 |
| spokes | 1.69 | 1.80 |
| spokes_one_missing | 1.59 | 1.75 |
| pinwheel | 2.47 | 1.70 |
| star | 1.93 | 1.06 |
| standing_islands | 3.56 | 3.18 |
| flower | 4.51 | 4.16 |
| pictogram | 3.74 | 3.65 |
