115 runs of 115 gave a trace; 106 have a tidied layer.

| Mark | Kept | Figures |
|---|---|---|
| 1. faults gone: right number of corners on 75% of the runs of the four designs | yes | {'old': 18, 'new': 25, 'runs': 31} |
| 2. new designs: a tenth fewer numbers, false edges no higher, no design up by over 0.25 | yes | {'numbers': [97.4182, 84.6727], 'false edges': [0.7362, 0.6909], 'by design': {'ten_walled_cells': (1.2112, 1.245), 'six_touching_points': (0.0988, 0.0925), 'seven_on_a_disc': (0.3188, 0.3912), 'twelve_cells_in_ring': (0.1743, 0.0829), 'six_slivers': (0.8638, 0.6288), 'two_banks_of_strips': (2.2637, 2.285), 'five_rows_of_triangles': (0.1525, 0.035)}} |
| 3. edges: at most 2% clearly worse, and no more than are clearly better | yes | {'runs': 106, 'better': 2, 'worse': ['seven_on_a_disc rough 205']} |
| 4. older designs no worse on average | yes | {'false edges': [2.1653, 2.1586], 'overlap': [0.9415, 0.9416]} |
| 5. overlap: at most 2% clearly worse, none 0.02 worse, no order or mirror changed | NO | {'better': 4, 'worse': ['seven_on_a_disc hard 205'], '0.02 worse': ['seven_on_a_disc hard 205'], 'symmetry': []} |

False edges: per cent of the edges over 0.3 m from the true ones, or true ones that far from any drawn. Numbers: two a corner, one more a curved edge.

