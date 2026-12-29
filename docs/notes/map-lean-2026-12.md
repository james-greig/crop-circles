# Why the crop map read flattened crop small (December 2026)

**Version 6, described here, was never merged by itself.** Its fault on grainy photos ("Correction" below) is mended in
version 7: `map-grain-2026-12.md`.

Map version 6 (`src/geometry/cropmap.py`). The map is still evidence only: the
tracer does not read it, so no trace changes.

**In short**

- **The cause:** the map took each crop's brightness from up to about 3 m around
  an edge. Laid crop is brighter or darker with the direction it lies, so in a swirl the brightness
  3 m off is not the brightness at the edge. That puts the edge in the wrong
  place, and further in on the dark sides than out on the bright ones. So discs read small, and oval.
- **The fix:** each crop's brightness is read beside the edge, within about 0.7 m.
  In narrow crop it is read from the crop itself.
- **On hard synthetic photos** (seeds 5–6, used once): discs' radii go from 24 mm small to 9 mm
  (middle disc), their false ovalness from 80 to 19 mm. All 44 photos are better.
- **On real photos** the maps gain 0.4% of flattened crop in the middle photo, and next to nothing new appears in
  open field. But **on two grainy photos the gain is mostly a fault**: CC-2021-GB-0017 (+5.4%) and CC-2023-GB-0005
  (+4.2%). Most of what version 6 adds there is standing crop, round bright specks. See "Correction" below.
- **Not fixed:** about 29% of the edge of crop under 6.5 px wide, on the hard photos checked, is still placed by
  colour alone, 21 mm too wide on average.

## How it was measured

Points every 10 cm along every true edge the photo shows (not at a wheel track, nor in visitors'
damage) are carried through the true camera to the map. The error is how far
the map's 50% line lies from there: minus where flattened crop reads small. The same true points are
used for every version, so the figures compare. An edge over 35 cm out counts as not found.

22 designs (library and departures), clean, typical and hard photos, whole correction as for a real
photo. Seeds 1–4 were used to find the cause and choose the settings; seeds 5–6 once,
after the code was final. Seeds 101–108 were not touched.

## Where the lean is (version 5, seeds 1–4, mm)

| | Clean | Typical | Hard |
|---|---|---|---|
| All edges, mean (middle) | -0.1 (-0.1) | -2.8 (-0.7) | -9.6 (-1.8) |
| Discs | -0.5 | -4.9 | -22.1 |
| Rings | 0.0 | -1.9 | -8.3 |
| Standing centres | 0.7 | -0.1 | -2.2 |

The middle error is small and the mean large: the lean is not an even shrinking. It comes from
some stretches that are far in. What sorts them is the direction the crop was laid (hard photos;
first row discs and rings, second row thin rings and paths):

| How the laid crop catches the light | Darkest | Darker | Middling | Brighter | Brightest |
|---|---|---|---|---|---|
| Crop over 6.5 px wide | -35 | -13 | -8 | -4 | +5 |
| Narrower crop | -79 | -22 | +3 | +34 | +44 |

On discs alone the darkest sides read 94 mm in and the brightest 28 mm out. A swirl has two dark and
two bright sides, hence the ovalness.

- **Size:** small discs suffer most (-37 mm under 2 m radius, -26 mm at 3.5–5 m, -4 mm over 10 m).
  In a small disc, 3 m takes in every direction of lay.
- **Distance from the unknown:** no sign that being near it matters (-5 mm at 0.5–1 m, -12 mm beyond 4 m).

## The cause

**One step of the map changed at a time** (22 hard photos, seed 1; mean lean, mm, with the
rms error in brackets):

| Change | Discs | All edges |
|---|---|---|
| Version 5 as it is | -21.1 (69) | -6.9 (49) |
| Flattened crop's brightness at edges: the true one | **-3.7 (24)** | **-1.8 (24)** |
| Standing crop's brightness at edges: the true one | -22.2 (69) | -8.2 (49) |
| Brightness read within 6 m, not 3 m | -25.0 (79) | -16.7 (61) |
| ... within 1.5 m | -11.6 (42) | -2.0 (43) |
| ... within 1 m | -6.8 (32) | -0.7 (42) |
| No 1 px smoothing of the colour mix | -20.8 (68) | -6.0 (49) |
| "Local" light in place of "field" | -21.3 (69) | -3.6 (49) |
| No edge step: colour alone | +0.2 (86) | +19.1 (90) |
| The two crops told apart perfectly to start with | -18.5 (64) | -5.7 (46) |
| ... and both true brightnesses | -3.4 (21) | -2.5 (21) |

So the flattened crop's brightness makes about 17 of the discs' 21 mm. Telling the crops apart (the
classes, the even odds, the shading model) makes about 3, mostly where a dark side is misread
by more than the 2 px the edge step can mend. The smoothing makes almost none.

**One thing about the photo changed** (the same 22 photos drawn again; same correction and settings):

