# Scoring phase 3 again on map version 7 (December 2026)

Map version 7 passed its one check on 2026-12-27 (`map-grain-2026-12.md`). The map's stated error, the measured edges, the joint fit and the
choosing of shapes were all scored on version 6, so each is scored again here. This part was written and committed before any of these photos
was made. The branch is `geometry/phase3-map7`: map version 7, step 5 with the short-arc scorer (`371cd69`), and main (`f51f3b9`).

## 1. The map's stated error

- **The recipe is the old one, unchanged** (`3fad54b`, `measured-edges-2026-12.md`): five causes, their weights fitted together on seeds 1–4 (Student
  likelihood, 6 degrees of freedom; equal say to clean, typical, hard and the three thin designs), then all raised by the least common factor, in steps of
  0.05, that puts at least 94% within two stated errors on clean, typical and hard photos and on the thin paths of each.
- The script that did the fit was not kept, so it is written again. **It must first give version 6's weights back from version 6's maps of the same
  photos.** If it does not, that is said here, and the difference with it.
- **Check:** seeds 15 and 16, scored once, after the weights are committed. Nothing is changed after it.
- **Marks, as before:** at least 93% of the map's positions within two stated errors on clean, typical and hard photos and on the thin paths of each;
  stated over real error no more than 2.5. No edge may move when the weights change.

### What seeds 1–4 gave (written before any photo of seeds 15 and 16 was made)

**The script does not give version 6's weights back on this Mac. The cause is the machine, not the script or the code.**

| | Blunt edge | Shading | Grain | Narrow crop | Borrowed level | Raised by |
|---|---|---|---|---|---|---|
| Version 6, as fitted in the cloud | 0.192 | 0.256 | 1.18 | 1.61 | 0.614 | 1.3 |
| Version 6, fitted again on the Mac | 0.066 | 0.300 | 1.15 | 2.04 | 0.636 | 1.25 |
| **Version 7, fitted on the Mac** | **0.123** | **0.321** | **1.15** | **2.09** | **0.643** | **1.25** |

- **The first script was found**, in the record of the session that wrote it, so nothing had to be guessed. It shows that "equal say" means six groups: the
  three thin designs together, and all the others, on each kind of photo. The thin designs are `thin_outer_ring`, `spokes` and `spokes_one_missing`. My
  first attempt had both of these differently; it was put right before version 7 was fitted. The first script, run word for word on the Mac's points, gives the
  same weights as the new one.
- **The code is not the cause.** The commit that set version 6's weights (`a0abc2c`), run on the Mac, gives the same photos, corrections and maps as today's code
  on all 8 photos tried.
- **The machine is.** That same old code gives slightly different figures here from those it gave in the cloud. The map's middle error on `bit_ring`, clean, seed 1, is
  0.066 px here and 0.072 there. What differs (processor or libraries) was not looked into.
- **It is not the random draw of points either.** Over 30 draws on the Mac the blunt-edge weight stayed at 0.14 or below, and the narrow-crop one at 1.87 or above.
- **The difference is small in what it does.** The two weights can trade places at almost no cost to the fit. Version 6's own weights still put 94.8% or more within two
  stated errors in every group of the Mac's photos.

**The weights for version 7** are 0.15, 0.40, 1.44, 2.61 and 0.80. Hard photos set the common factor. On the photos they were fitted to:

| | Clean | Typical | Hard |
|---|---|---|---|
| Within two stated errors | 96.0% | 96.0% | 94.3% |
| ... on thin paths | 97.5% | 95.3% | 94.4% |
| Stated over real error | 1.06 | 1.05 | 1.14 |
| ... on thin paths | 1.12 | 1.02 | 1.52 |

**No edge moved:** on all 264 photos everything but the map's stated error is identical with the old weights and the new.

**To watch in section 2:** its maps are made in the cloud and these weights were fitted on the Mac. So the share within two stated errors should be reported there too, on seeds
17 and 18. It is no new mark, and the weights are not to be changed for it.