| Design | Photos | Seed | Order | False edges measured | old | new | Overlap measured | old | new | Invented (m2) old | new | Lost old | new | Numbers old | new | Edges | Overlap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bar_and_discs | typical | 208 | 2 | 0.0 | 0.0 | 0.0 | 0.983 | 0.980 | 0.980 | 0.0 | 0.0 | 0 | 0 | 40 | 40 | same | same |
| bit_ring | typical | 214 | 8 | 0.0 | 2.35 | 2.35 | 0.980 | 0.936 | 0.936 | 13.45 | 13.45 | 0 | 0 | 32 | 32 | same | same |
| covered_disc | rough | 207 | 5 | 2.0 | 0.18 | 0.18 | 0.845 | 0.923 | 0.923 | 0.0 | 0.0 | 0 | 0 | 0 | 0 | same | same |
| extra_disc | typical | 210 | 5 | 0.0 | 0.95 | 0.95 | 0.979 | 0.959 | 0.959 | 0.0 | 0.0 | 1 | 1 | 0 | 0 | same | same |
| five_one_large | hard | 220 | 5 | 7.6 | 5.5 | 5.5 | 0.873 | 0.823 | 0.823 | 0.0 | 0.0 | 1 | 1 | 0 | 0 | same | same |
| five_paths | rough | 209 | 5 | 6.26 | 0.0 | 0.0 | 0.818 | 0.899 | 0.899 | 0.0 | 0.0 | 0 | 0 | 0 | 0 | same | same |
| five_rows_of_triangles | clean | 204 | 5 | 0.18 | 0.01 | 0.0 | 0.988 | 0.991 | 0.993 | 0.0 | 0.0 | 0 | 0 | 108 | 102 | same | same |
| five_rows_of_triangles | clean | 205 | 5 | 0.0 | 0.0 | 0.0 | 0.992 | 0.990 | 0.992 | 0.0 | 0.0 | 0 | 0 | 105 | 102 | same | same |
| five_rows_of_triangles | hard | 204 | 5 | 4.85 | 0.0 | 0.0 | 0.929 | 0.959 | 0.959 | 0.0 | 0.0 | 0 | 0 | 106 | 106 | same | same |
| five_rows_of_triangles | hard | 205 | 5 | 4.44 | 0.0 | 0.0 | 0.923 | 0.968 | 0.966 | 0.0 | 0.0 | 0 | 0 | 106 | 106 | same | same |
| five_rows_of_triangles | rough | 204 | 5 | 16.56 | 0.78 | 0.26 | 0.776 | 0.886 | 0.887 | 0.0 | 0.0 | 0 | 0 | 177 | 115 | same | same |
| five_rows_of_triangles | rough | 205 | 5 | 4.77 | 0.43 | 0.02 | 0.884 | 0.930 | 0.937 | 0.0 | 0.0 | 0 | 0 | 150 | 120 | same | better |
| five_rows_of_triangles | typical | 204 | 5 | 0.07 | 0.0 | 0.0 | 0.982 | 0.981 | 0.983 | 0.0 | 0.0 | 0 | 0 | 105 | 102 | same | same |
| five_rows_of_triangles | typical | 205 | 5 | 0.08 | 0.0 | 0.0 | 0.989 | 0.978 | 0.978 | 0.0 | 0.0 | 0 | 0 | 100 | 100 | same | same |
| flower | hard | 206 | 2 | 6.83 | 0.18 | 0.0 | 0.934 | 0.954 | 0.955 | 0.0 | 0.0 | 0 | 0 | 40 | 22 | same | same |
| four_in_twelve | clean | 218 | 4 | 0.0 | 0.0 | 0.0 | 0.996 | 0.994 | 0.994 | 0.0 | 0.0 | 0 | 0 | 32 | 32 | same | same |
| four_one_missing | rough | 221 | 4 | 4.31 | 4.3 | 4.31 | 0.905 | 0.794 | 0.794 | 91.86 | 92.08 | 0 | 0 | 64 | 52 | same | same |
| four_sails | hard | 208 | 4 | 5.79 | 0.0 | 0.0 | 0.929 | 0.956 | 0.956 | 0.0 | 0.0 | 0 | 0 | 24 | 24 | same | same |
| four_thin | clean | 211 | 4 | 0.05 | 0.06 | 0.06 | 0.973 | 0.951 | 0.951 | 0.0 | 0.0 | 0 | 0 | 0 | 0 | same | same |
| gapped_rings | clean | 208 | 7 | 0.0 | 0.0 | 0.0 | 0.995 | 0.994 | 0.994 | 0.0 | 0.0 | 0 | 0 | 42 | 42 | same | same |
| hand_built_discs | hard | 215 | 8 | 5.69 | 5.55 | 5.55 | 0.923 | 0.902 | 0.902 | 2.54 | 2.54 | 0 | 0 | 0 | 0 | same | same |
| linking_arcs | rough | 219 | 5 | 7.88 | 15.12 | 15.12 | 0.852 | 0.847 | 0.847 | 0.0 | 0.0 | 5 | 5 | 0 | 0 | same | same |
| loose_curves | clean | 212 | 6 | 1.28 | 5.61 | 5.61 | 0.973 | 0.832 | 0.832 | 7.63 | 7.63 | 6 | 6 | 0 | 0 | same | same |
| missing_disc | hard | 211 | 6 | 6.28 | 2.45 | 2.45 | 0.910 | 0.850 | 0.850 | 49.17 | 49.17 | 0 | 0 | 0 | 0 | same | same |
| moved_disc | clean | 213 | 6 | 0.33 | 3.76 | 3.76 | 0.990 | 0.962 | 0.962 | 5.05 | 5.05 | 0 | 0 | 0 | 0 | same | same |
| no_linking_arcs | clean | 220 | 5 | 0.0 | 0.0 | 0.0 | 0.997 | 0.990 | 0.990 | 0.0 | 0.0 | 0 | 0 | 0 | 0 | same | same |
| out_of_round | rough | 216 | 6 | 2.19 | 0.0 | 0.0 | 0.942 | 0.969 | 0.969 | 0.0 | 0.0 | 0 | 0 | 0 | 0 | same | same |
| pinwheel | rough | 220 | 6 | 3.99 | 0.82 | 0.81 | 0.924 | 0.956 | 0.955 | 0.0 | 0.0 | 0 | 0 | 132 | 120 | same | same |
| ragged_gap | hard | 218 | 2 | 4.06 | 1.02 | 0.95 | 0.948 | 0.952 | 0.954 | 0.0 | 0.0 | 0 | 0 | 88 | 84 | same | same |
| ring_5_discs | hard | 207 | 5 | 6.12 | 0.0 | 0.0 | 0.909 | 0.944 | 0.944 | 0.0 | 0.0 | 0 | 0 | 0 | 0 | same | same |
| ring_6_discs | rough | 208 | 6 | 1.82 | 0.0 | 0.0 | 0.932 | 0.942 | 0.942 | 0.0 | 0.0 | 0 | 0 | 0 | 0 | same | same |
| ring_8_discs | clean | 209 | 8 | 0.0 | 0.0 | 0.0 | 0.996 | 0.995 | 0.995 | 0.0 | 0.0 | 0 | 0 | 0 | 0 | same | same |
| ring_aside | typical | 213 | 6 | 0.0 | 0.0 | 0.0 | 0.994 | 0.982 | 0.982 | 0.0 | 0.0 | 0 | 0 | 0 | 0 | same | same |
| seven_on_a_disc | clean | 204 | 7 | 0.21 | 0.0 | 0.0 | 0.982 | 0.981 | 0.983 | 0.0 | 0.0 | 0 | 0 | 42 | 42 | same | same |
| seven_on_a_disc | clean | 205 | 7 | 0.0 | 0.0 | 0.0 | 0.986 | 0.984 | 0.984 | 0.0 | 0.0 | 0 | 0 | 42 | 42 | same | same |
| seven_on_a_disc | hard | 204 | 7 | 6.5 | 0.0 | 0.0 | 0.930 | 0.974 | 0.974 | 0.0 | 0.0 | 0 | 0 | 42 | 42 | same | same |
| seven_on_a_disc | hard | 205 | 7 | 4.51 | 0.0 | 0.68 | 0.934 | 0.952 | 0.928 | 0.0 | 0.0 | 0 | 0 | 42 | 44 | same | worse |
| seven_on_a_disc | rough | 204 | 7 | 21.51 | 2.45 | 1.17 | 0.801 | 0.888 | 0.894 | 0.0 | 0.0 | 0 | 0 | 196 | 105 | better | better |
| seven_on_a_disc | rough | 205 | 7 | 1.93 | 0.1 | 1.28 | 0.927 | 0.936 | 0.932 | 0.0 | 0.0 | 0 | 0 | 84 | 52 | worse | same |
| seven_on_a_disc | typical | 204 | 7 | 0.09 | 0.0 | 0.0 | 0.979 | 0.986 | 0.985 | 0.0 | 0.0 | 0 | 0 | 42 | 42 | same | same |
| seven_on_a_disc | typical | 205 | 7 | 0.0 | 0.0 | 0.0 | 0.978 | 0.976 | 0.977 | 0.0 | 0.0 | 0 | 0 | 42 | 42 | same | same |
| six_hooks | clean | 210 | 6 | 0.0 | 0.0 | 0.0 | 0.996 | 0.993 | 0.993 | 0.0 | 0.0 | 0 | 0 | 60 | 60 | same | same |
| six_one_square | typical | 219 | 6 | 0.0 | 2.41 | 2.41 | 0.995 | 0.978 | 0.978 | 1.27 | 1.27 | 0 | 0 | 0 | 0 | same | same |
| six_slivers | clean | 204 | 6 | 0.77 | 0.15 | 0.0 | 0.991 | 0.997 | 0.998 | 0.0 | 0.0 | 0 | 0 | 42 | 30 | same | same |
| six_slivers | clean | 205 | 6 | 0.57 | 0.0 | 0.0 | 0.992 | 0.994 | 0.997 | 0.0 | 0.0 | 0 | 0 | 42 | 30 | same | same |
| six_slivers | hard | 204 | 6 | 6.56 | 1.1 | 0.0 | 0.950 | 0.982 | 0.989 | 0.51 | 0.0 | 0 | 0 | 94 | 30 | better | better |
| six_slivers | hard | 205 | 6 | 2.25 | 0.8 | 0.0 | 0.972 | 0.972 | 0.977 | 0.0 | 0.0 | 0 | 0 | 84 | 30 | same | same |
| six_slivers | rough | 204 | 2 | 10.39 | 4.18 | 4.78 | 0.934 | 0.962 | 0.963 | 0.76 | 0.81 | 0 | 0 | 301 | 268 | same | same |
| six_slivers | rough | 205 | 6 | 2.7 | 0.24 | 0.25 | 0.961 | 0.982 | 0.982 | 0.0 | 0.0 | 0 | 0 | 54 | 42 | same | same |
| six_slivers | typical | 204 | 6 | 0.32 | 0.17 | 0.0 | 0.993 | 0.996 | 0.997 | 0.0 | 0.0 | 0 | 0 | 42 | 30 | same | same |
| six_slivers | typical | 205 | 6 | 0.61 | 0.27 | 0.0 | 0.987 | 0.991 | 0.992 | 0.0 | 0.0 | 0 | 0 | 42 | 30 | same | same |
| six_touching_points | clean | 204 | 6 | 0.25 | 0.0 | 0.0 | 0.990 | 0.992 | 0.992 | 0.0 | 0.0 | 0 | 0 | 36 | 36 | same | same |
| six_touching_points | clean | 205 | 6 | 0.0 | 0.0 | 0.0 | 0.995 | 0.991 | 0.991 | 0.0 | 0.0 | 0 | 0 | 36 | 36 | same | same |
| six_touching_points | hard | 204 | 6 | 5.48 | 0.0 | 0.0 | 0.949 | 0.965 | 0.965 | 0.0 | 0.0 | 0 | 0 | 36 | 36 | same | same |
| six_touching_points | hard | 205 | 6 | 5.81 | 0.0 | 0.0 | 0.930 | 0.963 | 0.963 | 0.0 | 0.0 | 0 | 0 | 36 | 36 | same | same |
| six_touching_points | rough | 204 | 6 | 18.2 | 0.64 | 0.64 | 0.816 | 0.899 | 0.899 | 0.0 | 0.0 | 0 | 0 | 60 | 60 | same | same |
| six_touching_points | rough | 205 | 6 | 2.06 | 0.15 | 0.1 | 0.926 | 0.956 | 0.953 | 0.0 | 0.0 | 0 | 0 | 48 | 36 | same | same |
| six_touching_points | typical | 204 | 6 | 0.41 | 0.0 | 0.0 | 0.986 | 0.989 | 0.989 | 0.0 | 0.0 | 0 | 0 | 36 | 36 | same | same |
| six_touching_points | typical | 205 | 6 | 0.0 | 0.0 | 0.0 | 0.987 | 0.975 | 0.975 | 0.0 | 0.0 | 0 | 0 | 36 | 36 | same | same |
| small_disc | rough | 212 | 6 | 1.25 | 4.32 | 4.32 | 0.946 | 0.924 | 0.924 | 9.21 | 9.21 | 0 | 0 | 0 | 0 | same | same |
| spokes | typical | 218 | 12 | 0.0 | 0.0 | 0.0 | 0.959 | 0.979 | 0.979 | 0.0 | 0.0 | 0 | 0 | 0 | 0 | same | same |
| spokes_one_missing | hard | 219 | 12 | 3.27 | 2.56 | 2.56 | 0.920 | 0.900 | 0.900 | 13.99 | 13.99 | 0 | 0 | 0 | 0 | same | same |
| standing_islands | typical | 222 | 7 | 0.0 | 0.0 | 0.0 | 0.997 | 0.996 | 0.996 | 0.0 | 0.0 | 0 | 0 | 0 | 0 | same | same |
| star | clean | 221 | 5 | 0.74 | 0.26 | 0.0 | 0.975 | 0.982 | 0.983 | 0.0 | 0.0 | 0 | 0 | 35 | 20 | same | same |
| strip_ring | hard | 214 | 10 | 2.57 | 0.0 | 0.0 | 0.972 | 0.980 | 0.980 | 0.0 | 0.0 | 0 | 0 | 60 | 60 | same | same |
| ten_walled_cells | clean | 204 | 10 | 1.44 | 0.25 | 0.24 | 0.946 | 0.940 | 0.940 | 0.0 | 0.0 | 0 | 0 | 16 | 16 | same | same |
| ten_walled_cells | clean | 205 | 10 | 0.69 | 0.0 | 0.0 | 0.959 | 0.946 | 0.946 | 0.0 | 0.0 | 0 | 0 | 0 | 0 | same | same |
| ten_walled_cells | hard | 204 | 10 | 3.31 | 0.33 | 0.34 | 0.901 | 0.905 | 0.907 | 0.0 | 0.0 | 0 | 0 | 80 | 64 | same | same |
| ten_walled_cells | hard | 205 | 10 | 3.33 | 0.24 | 0.51 | 0.900 | 0.876 | 0.911 | 0.44 | 0.0 | 0 | 0 | 104 | 72 | same | better |
| ten_walled_cells | rough | 204 | 2 | 17.82 | 4.2 | 4.2 | 0.626 | 0.845 | 0.845 | 0.0 | 0.0 | 5 | 5 | 40 | 40 | same | same |
| ten_walled_cells | rough | 205 | 10 | 4.07 | 3.32 | 3.32 | 0.827 | 0.860 | 0.860 | 1.79 | 1.79 | 0 | 0 | 18 | 18 | same | same |
| ten_walled_cells | typical | 204 | 10 | 1.58 | 0.71 | 0.71 | 0.939 | 0.924 | 0.924 | 0.71 | 0.71 | 0 | 0 | 22 | 22 | same | same |
| ten_walled_cells | typical | 205 | 10 | 1.05 | 0.64 | 0.64 | 0.943 | 0.907 | 0.907 | 0.98 | 0.98 | 0 | 0 | 9 | 9 | same | same |
| thin_outer_ring | clean | 217 | 6 | 0.0 | 0.0 | 0.0 | 0.997 | 0.989 | 0.989 | 0.0 | 0.0 | 0 | 0 | 0 | 0 | same | same |
| three_arms | hard | 209 | 3 | 6.18 | 0.0 | 0.0 | 0.887 | 0.938 | 0.938 | 0.0 | 0.0 | 0 | 0 | 33 | 33 | same | same |
| three_in_six | hard | 210 | 3 | 7.03 | 0.0 | 0.0 | 0.908 | 0.952 | 0.952 | 0.0 | 0.0 | 0 | 0 | 18 | 18 | same | same |
| three_in_six_wide | rough | 217 | 3 | 12.91 | 1.66 | 1.66 | 0.860 | 0.947 | 0.947 | 0.0 | 0.0 | 0 | 0 | 114 | 114 | same | same |
| three_in_twelve | typical | 215 | 3 | 0.0 | 0.0 | 0.0 | 0.994 | 0.993 | 0.993 | 0.0 | 0.0 | 0 | 0 | 0 | 0 | same | same |
| three_in_twelve_rays | hard | 216 | 3 | 2.58 | 0.0 | 0.0 | 0.942 | 0.953 | 0.953 | 0.0 | 0.0 | 0 | 0 | 132 | 132 | same | same |
| three_leaves | typical | 207 | 3 | 0.0 | 0.0 | 0.0 | 0.986 | 0.984 | 0.984 | 0.0 | 0.0 | 0 | 0 | 24 | 24 | same | same |
| three_one_turned | clean | 222 | 3 | 0.32 | 2.76 | 2.76 | 0.987 | 0.931 | 0.931 | 13.56 | 13.56 | 0 | 0 | 30 | 30 | same | same |
| twelve_cells_in_ring | clean | 204 | 12 | 0.32 | 0.05 | 0.05 | 0.992 | 0.994 | 0.994 | 0.0 | 0.0 | 0 | 0 | 120 | 120 | same | same |
| twelve_cells_in_ring | clean | 205 | 12 | 0.25 | 0.01 | 0.01 | 0.996 | 0.996 | 0.996 | 0.0 | 0.0 | 0 | 0 | 120 | 120 | same | same |
| twelve_cells_in_ring | hard | 204 | 12 | 2.86 | 0.0 | 0.0 | 0.967 | 0.975 | 0.975 | 0.0 | 0.0 | 0 | 0 | 120 | 120 | same | same |
| twelve_cells_in_ring | hard | 205 | 12 | 2.81 | 0.07 | 0.07 | 0.955 | 0.967 | 0.967 | 0.0 | 0.0 | 0 | 0 | 120 | 120 | same | same |
| twelve_cells_in_ring | rough | 205 | 12 | 2.37 | 1.06 | 0.42 | 0.939 | 0.961 | 0.960 | 0.0 | 0.0 | 0 | 0 | 144 | 120 | same | same |
| twelve_cells_in_ring | typical | 204 | 12 | 0.3 | 0.03 | 0.03 | 0.990 | 0.993 | 0.993 | 0.0 | 0.0 | 0 | 0 | 120 | 120 | same | same |
| twelve_cells_in_ring | typical | 205 | 12 | 0.16 | 0.0 | 0.0 | 0.995 | 0.992 | 0.992 | 0.0 | 0.0 | 0 | 0 | 120 | 120 | same | same |
| twelve_one_long | typical | 206 | 12 | 0.0 | 1.43 | 1.42 | 0.963 | 0.938 | 0.938 | 0.0 | 0.0 | 1 | 1 | 96 | 96 | same | same |
| twelve_rays | typical | 211 | 12 | 0.18 | 0.16 | 0.16 | 0.946 | 0.953 | 0.953 | 0.0 | 0.0 | 0 | 0 | 96 | 96 | same | same |
| two_and_two | hard | 222 | 2 | 7.2 | 10.49 | 10.68 | 0.909 | 0.891 | 0.888 | 13.81 | 13.85 | 0 | 0 | 43 | 42 | same | same |
| two_arms | typical | 221 | 2 | 0.0 | 0.0 | 0.0 | 0.974 | 0.973 | 0.973 | 0.0 | 0.0 | 0 | 0 | 22 | 22 | same | same |
| two_banks_of_strips | clean | 204 | 2 | 0.19 | 0.05 | 0.05 | 0.988 | 0.986 | 0.986 | 0.0 | 0.0 | 0 | 0 | 92 | 80 | same | same |
| two_banks_of_strips | clean | 205 | 2 | 0.01 | 0.0 | 0.0 | 0.994 | 0.989 | 0.990 | 0.0 | 0.0 | 0 | 0 | 98 | 80 | same | same |
| two_banks_of_strips | hard | 204 | 2 | 3.75 | 4.5 | 4.49 | 0.927 | 0.928 | 0.926 | 9.24 | 9.18 | 0 | 0 | 98 | 94 | same | same |
| two_banks_of_strips | hard | 205 | 2 | 4.53 | 5.33 | 5.19 | 0.916 | 0.899 | 0.900 | 7.4 | 7.4 | 0 | 0 | 209 | 195 | same | same |
| two_banks_of_strips | rough | 204 | 2 | 14.86 | 6.18 | 5.94 | 0.752 | 0.852 | 0.853 | 0.49 | 1.05 | 2 | 2 | 468 | 425 | same | same |
| two_banks_of_strips | rough | 205 | 2 | 5.86 | 2.02 | 2.61 | 0.827 | 0.875 | 0.870 | 1.23 | 0.81 | 0 | 0 | 541 | 476 | same | same |
| two_banks_of_strips | typical | 204 | 2 | 0.08 | 0.0 | 0.0 | 0.978 | 0.987 | 0.985 | 0.0 | 0.0 | 0 | 0 | 87 | 80 | same | same |
| two_banks_of_strips | typical | 205 | 2 | 0.04 | 0.03 | 0.0 | 0.988 | 0.985 | 0.985 | 0.0 | 0.0 | 0 | 0 | 98 | 80 | same | same |
| two_horns | clean | 206 | 2 | 0.92 | 0.84 | 0.84 | 0.995 | 0.992 | 0.992 | 0.0 | 0.0 | 0 | 0 | 20 | 20 | same | same |
| two_in_eight | rough | 211 | 8 | 3.1 | 0.0 | 0.0 | 0.912 | 0.940 | 0.939 | 0.0 | 0.0 | 0 | 0 | 16 | 14 | same | same |
| two_in_six | typical | 209 | 2 | 0.0 | 0.0 | 0.0 | 0.989 | 0.984 | 0.984 | 0.0 | 0.0 | 0 | 0 | 12 | 12 | same | same |
| two_in_six_arcs | hard | 212 | 2 | 7.26 | 7.99 | 7.99 | 0.932 | 0.926 | 0.926 | 7.92 | 7.92 | 0 | 0 | 26 | 26 | same | same |
| two_in_ten | rough | 213 | 2 | 3.21 | 27.7 | 27.69 | 0.895 | 0.739 | 0.740 | 98.28 | 97.97 | 0 | 0 | 230 | 212 | same | same |
| two_in_twelve | clean | 214 | 2 | 0.0 | 0.0 | 0.0 | 0.997 | 0.981 | 0.981 | 0.0 | 0.0 | 0 | 0 | 0 | 0 | same | same |

No tidied layer: five_round_a_bar typical 212

No tidied layer: ragged_and_12_sides clean 216

No tidied layer: ragged_and_16_sides typical 217

No tidied layer: ragged_and_9_sides rough 215

No tidied layer: three_and_four hard 213

No tidied layer: three_thin rough 210

No tidied layer: twelve_cells_in_ring rough 204

No tidied layer: two_small_in_rings clean 207

No tidied layer: two_thin rough 206
