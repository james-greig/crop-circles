# The joint fit, with the shapes given (phase 3, step 4)

Code: `src/geometry/fit.py`, tests `tests/test_fit.py`, scorer `src/benchmark/fit_bench.py`.

## The marks, written before any result was seen

Committed on 2026-12-26 before the fit had been run on any photo.

**How each photo is scored.** A synthetic photo goes through today's whole pipeline. Today's trace and the new fit are read
on that same photo, on this machine. Both are carried to the ground through the true camera, and each true edge is read
from them in the same way: the circle or line nearest to what was drawn along the part of the edge that can be seen.

**Two starts, reported apart:**

1. *Nudged truth.* The true edges, each number moved at random: centre and radius by 5 cm (one standard deviation, each), a line's ends
   by 5 cm across it, ends along the edge by 30 cm. The proposers' own middle distance is 1.4 cm, and 95% are within 8 cm.
2. *Proposals.* For each true edge, a proposal that `propose_bench.py` counts as close: once the nearest, once the furthest.

| Mark in 2.7 | How it is judged here | Clean and typical | Hard |
|---|---|---|---|
| Middle radius error | middle of the errors of the true circles and arcs, against today's | no worse than today | no worse than today |
| Radii within tolerance | share of whole circles | 95% within 0.05 m or 0.5% | 95% within 0.10 m or 1% |
| Planted departures of 5–20 cm | the wave or bow the fit reports, direction included | 95% within 2 cm | 95% within 4 cm |
| Round edges called not round | "called" when any 2- to 6-fold wave is over 3.03 of its own plain error, which chance does to 5% of round edges | at most 5% | at most 5% |
| Neutrality: found | twins' differing part fitted, neat against flawed | within 2 points | within 2 points |
| Neutrality: recovered | the flaw within two of its plain errors | 95% | 95% |
| Same answer | the fit draws no random numbers, so: three different nudges. 95% of numbers agree within a tenth of their plain error | yes | yes |
| Time | the fit alone, one core. The plan's 10 minutes is for a whole formation; I allow the fit 60 seconds | yes | yes |

**A harder neutrality test of my own:** the flawed photo is started from the *neat* twin's shapes. If the fit leans towards
what it is given, the flaw comes back too small.

**Reported, not judged:** how often the truth lies within two plain errors (radii, centres, angles, widths, ratios, metres), because
the full margins are step 6. **Not scored:** shapes found, invented area and missed shapes, which belong to step 5;
size in metres, which the camera fixes and the fit cannot change.

**Seeds.** 1–4 for tuning. 7 and 8 are kept for one check at the end. 101–108 are not run.


## Settings, frozen before the check

Written on 2026-12-26 after 43 tuning photos (seeds 1 to 4, typical and hard) and before any photo of seeds 7 and 8 was scored.
**No setting of `fit.py` was changed by the tuning:** the first values passed. Four were looked at and left:

- *Neighbouring points err together over 15 px, and a whole edge may lean by 0.05 px* (both from the plan, 2.3). On these photos the
  true figures are nearer 3 px and 0.02 px, so the stated errors are too wide here. Drawn photos cannot show that real ones are as kind.
- *An edge placed by the map alone may lean by half the map's error.* With every photo position removed, the truth still lies within
  two errors for at least 95% of numbers of each kind.
- *A free curve can bend every 1 m.* Bends every 0.35 to 0.7 m gave the same errors.
- *Waves are given for any circle seen for 60% of its length.* One round disc with a 65 degree gap was called not round, by waves that
  lie mostly in the gap. Refusing waves across such a gap would also drop a planted wave that is read correctly, so the rule stands.

## One mark already fails on the tuning photos

Found on the 12 clean tuning photos (seeds 1 to 4), before the check. The middle radius error as a share of the radius is 0.029%
against today's 0.016%, so **that mark fails on clean photos**. In millimetres the fit is ahead (1.3 against 2.5).

The cause is one design, `pinwheel`. It has two sets of six short arcs, each about 40 degrees long. The fit reads each arc by itself and
misses its radius by about 5 cm, within its stated error of 10 to 25 cm. Today's tracer draws one whole ring through all
six arcs, so they share a centre and a radius, and it misses by 1 to 4 mm. The design happens to be built that way. The fit may not
assume it. Both drawings lie equally close to the true edges (about 2 mm).

I changed neither the fit nor the mark. A line for whole circles alone was added to the reports afterwards. It is not a mark.

## Results of the check

Seeds 7 and 8, 76 synthetic photos on map version 6: 12 clean, 26 typical, 38 hard. The settings had been frozen. Tables:
`data/benchmark/joint-fit-check-2026-12-26.md` and `.csv`. The 88 tuning photos are apart, in `joint-fit-tuning-2026-12-26`.

**Every mark passes but one: the radius error on clean photos.** Started from the nudged truth, today's tracer in brackets:

| Mark | Clean | Typical | Hard | |
|---|---|---|---|---|
| Middle radius error, % of radius | **0.031 (0.015)** | 0.023 (0.029) | 0.027 (0.217) | **fails on clean** |
| Circles within tolerance | 76 of 76 (75) | 160 of 160 (155) | 236 of 236 (234) | passes |
| Planted departures recovered | 11 of 11 (0) | 11 of 11 (0) | 22 of 22 (0) | passes |
| Round edges called not round, at most 5% | 1 of 70 | 0 of 154 | 3 of 224 | passes |
| Twins found, neat and flawed | no twins | 11 of 11, 10 of 10 | 11 of 11, 10 of 10 | passes |
| Flaw within two of its errors | no twins | 10 of 10 | 10 of 10 | passes |
| Same answer from three nudges | 99.8% | 99.8% | 99.7% | passes |
| Longest fit | 0.3 s | 0.3 s | 0.4 s | passes |

Started from the proposals, nearest or furthest, the verdicts are the same and the figures almost so.
Today's tracer brought back 5 of 10 flaws within tolerance on typical photos and 4 of 10 on hard ones. The fit brought back all 20.

**Harder neutrality test.** Started from the neat twin's shapes, all 18 flaws came back within two errors, and with the
same numbers as from the nudged truth. The nineteenth and twentieth, a spoke turned by 3 degrees, are not in this count: the neat
spoke lies too far off to be matched to the turned one. A spoke that was not there was given to the fit, and came back "not fitted" both times.

**Errors by kind.** Middle errors in mm, typical then hard, today's in brackets:

| Edge | Radius, or place of a line | Drawn edge from the true edge |
|---|---|---|
| Discs under 10 m radius | 1.5 (2.8), 1.8 (14.9) | 2.3 (5.9), 5.6 (21.6) |
| Rings about 1 m wide | 0.3 (3.4), 1.3 (13.7) | 0.6 (4.5), 4.0 (16.3) |
| Sides of 0.6 m paths | 0.7 (17.1), 3.1 (23.3) | 1.4 (17.9), 5.1 (27.5) |
| Sides of areas (one design, a star) | 0.8 (1.6), 1.6 (11.3) | 1.4 (82.8), 3.1 (82.7) |
| Short arcs, radius 10 m or more | **62 (31)**, 116 (130) | 2.6 (11.5), 7.5 (51.0) |
| Short arcs, radius under 10 m | **137 (17)**, **374 (63)** | 4.5 (8.4), 10.7 (31.5) |

Widths of rings and 0.6 m paths are within 1 mm (today 4 to 5) on typical photos and 3 to 4 mm (today 11 to 14) on hard ones.
A free curve lies within 8 to 9 mm of the true edge on clean and typical photos and 25 mm on hard ones.

**Robustness.** Half the shapes missing, nudges three times as large, or up to 1,339 proposals given at once: the middle
radius error stays within 1 mm of the figures above. With every photo position removed it is 1 to 3 mm, but lines on hard photos go
from 4 to 15 mm. Sharing points between shapes made no difference anywhere, so on these photos the "joint" part is not tested.

**Truth within two stated errors.** 99 to 100% for radii, centres, places, angles, widths and ratios, where 95% would be right: the
stated errors are 1.4 to 5.7 times too wide on synthetic photos. **Radii in metres: only 67% on clean and typical photos, 76% on hard**,
as the camera's error in the size of a metre is not in the stated errors yet (step 6).

## What is wrong

1. **Short arcs.** A 40 degree arc alone does not fix its radius. The fit says so (its errors cover the misses), but its middle radius
   can be 6 to 37 cm out where the edge itself is right to about 1 cm. That fails the clean mark.
2. **The width of a band made of arcs** is given as one radius less the other, so it is 7 to 28 cm out on a 4 m band. It should be
   measured across the band. The fit's file should not be used for that width as it stands.
3. **An edge built off round** has far too wide a stated error on its radius, about 4 cm against 0.5 cm for a round one on typical
   photos, because the departure is counted as scatter.
4. **The end of a band with fewer than six points** is not fitted: 1 of 158 edges on clean photos, 1 of 336 typical, 1 of 494 hard.
5. **A long list is slower.** Given every proposal on a photo (up to 1,340), the fit took up to 64 s in the check and 118 s in tuning. The Mac was
   busy, and times doubled between two runs of the same photos. The time mark is for the known shapes only.
6. **Waves across a long gap** can be large and false (see the settings). The unseen stretches are listed beside them.

## What is unsettled

- **No real photo has been fitted.** They were held back while map version 6 is checked for coarse-grained photos. If the map
  changes, `fit_bench.py remake` makes the edges again and all of this must be scored again.
- **Synthetic photos are kinder than real ones.** Here the map and the photo place an edge 0.04 px apart; on real photos 0.2 to 0.8 px.
  So the map-only figures flatter the fit.
- **The radius mark** compares free arcs with a tracer that assumes they share a centre. Whether to judge short arcs by their
  drawn edge instead is James's to decide. I have not changed the mark.
- **The scorer was mended after the check was read**: it had left out nearly all widths. All 76 photos were scored again, `fit.py`
  untouched, and no other number changed.
