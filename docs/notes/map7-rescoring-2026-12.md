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

## Who does what

Section 1 is done on the Mac, section 2 in the cloud, both at the same time where they can be. Photos, corrections, maps and today's traces do not depend on
the stated error, so section 2's photos can be made first; their edges and proposals are then made again (`fit_bench.py remake`) with section 1's weights,
**and nothing of section 2 is scored before those weights are committed and have passed their check.** All of section 2, today's tracer included, runs on one machine.

## What this does not decide

Whether to go on if a stop rule is met again is James's to decide. No real photo is used here: the real run comes after, once, with its own marks.
Seeds 101–108 stay unrun.
