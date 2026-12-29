# Analysis

What we compute for each formation once the index is built, and how each
result feeds the hypothesis tests ([hypotheses.md](hypotheses.md)).

## Three representations of a formation

| | What | Where | Used for |
|---|---|---|---|
| **Vector geometry** | The design redrawn as exact shapes (circles, rings, arcs, paths, polygons) in metres, each with an error | `data/geometry/<id>.json` (format below) | symmetry, ratios, construction, encoded content, work needed |
| **Feature vector** | One fixed row of numbers per formation, derived from the record, the sky that night and the geometry | `data/analysis/*.csv` | statistics, trends, clustering, scoring |
| **Image embedding** | A learned fingerprint of each photo or redrawn SVG | `data/analysis/embeddings/` (planned) | near-duplicates, design families, novelty |

The vector geometry is the core: everything mathematical runs on it, not on
photos. How it is made from photos is in [vectorisation.md](vectorisation.md).

## Stages, by what each needs

| Stage | Needs | Can start | Status |
|---|---|---|---|
| 1. Record-level | the index only | now | `src/analysis/sky.py` written |
| 2. Image-level | photos in the cache, image libraries | photo URLs collected (`photos` table); fetching under way (`src/ingest/photo_fetch.py`); models next | URLs done, fetch running |
| 3. Geometry-level | vector geometry | now, on test designs; on real ones as they are traced | `src/geometry/`, `src/analysis/` written |
| 4. Dataset-level | 1–3 for many formations | after the index is complete | planned |

## 1. Record-level analyses (metadata only)

1. **The sky that night** (`sky.py`). For every formation with a day-precise
   date and a location: hours from sunset to sunrise, from civil dusk to
   dawn (sun 6° below the horizon) and nautical (12°), and how much of the
   moon was lit. This is the darkness side of the logistics test (A, D) and
   the time-of-night side of the natural test (C).
   The night used is the one before the date (date appeared if a source
   gives it, else date found). This is the darkness that night only, and the
   formation may be older; the logistics test uses it only where a source
   says the field was empty the day before (`observations.kind = time_window`).
2. **Day of the week found.** Human makers with day jobs predict more
   formations found on weekend mornings. Baseline: walkers and pilots also
   report more at weekends, so compare against the weekday pattern of
   *other* events from the same reporters, and against crop calendars.
3. **Season and crop.** Dates against the crop calendar (rape in April–May,
   barley June, wheat July–August) per country, to see whether timing
   follows crop height (any maker) or something else.
