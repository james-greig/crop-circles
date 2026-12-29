# Why the crop map reads grain in standing crop as flattened (December 2026)

Map version 6 mended the edges of flattened crop (`map-lean-2026-12.md`), but on two grainy real photos most of what
it added was standing crop, round bright specks. This note makes that fault appear on synthetic photos, where the
truth is known, tests the explanation, and then tries a cure. This first part, with the marks, was written and committed before
any cure was tried.

## The test photos

`src/benchmark/grain_bench.py` draws them. **The two real photos, CC-2021-GB-0017 and CC-2023-GB-0005, were used to
learn what the grain looks like**: the colours of the two crops, the grain's spread and size in brightness, the
smaller noise in colour alone, and the colour mix already recorded for each photo. Nothing else is taken from them.

| | CC-2021-GB-0017 | drawn "strong" | CC-2023-GB-0005 | drawn "close" | other synthetic photos |
|---|---|---|---|---|---|
| Grain in standing crop, against the step in brightness between the crops | 0.49 | the same | 0.48 | the same | about 0.1 |
| The same in the colour mix | 0.42 | 0.41 | 0.33 | 0.28 | about 0.1 |
| Standing ground read as flattened, version 5 → 6 | 12% → 16% | 15% → 19% | 21% → 27% | 18% → 20% | under 1.1%, no rise |

The real photos' last row has no truth behind it (it is what lies outside broad flattened crop), so compare it only roughly.

- **The colour mix matters.** With a mix learnt afresh from the synthetic photo, most of the grain cancels and the fault
  hardly shows (false crop 1.6% → 1.6%, and 6.1% → 6.2%, on three designs). With the photos' own recorded mixes it does show.
- **Five designs**: standing windows in a disc, thin paths and small discs of every size, narrow standing gaps, and
  two from the main set. All have a good deal of flattened crop. Designs with little of it were dropped: under this grain the map
  marks them "low contrast" everywhere, so they test nothing.
- They have no camera, wheel tracks or shadows.

## The fault, before any cure

Seeds 1–4, 20 photos of each grain (`data/benchmark/map-grain-before-2026-12-26.csv`):

| | strong, v5 | strong, v6 | close, v5 | close, v6 |
|---|---|---|---|---|
| **False flattened crop round specks, m² a photo** | 167 | 233 | 197 | 225 |
| the same, % of standing ground clear of edges | 14.5 | 19.3 | 17.6 | 20.1 |
| Flattened crop read as standing, % | 2.0 | 4.2 | 2.2 | 2.1 |
| Pixels wrong, % | 9.0 | 13.1 | 10.6 | 11.6 |
| Flattened crop under 1 m wide that is found, % | 93.0 | 95.2 | 91.4 | 91.3 |
| Standing gaps under 1 m wide that are kept, % | 80.4 | 78.1 | 74.8 | 73.9 |
| Thin paths and small discs found | 148 of 148 | 148 of 148 | 148 of 148 | 148 of 148 |

"Round specks" means over 0.3 m from any true flattened crop. Version 6 has more of it than version 5 on all 40 photos. Version
5 has a lot already: that is the colour mix's own misreading, not the edge step's.

## Marks for a cure, fixed before any was tried

1. False crop round specks no more than version 5's, for each grain.
2. Version 6's gains kept: lean, radius and pixels wrong within 5% of version 6's on the ordinary photos, seeds 1–4.
3. No thin path or small disc lost, here or on the ordinary photos. Here also, flattened crop under 1 m wide found no
   more than 1 point less than by version 5.
4. All tests pass, with a new one for the specks.

Settings are chosen on seeds 1–4 and checked once on 9–10. Real photos settle nothing.

## Is the explanation right?

The explanation was: a bright grain in standing crop is misread as flattened by the colour mix, is then read for its own
brightness, and that confirms and enlarges it. As the truth is known here, exactly the misread pixels can be barred
from setting a level, with nothing else changed. Seeds 1–4, 20 photos of each grain; false crop round specks, m² a photo:

| Version 6, with | strong | of the rise over v5, gone | close | of the rise over v5, gone |
|---|---|---|---|---|
| nothing barred | 233 | | 225 | |
| misread flattened pixels barred from the narrow-crop reading | 185 | 72% | 193 | 113% |
| misread flattened pixels barred from every level | 181 | 78% | 189 | 128% |
| no narrow crop of either kind read for its own brightness | 171 | 93% | 183 | 149% |
| *version 5* | *167* | | *197* | |

- **Mostly right.** Barring the misread specks removes 78% of the rise in strong grain and all of it in close grain.
- **It has a second half.** Dark grains do the same the other way: narrow "standing" crop, much of it misread, also sets its own level.
  In strong grain that is also why version 6 misses more flattened crop (4.2%, against 2.4% with neither read and 2.0% in version 5).
- No rule can use the truth, so these rows show only what is there to be gained. Barring all narrow crop is not a cure: reading it is what
  mended narrow crop's edges in version 6.

## One attempt at a cure: version 7, which misses the marks

