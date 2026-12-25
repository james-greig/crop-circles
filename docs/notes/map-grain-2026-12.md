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
