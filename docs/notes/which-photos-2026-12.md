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

## The real photos counted (2026-12-28, after the check)

**None of the 20 saved real photos is in range.** So under "clean and typical only" the new layer would draw none of them. Only the rule's own measures were worked out (`range_bench.py real`); no shape of a real design was proposed or chosen.

| | Synthetic, let in | The 20 real photos | Limit | Real photos that keep it |
|---|---|---|---|---|
| Open field read, m2 | 3,500 and more | 1,049–5,293; none on CC-2022-GB-0007 | 1,000 | 19 |
| Price | 3.00 | 3.00–14.43 | 3.00 | 5, and CC-2022-GB-0007, where no field was read |
| Middle stated error of the edge, mm | 7.8–10.7 | **28–259** | 11 | **0** |
| Photo px a metre | 7.7–11.0 | 8.3–16.1; 1.4 on CC-2022-GB-0007 | 7.5 | 19 |

**Scale is not the trouble; the edges are.** It is not a fault of loading: each photo matched its record's checksum and size. Two things add up:
- Where the photo itself places the edge, it is sure to 0.33–0.79 px, 26–72 mm (middle of each photo). On two synthetic photos put beside them it is 0.09 px, 9 mm (typical), and 0.10 px, 16 mm (hard). So the real photos are three to eight times less
  sure than the hard synthetic ones, in pixels.
- On a real photo 7 to 92% of the edge can be placed by the photo at all, against 95 to 97% on the synthetic. The commonest reason is that the two crops are too alike in brightness; the rest leans on the map, sure to 1.2–2.9 px.

**What it means.**
- No change of the limits would help: the best real photo is at 2.6 times the limit, and the best at a usable scale at 3.7 times. A rule loose enough to let them in would say nothing, as no check has been made at such errors.
- The synthetic photos are too easy. Even "hard" is much sharper at its edges than any of the real ones. Every pass of the chooser, and of the joint fit, was won on edges that real photos do not have. What the chooser does at an edge error of 40 to 70 mm is not known.
- The same benchmark judges today's tracer, whose figures may be flattered in the same way. That was not measured.
- The stated errors of real edges were not checked against a truth, as there is none. If they are too wide, real photos are better than this says.

**Suggested, not built:** first make synthetic photos whose edges are as uncertain as the real ones, matched on the measures above (error in pixels, share of the edge placed, price of the field), then score the chooser and today's tracer on them side by side. Only that can say
whether the new layer is worth having for these photos.

File: `data/benchmark/which-photos-real-2026-12-28.csv`.