4. **Where.** Point density and clustering (Ripley's K), distance to roads,
   footpaths, ancient sites, military and research sites, and makers' known
   home areas. Baseline: random points in arable land of the same region
   (land-cover maps), not random points anywhere. Alignment claims (leys)
   tested against the same random points, since many points always produce
   some alignments.
   For the message question (M2): alignments of formations with each other
   and with ancient sites, distances and bearings between formations of the
   same season and area against fixed ratios, groups that outline a shape,
   and meaningful coordinates in a coordinate system chosen in advance. Each
   is counted on the real points and on the random ones; only the excess
   counts.
5. **Archive coverage and bias.** Which archives list which formations, and
   how their stance relates to what they include. Spectacular formations are
   over-recorded and simple ones under-recorded; every later rate is read
   with this in mind.
6. **Geocoding** (done, [data/geo/README.md](../data/geo/README.md)). Place
   names matched offline against OS Open Names and GeoNames, with a
   precision measured against archive coordinates, plus grid references the
   parsers missed: 4,036 of 5,758 formations now have coordinates. Only
   1,248 are good to 500 m (425 to 100 m), so the road, site and alignment
   tests run on those; place names give a few kilometres, enough for weather
   and regional patterns.
7. **Dates and the sky** (M3). Formations per day against solstices,
   equinoxes, eclipses, planetary alignments and moon phase, and intervals
   between formations of the same family and area. Baseline: random dates
   drawn from the same crop season, country and weekday pattern, so crop
   height and weekends cannot pass for a signal. Needs only day-precise dates,
   so it can run before geocoding. The solstice, equinox and moon-phase parts of T-M3a are
   built ([src/analysis/datetest.py](../src/analysis/datetest.py), with
   offline astronomy in [astro.py](../src/analysis/astro.py)) and checked on
   synthetic data only before registration. The eclipse part is in
   [eclipses.py](../src/analysis/eclipses.py), with every eclipse NASA lists
   1901–2100 in [data/reference/eclipses.csv](../data/reference/eclipses.csv).

## 2. Image-level analyses (photos)

1. **Photo manifest** (done: the `photos` table, see
   [data-model.md](data-model.md)). Still to do: the kind of each photo
   (aerial, drone, ground, survey diagram) and its resolution, which need the
   photos themselves. Photos are fetched slowly into the cache, never the
   repo.
2. **Embeddings** (an open model such as DINOv2 or CLIP), for:
   - near-duplicates across archives, as a second signal for de-duplication;
   - design families, by clustering;
   - **novelty**: how far each design is from every design before it, so we
     can see when new ideas appeared and where.
3. **Quick raster measures** from the flattened-crop mask, before exact
   geometry exists: rotational and mirror symmetry by correlation, and
   fractal (box-counting) dimension of the edges.
4. **Radial profile** from the same mask, for centred designs: the distance
   from the centre to each flattened-standing edge, at every angle. Its
   Fourier descriptors (the strength of each repeat around the circle) do
   not depend on rotation, and a design with n-fold symmetry shows strong
   n-th, 2n-th, … terms, so they give a symmetry order and a shape
   fingerprint before any tracing. They also go in the feature row, for
   comparing designs. The limit: they describe outlines seen from one
   centre, so pictograms, paths and off-centre designs are left out, and
   detail inside the outline is lost. They do not replace the vector
   geometry.

## 3. Geometry-level analyses (vector geometry)

Each returns numbers for the feature vector, and where it tests a claim it
also returns the chance baseline.

Every geometry column is read from the trace as measured
(`shapes.measured`), never from the idealised trace: idealising puts
symmetry, shared centres and radii, and exact copies into the shapes, which
are among the things these analyses measure. Columns that the traces we
have cannot support are left blank, not filled from the idealised trace
(`features.NOT_MEASURED`; docs/vectoriser-review-2026-12.md).

1. **Symmetry** (`symmetry.py`). The symmetry group: rotations of order n
   (Cn) and mirror lines (Dn), found by checking which rotations and
   reflections map the shapes onto themselves within the measurement
   error. Reported strictly (every shape) and approximately (90% of
   shapes), since many designs are symmetric except for one feature.
   **Not reported for now:** a measured trace cuts each copy of a motif into
   different pieces, so whole shapes never match and every formation came
   out as order 1. The feature row gives instead the vectoriser's own
   photo-based order and score (`symmetry_found`, `symmetry_score`), which
   are biased upwards.
2. **Construction** (`construction.py`). The distinct centres (survey
   points), the distinct radii, and how circles relate: concentric, touching
   (tangent), and one circle's centre on another's edge, the usual way a
   design is set out with tape and pegs. Also the **description length**:
   how many numbers specify the design once its symmetry is used.
   This is our main complexity measure. **Not reported for now:** on a
   measured trace it counts the pieces the trace was cut into, and on an
   idealised one the copies the vectoriser made.
3. **Ratios against constants** (`ratios.py`). Ratios between radii (and
   between areas) tested against fixed sets: the diatonic ratios claimed by
   Gerald Hawkins, small whole-number ratios, and φ, π, √2, √3, √5, e.
   - A ratio counts only if its measurement error is smaller than the
     tolerance; otherwise it is reported as unresolvable.
   - The baseline is the number of hits from random designs with the same
     number of radii over the same range (Monte Carlo), not zero. With many
     ratios and many constants, some hits are certain.
   - Which measure (radius or area), which set and which tolerance count as
     the test are fixed in [hypotheses.md](hypotheses.md#test-settings) (T-M1a, T-M1b) before results are
     seen. The other variants are reported as exploratory.
4. **Work needed** (`raster.py`). Flattened area and length of
   flattened-standing boundary. A work model (person-minutes per m² and per
   metre of edge, with its uncertainty) will be fitted to formations whose
   makers filmed or timed the build, then compared with the darkness that
   night. Formations needing more time than the night gave are the outliers
   that matter for A and D.
5. **Layout accuracy.** How far measured centres and radii sit from the best
   exact construction that explains them, compared with formations made by
   known teams from dated plans.
6. **Fractals and recursion.** Self-similarity across scales, box-counting
   dimension, and fits to known sets (Julia, Koch, Sierpinski).
7. **Encoded content.** Find regular grids and rings of segments, read them
   as bit strings, and try fixed decoders (binary numbers, 7- and 8-bit
   ASCII, BCD, digits in other bases). Baseline: how often random bit
   strings of the same length decode to something that looks meaningful.
   Every decoded item gets the date its knowledge was first public.
8. **Astronomical diagrams.** Where a design shows planets or stars, compare
   it with ephemerides to find the dates it could show.

Items 3, 6, 7 and 8 are the tests of M1 (the designs carry information).

## 4. Dataset-level analyses

1. **Complexity over time and place**, with change points, set against when
   tools became available (survey tape, consumer GPS, design software).
2. **Families and spread**: clusters of designs, where each family first
   appears, and whether elements spread from one country to others (lead
   and lag).
3. **Similarity graph.** Each formation a node; links weighted by how alike
   two designs are (feature rows, radial profiles, embeddings) and how close
   they are in time and place. Communities in the graph (Louvain or similar)
   are design families. Chains through it, each design extending the one
   before, are candidate series. This is the main tool for M4 (the
   formations combine into something larger) and for spread between
   countries. A series counts only if it is tighter than series in graphs
   built from known teams' work, or from designs shuffled within the same
   years.
4. **Combinations** (M4). Designs that fit together by shape, scale or
   content when placed side by side or overlaid, and content that only reads
   across several formations. The search is wide, so every combination tried
   is logged, and the baseline is the same search on shuffled designs.
5. **Outliers.** Formations far from the rest in the feature rows
   (isolation forest or distance to nearest neighbours), and far from every
   design before them (novelty). **Each outlier is checked against its
   sources before anything else**: in a scraped index most outliers are
   errors (a wrong date, feet read as metres, two formations merged). Only
   outliers that survive the check go forward.
6. **Logistics outliers**: work needed against darkness, with uncertainty.
7. **Claim timing** (from the claims table): maker claims and debunking
   against the first press coverage of each formation.
8. **Scoring**: each test above writes per-formation items (supporting,
   weakening or neutral, with the reason) into `hypothesis_scores`, for A–E
   and for M1–M4.

## Guards against fooling ourselves

- **Pre-registration**: tests, tolerances and baselines are fixed in
  [hypotheses.md](hypotheses.md) before results are looked at.
- **Many tests**: across all tests, p-values are corrected for the number
  of tests (Benjamini–Hochberg), and we report how many we ran.
- **Measurement error**: every geometric number carries an error from the
  photo and the scale, and a result finer than that error is not reported.
- **Selection bias**: archives, photos and geometry favour well-known
  English formations; rates are given per archive and per country, not only
  pooled.
- **Two baselines for any message**: a pattern must beat chance (random
  designs, places or dates with the same basic properties) and copying
  (designers who see each other's work already make families, themes and
  repeated numbers).
- **Pictures of clusters**: PCA, t-SNE and UMAP maps are for looking only.
  t-SNE and UMAP can show clusters that are not there and distort distances,
  so a cluster counts only if a method working on the real distances
  (HDBSCAN, for example) finds it, and it survives resampling.
- **No model without a question**: no graph neural networks or other
  trained models unless a test needs one. With no labels and about 6,000
  formations, plain community detection and nearest neighbours do the same
  job and can be checked.
- **Negative results** are reported in full.

## Sealed holdout

Any search through hundreds of ideas finds patterns that are chance. So 30%
of formations are kept out of every exploration, and a pattern counts only
if a test written in advance confirms it on them.

- **The split** (`src/analysis/split.py`) is public and reproducible: a
  group of formations is held out when
  `sha256("cc-holdout-v1:<group key>") / 2^256 < 0.30`. Groups keep
  related formations together: possible duplicates from `matches.csv`, and
  formations in the same year within 1.5 km (or, without coordinates, with
  the same country, year and place name). `data/analysis/split.csv` is
  append-only and hash-chained: a formation never changes side. If a later
  merge links a holdout group to an explored one, its holdout members are
  excluded rather than moved. A record merged into another still counts, on
  the side it was given: a holdout formation that absorbs an explored record
  is excluded.
- **Assigned 2026-12-20**, after the hypotheses were frozen: 4,162
  formations to explore and 1,596 to the holdout, in 1,345 of 4,790 groups
  (28.1%). The rule gives 29.8% on 200,000 random keys, so the shortfall is
  chance in these IDs. The salt was not changed to get closer to 30%:
  picking it after seeing the split would be a choice made with the data.
- **Exploration** uses only `data/analysis/explore/`, a bundle with the
  holdout removed from every table, derived CSV and geometry file. Every idea
  tried is logged with `confirm.py log`, including failures.
- **Confirmation** (`src/analysis/confirm.py`): `register` freezes a test
  script (`src/analysis/registered/<id>.py`, committed) with its idea, null
  model and alpha, and checks it runs on the exploration bundle. `run`
  builds the holdout in a temporary folder, runs the frozen script once, and
  keeps only the numbers it returns; the folder is then deleted. A second run,
  an edited script or an edited record is refused. `report` applies
  Benjamini–Hochberg across every holdout result.
- **Per-item tests** (T-A1, T-D1, T-D2, T-M1c, T-M1e, T-M4b) work
  differently, by the change-log entry of 2026-12-21. They need no
  minimum number of groups, do not go through `confirm.py`, and are left
  out of the Benjamini–Hochberg correction. Each is recorded as a reviewed
  table giving every item's split. Where the verdict rests only on outside
  facts (T-D1, T-D2, T-M4b), every item counts; where the method is
  developed on exploration items, only holdout items do.

**What it cannot stop**: anyone with the repo can read `data/index` and the
cache directly. The seal is tamper-evident, not secret. For discovery runs:
- start the session in a folder holding only the exploration bundle
  (`python3 src/analysis/split.py --out <folder>`), not in the repo;
- read the committed `src/analysis/registered/` scripts before running
  them, since a script could copy the holdout out during its one run;
- treat any holdout access outside `confirm.py run` as a broken seal, and
  log it.

**Seal log** (holdout looks outside `confirm.py run`):

| Date | What was seen | Effect |
|---|---|---|
| 2026-12-19 | While testing confirm.py on a scratch copy of the index (cropcirclesonline only, 1,320 formations), an example weekend test was run on the real holdout: 38% of holdout formations found on Sat/Sun against 29% by chance | The weekend-found test cannot be confirmed on this holdout; treat it as exploratory |
| 2026-12-20 | The review of 707 observation and claim candidates (data/review) read report text for formations on both sides of the split, one at a time, against fixed rules. Nothing was counted or compared by split, and no test was run | Data curation, applied the same way to every formation; no test is affected. Logged because it read holdout records outside `confirm.py run` |
| 2026-12-20 | The index build now clears archive coordinates that cannot be right (data/geo/README.md, "Wrong archive coordinates"): a placeholder point shared by formations in 3+ regions, and coordinates over 50 km from a place match the record's county confirms. Choosing the 50 km cutoff read the errors of all 749 confirmed matches, on both sides of the split. 14 formations moved | Data curation from coordinates and place names only, applied the same way to every formation; no test was run and the split did not change. Already-run tests are unaffected: T-A3 and T-B3 had left these formations out of their samples by their own rules |
| 2026-12-21 | The duplicate review (data/index/match_overrides.csv, 503 decisions) read cached archive pages and photos for formations on both sides of the split, one pair at a time: the 435 ambiguous cross-archive pairs, duplicates inside one archive, and joins that looked wrong. A "same" needed evidence beyond date and place (a link, description, size, grid reference or photo). The index went from 5,758 to 5,531 formations | Data curation, applied the same way to every formation; nothing was counted or compared by split, no test was run, and no merged formation mixes explore and holdout records. H0001–H0006 ran on the index before this review and are not rerun. H0007–H0009, registered but not yet run, will run on the reviewed index |
| 2026-12-21 | The T-D2 audit (data/review/physical_evidence.csv) read the cached archive pages behind all 116 physical-trace observations, 24 of them on 18 holdout formations, one at a time, to find who measured each trace and whether anyone repeated it. Every item was judged by the same rules whatever its split. The man-made comparison for ICCRA's node and meter tests (Trevor WI 2005, `CC-2005-US-0004`) is a holdout formation | Data curation for a per-item test; nothing was counted or compared by split, and `confirm.py` was not called. No item passes on either side, so no registered or future test is affected |
| 2026-12-21 | Scoring (`score.py members`) rebuilt the holdout bundle in a temporary folder, as `confirm.py run` does, to list which formations the confirmed H0008 counted: each 100 m-located group's best-located member, picked by the registered sample code from coordinates and location precision (82 formations, the n of the run). It also counted which archives list those 82 (Vigay 81, Crop Decoder 40, Connector 28, cropcirclesonline 12). `score.py run` then read the claims and observations of every formation, both splits, and wrote items with their split | Identifies the formations of a test already run; no test was run and nothing was compared by split. H0007 and H0009, the other tests on this sample, have already run. The archive counts show the archive check applies to H0008 (two archives hold 30 or more), but the check needs per-archive counts the single run did not return, so it is not done (question for James) |
| 2026-12-23 | To fetch ERA5 for T-C1's holdout before registration (approved by James Greig: "Approve the fetch"), `era5.py plan data/index` read the date, coordinates and location precision of every formation in the full index, both splits, without reading `split.csv` or the groups. Every formation with a day-precise date and a location to 5 km was planned as its own group: 2,989 formations at 631 grid points. Nights already cached for exploration were skipped, leaving 54 requests (369,999 fields, about 0.30 GB). Those counts, set against the exploration's 1,842 groups at 490 points, hint at the size of the holdout's T-C1 sample | Data fetching, applied the same way to every formation; nothing was counted or compared by split. The downloaded files are only stored and checksummed: no holdout weather is decoded or compared with a formation until `confirm.py run`. T-C1 is not yet registered |
| 2026-12-23 | The archive check of H0008 (`archive_check.py H0008 --holdout`, approved by James Greig: "Run it once") rebuilt the holdout bundle in a temporary folder and ran the frozen H0008 script once on the formations of each archive holding at least 30 of the 82 tested: Vigay (81) and Crop Decoder (40). Only the numbers per archive were kept | The frozen rules require this check of a confirmed result. The rule for "same way" (ratio over 1) was fixed before any per-archive number was seen. H0008 had already had its single run; no other test on this sample is waiting |
| 2026-12-24 | The T-D2 paper check read published studies and BLT lab reports that give results for named formations on both sides of the split, among them the man-made 1992 West Wycombe contest formation (`CC-1992-GB-0104`), a holdout formation | Curation of T-D2's sources only; no index record was read or changed, nothing was counted or compared by split, and `confirm.py` was not called. No T-D2 decision changed |
| 2026-12-24 | The scope review (data/review/scope.csv) screened page text and photos for every formation, both sides of the split, for records that are not marks in growing plants or not formations at all. One rule was applied to all, and who or what made a formation was never a reason. 50 records marked. Nothing was counted or compared by split, and no test was run | Data curation, applied the same way to every formation. No registered result changes: analyses do not read `scope` yet |
| 2026-12-25 | Collecting dated origin claims and press reports ([evidence-collection.md](evidence-collection.md)) searched the cached text of every formation, both sides of the split, for claim words and press names, and reads cached and public pages one at a time against rules committed beforehand. `split.csv` is not read, every origin claim on a page is entered whatever it favours, and nothing is counted or compared by split. Neither T-B1 nor `confirm.py` is run | Data curation, applied the same way to every formation. T-B1 has no registered test yet. The new claims change formation scores, which are recomputed for all formations by the frozen rules |
| 2026-12-25 | The second duplicate review (data/index/match_overrides.csv, 46 decisions, approved by James Greig: "Make them all") read cached archive pages and photos for formations on both sides of the split, one case at a time. The index went from 5,531 to 5,495 formations. `split.csv` was not read, and nothing was counted or compared by split. Most of the merged records were in different groups when the split was assigned, so some merges will join the two sides. How many was not looked at. `split.py` ignored merged-away records, so it would have left such a formation in the holdout; it now excludes it, as the rule above says, and `score.py` marks its items `excluded` | Data curation, applied the same way to every formation; no test was run, and recorded holdout results stand as run. The holdout for later tests is smaller. Two gaps remain, both from records leaving a group without a merge between them: `CC-2007-GB-0141` lost its link to `CC-2007-GB-0142` when that merged into `CC-2007-GB-0025`, and one page each moved from `CC-2001-GB-0080` to `CC-2001-GB-0084` and from `CC-2002-GB-0086` to `CC-2002-GB-0134`. If those sit on different sides, the rule does not exclude them |
| 2026-12-25 | The third duplicate review (data/index/match_overrides.csv, 415 decisions, approved by James Greig: "Yes, approve all") read cached archive pages and photos for formations on both sides of the split, one case at a time. It covered all 344 pairs of records where a Crop Decoder page linked a Connector page on another record. The index went from 5,495 to 5,246 formations and the split groups from 4,802 to 4,608. `split.csv` was not read, and nothing was counted or compared by split. 207 of the merged formations join records from different groups, so some will join the two sides. How many was not looked at; `split.py` excludes such a formation from the holdout and `score.py` marks its items `excluded` | Data curation, applied the same way to every pair; no test was run, and recorded holdout results stand as run. The holdout for later tests is smaller. The gap noted in the row above also applies to the 20 records split here, each of which lost a page or photo to another formation without a merge: if the two sit on different sides, the rule does not exclude them. The page moves are the rows of `match_overrides.csv` dated 2026-12-25 that say "different", and [sources.md](sources.md#the-merged-index-2026-12-19) sums them up. Place matching was rerun, so location precision changed slightly for about 1,500 formations that were not merged |
| 2026-12-26 | Entered late, for work done on 2026-12-25 and 26: the search for T-A1's timed builds (`data/reference/timed_builds.csv`) read pages about builds by known teams, some of them listed as holdout formations, among them the 1992 competition (`CC-1992-GB-0104`) and Avebury 1999 (`CC-1999-GB-0071`, now excluded). The Avebury design was measured from its makers' plan. A review of that work read the split, name, date, place and crop of the formations it names | Known man-made builds, read to fit T-A1's work model. By the change log a build used in the fit is never scored by T-A1. Nothing was counted or compared by split, and no test was run |
| 2026-12-26 | Entered late, for work done on 2026-12-25: the search for encoded-content candidates ([encoded-content.md](encoded-content.md)) covered exploration formations only, but touched the holdout in two ways. Some pictures of explored formations also show other formations, some perhaps in the holdout. And the word search read the web address of every record in the full index, both sides, to leave out pages that several formations share | No holdout page, photo record or file was opened, and nothing seen of another formation was written down or used. Nothing was counted or compared by split, decoded or tested. T-M1c and T-M1e still need the holdout searched, by rules now fixed in the change log |

## Holdout results

Every registered test's single holdout run, from
`data/analysis/holdout_results.csv` (`confirm.py report` gives the
Benjamini–Hochberg decisions across all of them).

| Test | Run | Exploration (70%) | Holdout (30%) | Decision |
|---|---|---|---|---|
| H0001 T-M3a solstice or equinox | 2026-12-20 | 136 vs 100.5 expected, 1.35×, p 0.0003 | 44 vs 37.4, 1.18×, p 0.16 | Not confirmed |
| H0002 T-M3a full moon (two-sided) | 2026-12-20 | 266 vs 298.0, 0.89×, p 0.051 | 117 vs 119.1, 0.98×, p 0.89 | Not confirmed |
| H0003 T-M3a new moon (two-sided) | 2026-12-20 | 318 vs 297.6, 1.07×, p 0.22 | 120 vs 118.9, 1.01×, p 0.94 | Not confirmed |
| H0004 T-M3a eclipse (every eclipse NASA lists) | 2026-12-20 | 120 vs 127.2, 0.94×, p 0.76 | 48 vs 49.5, 0.97×, p 0.61 | Not confirmed |
| H0005 T-A3 nearer public roads | 2026-12-20 | median 203 m vs 268 m, 0.76×, p 0.0001 (641 groups) | 231 m vs 265 m, 0.87×, p 0.062 (220 groups) | Not confirmed |
| H0006 T-B3 nearer military and research sites | 2026-12-20 | median 7.3 km vs 7.2 km, 1.02×, p 0.82 (641 groups) | 7.6 km vs 7.2 km, 1.07×, p 0.96 (220 groups) | Not confirmed |
| T-A5 avoid remote places | — | not run: 0.02% of random arable points are over 1 km from a road or footpath, so the test cannot discriminate (change log, idea I0001) | — | Not run |
| H0007 T-M2a(i) alignments among formations | 2026-12-21 | 929 vs 631, 1.47×, p 0.0001 (222 groups) | 32 vs 21, 1.52×, p 0.060 (82 groups) | Not confirmed |
| H0008 T-M2a(ii) alignments with scheduled monuments | 2026-12-21 | 255,599 vs 219,793, 1.16×, p 0.0001 (222 groups) | 91,322 vs 72,846, 1.25×, p 0.0001 (82 groups) | **Confirmed** |
| H0009 T-M2b bearings and distance ratios | 2026-12-21 | 91 vs 102, 0.89×, p 0.82 (222 groups) | 4 vs 4, 1.00×, p 0.54 (82 groups) | Not confirmed |
| H0010 T-C1 weather (CAPE on the night) | 2026-12-23 | mean rank 0.493 among own baseline nights (needs 0.667), p 0.83 (1,842 groups) | mean rank 0.477, p 0.99 (740 groups) | Not confirmed |
| T-B1 debunking stories around events | — | not run: 59 groups with a day-dated hoax or maker claim, about 107 needed; no usable list of events (change log, 2026-12-29) | — | Not run |
| T-D2 physical anomalies (per item) | 2026-12-21, per item, not through `confirm.py` | 0 of 63 anomaly items hold up (50 groups) | 0 of 14 (12 groups) | No item holds up ([T-D2](#t-d2-do-physical-anomalies-hold-up)) |

**What H0001 shows.** The exploration excess did not repeat strongly
enough on the holdout. The holdout is smaller (1,169 groups): with the
correction across all four date tests it needs p ≤ 0.0125 (53 hits), which
a real 1.3× excess reaches only about a quarter of the time. "Not
confirmed" is not "disproven". Either way, both estimates sit below the
frozen 1.5× threshold, so under the frozen rules the result could not
have counted towards M3, and it scores neutral. Formations found on
moon phases and eclipses look like chance in both splits.

**What H0005 shows.** Formations sit nearer public roads than random arable land in the same 10 km squares, in both splits, but the holdout excess is smaller (0.87×, against the frozen 0.8× threshold) and not significant after the correction across all six tests. Even a confirmed result would need care: a formation near a road is more likely to be seen and reported, so a road effect can come from who finds formations rather than where they are made. Only formations located to 500 m or better are tested, and those are the ones most often reported from a road or a flight. No evidence either way on T-A5, which the data cannot test; no sign at all that formations cluster near military or defence-research sites (H0006).

**T-M3a as a whole** (all four parts run): no evidence that formations are
found on astronomical dates more often than their season and weekday
pattern explain.

**What H0007–H0009 show.** Run 2026-12-21 on the index after the duplicate
review (1,528 holdout formations; 82 groups in the 100 m sample, one 10 km
square using its 100 km square's pool).
- **H0008 is confirmed**, the first result to be. Triples of formations and
  scheduled monuments that line up within a 50 m strip are 1.25 times as
  common as for random arable points in the same 10 km squares at the same
  distance from a road (91,322 against 72,846; 2,928 with two formations,
  88,394 with one), p 0.0001. That survives the correction across all nine
  holdout results. On exploration the same test gave 1.16×, under the
  frozen threshold. On the holdout it meets the threshold with almost
  nothing to spare (1.2536× against 1.25×).
- **What it does not show.** On exploration, moving each formation a random
  distance of up to 2 km left its monument-alignment count unchanged
  (1.00–1.02×, the clustering check above). So there the excess came from
  formations sitting in monument-rich parts of their squares, not from lines
  laid out to 50 m. A formation near many monuments lines up with many
  pairs of them. That check is exploratory, was not registered, and cannot
  now be run on the holdout without breaking the seal. It remains the most
  likely reading. Formations nearer monuments than chance fit makers
  choosing well-known landscapes (A) as well as they fit a message in the
  places (M2).
- **Scoring.** No copying baseline is available, so under the frozen rules
  the result scores at half weight: a moderate item (2) halved to 1 for M2
  for each formation it includes. That is below the 3 that "evidence of a
  message" needs, so H0008 cannot settle M2 for any formation on its own.
- **H0007** (alignments among formations) is above its effect threshold
  (1.52×) but not significant on the small holdout sample (32 against 21,
  p 0.060). **H0009** (bearings and distance ratios) shows nothing: 4 hits
  against 4.

**What H0010 shows.** Run 2026-12-23 at 23:18 UTC (1,528 holdout
formations; 740 groups with a day-precise date and a location to 5 km,
every one with its night and a median of 300 baseline nights in the pinned
ERA5 files). Formation nights are no more unstable than other nights at the
same place and season. The mean rank of the night's CAPE among its own
baseline nights is 0.477, below the 0.500 of no effect, p 0.99. 32.2% fall
in their own top third, where chance gives 33.3%. Wind speed is ordinary
too: mean rank 0.503, two-sided p 0.76. This repeats the exploration
result (0.493, p 0.83). Across all ten holdout results the
Benjamini–Hochberg decisions are unchanged: H0008 is the only one
confirmed. Hypothesis C predicts links to weather; on this test, at ERA5's
scale (about 30 km, three-hourly), there is none. The test cannot see
weather finer than that, such as a local gust or a vortex smaller than a
grid cell.

### Archive check of H0008

**Status: done. H0008 points the same way in both archives that qualify on
the holdout, so it does not "depend on the archive".** Run once on the
holdout on 2026-12-23 at 23:50 UTC, approved by James Greig ("Run it once"),
after the same check on exploration data. The frozen rules ask that a
confirmed result point the same way in every archive that holds at least 30
of the formations tested. `src/analysis/archive_check.py` runs the frozen
H0008 script, unchanged, on each archive's formations alone.
"Same way" means the real count is above the random baseline (ratio over 1)
in every such archive, a reading fixed before any per-archive number was
seen. The effect threshold and p are reported but do not decide.

| Archive (exploration) | Formations tested | Real / random | Ratio | p |
|---|---|---|---|---|
| Vigay | 214 | 252,021 / 216,334 | 1.17× | 0.0001 |
| Crop Decoder | 108 | 161,979 / 138,692 | 1.17× | 0.0001 |
| Connector | 86 | 121,756 / 102,697 | 1.19× | 0.0001 |
| cropcirclesonline | 30 | 54,405 / 45,583 | 1.19× | 0.0004 |
| Whole sample, today's index | 222 | 255,952 / 220,665 | 1.16× | 0.0001 |

On exploration it points the same way in all four (idea I0027). The archives
are not independent: 106 of Crop Decoder's 108 formations are also in Vigay,
so this mostly shows that no one archive's choice of formations makes the
effect. It says nothing about why formations and monuments sit together.

**On the holdout** two archives hold at least 30 of the 82 formations:

| Archive (holdout) | Formations tested | Real / random | Ratio | p |
|---|---|---|---|---|
| Vigay | 81 | 90,789 / 72,377 | 1.25× | 0.0001 |
| Crop Decoder | 40 | 55,311 / 43,150 | 1.28× | 0.0001 |
| Whole sample (H0008's run) | 82 | 91,322 / 72,846 | 1.25× | 0.0001 |

Vigay holds all but one of the 82, so its figure is nearly the whole result
again. Crop Decoder's 40 are the real test, and at least 39 of them are also
in Vigay, so this is a check on the choice of formations, not a second
confirmation. The likeliest reading of H0008 does not change: formations sit
in monument-rich parts of their squares (above).

The look ran outside `confirm.py run` and is in the seal log. The numbers
are in `data/analysis/archive_checks.csv` (hash-chained; a second run is
refused). H0008 still scores at half weight, because no copying baseline
exists.

## T-D2: do physical anomalies hold up?

**Status: run 2026-12-21, per item. No anomaly claim holds up, so no item
passes on either side of the split.** How a per-item test meets the holdout
rules was settled the same day in the
[change log](hypotheses.md#change-log) (see
[the holdout](#t-d2-and-the-holdout) below). The audit is in two tables:
[`physical_claims.csv`](../data/review/physical_claims.csv) has one row per
anomaly claim, with its evidence and sources.
[`physical_evidence.csv`](../data/review/physical_evidence.csv) has one row
per observation, with its split.

**Sample.** Every observation of a physical trace: the 116 rows of kind
`magnetic`, `radiation`, `node_changes`, `soil_sample`, `equipment_failure`
and `stem_bending`, plus four `other` rows that report one (burns to a
witness; root damage; seed, embryo and growth changes). That is 120 items in
all, including four added during the audit (see below):

| | Exploration | Holdout |
|---|---|---|
| Anomaly reported | 63 items (50 groups) | 14 items (12 groups) |
| Looked for, not found (`negated`) | 20 | 8 |
| Samples taken, no result reported | 13 | 2 |

**Checked against the papers, 2026-12-24.** The audit first cited most of
the published studies from summaries. They have now been read where an open
copy exists ([Sources](#t-d2-sources) says which). No decision changed. Four
things did:
- **BLT's own tests on man-made circles were missing.** They show longer
  or thicker nodes, bent nodes, a few split nodes and cavities, and larger
  cell-wall pits, though less than BLT reports from formations. So PA01 and
  PA03 now fail the second condition as well, at least in part.
- **The windfall finding at Ehlen 1998 is BLT's, not Hoos's.** BLT measured
  a larger node increase in chaotically flattened crop than in the formation
  beside it.
- **The gravitropism figures had the wrong source.** They come from planked
  circles in Levengood & Talbott 1999. Levengood 1994, which Haselhoff et
  al. cite for them, does not contain them.
- **The count of radiation checks that found nothing was wrong:** it is 15,
  not 16.

**How the frozen criterion was read.** The criterion has two conditions,
and they are judged for each anomaly claim. An item counts only if its claim
meets both.
1. *Reproduced by an investigator with no stake.* The anomaly was found
   again, by a second measurement, by someone without a stake. That can be
   at the same formation, or the same effect measured the same way
   elsewhere. One measurement is not a reproduction, however disinterested
   the person who made it. Stake is as defined in
   [Scoring](hypotheses.md#each-item). BLT Research says board flattening
   cannot explain genuine formations, and ICCRA uses node tests to certify
   formations "as not being mechanically made", so both count as having a
   stake. CICAP and other sceptics count as having a stake the other way.
2. *Absent in known man-made formations tested the same way.* The same
   method was used on a formation known to be man-made (from a maker or
   commission claim, or from construction marks), and found nothing.

**Result by claim.**

| Claim | Items (explore / holdout) | Reproduced without a stake? | Man-made formations tested the same way | Decision |
|---|---|---|---|---|
| PA01 node elongation | 15 / 3 | No. Every positive result is from BLT/Levengood, ICCRA or Haselhoff's team. Tolleson AZ 2005 and Hoeven NL 1999 were each measured by two labs, but both labs have a stake | Present, but smaller. BLT's planked wheat circles (1997) had nodes about 16–21% longer after 6 days, 21–44% after 10 and 50% after 22; its rolled circles (1994) had nodes up to 8.6% thicker. Haselhoff et al. 2014 found 11% in one man-made circle against 71% at Hoeven. ICCRA found none at Trevor WI 2005. Nodes also lengthen in weather-flattened crop, by BLT's and ICCRA's own reports | Does not hold up |
| PA02 expulsion cavities, bent nodes | 13 / 2 | Not shown. At Limerick PA 1992 Bruce Rideout (Ursinus College) and Levengood both saw node splitting and bending, the only repeat by someone outside BLT and ICCRA; Rideout's stake is unknown | Present. BLT's rolled circles (1994) had bent nodes, and split nodes and cavities in 6% of plants each, which Levengood judged to look different and to be much rarer than in formations. ICCRA found cavities in naturally flattened crop beside the commissioned New Park PA 2004 formation | Does not hold up |
| PA03 other lab plant changes (cell-wall pits, seed weight, germination, bract conductivity) | 5 / 2 | No: Levengood's lab, with germination tests by two of his sample collectors mentioned but not shown. In a blind trial he placed 5 of 10 samples correctly, which he called chance | Partly, by Levengood only. Pits were 36% larger in the 1992 West Wycombe contest formation. Seed weight, seedling growth and conductivity did not change in man-made samples | Does not hold up |
| PA04 magnetic particles in soil | 9 / 5 | No: BLT/Levengood or unnamed sources only. Magnet drags found nothing at two formations. At Ehlen 1998 BLT found less inside the flattened crop than in control soil | Not tested | Does not hold up |
| PA05 raised radioactivity | 13 / 2 | No. Readings by people without a stake (a ranger, a sheriff, Civil Defense, a national lab) are single readings. They are small (0.5% above background) or have another explanation (a radioactive object; a nuclear site). 15 items looked and found nothing | ICCRA found no difference at Trevor WI 2005 | Does not hold up |
| PA06 electric and magnetic fields, compass deviations | 7 / 2 | No: all single readings, two of them beside power lines or a nuclear plant | ICCRA found no difference at Trevor WI 2005 | Does not hold up |
| PA07 equipment failure | 4 / 1 | No: anecdotes, nothing measured | Similar claims: at a formation planted for Stern TV (2002), visitors reported strong energies and a phone battery that recharged itself | Does not hold up |
| PA08 stems bent, not broken | 2 / 0 | No: field impressions | Present in FGK's man-made formations of 1997–98, though Hoos, who proposed them, calls the work unscientific and rests this on his own photos; Kutzer & Kleinferchner also report it | Does not hold up |
| PA09 soil changes (water-repellent coating, burnt organic matter) | 2 / 1 | Unclear. Delphos KS 1971 soil was analysed by Faruk (1970s), Oak Ridge National Laboratory (1975) and Budinger (1999, for a UFO trace researcher). Budinger says Oak Ridge also saw signs of a surface coating, but gives only a footnote | Not tested | Does not hold up |
| PA10 burns to a witness | 1 / 0 | No: one medical report | Not applicable | Does not hold up |
| PA11 heat damage to roots | 1 / 0 | No: one lab (Battelle, for Project Blue Book), no stake, one set of samples | Not tested, but the same lab charred grass roots by heating them in sandy soil to about 300 °F | Does not hold up |

No claim is shown to meet the first condition. PA01, PA02 and PA08 also
fail the second, because the same traces turn up in man-made circles, and
so do PA03's larger cell-wall pits. Ordinary heat gives PA11's charred
roots.

What is left of the node claim is about size and pattern. BLT and Haselhoff
answer that formations show larger increases, falling off from the centre,
and longer nodes in plants still standing, which flattening would not
explain. That is a fair point, but every measurement behind it comes from
people with a stake, and BLT's largest increase at Ehlen was in chaotically
flattened crop.

The items closest to passing were Tolleson 2005, where two labs found the
same thing but both have a stake; Limerick 1992, where an academic of
unknown stake saw the same node changes as Levengood in crop flattened by
wind and rain; and Delphos 1971, if the Oak Ridge analysis can be found and
shows the coating. Even then Delphos would need a test on man-made
formations. The readings by officials have no stake but were never repeated.

<a id="t-d2-sources"></a>
**Sources.** Each claim's row in `physical_claims.csv` lists its sources,
and each item links its archive page.

*Read (2026-12-24).* Several are scans, read by text recognition, with the
tables quoted here checked against the page images where they decide a point
(1999 Fig. 2; Reports 27 and 114):
- Levengood 1994, *Physiologia Plantarum* 92:356–363; Levengood & Burke
  1995, *JSE* 9(2):191–199; Levengood & Talbott 1999, *Physiol. Plant.*
  105:615–624; and Levengood's or BLT's Reports 9 (1992), 15 and 18 (1993),
  27 (1994), 114 (Ehlen 1998) and 123 (Hoeven 1999). All are on
  [ICCRA's site](https://iccra.org/levengood/ccpub.htm).
- Haselhoff, Boerman & Bobbink 2014, *JSE* 28(1):17–33
  ([abstract](https://journalofscientificexploration.org/index.php/jse/article/view/701)).
- Hoos 2004, *Zeitschrift für Anomalistik* 4:102–144, with commentaries
  ([PDF](https://www.anomalistik.de/images/pdf/zfa/zfa2004_123_102_hoos.pdf)):
  the parts on physical traces, UNION and Stern TV.
- Budinger 1999, Delphos soil analysis
  ([PDF](https://documents.theblackvault.com/budinger/UT001.pdf)).
- Nickell 1996, *Skeptical Briefs* 6(2)
  ([page](https://skepticalinquirer.org/newsletter/levengoods-crop-circle-plant-research/)):
  through a summary with quotations, not the full text.

*Not read:*
- Grassi, Cocheo & Russo 2005, *JSE* 19(2), and their 2007 reply, *JSE*
  21(3):576–582. The journal's archive starts later and CICAP's site refuses
  automated requests, so their argument is taken from CICAP's press release
  and Haselhoff et al. 2014.
- Kutzer & Kleinferchner 1999, from the [prior-work survey](prior-work.md).
- Faruk 1989 and the 1975 Oak Ridge analysis, both cited by Budinger.
- BLT Lab Report 86, "Control Study" (1997). Andreas Müller cites it in his
  commentary on Hoos as BLT checking itself; it may be the 1997 Maryland
  study published in 1999. He also says independent studies support BLT, but
  the two he names are Haselhoff 2001 and a page on BLT's own site.

### T-D2 and the holdout

The frozen text did not say how per-item tests meet the holdout rules. The
change-log entry of 2026-12-21, agreed by James Greig after this audit,
settles it for every test scored per item or per formation:
1. **No 30-group minimum.** That rule guards statistics computed across
   groups, and a per-item test computes none. T-D2's holdout has 18 groups
   with any physical-trace item, 12 of them with a reported anomaly. That
   does not stop T-D2 from running.
2. **Every item counts.** T-D2's verdicts rest only on outside facts that
   the frozen criterion names: who reproduced a trace, and how known
   man-made formations tested. No choice was tuned on exploration items,
   so items on both sides count, and each one's split is recorded. Tests
   whose method is developed on exploration items (T-M1c, T-M1e, T-A1)
   count only their holdout items.
3. **Not through `confirm.py`.** `run` needs a p-value and lets only
   numbers out, so it cannot return a per-item verdict, and a placeholder
   p would make the Benjamini–Hochberg correction stricter for every real
   test. T-D2 is recorded as the two reviewed tables, the row in the
   results table and the seal-log entry. `register` and `run` were not
   called.
4. **The reading of the criterion** described above is adopted as T-D2's
   definition.

The entry was written after the audit, but no item passes under any
reading of these four points, so the audit's result could not have
steered it.

**For scoring (not done here).** `hypothesis_scores` is not written.
Hypothesis D lists, as counting against it, "physical anomalies that could
not be reproduced, or that also show up in known man-made formations".
The audit records which items those are. How much weight they carry is a
question for when scoring is built.
*Update 2026-12-24:* each item that fails T-D2 now counts weakly against D
([Scoring](#scoring-phase-4), Q4 in the change log).

**Curation from the audit** (data/review/decisions.csv, 2026-12-21). The
first review's keyword cues missed four physical findings in the cache.
They are now confirmed and appended as observations 482–485, so existing
observation IDs did not change:
- root and leaf heat damage at West Palm Beach FL 1952 (`CC-1952-US-0001`),
  found by Battelle's lab against controls;
- node splitting at Limerick PA 1992 (`CC-1992-US-0017`), seen by Bruce
  Rideout;
- node bending with larger cell-wall pits, and reduced embryo development,
  at the same formation, both from Levengood.

All four are on exploration formations, and none passes. Observation 444
(New Park PA 2004) had said the expulsion cavities were "not in the made
circles". The page gives no result for the made circles, and the detail
now says so.

## T-M2a and T-M2b: exploration

**Status: registered 2026-12-21 as H0007 (T-M2a(i)), H0008 (T-M2a(ii)) and
H0009 (T-M2b)**, with definitions 1–6 below adopted in the
[change log](hypotheses.md#change-log); run on the holdout 2026-12-21
(results under [Holdout results](#holdout-results): H0008 confirmed, H0007
and H0009 not). The clustering check was not registered.
Code: `src/analysis/alignments.py` (tests in `tests/test_alignments.py`);
ideas I0002–I0010 in `data/analysis/ideas.csv`.

**Monuments.** Historic England's scheduled monuments (National Heritage
List for England), fetched 2026-12-20 from its Open Data Hub feature service
(`src/geo/monuments.py`): 20,006 list entries, sha256 of the stored lines
`e522f617db4cfbe753580e3c32eff3b4b6f12b4201c97a0c5e985f9257fb5a8a`, kept in
the cache (`context/monuments/`), not the repo. Licence: Open Government
Licence v3; © Historic England 2026, contains Ordnance Survey data © Crown
copyright and database right 2026. The Historic England Data used here was
obtained on 2026-12-20; the most up-to-date version is at
HistoricEngland.org.uk. England only: Scotland's and Wales's lists are not
needed (below).

**Sample.** Only Great Britain has formations located to 100 m or better
(421 in the whole index after #26; no other country has any), and every exploration
one is in England. If a holdout formation were in Scotland or Wales, its
monument count would miss their lists, for its random points alike. On the exploration split: 310 formations, 222 groups after the
split's grouping; 21 seasons,
1995 the largest (46 groups). Enough for every test (at least 30 groups).
The holdout count was not looked at: the scripts return "not run" if it is
under 30. Formations elsewhere: **not run**, as no other country has a
formation located to 100 m. Copying baseline: **not available** (one
formation with a known team's dated plans is located to 100 m, against 30
needed), so any M2 result could score at half weight at most.

**Proposed definitions** (what the frozen settings leave open; each chosen
to apply to real and random points alike):
1. Sample, region and pools as T-A3: each group once at its best-located
   member; the 10 km square as region; the same 1,000-point arable pools.
2. Same distance-to-road distribution: each formation's random point is
   drawn from its square's pool, restricted to the formation's band of
   distance to a public road (0–50, 50–100, 100–200, 200–400, 400–800, over
   800 m); if fewer than 10 pool points fall in that band, from its 100 km
   square's pool. On exploration this matches the medians (195 m real, 194 m
   random; 261 m unmatched) and no square needed the fallback.
3. Alignment: the narrowest strip holding all three points (the triangle's
   smallest altitude) is at most 50 m wide, its longest side at most 30 km,
   and every pair at least 100 m apart (at 100 m precision closer points
   cannot be told apart, and any third point "aligns" with two of them).
4. (ii) counts every triple of formations and monuments with at least one
   of each. A monument is its list entry's own grid point. Monuments stay
   fixed in the baseline.
5. T-M2b: a season is the calendar year found. Bearings: pairs in the same
   year at most 20 km apart; the pair's axis from true north at its midpoint
   within 1° of north–south, east–west, or the axis of sunrise or sunset at
   either solstice (sun's centre at −0.833°, flat horizon, the pair's
   latitude and year). Ratios: triples in the same year with all sides at
   most 20 km; each of the three side ratios against φ, π, √2, √3, √5, e
   within 0.01 in log space. As in `ratios.py`, a bearing or ratio counts
   only if its own error from the location precision is within the
   tolerance (a bearing needs about 2.3 km, a ratio about 6 km at 100 m
   precision). Statistic: bearing hits plus ratio hits.
6. 10,000 draws with `confirm.py`'s seed; baseline the median of the draws;
   p the share of draws at least as large (one-sided).

**Rerun on 2026-12-21 after #26** (archive coordinates that cannot be right
cleared from the index): the two exploration formations it moved out of the
100 m sample were the two the location-error rule had already left out, so
the 222 groups and every number below are unchanged. The values stored at
registration (registry.csv) came from the index before #26 and match.

**Results on the exploration split** (10,000 draws for the proposed tests,
1,000 for each variant):

| Test | Real | Random (median) | Ratio | p | Frozen threshold |
|---|---|---|---|---|---|
| T-M2a(i) among formations | 929 | 631 | 1.47× | 0.0001 | 1.25× met |
| T-M2a(ii) with monuments | 255,599 | 219,793 | 1.16× | 0.0001 | 1.25× not met |
| ↳ two formations + one monument | 22,997 | 16,666 | 1.38× | | |
| ↳ one formation + two monuments | 232,602 | 203,128 | 1.15× | | |
| T-M2b bearings + ratios | 91 | 102 | 0.89× | 0.82 | 1.5× not met |
| ↳ bearings (304 pairs) | 21 | 20 | | | |
| ↳ ratios (1,044) | 70 | 82 | | | |
| Variant: no minimum separation | (i) 1,175; (ii) 271,911 | 713; 231,817 | 1.65×; 1.17× | 0.001 | |
| Variant: pairs at least 1 km apart | (i) 630; (ii) 201,727 | 494; 178,227 | 1.28×; 1.13× | 0.001 | |
| Variant: strip 25 m wide | (i) 475; (ii) 127,606 | 313; 109,648 | 1.52×; 1.16× | 0.001 | |
| Variant: not matched on road distance | (i) 929; (ii) 255,599; M2b 91 | 638; 225,145; 103 | 1.46×; 1.14×; 0.88× | | |
| Variant: T-M2b, every bearing and ratio | 138 | 121 | 1.14× | 0.13 | |

**Clustering check** (exploratory, idea I0010). Real formations sit closer
together than the matched random points: 16 pairs within 250 m against about
4, 78 within 1 km against about 33, because the same fields and hillsides
were used year after year. Clustered points make more alignments whether or
not anyone aimed for them. So the real points were each moved a random
distance up to D in a random direction, which keeps where they cluster but
breaks any line laid out to 50 m:

| D | T-M2a(i) real / moved | p | T-M2a(ii) real / moved | p |
|---|---|---|---|---|
| 250 m | 929 / 951, 0.98× | 0.70 | 1.00× | 0.76 |
| 500 m | 929 / 906, 1.03× | 0.30 | 1.00× | 0.49 |
| 1 km | 929 / 836, 1.11× | 0.025 | 1.01× | 0.31 |
| 2 km | 929 / 782, 1.19× | 0.004 | 1.02× | 0.11 |

Moved half a kilometre, the formations line up just as often. The excess
over farmland at random in T-M2a(i) (and the smaller one in (ii)) comes from
where formations cluster at scales of a kilometre or two, not from lines
laid out to 50 m. Under the frozen baseline, T-M2a(i) is therefore likely to
pass its threshold on the holdout too, for that reason. T-M2b shows nothing.

**Decision** (James Greig, 2026-12-21): definitions 1–6 adopted and the
three tests registered as written, knowing T-M2a(i) is expected to pass
through clustering. The clustering check stays exploratory.

## T-C1: exploration

**Status: registered as H0010 and run on the holdout on 2026-12-23 (UTC):
not confirmed** (mean rank 0.477, p 0.99, 740 groups; see
[Holdout results](#holdout-results)). All definitions adopted. Definitions 3 and 4
below (three-hourly times, the 10 years either side) were chosen by James
Greig on 2026-12-22, before any ERA5 value was compared with a formation.
He adopted the rest unchanged on 2026-12-24, after the exploration result
below. Both are in the [change log](hypotheses.md#change-log). The exploration result
is null (below). The holdout's weather was fetched before registration (see
"Holdout data" below) and first decoded by the registered run. Code: `src/analysis/weather.py`
(the test) and `src/geo/era5.py` (fetching and reading ERA5), tests in
`tests/test_weather.py` (synthetic weather only); ideas in
`data/analysis/ideas.csv`.

**Frozen setting.** Formations with a day-precise date and a location to
5 km; CAPE and wind on the night, from ERA5; baseline nights from the same
place and the same weeks of other years; a result if "mean CAPE in the top
third of the baseline nights". Primary, one-sided: hypothesis C predicts
formations on convectively unstable nights.

**Sample on the exploration split.** 1,842 groups (one per split group) at
490 ERA5 grid points, from 4,003 exploration formations. Left out: 982 with
no coordinates, 555 with no day-precise date, 308 located worse than 5 km,
5 location errors (`data/geo/disagreements.csv`), and 311 further members
of groups already in. By country: Great Britain 1,366 groups, United States
144, Germany 71, Canada 47, Italy 46, France 31, Netherlands 27, others 110.
1954–2026, median 2003; 76 groups by 1989. 219 dated by a source's "appeared"
date, the rest by the date found. Enough for the test (at least 30 groups);
the holdout count was not looked at.

**Data.** ERA5 hourly data on single levels (Copernicus Climate Change
Service, `reanalysis-era5-single-levels`, 0.25°, 1940 onwards), from the
Climate Data Store's retrieve API, called with `urllib`: CAPE
(`convective_available_potential_energy`) and the two 10 m wind components.
The CDS notice of 2026-12-15 renamed only "Evaporation" to "Total
evaporation"; these three request names are unchanged (checked against the
dataset's own process description). Raw GRIB files are kept in the cache
(`context/era5/raw/`), never in the repo; `context/era5/manifest.jsonl`
records each request, its job, size and sha256. Licence: Copernicus
licence; "Generated using Copernicus Climate Change Service information
2026"; Hersbach et al. (2023), doi:10.24381/cds.adbb2d47.

*How it was fetched.* Each request is one box of grid points, one calendar
month, the days and UTC hours that box's nights need, and the years needed.
Boxes are grown per month by merging neighbouring grid points while a merge
adds at most 1,000 unneeded points. The CDS runs one request per user at a
time and processes about 19 fields a second (a one-year request for a box
over England, seven months, 11,067 fields: 34 minutes queued, 10 running; a
request for one box-month across all 87 years was restarted by the CDS
after 80 minutes and cancelled). At that rate the most literal data, every
hour of every night in every year, would take 3–8 days of CDS time for the
exploration sample alone, which is why definitions 3 and 4 thin it. The
three-hourly times for the 10 years either side came to 90 requests,
999,135 fields and about 2.4 GB.

*What was fetched.* 2026-12-21 to 2026-12-23: 90 requests, two of them
retried after the network dropped. The cache holds 91 raw GRIB files
(2.3 GB; the extra one is the one-year timing request for England described above), all matching
`manifest.jsonl` (`python3 src/geo/era5.py check`). The manifest's sha256 is
`311de5c8e40834c892a668e76622ce41cfe75521ace51780f4076da203614358`.
`era5.py plan` on the exploration bundle now needs 0 further requests.

**Definitions** (what the frozen text leaves open; all adopted, see Status):
1. **Sample.** The night's morning is the date appeared if a source gives it
   to the day, else the date found (as `sky.py`); location precision at
   most 5,000 m; the morning from 1940-01-02 to 2026-11-30 (the last whole
   ERA5 month). Each split group once, at its member with the finest
   location precision (ties: lowest ID). Formations in
   `data/geo/disagreements.csv` are left out as location errors (as T-A3).
2. **Place.** The ERA5 grid point nearest the formation's given location
   (at most about 16 km from it at British latitudes; ERA5's own resolution
   is about 30 km). The formation's night and all its baseline nights use
   the same point.
3. **The night.** The one ending on the morning of the date (as `sky.py`),
   from sunset on the evening before to sunrise, at the grid point (sun's
   centre at −0.833°). Its CAPE is the mean of ERA5's values at the
   three-hourly UTC times (00, 03, …, 21) that fall in it, its wind the mean
   10 m wind speed √(u² + v²) at the same times. In a British summer that is
   21, 00 and 03 UTC; in winter up to five times. A night counts only if
   every one of its times is in the data. *Why three-hourly:* hourly values
   would triple the fetch (above). CAPE changes slowly over a night, and
   night max CAPE is reported as a variant.
4. **Baseline nights.** At the same grid point, the nights ending on the 15
   mornings from 7 days before to 7 days after the same calendar day (29
   February as 28 February), in the 10 years either side of the
   formation's year, not its own year: 300 nights (fewer before 1950 and
   after 2016). *Why 10 years:* summer CAPE is expected to rise as the climate
   warms, and the earliest ERA5 years rest on far fewer observations, so
   nights near the formation's own year are the fairer baseline; every other
   year from 1940 would also more than double the fetch. "Weeks" is read as
   the two weeks centred on the date.
5. **Statistic.** Each group's night is ranked among its own baseline
   nights: r = (baseline nights with less CAPE + half of those with equal
   CAPE) / their number. r averages 0.5 when formations fall on ordinary
   nights, even though many nights have zero CAPE. The statistic is the mean
   r over groups.
6. **Counts as a result.** "Mean CAPE in the top third of the baseline
   nights" is read as the mean r being at least 2/3: the average formation
   night as unstable as a top-third night at its own place and season. The
   plainest literal reading, the formations' mean CAPE against the top third
   of all baseline nights pooled, cannot be used: CAPE is so skewed that the
   pooled mean sits above the pooled 2/3 point, so random nights would meet
   it (shown below and in the unit tests).
7. **p.** 10,000 draws with `confirm.py`'s seed; each draw replaces every
   group's night with one of its own baseline nights at random, ranked among
   the others. p = (1 + draws with a mean r at least the real one) /
   (1 + draws), one-sided.
8. **Wind** is reported in the same way (mean rank of the night's wind
   speed, two-sided) but does not enter the decision: the frozen criterion
   names CAPE only, and C makes no single prediction about wind (a vortex
   theory needs some wind; convection does not).

**Exploration result (2026-12-23).** Under these definitions,
formation nights are ordinary nights. The mean rank of the formation
night's CAPE among its own baseline nights is **0.493** (no effect: 0.500;
a result: at least 0.667), p 0.83 from 10,000 draws, over 1,842 groups. Every
group had its night and a median of 300 baseline nights. 31.7% of
formation nights fall in their own top third (no effect: 33.3%). Wind is
just as ordinary: mean rank 0.493, two-sided p 0.34. Logged as I0011.

| Variant (1,000 draws each) | Groups | Mean rank | p | Top third |
|---|---|---|---|---|
| Night maximum CAPE instead of the mean | 1,842 | 0.494 | 0.80 | 32.1% |
| Baseline 3 days either side, not 7 | 1,842 | 0.494 | 0.79 | 32.5% |
| Baseline 5 years either side, not 10 | 1,842 | 0.493 | 0.84 | 31.8% |
| The night before (formation a day older) | 1,842 | 0.497 | 0.68 | 33.1% |
| Great Britain only | 1,366 | 0.487 | 0.95 | 30.3% |
| Outside Great Britain | 476 | 0.511 | 0.19 | 35.5% |
| Date appeared given by a source | 219 | 0.489 | 0.70 | 29.2% |
| Found by 1989 | 76 | 0.502 | 0.47 | 32.9% |
| Archive: connector | 1,053 | 0.497 | 0.62 | 32.1% |
| Archive: crop_decoder | 1,088 | 0.497 | 0.64 | 32.2% |
| Archive: cropcirclesonline | 442 | 0.504 | 0.37 | 31.9% |
| Archive: iccra | 125 | 0.466 | 0.92 | 26.4% |
| Archive: vigay_iccdb | 645 | 0.490 | 0.78 | 29.5% |
| Wind speed (two-sided) | 1,842 | 0.493 | 0.35 | 31.9% |

All logged as I0012–I0025 and dropped. No variant comes near the 2/3
threshold; the largest mean rank, 0.511 outside Great Britain, is within
chance (p 0.19). The variants are the reasonable alternatives to each
proposed definition. None of them was chosen after seeing a result, and
the proposals were adopted as written.

*The literal reading* (I0026): the formations' mean night CAPE is
45.6 J/kg. The top-third point of all baseline nights pooled is 10.1 J/kg,
and their mean is 48.9 J/kg. Random baseline nights clear that bar in 100%
of draws. That is why definition 6 ranks each night at its own place and
season instead.

**Holdout data.** The registered script reads ERA5 only from the cache,
pinned by the manifest's sha256, so the holdout's grid points must be
fetched before registration. Approved by James Greig on 2026-12-23
("Approve the fetch"): `python3 src/geo/era5.py fetch data/index --step 3
--years 10 --slack 1000` plans from the full index, where every formation is
its own group and the split is never read, and fetches whatever the cache
lacks: 54 requests, 369,999 fields. Logged in the
[seal log](#sealed-holdout). Fetched 2026-12-23 (08:35–17:49 UTC, no
failures). The cache now holds 145 raw files (2.7 GB), all matching
`manifest.jsonl`, and `era5.py plan` needs nothing more for the full index
or the exploration bundle. The manifest's sha256 is
`7efa10f91b4c0be6df29dcbffa0b887b447c6dd10bf4132d409bf5a0a4a808d2`; the
registered script should pin this. Nothing about the holdout's weather is
decoded until `confirm.py run`.

**Registration.** Registered as **H0010** on 2026-12-23 at 23:10 UTC,
approved by James Greig ("Merged, register it"), after #55 and #59 were
merged and the index and exploration bundle rebuilt from `main` (no new
split rows). Frozen script: `src/analysis/registered/H0010.py` (sha256
`9f1fde3c…`), a byte-for-byte copy of the reviewed draft. Its docstring still
carries the draft's line "DRAFT for review: not registered"; it cannot be
edited without breaking the frozen hash, so this note stands in for it. It pins by sha256
`weather.py`, `sky.py`, `era5.py`, the two modules `era5.py` imports, the
location-error list, and the ERA5 manifest (`7efa10f9…`). It checks every
raw file against the manifest before it decodes anything, returns 11
numbers and prints nothing. `confirm.py register` ran it on the exploration
bundle and got the result above (mean rank 0.4934, p 0.8316, 1,842
groups). Alpha 0.05. Idea and null model, as registered:

- *Idea:* "T-C1: formations fall on convectively unstable nights: the night's mean ERA5 CAPE ranks in the top third of the same place's baseline nights (mean rank at least 2/3) (C)"
- *Null:* "Each group's formation night is exchangeable with its own baseline nights: the same ERA5 grid point, mornings from 7 days before to 7 days after the same calendar day, in the 10 years either side of its year, not its own; 10,000 draws, each replacing every group's night with one of its baseline nights at random; one formation per split group at its finest-located member; location errors left out; one-sided p = share of draws with a mean rank at least the real one"

It counts only if the holdout mean rank is at least 2/3, and only after
Benjamini–Hochberg across every holdout result. Run once on the holdout
on 2026-12-23 at 23:18 UTC with James's go-ahead ("Merge and run it"),
from `main` after #60 was merged. It took 4 minutes.

## T-M4a: exploration

**In short: not registered, and not recommended for it.** On photos the test was not computed, because photo
embeddings follow the photo (this section). On plain **drawings** the embeddings do follow the design, and close
formations are somewhat more alike than shuffled ones, 1.39 times (p 0.010), under the frozen 1.5
([T-M4a on drawings](#t-m4a-on-drawings)).

**Status on photos: stopped before the test.** Photo embeddings fail the checks set for them
below: how alike two photos are follows the circumstances of the photo more than the design. T-M4a
was therefore **not computed** from them, and nothing in this part says whether formations form series. The
definitions and checks were written on 2026-12-25 and committed (`0a8257d`) before any similarity
between two formations was computed; none is adopted. No holdout photo was embedded. Code:
`src/analysis/series.py` (the test, standard library), `src/analysis/embed.py` (embeddings) and
`src/analysis/embed_checks.py` (photo kinds and the checks), the last two in the separate
environment; tests in `tests/test_series.py` and `tests/test_embed.py` (made-up data).

**Frozen setting.** Formations with an image embedding or vector geometry; pairs within 14 days
and 100 km whose similarity is in the top 5% of all pairs; designs shuffled among formations of
the same year and country; a result at 1.5 times the shuffled count and above the copying
baseline. Primary, one-sided.

**Proposed definitions** (what the frozen text leaves open):
1. **Model.** DINOv2-base (Meta, Apache 2.0), `facebook/dinov2-base` at revision `f9e44c81`,
   weights sha256 `d73036b5…`, half precision. An embedding is the model's image token, 768
   numbers scaled to length 1. The whole photo is padded to a square, never cropped or stretched,
   at 224 pixels.
2. **Photos.** Files listed for one formation only, at least 200 pixels on the shorter side; at
   most 12 per formation, photographers in turn, each one's best first by `pick.py`'s score from
   filename, credit and size.
3. **Which photos show the design.** 480 random exploration photos, one per formation, were
   labelled by eye (by the model running this session) as *design* (a real photo from the air with
   the whole design in view, filling a good part of the frame, nothing drawn on it), *drawing* (one
   plain drawing of the design) or *other* (ground shots, close-ups, distant views, collages,
   annotated pictures): `data/analysis/photo_kind_labels.csv`. A linear classifier on the
   embeddings is fitted on 360 and checked on the other 120. A photo counts as *design* at the
   lowest of the probabilities 0.5, 0.6, 0.7, 0.8, 0.9 that gives at least 90% precision on the 120.
4. **The same picture under two formations.** Photos of different formations whose average hashes
   differ by at most 6 of 64 bits and whose similarity is at least 0.95 are taken as one picture
   filed twice, and both are dropped.
5. **One vector per formation.** The mean of each photographer's design photos, then the mean over
   photographers (uncredited photos count as one), scaled to length 1. Similarity is the dot product.
6. **Sample.** Date appeared if a source gives it to the day, else date found, to the day; location
   precision at most 5,000 m; country known; each split group once, at its member with the finest
   location precision (ties: lowest ID). Location errors (`data/geo/disagreements.csv`) and records
   marked as not crop formations are left out.
7. **Close and alike.** Close: dates at most 14 days apart, across a new year too, and at most
   100 km apart. Alike: similarity in the top 5% of all pairs of the sample, whatever their dates
   and places.
8. **Shuffle.** Design vectors shuffled among the sample's formations of the same calendar year and
   country, 10,000 draws with `confirm.py`'s seed; the baseline is the median count; p is one-sided.
9. **Copying baseline.** Known teams' formations with plans or footage dated before: 2 in the
   index when this was written (both footage), 30 needed, so "not available"; a result could score at half
   weight at most. The first batch of dated claims, merged later on 2026-12-25, brings it to 13 (15 with
   commissioned ones that name no team), still too few.

**Does an embedding follow the design, or the photo?** The shuffle does not protect against this.
Formations close in time and place share the photographer, the flight, the crop's ripeness and the
light, and the shuffle breaks those links along with the designs'. So before T-M4a is computed the
embeddings must pass three checks, fixed here:
- **Check 1, made-up photos** (`src/benchmark/render.py`): 8 designs, each in 8 fields (crop colour,
  light, tramlines, camera). How often is the same design in another field more alike than another
  design in the same field? Pass: at least 80% (50% means design and field pull equally).
- **Check 2, real photos:** how often are two photos of one formation by different photographers more
  alike than two photos by one photographer of different formations within 14 days? Pass: at least
  80%. The two photos of one formation also share the field, which flatters the embedding, so the
  same figure is given for the photos' **corners** alone, which hold field and hardly any design.
- **Check 3, drawings:** for formations with both a design photo and a plain drawing, how much of the
  photos' similarity between two formations is explained by their drawings' similarity, and how much
  by the circumstances (likeness of the corners, a shared photographer, the gap in day of the year,
  the same crop, the same year)? Pass: the drawings add more to the explained variance of the ranks
  than the circumstances do. Differences in drawing style blur this check, against the embedding.

The checks are run on the whole photo, on the photo without colour and at 448 pixels. If the
whole photo fails and another view passes all three, that view is proposed instead, a choice made
by the checks and not by T-M4a's result. If no view passes, the finding is that embeddings follow
the photo rather than the design, and T-M4a is not computed from them. If T-M4a is computed, the same
test on the corners alone is its control.

**Sample on the exploration split.** Of 4,003 formations, 1,465 with a day-precise date, a location to
5 km and a usable photo were shortlisted (10,145 photos). The classifier reached
95% precision and 82% recall on the 120 check photos for *design* (at probability 0.7), and 90% and
90% for *drawing* (0.5; only 10 true drawings, so a rough figure). 1,131 formations have at least one
design photo (3,511 photos) and 591 a plain drawing (1,157); 40 photos were dropped as filed under two
formations. Under the sample rules that leaves **958 groups** (808 in Great Britain, 1984 to 2026)
with 2,329 close pairs: ample for the test. The holdout count was not looked at. Left out beforehand:
41 formations that are location errors or marked as not crop formations. The second list (`scope.csv`,
50 records, 32 of them in this split, sha256 `3c9bd4f5…`) comes from a review not yet merged; it was
read as it stood on 2026-12-24.

**Result of the checks (2026-12-25).** No view passes all three. Logged as I0028 to I0030.

| View | 1. Same design beats same field (needs 80%) | 2. Same formation beats same photographer (needs 80%) | 3. Drawings add / circumstances add (drawings must add more) | Passes |
|---|---|---|---|---|
| Whole photo, 224 px (proposed) | 60% | 86% | 0.068 / 0.167 | No |
| Without colour | 70% | 87% | 0.106 / 0.117 | No |
| 448 px | 92% | 88% | 0.078 / 0.173 | No |
| Corners only (control) | 0% | 52% | — | — |

Check 2 rests on 427 formations photographed by two or more named photographers and 2,351 pairs of
formations by one photographer; check 3 on 456 formations with a photo and a drawing (103,740 pairs). The 95%
intervals of the drawings' lead in check 3, resampling formations, are −0.163 to −0.045 (whole),
−0.065 to 0.039 (without colour, so a tie) and −0.160 to −0.033 (448 px).

**What this shows.**
- *Embeddings do see the design.* They recognise a formation across photographers (check 2, where the
  corners alone are at chance), and a formation's photo picks out its own drawing over another
  formation's 93% of the time.
- *But between different formations, likeness follows the photo's look more.* Nearly all of the
  circumstances' share comes from the corners (0.09 to 0.15); a shared photographer, season, crop and
  year add under 0.01 each once the corners are known. Without the corners in the comparison the drawings add more
  (0.09 to 0.13 against 0.03), so check 3 turns on how alike the photos' surroundings, light and framing are.
- *And that look would pass for a series.* Added after the checks were read (I0031): T-M4a's sums on
  the **corners alone** give 429 alike close pairs against 241 shuffled, **1.78 times, p 0.0001**, over the
  1.5 threshold with hardly any design in view. Formations close in time and place share a photographer in 70% of
  pairs, others of the same year and country in 44%, and the shuffle breaks that link. A high T-M4a
  count from photo embeddings could therefore not be read as a series.

**Limits.** The labels are one model's reading of small pictures. The made-up photos are plainer than real
ones, and most share an outer ring, which makes check 1 strict. Where a design fills the frame, the corners
hold a little of it. Differences in drawing style count against the embeddings in check 3. Only one model
was tried.

**Recommendation: do not register T-M4a on photo embeddings.** The frozen text also allows vector geometry,
which holds no field or light, but only 15 formations are traced. The nearer route is embeddings of
the plain **drawings**: 522 exploration groups have one, with 672 close pairs. They have their own confound,
the illustrator's style, so they need checks of the same kind, fixed first (next section).

### T-M4a on drawings

**Status: explored, not registered.** The definitions and checks were written on 2026-12-25 and committed
(`7e7287a`) before any similarity between two drawings was computed (James asked for this follow-up that day);
none of it is adopted. Exploration split only. Code: `src/analysis/drawing_checks.py`,
with `series.py`, `embed.py` and `embed_checks.py`. Everything not named here is as above: model, sample,
close, alike, shuffle and copying baseline.

What was looked at first: who is credited with the drawings, how many there are, and 120 random ones by eye,
to write the cleaning rules. One hand, Bertold Zugelder with cropcirclecenter.com, has about 30% of them.

**Proposed definitions.**
1. **Drawings.** The photos classified as *drawing* above, kept if they have an even background and one ink
   colour (`plain_drawing`: the upper quartile of the border's distance from its median colour is at most
   25 of 255, the ink's at most 60). This leaves out photographed sketches and coloured artwork: 865 of 1,157 stay,
   for 531 formations. Of the 120 looked at, 89 stay, of which about five are poor (a star map, a page with two
   figures, a photographed sketch).
2. **Views.** *plain* (proposed): the ink alone, black on white, without captions, logos and frames, cropped to
   the design, at 448 pixels. *turned*: the same at 224 pixels in eight directions, averaged, since which way up a
   drawing is means little. *sharp*: the drawing as published, at 448 pixels. The first of the three, in this
   order, that passes every check is used.
3. **Hand.** Who drew it, from the credit, with cropcirclecenter.com joined to Zugelder and solarstar48 to maya48 (my reading of the credits and the drawing style). One vector
   per formation: the mean of each hand's drawings, then over hands.

**Checks. A view must pass all four.**
- **Check 1, made-up drawings:** 8 designs, each in 8 styles like the archives' (black, grey on a gradient, pale
  grey, green, white on black, outlines, with a scale bar and caption, pencil), turned and scaled. How often is
  the same design in another style more alike than another design in the same style? Pass: at least 80%.
- **Check 2, two hands:** how often are two drawings of one formation by different hands more alike than two
  drawings by one hand of different formations within 14 days? Copies of one drawing under two credits (rule 4
  above) count once. Pass: at least 80%.
- **Check 3, photos:** for formations with a drawing and a design photo, how much of the drawings' similarity is
  explained by the photos' similarity (without colour, the view that followed the design best), and how much by the
  circumstances (likeness of the drawings' corners, a shared hand, season, crop, year)? Pass: the photos add more.
- **Check 4, style alone:** T-M4a's sums on the **corners** of the drawings as published, which hold background,
  caption and logo and little of the design. Pass: under 1.5 times the shuffled count, and p over 0.05. This is the control
  that the photos would have failed.

**If a view passes,** T-M4a is computed once on it as the primary, then as fixed variants: the other views;
shuffled only among formations drawn by the same hand; without close pairs under 5 km apart (the location
limit), which could be one formation recorded twice; Great Britain only; top 2.5% and 10%; 7 and 28 days; 50 km.
The alike close pairs are then looked at by eye. **Registering is recommended only if** the primary, the same-hand
shuffle and the version without pairs under 5 km all reach 1.5 times with p under 0.05. If no view passes, T-M4a is
not computed on drawings.

**Sample on the exploration split:** 474 groups, 552 close pairs.

**Result of the checks.** All three views pass all four, so *plain* is used, as proposed. Logged as I0032 to I0034.

| View | 1. Same design beats same style (needs 80%) | 2. Same formation beats same hand (needs 80%) | 3. Photos add / circumstances add (photos must add more) | 4. Style alone (needs under 1.5, p over 0.05) |
|---|---|---|---|---|
| Plain (used) | 98% | 94% | 0.117 / 0.048 | 1.14 times, p 0.09 |
| Turned | 98% | 95% | 0.131 / 0.071 | the same |
| As published | 97% | 92% | 0.125 / 0.065 | the same |

Check 2 rests on 149 formations drawn by two or more hands and 767 pairs of formations by one hand; check 3 on 413
formations (85,078 pairs). The 95% intervals of the photos' lead in check 3 are 0.006 to 0.128 (plain),
−0.008 to 0.128 (turned) and 0.002 to 0.116 (as published), so that check is passed, but not by a wide margin.

**Result of T-M4a on exploration.** Logged as I0035 (primary) to I0045.

| | Close pairs | Alike | Shuffled (median) | Ratio | p |
|---|---|---|---|---|---|
| **Primary** | 552 | 46 | 33 | **1.39** | 0.010 |
| Shuffled within the same hand too | 552 | 46 | 36 | 1.28 | 0.029 |
| Without pairs under 5 km apart | 504 | 40 | 30 | 1.33 | 0.035 |
| View turned | 552 | 39 | 31 | 1.26 | 0.088 |
| View as published | 552 | 54 | 42 | 1.29 | 0.028 |
| Great Britain only | 547 | 42 | 30 | 1.40 | 0.022 |
| Top 2.5% | 552 | 22 | 17 | 1.29 | 0.13 |
| Top 10% | 552 | 80 | 64 | 1.25 | 0.016 |
| 7 days | 298 | 31 | 18 | 1.72 | 0.0015 |
| 28 days | 1,009 | 75 | 62 | 1.21 | 0.036 |
| 50 km | 389 | 37 | 23 | 1.61 | 0.003 |

**What this shows.**
- *A weak lean, not a result.* The primary has about 13 more alike pairs than shuffling gives, out of 552. The ratio is over 1 in every
  variant, but the primary, the same-hand shuffle and the version without near pairs are all under the frozen 1.5.
- *Closer pairs lean more:* 1.72 times within 7 days, 1.61 within 50 km. These are two of ten variants and were seen here, so
  they are a reason for a new hypothesis on new data, not for changing this one's window.
- *Style explains part of it at most.* The two drawings of an alike pair share a main hand in 39% of cases, those of any close pair in
  36%; shuffling within hands takes the ratio from 1.39 to 1.28.
- *By eye,* most of the 46 pairs share a type (round, many-fold, equally dense) more than a motif; a few look like families, such as three rayed
  designs of 2001. One pair, CC-2020-GB-0003 and CC-2020-GB-0004, is the same design on the same day about 1 km apart, so probably
  one formation recorded twice (merged into `CC-2020-GB-0003` after this run, on 2026-12-25); the version without near pairs leaves it out.
- *Alike is not a series by one maker.* Fashion within a season, or one team copying another, would give the same count, and the copying
  baseline that should tell these apart is not available (at most 15 formations by now, 30 needed).

**Could the holdout settle it?** Hardly. The holdout was not looked at; if it has drawings as often as the exploration split, it
gives about 181 groups, 80 close pairs and 5 alike pairs by shuffling. In 200 random samples of that size from the exploration
groups, the test reached 1.5 times with p under 0.05 in 12%.

**Limits.** Only formations that someone drew are in: the better known ones, mostly in Great Britain (407 of 474). Drawings are
readings of a formation, not measurements. The drawing classifier was checked on only 10 true drawings. One model was tried.

**Recommendation: do not register T-M4a on drawings now.** The rule set beforehand is not met, and the holdout is too small to
settle an effect of this size, so a run would most likely spend it for nothing. It is worth another look once traced geometry covers
some hundreds of formations, or once enough dated copies are known for the copying baseline. For the tracer, the plain drawings
are a usable reference: a formation's drawing picks out its own photo over another's in 87% of comparisons.

## Scoring (Phase 4)

**Status: built 2026-12-21; the eleven mapping questions answered 2026-12-24;
rescored 2026-12-25 on the first batch of
[dated claims](evidence-collection.md). No rule, weight or reading changed.**
`src/analysis/score.py` turns claims, observations and confirmed dataset
results into items and verdicts as the frozen
[Scoring](hypotheses.md#scoring) section and its
[change log](hypotheses.md#change-log) say, and writes
`data/index/hypothesis_scores.csv` (one row per formation and hypothesis,
with its score, verdict and the items behind it). Every input, scored or
not, is listed in `data/analysis/score_items.csv` with its rule, status,
weight and reason. Tests: `tests/test_score.py`.

**What scores.** 1,018 inputs (683 before the new claims): 552 score, 98 repeat a
fact already counted, 360 are neutral and 8 wait. Weight is strength × reliability.

| Input | Items | Marks | Rule |
|---|---|---|---|
| Maker's footage or plans dated before the formation | 36 | A+ B− D− | strong, Checked: 3 |
| Made openly or to order, no plans or footage offered | 20 | A+ B− D− | strong, by who reports it (Q6) |
| Maker, commission and hoax claims without such evidence | 254 | A+ | weak, by claimant, halved for a stake (Q5) |
| Construction marks found | 8 | A+ C− D− | moderate |
| Construction marks looked for, none found | 19 | A− C+ D+ | weak (Q3) |
| Witness accounts of lights | 35 | C+ D+ | weak (Q1) |
| Physical anomalies that fail T-D2, and lab-test claims on them | 84 | D− | weak, Checked, at most 3 per formation (Q4) |
| Claims that it was natural, non-human, not human-made or not natural | 112 | C+, D+, A− or C− | weak (Q8) |
| H0008, for the 82 holdout formations it counted | 82 | M2+ | moderate at half weight: 1 |
| Report basis; sounds and animals; traces looked for or with no result; claims of kind `other` or that no formation existed | 360 | none | neutral (Q2, Q4, Q10) |
| Time windows; court convictions; `other` observations | 8 | none | wait: on T-A1 (4), on the court records (2, Q7), on the review queue (2, Q9) |

The B part of Q5 (a claim made after press coverage, with no earlier evidence)
is still not scored for any formation. The index has held press dates since
2026-12-25, but the scorer does not compare them yet, and no claim would qualify
if it did: of the 6 claims whose source says there was no earlier evidence, none
is dated after a known press report. **So no input supports B today, and "fits
B: 0" says nothing for or against it.**

**The order things happened in.** The eleven readings were adopted after the
first verdict counts had been seen (2 fit A, 8 unexplained, 5,521 with no
evidence), and before anyone had worked out what they would do to a verdict.
They changed no fit. The twelve further readings the scorer needs (R1–R12,
`READINGS` in `score.py`) were confirmed the same day, also after the counts
had been seen, and are in the change log.

**Who or what made it** (5,246 formations):

| Verdict | Now (2026-12-25) | Before the new claims (2026-12-24) | Before the readings |
|---|---|---|---|
| fits A | 17 | 2 | 2 |
| fits B, C or D | 0 | 0 | 0 |
| unexplained | 355 | 194 | 8 |
| unexplained (no evidence) | 4,874 | 5,335 | 5,521 |

The first column also follows the merges of 2026-12-25, which took the index
from 5,531 to 5,246 formations; the other two are for 5,531.

All 17 fit A for the same reason: a source says that plans or filming existed
before the formation did (A 3 or 3.3, B −3, D −3). Nobody on the project has
seen the plans or films.

| Formation | What the source says |
|---|---|
| `CC-1991-GB-0039` Chilgrove | Bower and Chorley's demonstration in front of the press (scored before) |
| `CC-2002-US-0026` Careytown | MIT students, filmed by the Discovery Channel (scored before) |
| `CC-1992-GB-0104` | The 1992 crop circle making competition, to a set design |
| `CC-1997-NL-0014` Nieuwerkerk | A Dutch team showed its planning and had the farmer's permission |
| `CC-1998-GB-0069`, `-0070` Milk Hill | Two demonstrations filmed for the BBC's Countryfile |
| `CC-1998-BE-0006` Huise, Belgium | Ordered by the broadcaster VRT for a programme, and said to have been filmed |
| `CC-1998-NZ-0001` Winton | Made on camera for NBC |
| `CC-1999-GB-0071` Avebury | Ordered by the Daily Mail; the makers show the diagrams they carried |
| `CC-2000-GB-0102` Erddig | Made for Channel 4 and filmed; design published the day before |
| `CC-2001-GB-0057` Beckhampton | Made for an HTV documentary; surveying diagram shown |
| `CC-2002-GB-0088` Poynings | Made for a Levellers video, with the band filmed helping |
| `CC-2004-GB-0009` Yatesbury | Hello Kitty, for Sanrio; construction diagrams shown |
| `CC-2005-US-0002` Riverside, Missouri | Land art mown in a field for the city |
| `CC-2009-GB-0053` Yatesbury | Made for National Geographic; working diagram shown |
| `CC-2010-GB-0071` Yatesbury | The QI logo, for the BBC; photographed being made |
| `CC-2024-GB-0005` Badbury Rings | A blog says a team published the plan four months earlier; it reports two of them saying that others stole the design and made it |

These are mostly open commissions, so they say little about formations nobody
claims. For the 355 unexplained, the evidence is too weak to settle anything:
the highest score is 1.5 for A, 0.6 for C and 0.6 for D, against the 3 needed
to fit. Of the 4,874 with no evidence, 5 have an input that waits. Read
literally ("no items at all", counting neutral and waiting inputs as items),
4,524 formations have none.

**Does it carry a message**: M1–M4 are **not settled** for all 5,246
formations. Only M2 has items: 82 formations at 1.0 each, under the 3 that
"evidence of a message" needs. M1, M3 and M4 have no items at all; M1 and
M4 wait on vector geometry.

**E** is assessed across subsets at the end, not per formation. All 17
formations that fit anything fit A, so there are no subsets to compare.

**Sensitivity** (each frozen number halved and doubled, one at a time):

| Setting | Halved | Frozen | Doubled |
|---|---|---|---|
| Score to fit (3) | 17 fit A | 17 fit A | 0 fit A (372 unexplained) |
| Lead (2) | 17 fit A | 17 fit A | 0 fit A (372 unexplained) |
| Weakening item that blocks (2) | 17 fit A | 17 fit A | 17 fit A |
| Per-source cap (3) | 0 fit A (372 unexplained) | 17 fit A | 17 fit A |
| Message threshold (±3) | all M not settled | all M not settled | all M not settled |

No setting gives any formation evidence of a message, or a fit to B, C or D.

## Geometry file format

```json
{
  "formation_id": "CC-2001-GB-0042",
  "units": "m",
  "north_deg": null,
  "err_m": 0.5,
  "scale_rel_err": 0.02,
  "source": {"photo": "<url>", "method": "hand_traced", "by": "", "reviewed": false},
  "shapes": [
    {"type": "circle",  "cx": 0, "cy": 0, "r": 12.0},
    {"type": "ring",    "cx": 0, "cy": 0, "r_in": 20, "r_out": 23},
    {"type": "arc",     "cx": 0, "cy": 0, "r_in": 30, "r_out": 33, "a0": 0, "a1": 90},
    {"type": "path",    "points": [[0, 0], [40, 0]], "width": 2},
    {"type": "polygon", "points": [[0, 0], [5, 0], [5, 5]], "fill": "standing"},
    {"type": "polygon", "points": [[-10, 0], [0, 0], [10, 0]], "mids": [null, null, [0, 10]]}
  ],
  "tramlines": [
    {"type": "path", "points": [[-33.4, 23.2], [-22.5, -37.5]], "width": 0.25, "found": "traced"}
  ]
}
```

- Coordinates in metres in the design's own frame; `north_deg` is the
  bearing of +y from true north, where known.
- Angles in degrees anticlockwise from +x; an arc runs anticlockwise from
  `a0` to `a1`.
- Shapes are drawn in order: a later shape lies over an earlier one.
  `fill` is `flat` (flattened crop, the default) or `standing` (an island
  left standing inside a flattened area).
- A polygon's edges are straight unless it has `mids`: one entry per edge
  (edge i runs from point i to point i + 1, the last back to the first),
  `null` for a straight edge or a point on a curved one, which is then the
  circular arc through its two ends and that point. With a curved edge a
  polygon may have just two points (a lens, a segment of a circle).
- `err_m` is the default 1-sigma position error; a shape may carry its own
  `err`. `scale_rel_err` is the 1-sigma error of the overall scale, which
  does not affect ratios or symmetry but does affect areas.
- `tramlines` holds the field's wheel tracks (or, where none was traced, the
  marked tramline itself: `found` is `marked midline`). They are not part
  of the design, and no analysis reads them.
- A traced curved path is an `arc` with `seen`. A traced path may also carry `seen` (`clear`, or `faint`: seen along under
  60% of its length), `ends_on` (what each end meets: `ring`, `thick` or
  `thin`, a path) and `piece` (true when it is one of several pieces of one
  straight line). The analyses ignore these.

## Running

```bash
python3 src/analysis/sky.py            # -> data/analysis/sky.csv
python3 src/analysis/features.py       # data/geometry/*.json -> data/analysis/geometry_features.csv
python3 src/geometry/shapes.py data/geometry/<id>.json   # writes <id>.svg beside it
python3 src/analysis/split.py          # assign the split, rebuild data/analysis/explore/
python3 -I src/geo/monuments.py        # Historic England scheduled monuments -> $CC_CACHE/context/monuments/
python3 src/analysis/alignments.py <bundle>   # T-M2a(i), T-M2a(ii), T-M2b on one bundle
python3 src/analysis/archive_check.py H0008 --bundle <bundle>   # a confirmed result, archive by archive (exploration)
$PY src/analysis/embed.py <bundle>     # photo embeddings -> $CC_CACHE/embeddings/ ($PY: the separate environment)
$PY src/analysis/embed_checks.py <bundle> real --view whole   # do they follow the design? (T-M4a)
$PY src/analysis/drawing_checks.py <bundle> embed --view plain    # the same for drawings: embed, checks, test, pairs
$PY src/analysis/drawing_checks.py <bundle> checks --view plain
python3 src/analysis/confirm.py log --idea ... --method ... --result ... --decision dropped
python3 src/analysis/confirm.py register test.py --idea ... --null ...
python3 src/analysis/confirm.py run H0001
python3 src/analysis/confirm.py report
python3 src/analysis/confirm.py verify
python3 src/analysis/score.py members  # which formations each confirmed result counted (needs the cache)
python3 src/analysis/score.py run      # -> data/index/hypothesis_scores.csv, data/analysis/score_items.csv
python3 src/analysis/score.py report   # verdict counts and the halved/doubled sensitivity
```