### The check on seeds 15 and 16: PASSED

**All the marks are met, so section 2 may be scored.** 132 photos, none failed, scored once on 2026-12-27 with the weights of commit `203a003`. Nothing was changed after it.

| | Clean | Typical | Hard | Mark |
|---|---|---|---|---|
| **Within two stated errors** | 96.1% | 96.2% | 94.3% | at least 93% |
| **... on thin paths** | 97.4% | 95.3% | 96.5% | at least 93% |
| **Stated over real error** | 1.05 | 1.08 | 1.09 | no more than 2.5 |
| **... on thin paths** | 1.12 | 1.05 | 1.70 | no more than 2.5 |
| Within two, with version 6's weights | 97.1% | 97.2% | 94.8% | |
| ... on thin paths | 97.9% | 96.1% | 96.4% | |

- **No edge moved** on any of the 132 photos.
- **Version 6's weights would have passed as well.** The new ones state a slightly smaller error, and are used because the recipe gives them, not because the old ones failed.
- On thin paths in hard photos the error is still stated wider than it need be (1.70), as with version 6.

Figures: `data/benchmark/map-error-map7-2026-12-27.csv`.

## 2. Joint fit and choosing shapes

- **Code and settings frozen** as on `371cd69`; only the map, its edges and the stated error are new. Seeds 1–6 are run first, to see that it works.
  Nothing is tuned on them without that being said here.
- **Check:** seeds 17 and 18, scored once.
- **Marks:** those of `docs/phase-3-plan.md`, 2.7, and `choosing-shapes-2026-12.md`, unchanged, with short arcs judged by their drawn edge. Both stop rules
  stand: under 95% of shapes found on hard photos, and any neutrality mark missed. Today's tracer is run on the same photos on the same machine.
- The results on version 6 stay on record as they are.

### Seeds 1–6: it works (written before any photo of seeds 17 and 18 was scored)

239 photos, the same designs, conditions and seeds as step 5's tuning. None failed, and nothing was tuned or changed. `fit.py`, `choose.py` and both scorers are
byte for byte those of `371cd69`. Maps, edges and proposals were made again with section 1's weights before anything was scored. Tables:
`data/benchmark/choosing-shapes-map7-tuning-2026-12-27.md` and `joint-fit-map7-tuning-2026-12-27.md`.

| | Clean | Typical | Hard |
|---|---|---|---|
| True shapes found, map version 7 | 99.6% | 98.6% | 93.9% |
| ... map version 6 | 99.6% | 98.6% | 95.1% |
| ... today's tracer | 85.7% | 91.2% | 86.5% |

On hard photos 784 of 835 shapes are found, where version 6 gave 794. Every neutrality mark passes on these seeds, as it did on version 6.

**The check, set out beforehand.** 100 photos: those of step 5's first check, with seed 17 in place of 9 and 18 in place of 10. Code frozen at this commit. Scored once,
by `choose_bench.py` and by `fit_bench.py`. The photos have been made, and nothing about them has been looked at but that the files are there. The share of the map's
positions within two stated errors is reported too, as section 1 asks. It is not a mark.

### Result: the check on seeds 17 and 18

**It does not pass every mark. By the marks for choosing shapes, neither stop rule is met this time.** 95.9% of shapes are found on hard photos, just over the line of 95%, and
every neutrality mark for the chosen shapes passes. **But the joint fit's own scorer missed one neutrality mark**, from one of its three starts (below). Read strictly, "any neutrality
mark missed" includes that one. **Whether to go on is James's to decide, and the work stops here.**

100 photos, scored once on 2026-12-27, none failed, nothing changed after. Today's tracer, on the same photos and machine, is in brackets. Full tables:
`data/benchmark/choosing-shapes-map7-check-2026-12-27.md` and `joint-fit-map7-check-2026-12-27.md`.

#### Every mark, version 7

