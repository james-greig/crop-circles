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

## 2. Joint fit and choosing shapes

- **Code and settings frozen** as on `371cd69`; only the map, its edges and the stated error are new. Seeds 1–6 are run first, to see that it works.
  Nothing is tuned on them without that being said here.
- **Check:** seeds 17 and 18, scored once.
- **Marks:** those of `docs/phase-3-plan.md`, 2.7, and `choosing-shapes-2026-12.md`, unchanged, with short arcs judged by their drawn edge. Both stop rules
  stand: under 95% of shapes found on hard photos, and any neutrality mark missed. Today's tracer is run on the same photos on the same machine.
- The results on version 6 stay on record as they are.

## Who does what

Section 1 is done on the Mac, section 2 in the cloud, both at the same time where they can be. Photos, corrections, maps and today's traces do not depend on
the stated error, so section 2's photos can be made first; their edges and proposals are then made again (`fit_bench.py remake`) with section 1's weights,
**and nothing of section 2 is scored before those weights are committed and have passed their check.** All of section 2, today's tracer included, runs on one machine.

## What this does not decide

Whether to go on if a stop rule is met again is James's to decide. No real photo is used here: the real run comes after, once, with its own marks.
Seeds 101–108 stay unrun.
