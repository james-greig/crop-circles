# Which photos the new layer may draw (December 2026)

Step 5's chooser reads paths that meet rightly on clean and typical synthetic photos, and fails on hard ones ([meeting-paths-2026-12.md](meeting-paths-2026-12.md), check on seeds 37 and 38). Told so, and offered "carry on
with step 5 for clean and typical photos, and keep today's tracer for hard ones" or "stop here", James said **"Clean and typical only"** (2026-12-28). The two stop rules that were met stay on record as met, for hard photos.

"Hard" is a word for synthetic photos. A real one does not say which kind it is. So a rule is needed that works from the photo alone, fixed before any real photo is looked at with it.

## What makes a photo hard (seeds 1 and 2, a trial and not a check)

The benchmark's hard photos differ from its typical ones in eight settings. Typical photos were made hard in one way at a time: 56 photos, 7 for each kind. The first column holds steps and turns of 3 degrees read within two errors. The other
kinds are the photos of earlier trials and checks.

| | Flaws read | Price | Middle stated error of its edge, mm | Photo px a metre, all but a tenth |
|---|---|---|---|---|
| clean (34 photos) | 143 of 144 | 3.00 | 7.7–7.9 | 11.0 |
| typical (63) | 144 of 144 | 3.00 | 8.1–9.5 | 9.3–9.8 |
| ... with shading and cloud shadow | 48 of 48 | 3.00 | 8.0–10.0 | 9.5–9.8 |
| ... with grain and strong JPEG | 47 of 48 | 3.00 | 9.1–10.6 | 9.5–9.7 |
| ... tilted 30 degrees, more lens bend | 48 of 48 | 3.00 | 8.5–10.1 | 7.8–8.4 |
| ... with damaged crop | 46 of 48 | 3.96–5.59 | 8.0–9.2 | 9.5–9.8 |
| ... at 7 px a metre, not 11 | **43 of 48** | 3.00 | 13.9–16.2 | 6.3–6.5 |
| ... at 7 px a metre, with grain | **44 of 48** | 3.00 | 15.5–17.6 | 6.4–6.5 |
| hard, but undamaged | **42 of 48** | 3.00 | 15.1–21.1 | 5.5–5.8 |
| halfway in everything | 46 of 48 | 3.54–5.70 | 10.7–13.4 | 7.4–7.7 |
| hard (75) | **116 of 144** | 4.05–7.34 | 14.5–20.7 | 5.3–5.8 |

Two things do the harm: a small scale, and damaged crop on top of it. Shading, grain and tilt by themselves do none that shows. The price alone parts clean and typical from hard without a mistake, but would let in the merely coarse photos, which fail.

## The rule

A photo is **in range** (`choose.kind_of`, `choose.py` version 3) where all of these hold:
1. at least 1,000 m2 of open field was read (`RANGE_FIELD_M2`; the synthetic photos have 3,500 or more). With none, nothing says what chance offers there;
2. the open field offers nothing over the least price;
3. half its edge, by length, is placed with a stated error of 11 mm or less (`RANGE_ERROR_M`);
4. all but a tenth of its edge is shown at 7.5 photo px a metre or more (`RANGE_PX_PER_M`).

The last two limits lie just outside what was read rightly above, and well short of what was not. The rule only says so, with its reasons, in the chooser's result ("photo"). It changes no shape. A photo out of range stays with today's tracer.

It judges by scale and stated error, so a fault that neither shows passes it by: ragged real edges, or a stated error that is too small. It says that a photo is like the synthetic ones that were read rightly. It does not say that the reading is right.

## The check: marks fixed before any photo of it was made (2026-12-28)

Once, seeds 39 and 40 (in no record so far), `src/benchmark/range_bench.py`: 112 photos of ten kinds. "near" is new: 9 px a metre, tilt 22 degrees and the rest halfway to hard, undamaged, so that it falls near the limits.
Over all the photos **let in**, taken together:
- steps and turns of 3 degrees read within two errors: at least 95%;
- turns of 1 degree read, or said to be open (James's decision): at least 95%;
- paths in line read as in line: at least 95%;
- true shapes found: at least 95% (eight of step 5's 13 designs, its four hardest among them).

And: every clean and typical photo is let in, and no hard one. A photo that stops with an error is a miss. Each kind is also reported by itself, with no mark. If a mark is missed, the limits are not moved to suit these photos.

No real photo has been looked at with this rule. How many pass is not known, and is to be counted only after this check.

## Results of the check (2026-12-28, seeds 39 and 40, run once)

**Every mark is met.** 112 photos, 80 let in; none stopped with an error. The rule and its limits are as committed before it (`b575d52`).

| On the photos let in | | Needed |
|---|---|---|
| Steps and turns of 3 degrees read within two errors | 239 of 240 | 95% |
| Turns of 1 degree read, or said to be open | 120 of 120 | 95% |
| In line, and read so | 120 of 120 | 95% |
| True shapes found | 339 of 340 | 95% |
| Clean and typical photos let in | 32 of 32 | all |
| Hard photos let in | 0 of 4 | none |

| Photos | Let in | Steps and 3 degree turns read | True shapes found | Error, mm | Px a metre | Price |
|---|---|---|---|---|---|---|
| clean | 16 of 16 | 48 of 48 | 68 of 68 | 7.8–8.1 | 11.0 | 3.00 |
| typical | 16 of 16 | 47 of 48 | 68 of 68 | 8.3–9.6 | 9.4–9.7 | 3.00 |
| shaded | 16 of 16 | 48 of 48 | 67 of 68 | 7.8–10.2 | 9.4–9.7 | 3.00 |
| grainy | 16 of 16 | 48 of 48 | 68 of 68 | 9.4–10.7 | 9.4–9.7 | 3.00 |
| tilted | 16 of 16 | 48 of 48 | 68 of 68 | 8.7–10.2 | 7.7–8.3 | 3.00 |
| near | 0 of 16 | 47 of 48 | 67 of 68 | 11.0–13.3 | 7.3–7.7 | 3.00 |
| coarse | 0 of 4 | 44 of 48 | – | 13.8–14.2 | 6.4 | 3.00 |
| damaged | 0 of 4 | 47 of 48 | – | 8.3–8.5 | 9.6–9.7 | 4.95–6.77 |
| undamaged | 0 of 4 | 41 of 48 | – | 15.0–16.0 | 5.5 | 3.00 |
| hard | 0 of 4 | 34 of 48 | – | 16.2–16.6 | 5.6 | 5.14–6.76 |

**The rule is strict.** It keeps out photos that are read well: those near the limits (47 of 48) and the merely damaged ones (47 of 48). The limits are not moved for that here: to widen them needs its own trial and its own check on unused seeds.

**Limits.** Synthetic photos, and few of each kind; those let in resemble one another. All those kept out for the price are damaged in the same way.

**Tests.** 932 run, none fails, 2 are skipped (63 files, Python 3.11), on the code checked.

File: `data/benchmark/which-photos-check-2026-12-28.csv`.