| Mark | Clean | Typical | Hard |
|---|---|---|---|
| True shapes found (99.8%; hard 97%) | **99.0% (80.0) ✗** | **99.7% (93.2) ✗** | **95.9% (87.6) ✗** |
| Missed edges listed (all) | **1 of 2 ✗** | **2 of 4 ✗** | **33 of 37 ✗** |
| Invented, m | 0 (220) ✓ | 0 (256) ✓ | 5.7 (617) ✓ |
| Middle radius error, circles, % | 0.009 (0.012) ✓ | 0.016 (0.043) ✓ | 0.019 (0.211) ✓ |
| Short arcs, drawn edge from the true one, mm | **2.51 (2.35) ✗** | 2.45 (11.80) ✓ | 5.95 (20.51) ✓ |
| Short arcs found that lie within 5 cm (10 cm on hard) | 23 of 23 ✓ | 23 of 23 ✓ | 45 of 45 ✓ |
| Circles within tolerance | 100% (97.5) ✓ | 100% (96.7) ✓ | 100% (97.7) ✓ |
| Planted departures recovered | 11 of 11 (0) ✓ | 11 of 11 (0) ✓ | 22 of 22 (0) ✓ |
| Round edges called not round | 0 of 71 ✓ | 0 of 222 ✓ | 7 of 289 ✓ |
| Neutral: neat and flawed found alike | – | 11 of 11, 10 of 10 ✓ | 11 of 11, 10 of 10 ✓ |
| Neutral: same kind of shape | – | 15 of 15, 15 of 15 ✓ | 15 of 15, 15 of 15 ✓ |
| Neutral: flaw within two of its errors | – | 10 of 10 ✓ | 10 of 10 ✓ |
| Nothing where the spoke is missing | – | ✓ | ✓ |
| Bare ring: nothing but its two edges | ✓ | ✓ | ✓ (8 shapes on damage) |
| Same answer | 100% ✓ | 100% ✓ | 98.0% ✓ |
| Longest photo, minutes | 0.6 ✓ | 0.7 ✓ | 1.2 ✓ |

#### Version 6 beside it

Version 6 was checked on other photos (seeds 9 and 10), so a difference here can come from the photos as well as from the map. Its short arcs are the reading made again under the new rule.

| | Clean: 6, then 7 | Typical: 6, then 7 | Hard: 6, then 7 |
|---|---|---|---|
| True shapes found | 100% ✓, 99.0% ✗ | 100% ✓, 99.7% ✗ | 90.9% ✗, 95.9% ✗ |
| ... today's tracer | 82.0%, 80.0% | 93.2%, 93.2% | 85.5%, 87.6% |
| Missed edges listed | 0 of 3 ✗, 1 of 2 ✗ | 1 of 1 ✓, 2 of 4 ✗ | 67 of 72 ✗, 33 of 37 ✗ |
| Invented, m | 0 ✓, 0 ✓ | 0 ✓, 0 ✓ | 0.5 ✓, 5.7 ✓ |
| Middle radius error, circles, % | 0.010 ✓, 0.009 ✓ | 0.011 ✓, 0.016 ✓ | 0.031 ✓, 0.019 ✓ |
| Short arcs, drawn edge, mm | 2.01 ✗, 2.51 ✗ | 2.1 ✓, 2.45 ✓ | 6.1 ✓, 5.95 ✓ |
| Short arcs close enough | all ✓, all ✓ | all ✓, all ✓ | all ✓, all ✓ |
| Circles within tolerance | 100% ✓, 100% ✓ | 100% ✓, 100% ✓ | 100% ✓, 100% ✓ |
| Planted departures recovered | 11 of 11 ✓, 11 of 11 ✓ | 11 of 11 ✓, 11 of 11 ✓ | 20 of 22 ✗, 22 of 22 ✓ |
| Round edges called not round | 0 ✓, 0 ✓ | 0 ✓, 0 ✓ | 5 of 241 ✓, 7 of 289 ✓ |
| Neutral: flaw within two of its errors | – | 10 of 10 ✓, 10 of 10 ✓ | **9 of 10 ✗, 10 of 10 ✓** |
| Neutral: found alike; same kind; no false spoke | – | all ✓, all ✓ | all ✓, all ✓ |
| Bare ring | ✓, ✓ | ✓, ✓ | ✓, ✓ |
| Same answer | 100% ✓, 100% ✓ | 100% ✓, 100% ✓ | 99.9% ✓, 98.0% ✓ |
| Longest photo, minutes | 1.0 ✓, 0.6 ✓ | 1.2 ✓, 0.7 ✓ | 1.4 ✓, 1.2 ✓ |