| Photo | Discs | All edges |
|---|---|---|
| As it is | -21.1 (69) | -6.9 (49) |
| Laid crop equally bright in every direction | **-2.1 (22)** | +2.5 (29) |
| Half as much shading by lay | -5.7 (31) | +0.3 (33) |
| No clouds or gradient | -21.3 (69) | -8.0 (50) |
| No camera noise | -22.1 (66) | -6.4 (47) |
| Hardly any JPEG loss | -19.8 (65) | -6.4 (48) |

The two trials agree. Clean photos have no such shading, and no lean.

**Why it comes out small and not just uneven.** The 50% line is right: it is where
brightness is halfway between the two crops. But halfway from a wrong level moves the edge
unevenly. In a blurred edge, a crop darker than thought moves it further in than one as much brighter moves
it out. Errors that cancel in brightness do not cancel in position.

**The lead from the measured-edges work** (narrow crop has no wide patch of its own near by, so it is given
the brightness of crop elsewhere) is right, and is the same fault at its worst: see the "narrower crop" row above.

## The fix

At an edge (`edge_levels`):

- each crop's brightness is that of its own pixels clear of the edge within about 0.7 m, not 3 m;
- crop too narrow to have such pixels is read from its own middle, with the other
  crop's share of the blur taken off, but only where at least 70% of what a pixel shows is
  its own. In thinner crop than that, width and brightness cannot be told apart, and the old way stays;
- where little of the crop is that near, the reading leans on the 3 m one, as before.

Both crops are treated alike. No offset is added, no mask grown, no shape assumed. Only
pixels within 2 px of an edge can change, as before. Nothing moves where the two crops are equally
bright, or where a photo is read by brightness alone (no colour mix).

**Settings** were chosen on seeds 1–4, and matter little: 0.5 m or 1 m in place of 0.7 changes the
discs' lean by 2 mm at most (tried with the two passes below).

**A second pass was built and dropped.** Placing the edges twice took the hard photos' mean lean from
about -4 to -2 mm, but in faint, coarse crop it read more grain as flattened. That was first seen as
extra specks on the real photos; it was then checked, and the choice made, on synthetic
photos with coarse grain. So the real photos did prompt one change, towards the simpler
version.

## Result on synthetic photos

Version 5 → 6. Lean and rms in mm.

| | Lean, seeds 1–4 | rms, 1–4 | Lean, **seeds 5–6** | rms, **5–6** | Edge found, **5–6** |
|---|---|---|---|---|---|
| Clean, all | -0.1 → 0.0 | 11 → 10 | 0.0 → 0.1 | 11 → 10 | 97.9% → 97.9% |
| Typical, all | -2.8 → -1.4 | 19 → 14 | -3.1 → -1.4 | 19 → 14 | 99.2% → 99.2% |
| Hard, all | -9.6 → -3.9 | 53 → 39 | -9.5 → -4.2 | 57 → 43 | 95.8% → 96.9% |
| Hard, discs | -22.1 → -7.0 | 71 → 33 | -20.6 → -9.3 | 71 → 41 | 95.0% → 96.6% |
| Hard, rings | -8.3 → -4.7 | 44 → 39 | -7.9 → -3.9 | 49 → 43 | 96.9% → 97.3% |
| Hard, thin paths | 3.1 → 6.1 | 82 → 55 | -0.4 → 4.8 | 83 → 53 | 91.9% → 98.3% |

Whole discs, middle one (seeds 5–6):

| | Radius | Ovalness |
|---|---|---|
| Clean | -0.7 → -0.7 | 3.2 → 2.4 |
| Typical | -5.6 → -1.4 | 26.5 → 5.0 |
| Hard | -24.3 → -8.6 | 80.3 → 19.0 |

- **Photo by photo** (rms, by over 0.5 mm): seeds 5–6, 125 of 132 better, none worse. Seeds
  1–4, 244 of 264 better, one worse, by 0.8 mm (pictogram/typical/1).
- **Thin paths** now lean out by 5–6 mm in the mean, where wide and narrow errors used to cancel. Their spread is a third
  less, and more of them are found.
- **Pixels wrong** (seeds 1–2, field light): clean 0.233 → 0.229%, typical 0.286 → 0.257%, hard 0.834 → 0.634%. No hard map is worse.
  Wrong and sure of it, hard: 0.26 → 0.17%.
- **`edge_bench.py`'s own scores** (measured-edges branch at `cdfea7f`; seeds 5–6, hard): the map's
  middle error 20 → 15 mm, false edge 12.5 → 9.3 m a photo. The photo's own positions barely change,
  and are still better than the map's (11 mm).

**Costs**

- In hard photos, open field read as flattened goes from 0.003% to 0.005%.
- In faint, coarse crop (8 photos drawn for this, crops half as far apart) false flattened pixels rise by 19%, from
  about 1,990 to 2,370 a photo, while pixels wrong in all fall from 2.94 to 2.73%.

**The default benchmark** (`run.py`) scores the tracer, which never loads the map. Its 100 runs on seed 1,
`main` at `5cd6a12` against this branch on the same Mac, give the same scores to the last digit. All 713 tests pass.