**The rule.** The photo itself shows how big a piece grain alone can make. Grain that strays as far *below* standing
crop's level as a misread speck is above it cannot be flattened crop, so its pieces are chance and nothing else. A narrow piece may set
its own level only if, among pieces its size or larger, that opposite grain has at most 1 for every 20 read (`CHANCE`).
The same is done for dark grain in flattened crop. Round pieces that fail, the edges are placed as version 5 placed them.

| Mark | Result | |
|---|---|---|
| 1. False crop round specks no more than version 5's | strong 168.7 m² against 167.0 (+1.0%); close 197.8 against 196.7 (+0.5%). Version 6: 232.8 and 224.7 | **missed, by a little** |
| 2. Lean, radius and pixels wrong within 5% of version 6's | clean: the same. Typical: 2.8%, 5.9% and 0.4% worse. Hard: 14%, 18% and 3.0% worse | **missed** |
| 3. No thin path or small disc lost | none of 148 in each grain, none of 945 outlines on the ordinary photos; crop under 1 m wide 0.0 and 0.3 points below version 5 | met |
| 4. All tests pass, with a new one for the specks | 716 run, none failed; three new | met |

Mark 2 in millimetres, 88 photos of each kind (`data/benchmark/map-grain-ordinary-2026-12-26.csv`):

| | version 5 | version 6 | version 7 |
|---|---|---|---|
| Typical: lean / middle disc radius | −2.8 / −4.9 | −1.4 / −1.5 | −1.4 / −1.6 |
| Hard: lean / middle disc radius | −9.6 / −24.6 | −3.9 / −6.8 | −4.4 / −8.0 |
| Hard: pixels wrong | 0.865% | 0.686% | 0.706% |

- It removes 96–97% of the rise in false crop, and keeps 89–97% of version 6's gains on typical and hard photos.
- **Its one setting does not rescue mark 1.** At 0.2, 0.05, 0.02, 0.01 and 0 the false crop in strong grain is 172.5, 168.7, 168.5, 168.5
  and 168.5 m². 0.05 was the value first written down, and mark 2 was measured only at that.
- **Not looked into:** why hard photos lose some of the gain.
- Work stopped here, as agreed beforehand: one attempt, not a string of rules. **Seeds 9–10 were not run**, so nothing here has been
  checked on photos the rule was not tried on.

## The 20 real photos, for this fault only

Settles nothing: no truth is known here, and no setting came from it. A photo counts as affected when what is added over
version 5 round specks (over 2 pixels from its broad flattened crop) comes to at least 1% of version 5's flattened crop, and is on average nearer standing crop's
brightness than flattened crop's. That was fixed before the count was run, but after CC-2021-GB-0017 and CC-2023-GB-0005 had been looked at.

**Version 6 affects 5 of 20, version 7 none.** Added round specks, as a share of version 5's flattened crop:

| | version 6 | version 7 | brightness of version 6's (0 standing, 1 flattened) |
|---|---|---|---|
| CC-2021-GB-0017 | 5.9% | 0.15% | 0.08 |
| CC-2023-GB-0005 | 3.9% | 0.06% | 0.36 |
| CC-2020-GB-0023 | 2.5% | 0.21% | −0.06 |
| CC-2023-XX-0002 | 1.8% | 0.04% | 0.35 |
| CC-2022-GB-0007 | 1.6% | 0.18% | 0.37 |

On the other 15 version 6 adds 0.71% at most. The three new ones were counted, not looked at by eye. On CC-2021-GB-0007 the edges are
not placed by brightness at all, so it cannot be affected.

## Where it stands

Version 7 is on this branch as a record of the attempt. It misses two of its marks, so it is **not to be merged** without a
decision to accept it.

## One check on unused photos: seeds 13 and 14

James agreed to it on 2026-12-27 ("Run the check"). This part was written and committed before any of these photos was made. Seeds 9–12 had been used
by other work by then, so 13 and 14 take the place of 9–10.

- **Photos:** as before, on two seeds: the grain photos (5 designs, 2 grains: 20 photos) and the ordinary photos (22 designs, clean, typical and hard: 132).
- **Code:** version 7 as it is at `70a68a4`, unchanged, beside versions 5 and 6 on the same photos. Run once.
- **The four marks above stay as they are,** and are reported again. Version 7 has already missed marks 1 and 2, and that stays on record.
- **What this check decides** is whether what was found on seeds 1–4 holds on photos the rule was not tried on. These limits are Claude's, chosen
  knowing the results on seeds 1–4. It holds if all of these do:
  - a. false crop round specks is at most 2% over version 5's, in each grain (it was 1.0% and 0.5%);
  - b. on typical and on hard photos, at least 85% of version 6's gain over version 5 is kept, in lean, in disc radius and in pixels wrong (it was 89–97%);
  - c. on clean photos, no more pixels are wrong than by version 5;
  - d. mark 3 is met: no thin path or small disc lost, and crop under 1 m wide found no more than 1 point less than by version 5;
  - e. all tests pass.
- If any fails, version 7 is not taken up and it goes back to James.

### Result: it holds

All 152 photos were made and scored, none failed, and version 7's code was not changed. Every limit is met:

| | limit | seeds 1–4 | seeds 13–14 |
|---|---|---|---|
| a. false crop round specks over version 5, strong grain | at most 2% | 1.0% | 0.2% |
| a. the same, close grain | at most 2% | 0.5% | 0.5% |
| b. typical photos: gain of version 6 kept (lean, disc radius, pixels wrong) | at least 85% | 97, 97, 97% | 99, 100, 97% |
| b. hard photos: the same | at least 85% | 90, 93, 89% | 93, 100, 91% |
| c. clean photos: pixels wrong, versions 5 and 7 | no more than 5 | 0.233, 0.228% | 0.236, 0.232% |
| d. thin paths and small discs lost | none | none of 945 | none of 456 |
| d. crop under 1 m wide found, version 7 less version 5, strong and close | at least −1 point | 0.0, −0.3 | +0.1, −0.4 |
| e. tests | all pass | 716 | 716 |

The same photos, by version:

| | version 5 | version 6 | version 7 |
|---|---|---|---|
| false crop round specks, strong / close, m² | 162.3 / 187.9 | 225.3 / 212.9 | 162.7 / 188.9 |
| typical: lean / disc radius, mm; pixels wrong | −2.3 / −5.9; 0.292% | −1.2 / −1.8; 0.263% | −1.2 / −1.8; 0.264% |
| hard: lean / disc radius, mm; pixels wrong | −12.8 / −22.3; 0.827% | −6.2 / −7.1; 0.655% | −6.7 / −7.1; 0.670% |

**The four marks fixed before the cure, on these seeds:** mark 1 is missed again (specks 0.2% and 0.5% over version 5, where none was allowed).
Mark 2 is missed again, by lean on hard photos only (7.6% worse than version 6, 0.5 mm, where 5% was allowed); the other eight figures are within it.
Marks 3 and 4 are met. So version 7 is taken up on this check's own, looser limits, not because it met the first marks.

**Not even:** the rise in specks on close grain is nearly all in one design, `standing_islands`: 9% and 14% over version 5 there (3.4 and 4.4 m²),
and under 1.5% on the other four. Version 6 is 21% and 27% over on the same two photos. The limit was on the mean, so it does not decide the check.

The first start of the run was cut off when the Mac restarted, before any result was read. The scoring scripts were lost with it and were written again;
they gave the old figures on three photos of seed 1 (one hard, two grain) before the run was started again. They are not in the repository.

**What follows.** The map's stated error, the measured edges, the joint fit and the choosing of shapes were all scored on version 6 and have to be
scored again on version 7. No saved trace was made with version 6 or 7.
Figures: `data/benchmark/map-grain-check-2026-12-27.csv` and `map-grain-ordinary-check-2026-12-27.csv`.

## On main of 29 December 2026

Merged with main (`e0b2882`) for James to decide on, with no change to the map's code but a comment. Versions 5 and 7 were scored again on seeds 1-4, which is a
repeat and not a new check: the 40 grain photos give the same figures to the last digit, and on ordinary photos the gain is the same (hard photos: pixels wrong 0.849 → 0.697%).
Both misses stand. Figures and what gets worse: `docs/benchmark.md`, "The crop map, version 7".

### The 20 real photos again, with the code on main

Run on 29 December 2026 with versions 5, 6 (as a control) and 7, in both lights, on one Mac: 120 maps, none failed. The rule is the one above: a photo is
affected when the added round specks come to at least 1% of version 5's flattened crop and are on average nearer standing crop's brightness.

**Version 7 affects none of the 20 in either light. Version 6 affects 7 in field light and 6 in local light.** Every photo where version 6 adds 1% or more:

| Added round specks, % of version 5's flattened crop | version 6, field | version 7, field | version 6, local | version 7, local |
|---|---|---|---|---|
| CC-2021-GB-0017 | 6.65 | 0.24 | 6.95 | 0.22 |
| CC-2023-GB-0005 (not affected: brightness 0.56 and 0.64) | 4.58 | 0.10 | 2.77 | 0.11 |
| CC-2020-GB-0023 | 3.71 | 0.62 | 3.37 | 0.38 |
| CC-2020-GB-0005 | 2.21 | 0.58 | 2.21 | 0.77 |
| CC-2023-XX-0002 (under 1% in local light) | 2.20 | 0.26 | 0.97 | 0.29 |
| CC-2022-GB-0007 | 2.04 | 0.39 | 2.44 | 0.43 |
| CC-2022-GB-0004 | 1.41 | 0.08 | 1.27 | 0.08 |
| CC-2020-GB-0007 | 1.29 | 0.32 | 1.28 | 0.33 |

- On the other 12, version 7 adds 0.49% at most. Its total flattened area is within 0.54% of version 5's on all 20.
- Close-ups of six photos were looked at, and agree: version 6 scatters false flattened crop over standing crop, version 7 leaves small patches.
- **Not the same figures as the first count above.** That count's script was not kept, so "broad" flattened crop was defined again, before any figure was seen:
  what is left of version 5's after an opening with a disc of 0.5 m radius. That is why the affected photos of version 6 differ. Compare versions within one count only.
- It settles only this fault: no truth is known on real photos, so it does not show that version 7's edges are right.