#### The two stop rules

1. **Under 95% of shapes found on hard photos: not met, but only just.** 378 of 394 are found. 375 are needed: four more misses would have crossed the line. **The better figure than version 6's 90.9% should not be put down to the new map:**
   - On the *same* hard photos of seeds 1 to 6, version 7 finds slightly fewer than version 6: 784 of 835 (93.9%) against 794 (95.1%). It loses 11 shapes and gains 1. Ten of
     the 11 are in the designs with thin spokes.
   - It moves a lot from seed to seed. Version 7 on hard photos: 87.9, 93.6, 95.7, 100, 89.9 and 96.3% on seeds 1 to 6; 92.9 and 96.9% on 17 and 18. The seeds do not all have the same designs.
   - The open field asked a lower price here (middle 4.3 a number, against about 5.7 in version 6's check). A lower price lets more short pieces in.
   - All eight seeds together: 1,162 of 1,229, or 94.5%. That is no mark, as six of them are tuning seeds. It says that the true figure lies near the line.
2. **A neutrality mark missed: none for the chosen shapes, one in the joint fit's own scorer.**
   - The mended wave rule, which had never been tried on fresh photos, holds here: both ovals are read within two of their errors, on typical and hard photos.
   - The joint fit alone is started three ways: from the truth nudged, from the nearest proposals and from the furthest. From the first two, all 10 flaws on hard photos come back within two errors.
     **From the furthest it is 9 of 10, a miss.** A spoke turned by 1 degree was read as 0.91, give or take 0.04. That is 2.3 of its errors.
   - The same flaw was read as 0.86, give or take 0.03, on one tuning photo (seed 2, hard), from the same start. So it has now happened twice. Nothing was changed. The cause was found afterwards (below).
   - Version 6's check on seeds 9 and 10 shows no figures from this start, so the two cannot be compared on it.

#### What fails

- **Shapes found, on all three kinds of photo.** One shape is missed on clean photos and one on typical ones, both a band of `pinwheel`. Of the 16 on hard photos, 5 are in `pinwheel`, 8 are single
  spokes, 2 are the thin ring of `thin_outer_ring` and 1 is the ring of `star`. Four of the 8 spokes are the same spoke in four twin photos that are nearly alike, so the
  misses are not all separate events. Today's tracer still finds more band ends (47 of 48 against 29) and more rings under 0.8 m wide (16 of 16 against 12).
- **Missed edges listed.** All 43 missed edges are either listed or in part accepted, but 7 are not listed for enough of their length.
- **Short arcs on clean photos.** 0.16 mm further from the true edge than today's. No margin was allowed.

#### The joint fit with the shapes given

| | Clean | Typical | Hard |
|---|---|---|---|
| Whole circles, middle radius error, % | 0.009 (0.012) ✓ | 0.016 (0.043) ✓ | 0.019 (0.197) ✓ |
| Circles within tolerance | 80 of 80 ✓ | 239 of 239 ✓ | 315 of 315 ✓ |
| Planted departures recovered | 11 of 11 ✓ | 11 of 11 ✓ | 22 of 22 ✓ |
| Round edges called not round | 0 of 71 ✓ | 0 of 222 ✓ | 8 of 294 ✓ |
| Flaw within two of its errors: nudged; nearest; furthest | – | 10; 10; 10 of 10 ✓ | 10 ✓; 10 ✓; **9 of 10 ✗** |
| Same answer from three nudges | 99.8% ✓ | 99.7% ✓ | 98.8% ✓ |
| Every edge, drawn from the true one, mm | 1.6 (3.4) | 1.4 (8.5) | 4.8 (22.1) |
| Edges not fitted, and listed so | 0 of 178 | 0 of 455 | 1 of 629 |
| The old radius mark, short arcs included, % | 0.032 (0.012) ✗ | 0.020 (0.063) ✓ | 0.034 (0.219) ✓ |

The old radius mark is shown because this scorer still prints it. Since 27 December it is not a mark; the whole circles are. On clean photos it would have failed again.

#### Reported, not judged

- **The map's stated error, on maps made in the cloud.** The share within two stated errors is 94.2, 95.6 and 95.3% on clean, typical and hard photos, and 96.0, 95.4 and 97.2% on their
  thin paths. Stated over real error is 1.76 at most. So weights fitted on the Mac suit this machine too. This is over 72 photos: the 28 twins are left out, as `edge_bench.py` does not
  know them, and they were not in section 1's check either.
- **Shapes accepted on visitors' damage:** 131 on hard photos, 679 m (today 2,587 m). In version 6's check it was 46, 258 m. On the same tuning photos it is 142, 744 m on version 7 and 136, 708 m on version 6.
- **Today's tracer** is main's of 27 December, newer than the one in version 6's check.

**Still untried:** a real photo.

**Tests.** All 918 tests pass on the code that was scored (61 files, Python 3.11, 2026-12-27).

### The joint fit's neutrality miss, looked into afterwards (2026-12-27, at James's word)

This is a diagnosis made after the check. No code, setting or mark was changed, and **the miss stays on record as a miss**.

**Cause: the fit was given one line for two spokes.** The furthest proposal for one side of the turned spoke runs on across the centre and along the opposite spoke. One is turned by 1 degree and
the other is not, so one straight line through both comes out in between. That pulls the reading towards the neat design.

| Turned by 1 degree; hard photos | As given (the long line) | The same line cut at the spoke's end | From the nudged truth |
|---|---|---|---|
| Seed 2 (tuning) | 0.857 ± 0.028 | 0.996 ± 0.035 | 0.995 ± 0.035 |
| Seed 18 (check) | 0.909 ± 0.040 | 1.025 ± 0.035 | 1.025 ± 0.035 |

- **The measured edges and the new map are not to blame.** The same edges give the right angle once the line covers one spoke.
- **The fit does show that something is wrong.** It reports the long line as bowed by about 10 cm, 4 to 5 times that figure's own error, with nearly 10 m in the middle where no edge is seen. But the
  stated error of the angle does not grow to cover it, and the scorer reads only the angle. The fit takes the shapes it is given; splitting one is the chooser's work.
- **The chooser did not make this mistake.** Over all 46 photos of designs with spokes (seeds 1 to 6, 17 and 18), none of its 1,071 accepted lines runs through two spokes, though such lines were among its
  proposals. It ends a line at a metre or more of readable crop with no edge. It read this flaw within two of its errors on all six photos that have it.
- **What this does not show.** Here the spokes stop well short of the centre. Where two paths nearly in line meet, or cross flattened crop, there is no such gap to end the line at. No design here tests that.

## Who does what

Section 1 is done on the Mac, section 2 in the cloud, both at the same time where they can be. Photos, corrections, maps and today's traces do not depend on
the stated error, so section 2's photos can be made first; their edges and proposals are then made again (`fit_bench.py remake`) with section 1's weights,
**and nothing of section 2 is scored before those weights are committed and have passed their check.** All of section 2, today's tracer included, runs on one machine.

## What this does not decide

Whether to go on if a stop rule is met again is James's to decide. No real photo is used here: the real run comes after, once, with its own marks.
Seeds 101–108 stay unrun.