## The 20 exploration photos

Drawn as `real_one` in `edge_bench.py` does. Field light; local light is much the same. These
are changes, not improvements: nobody knows the true edges.

- Flattened crop changes by +0.4% in the middle photo, from -0.5% (CC-2021-GB-0010) to +5.4%
  (CC-2021-GB-0017). Edges move out by 0.03 px in the middle photo, from -0.03 to 0.13 px.
- CC-2021-GB-0007 does not change at all, and CC-2021-GB-0001 hardly: their crops are too alike in
  brightness for edges to be placed by it.
- **Open field** (past the outer ring): 81 new specks on the 20 photos together, 136 pixels in all,
  mostly single pixels. Flattened pixels there go from 35,162 to 35,283. The largest rise is on CC-2022-GB-0007
  (2,237 to 2,598), at the edges of crop already read as flattened. The most in new specks is 43 px, on CC-2020-GB-0023.
- **Over 1 m from anything read as flattened before:** 94 px on CC-2020-GB-0023 and 109 on CC-2022-GB-0007, and one pixel each on
  two others. All of it lies within 2 px of what the colour mix had read as flattened, which version 5's
  edge step had taken away. Whether it is crop or grain is not known.
- Specks inside the designs: about 1,450 new and 1,680 gone.
- **Against the photo's own edges** (`boundaries.py`), the photo still lies further out on 16 of 20
  (17 before): 0.06 px in the middle photo (0.09), and 0.29 px on CC-2021-GB-0021 (0.39). The two are
  apart by 0.30 px (0.34). By the test fixed in advance 5 photos of 20 disagree (8 before);
  by the count with room, 13 (13). The two ways of reading an edge are now more alike, so
  closer agreement is partly built in, and is no proof.

So most of the real photos' lean remains: in the middle photo, about a third of it has gone.

### Correction: standing crop read as flattened

Added after the two photos were looked at again. The +5.4% on CC-2021-GB-0017 was first given above
as a plain change. It is mostly a fault.

| | CC-2021-GB-0017 | CC-2023-GB-0005 |
|---|---|---|
| Flattened crop, version 5 → 6 | +5.4% | +4.2% |
| Of the pixels added, round specks and not at the edge of broad flattened crop | 72% | 76% |
| Brightness round those specks (0 as standing crop, 1 as flattened) | 0.08 | 0.36 |

The photos show standing crop there: the small standing windows, the triangles' borders and the ground
between the discs on the first; the "eyes" and the bands between the curves on the second, where the two crops
are less distinct. Version 5 has specks in the same places; version 6 makes them larger and more numerous. On
CC-2021-GB-0017 it also loses some true flattened crop in the right-hand disc.

- **Likely cause, not yet tested:** a bright grain is first misread as flattened, and is then read for its own
  brightness, which confirms it.
- **The synthetic photos do not show it.** With coarse grain, and coarse grain in faint crop, version 6 has fewer
  pixels wrong than version 5 on 49 of 52 drawings (26 photos, each drawn both ways), and more on one. So the results
  above stand for the edges of broad crop, but say nothing about this.
- **How many of the 20 photos it touches is not known.** Only these two were looked at for it. Until it is mended, do not trust
  small flattened pieces inside standing crop on a grainy photo.

## Not settled

- **Thin crop placed by colour only.** On ten hard photos with thin crop, 29% of its edge points
  have no edge placed by brightness. In nearly all, one crop has no pixel clear of an edge within 3 m, and the edge step
  still asks for that. There the colour's soft edge
  stays: 21 mm too wide on average, and 20% not found. Letting narrow crop's own brightness stand alone there is the next thing to
  try. It was seen after seeds 5–6 were used, so it needs fresh seeds.
- **Dark sides misread by over 2 px** cannot be mended by the edge step: star/hard and the thinnest rings
  (thin_outer_ring/hard, 22% not found) gain least. "Local" light reads some of these better.
- **About 2–3 mm** (0.02 px) stays even with everything true. On a disc of 4 m the
  photo's blur should pull the edge in by about 2 mm, by calculation; this was not tested by itself.
- **The rest of the real photos' lean.** Real edges may be ragged or sloping, or real crop shaded
  in ways the synthetic photos do not have.
- **Only one kind of shading was tested:** crop laid in circles and lines, brightest and darkest twice a
  turn. Standing crop in the synthetic photos has no shading of its own beyond light and grain.
- **Pictogram** has only about 40% of its edges found on hard photos, by both versions, because the
  corrected image cuts the rest off. That is not the map's doing.
- **The tracer has the same rule** (`vectorise.place_edges`, brightness over 3 m), so it likely has the same
  fault. It was not touched or measured here.
- The map's stated error in `boundaries.py` was scaled on version 5's maps. It should be scaled again.

Figures: `data/benchmark/map-lean-2026-12-26.csv` (lean by group), and the same name with `steps-`
(the two trials), `pixels-`, `edges-`, `grain-` and `real-` before the date.
Tests: `tests/test_cropmap.py`, `ShadedCrop` and `Edges`.
