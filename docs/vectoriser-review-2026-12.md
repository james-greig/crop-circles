# Critical review of the vectoriser (2026-12-21)

Status: for discussion. Nothing in this review has been implemented. Every
number below was measured on the code on `main` (commit c3e7243) and the
fifteen accepted traces in `data/geometry/`, unless it says otherwise.

## Summary

The external review is right on every factual point I could check. I
reproduced all six of its findings, and found seven more problems of my own.

The system we built produces good-looking drawings. It is not yet a
measuring instrument, for three reasons:

1. **Assumptions enter early and cannot be separated out later.** The
   perspective correction assumes the outer ring is a circle. The vectoriser
   then makes the ring round a second time, and averages the map over the
   symmetry it detected. After that, roundness and symmetry are inputs, not
   findings.
2. **There is no independent measure of accuracy.** The "mismatch" figure
   compares a vector with the vectoriser's own map. No trace has ever been
   compared with a known truth.
3. **The shapes come from a sequence of hand-set rules** (138 thresholds),
   tuned on the same fifteen formations they are judged on.

My recommendation: stop tuning rules; quarantine the idealised geometry from
the analyses now; build a benchmark with known truth before anything else;
then rebuild the measurement path as layers with one joint fit and sampled
uncertainties (architecture D in section 7).

I disagree with the external review in a few places (section 4), mainly on
its accuracy targets, which no method can meet at this photo resolution, and
on what a single photograph can ever say about ellipticity.

## 1. Assessment of the existing vectoriser

What it does, in order: choose a photo; correct perspective from the marked
outer ring and tramlines; set scale from the wheel gauge; threshold a colour
map into flattened and standing crop; make the outer ring round; detect
symmetry and average the map over it; search for circles, discs, paths and
curves in turn; turn what is left into polygons; make copies exact.

What it does well:

- Finds the large circles and rings reliably and repeatably (radii moved by
  0.2 m or less across random seeds).
- Tramline snapping and the wheel-gauge scale are sound and independent of
  the design.
- On clean synthetic photos the *measured* path recovers every shape (7 of 7
  in each test in section 2.1, radii within 0.02 m).

What it does badly:

- Whole pieces go missing or are invented in every real trace (up to 135 m²
  missed and 163 m² invented in a single formation of 3,000 to 4,600 m²,
  measured on today's re-traces).
- Small changes in input change the output: re-correcting the same fifteen
  photos changed eleven traces and made five worse.
- It cannot say how uncertain any individual number is.
- It silently changes the properties the research is meant to test.

## 2. Reproducing the external findings

### 2.1 Symmetry-induced information loss: confirmed, and worse than reported

Seven synthetic designs, each an outer ring (24 to 25 m) with discs, at
10 px/m with noise, run through `vectorise()` measured and idealised.

| Design | Symmetry found (score) | Measured trace | Idealised trace |
|---|---|---|---|
| Five discs plus one extra disc 3 m across | 5-fold (0.91) | all 7 shapes | extra disc **removed** |
| Five discs plus one extra disc 6 m across | 5-fold (0.77) | all 7 shapes | extra disc **removed** (28 m²) |
| Six places, one left empty | 6-fold (0.59) | 6 shapes, place empty | sixth disc **invented** |
| Six discs, one 20% smaller (3.2 m) | 6-fold (0.83) | radius 3.18 m | radius **3.96 m** |
| Six discs, one moved 1 m | 6-fold (0.85) | in place within 0.01 m | **moved back** 1.1 m |
| Eight discs plus eight "bit" places reading 10110100 | 8-fold (0.86) | bits correct | **all eight bits set** |
| Whole design built 3% out of round | 6-fold (0.96) | **made round** | made round |

Points the external review did not make:

- The idealised path invents as readily as it removes. A design with one of
  six elements missing scores 0.59, above the 0.4 acceptance level, and the
  missing element is drawn in.
- A binary pattern with half its bits set becomes all ones: the averaged map
  sits at one half, and the threshold takes one half as flattened. Any
  encoded information in a repeated motif is destroyed.
- The last row fails in the *measured* trace too (section 2.2).
- A symmetry check I added today (uncommitted) does not help with any of
  these cases.

### 2.2 Forced circularity: confirmed, and it starts earlier than `round_up()`

- `round_up()` is applied before the measured trace is made, so the measured
  layer is not free of it. In the synthetic test a design built 3% out of
  round came back round in both layers, with nothing but a "3.04% out of
  round" note in the working record.
- On the fifteen accepted traces the adjustment ranged from 0.31% to 5.05%.
- More fundamentally, the perspective correction itself uses the ring as a
  circle (`homography.py`: "each circle with 5 or more points gives 2
  constraints"). So the ring's roundness is assumed twice.
- Our own two-photo comparison (docs/vectorisation.md) found a single
  photo's correction is uncertain by 0.7 to 15%, against a self-estimate of
  0.2 to 1.3%. The out-of-round figure is therefore mostly correction error,
  but we cannot say how much, which is the problem.

The circular reasoning is real: roundness is used to correct photographs
that are then analysed for roundness. See section 4 for why simply deleting
`round_up()` does not solve it.

### 2.3 Contamination of downstream analysis: confirmed exactly

`src/analysis/features.py` reads the measured shapes for the symmetry
columns only. Tangencies, concentricity, centre and radius counts,
description length, flattened area, boundary length and every ratio test
read `design["shapes"]`, which is the idealised geometry for 11 of the 15.

| Formation | Measurement | Measured | Idealised |
|---|---|---|---|
| CC-2020-GB-0007 | shapes | 45 | 17 |
| CC-2020-GB-0007 | flattened area | 1,462 m² | 1,271 m² |
| CC-2020-GB-0023 | flattened area | 1,381 m² | 1,691 m² |
| CC-2020-GB-0021 | tangencies | 1 | 6 |
| CC-2020-GB-0005 | concentric pairs | 5 | 15 |
| CC-2022-GB-0011 | shapes | 28 | 13 |

All six match the external review's figures. Implications by hypothesis:

- **Tangency, concentricity, shared radii**: invalid as evidence. Making
  copies exact creates these relations.
- **Construction complexity (description length)**: invalid. Idealising
  reduces the shape count by design.
- **Ratios**: partly protected, since concentric rings are barely changed,
  but see section 2.5: almost no ratio is resolvable anyway.
- **Flattened area and boundary**: differ by up to 22% between layers.
- **Symmetry**: reads the measured layer, but that test is broken
  (section 2.4).

No result from these analyses should be reported until this is fixed.

### 2.4 Disagreement between symmetry tests: confirmed, cause found

All 11 idealised formations return a measured rotation order of 1. The cause
is the representation, not the tolerance:

- At the imposed order and centre, the share of measured shapes that match a
  copy is 0 to 30% (median 9%). Widening the tolerance to 2 m lifts the best
  case to 64%, still short of the 90% the test needs.
- At the least-matching turn, **19 of 239 polygons and 14 of 148 paths
  match a copy** (8% and 9%). Circles and rings match; almost nothing else
  does.
- The measured trace cuts each repeat of a motif into different pieces
  (different joins, different vertex counts). A test that asks "does this
  named shape land on another named shape" fails on that, even when the
  boundaries agree to a few centimetres.

So the shape-matching symmetry column carries no information. The
image-based score is the only working symmetry measure, and it is biased
upward: the centre is searched over 1.2 m to maximise the score, and the map
has already been made round.

### 2.5 Uncertainty: confirmed, and the 1% ratio test is not supportable

- 586 accepted shapes, 251 with their own error estimate. The other 335 fall
  back to one figure for the whole formation (0.17 to 0.35 m; 2.81 m for
  CC-2021-GB-0017).
- That figure covers edge fit only. It leaves out correction error, the
  threshold's placement of the edge, and anything that differs with
  direction.
- The ratio test only counts a ratio whose own error is within 1%. Across
  the fifteen formations there are 96 radius pairs; **15 are resolvable, and
  all 15 are pairs of rings larger than 27 m** (ratios 1.02 to 1.18). No
  ratio involving an inner feature can be tested. The current result is 1
  hit against 1.9 expected by chance: no evidence of anything.

Common scale and relative geometry must be kept apart, as the external
review says. A fuller breakdown by what each quantity survives:

| Quantity | Survives a scale error | Survives a stretch in one direction | Survives residual perspective tilt |
|---|---|---|---|
| Counts, topology, which shapes touch or cross | yes | yes | yes |
| Tangency and collinearity (as incidence) | yes | yes | yes |
| Ratio of radii of concentric circles | yes | yes | nearly |
| Area ratios | yes | yes | nearly |
| Ratios of lengths in different directions | yes | **no** | no |
| Angles, equal spacing round a circle | yes | **no** | no |
| Roundness of anything | yes | **no** | no |
| Absolute sizes in metres | **no** (10 to 15%) | no | no |

The top rows can be tested today on a sound trace. The bottom rows need a
correction far better than a single photo gives.

### 2.6 Overfitting and accumulated rules: confirmed

- 85 module-level thresholds in `vectorise.py` and 53 in `trace.py`.
- 25 comments in `vectorise.py` justify a threshold by naming one of seven
  specific formations.
- Every threshold was set on formations that are also the accepted set.
  There is no held-back development set.
- Evidence from today: of twelve new formations tried in the last batch,
  five were rejected. Re-tracing the fifteen on slightly different
  corrections changed eleven and worsened five. Adding one *correct*
  tramline to CC-2021-GB-0004 changed its centre and made it worse.
- Repeatability across random seeds (same input, published code): clean
  designs are stable (CC-2020-GB-0021: identical shapes in four runs);
  ragged ones are not (CC-2021-GB-0007: 24 to 32 shapes, 1 to 5 paths).

## 3. Further problems found independently

1. **The published traces cannot be reproduced from the repository.** The
   marks and correction records for all fifteen exist only in a temporary
   session folder. I have copied them to
   `~/research/crop-circles-cache/rectify_records_backup_2026-12-21/` so a
   reboot cannot lose them. They belong in the repository.
2. **"Reviewed" does not mean checked against anything.** The accepted
   traces were accepted from side-by-side pictures, on my recommendation,
   and none was opened in the review editor. They are not ground truth and
   should not be used as a reference set.
3. **The mismatch figure is self-referential.** It compares the vector with
   the thresholded map the vector was made from. CC-2020-GB-0023 improved
   from 13.5% to 10.2% while staying unusable; CC-2021-GB-0017 scored 3.2%
   while missing its outer ring. On today's re-traces a median 69% of mismatch lies
   within 0.3 m of an edge (ragged crop edges), which hides the whole-piece
   errors that matter.
4. **Resolution is a hard limit.** The traced photos are all 1,200 px wide:
   a median 11.4 px per metre. A 0.5 m path is under 6 px. Of 46,660 fetched
   photos, 0.4% are 1,600 px or wider, so better photos are mostly not
   available.
5. **The measured layer is already an interpretation.** Before it is saved
   the map has been made round, wheel tracks cut out, pieces under 1 m²
   dropped and shapes fitted. The map itself is not kept. There is no record
   of what was observed, only of what was concluded.
6. **Selection bias in what gets traced.** The pipeline needs an outer ring
   to start, an overhead view and good contrast. Formations without a round
   outline cannot be traced at all. Any statistic about how round or
   symmetric formations are is conditioned on that filter.
7. **Today's four uncommitted fixes add to the problem.** Two of them (rings
   from chord pieces, refusing a symmetry order) are idealising rules. I
   recommend not merging them into the measurement path.

## 4. Where I disagree with the external review

- **Its accuracy targets are not achievable as stated.**
  - A relative radius error under 0.5% means 1.5 cm on a 3 m disc: 0.16 px.
    The crop edge is not physically defined that finely (plants stand
    roughly 0.1 to 0.15 m apart, and JPEG chroma alone shifts edges by up to
    0.2 px).
  - An angular error under 0.25° is 0.13 m at 30 m from the centre, which is
    feasible, and 0.02 m at 5 m, which is not.
  - 99% precision and recall is realistic on clean synthetic images only.
  - Targets should be tiered, and stated as "x metres or y%, whichever is
    larger" (section 10).
- **Removing `round_up()` does not recover ellipticity.** A circle seen at
  an angle is an ellipse. With one photo, the ring's ellipticity and the
  camera's tilt are the same unknown unless something independent fixes the
  camera. Tramlines give the horizon of the field (which removes the
  perspective) but leave about one unknown stretch. The honest output is
  "ellipticity not measurable from this photo", not zero and not 3%.
- **Sub-pixel edges will not move the error budget.** Worth storing, but
  the limits are the correction and the raggedness of laid crop.
- **Photogrammetry is a poor fit.** Two to four web photos from different
  cameras of a flat field is the worst case for structure-from-motion. What
  does work is a direct plane-to-plane match between photos, which we
  already have in `pair.py`.
- **Learned segmentation is a labelling aid, not a measurement.** Its
  boundaries are uncalibrated unless we calibrate them against truth.
- **Symmetry pooling is not wrong in itself.** Using all copies as evidence
  is the best noise reduction available. The error is tying the copies
  together *before* measuring. Fit each copy freely, then test whether they
  agree.
- **Four layers are one short.** Relations (concentric, tangent, equal,
  n-fold) need their own layer of tested claims between fitted geometry and
  the idealised design, each with a test statistic. Otherwise they are
  smuggled into either C or D.
- **Full automation is the wrong goal for the benchmark.** A small number of
  ground-truth designs must be made by hand or synthetically. That is hours,
  once, not per formation.

## 5. Components worth keeping

- Photo picking, tramline snapping, automatic tramline seeds, wheel-gauge
  scale.
- The homography solver's machinery, re-parametrised (section 8).
- `pair.py` (correcting two photos together): it becomes central.
- The shape schema, `raster.py`, and the ratio test's Monte Carlo baseline.
- The review editor, for approving and for building truth.
- The sealed holdout split, and the synthetic photo generator in the tests.
- The site, once it labels what it shows.

## 6. Components to replace

| Now | Replace with |
|---|---|
| One colour threshold | A probability map with an "unknown" class (tracks, shadow, obstruction) |
| Ring assumed round in the correction | A camera fit that states which assumptions it used and what they leave untestable |
| `round_up()` | Removed from measurement; roundness becomes a tested claim |
| Symmetry averaging before fitting | Per-copy free fit; symmetry tested afterwards; averaging only in the idealised layer |
| Circles, then paths, then polygons, in sequence | One joint fit with a penalty per extra shape |
| "Mismatch" against own map | Benchmark score against known truth, plus repeatability and two-photo agreement |
| One error figure per formation | A sampled distribution for every parameter and derived quantity |
| Analyses reading `design["shapes"]` | Analyses declaring which layer and which row of the table in 2.5 they rely on |

## 7. Four architectures compared

| | A. Patch the current pipeline | B. Layered, bottom-up | C. Global inverse rendering | D. Propose bottom-up, verify top-down |
|---|---|---|---|---|
| Idea | Keep the rules; split layers; fix analysis inputs | Probability map, contours, robust multi-shape fitting, then relations | Guess a design, render it through the camera, optimise against the photo | B's detectors propose; C's joint fit refines and measures |
| Stops contamination | yes | yes | yes | yes |
| Uncertainties | no | per shape, approximate | full, by sampling | full, by sampling |
| Uses several photos | no | awkward | naturally | naturally |
| Risk of imposing structure | high (rules remain) | low | medium (depends on the design prior) | low (free fit first) |
| Fragility | unchanged | medium | local minima without a good start | lowest |
| Competing explanations compared | no | weakly | yes | yes |
| Effort, after the benchmark | 1 to 2 weeks | 4 to 6 weeks | 6 to 10 weeks | 5 to 8 weeks |

- **A** fixes the scientific contamination quickly but leaves an instrument
  with no error bars and the same fragility.
- **B** is the external review's proposal. It is sound, but bottom-up
  fitting alone cannot combine photos well or compare whole explanations.
- **C** is the most principled, and the research survey found no existing
  tool that does it for circles, arcs and lines with uncertainties (diffvg
  and similar optimise freeform curves for appearance). It needs a good
  starting point, which is exactly what B provides.
- **D** is my recommendation.

## 8. Recommended architecture (D)

Five layers, all kept permanently:

- **A. Evidence.** Photo reference and hash, marks, camera fit with its
  samples, probability maps, masks of unknown regions, every transformation.
- **B. Measured boundaries.** Contours of the probability map in ground
  coordinates, with local width of the uncertain band. No shapes yet.
- **C. Fitted geometry.** Circles, arcs, lines, polygons (ellipses and free
  curves where needed), each with free parameters. No shape is tied to any
  other. Chosen by one objective that pays for fit and charges for each
  extra shape. Alternatives that score nearly as well are kept.
- **R. Relations.** Each candidate claim (these are concentric, these two
  touch, these six are equal, this is n-fold) with a test statistic and a
  probability, computed from layer C and its uncertainties.
- **D. Idealised design.** Built only from relations that passed, with every
  element marked observed, adjusted or inferred. This is the picture for the
  site. No analysis reads it except "what was probably intended".

Rules that make it an instrument:

1. **An assumptions ledger.** Each trace lists every assumption used (ring
   is a circle, tramlines evenly spaced, wheel gauge 1.9 m, flat ground) and
   which quantities that makes untestable.
2. **Camera fitted two ways.** Once with circles allowed to be ellipses and
   once with them round. If the data cannot tell the two apart, roundness is
   reported as unmeasurable for that photo.
3. **Uncertainty by sampling.** Draw the camera, the map threshold and the
   fit many times (GUM Supplement 1 style). Every radius, angle and ratio
   gets a distribution. Scale error then cancels in ratios automatically.
4. **Second photos used wherever they exist,** to pin the camera and to
   measure real repeatability.
5. **Form error measured, not removed.** For each ring, the deviation from
   the fitted circle round its circumference, as harmonics. The second
   harmonic (ellipse) is confounded with the camera; the third and above are
   largely not, and are the real construction signal.

Why this is better than the sequential pipeline: every shape is judged
against all the evidence at once, an extra shape must earn its place, and
competing readings can be compared on one number. The same machinery gives
the error bars.

## 9. Proposed data model (outline)

```
trace/
  evidence:   photo {url, sha256, width, height}, marks, tramlines {snapped, gauge_px},
              camera {model, parameters, samples[N], assumptions[]},
              maps {p_flat, unknown} (stored privately, hashed here),
              transforms [ordered, each reproducible]
  boundaries: contours [{points_m, band_width_m, obscured: bool}]
  fitted:     shapes [{id, type, params, covariance, residual_rms_m,
                       harmonics[], support_fraction, alternatives[]}],
              model_score, runner_up_models[]
  relations:  [{kind, members[], statistic, p_or_bayes_factor, assumes[]}]
  ideal:      shapes [{..., status: observed | adjusted | inferred, from_relations[]}]
  quality:    {px_per_m, repeatability, second_photo_agreement, tier}
  provenance: {code_version, seed, benchmark_version}
```

Each analysis states the layer it reads and the invariance it needs; the
loader refuses a trace whose quality tier does not support it.

## 10. Validation and benchmarking

Before any further development:

- **Synthetic, with exact truth** (extends the generator in the tests):
  - clean; noisy; oblique with real perspective; lens distortion; tramlines
    across the design; shadows and uneven light; partial damage; half
    resolution; two views of one design;
  - the seven asymmetry designs of section 2.1 as permanent tests, plus
    overlapping systems and deliberately imperfect builds (centre drift,
    one radius off, accumulated angle error).
- **Real, without truth:** repeatability across seeds and across small
  changes to the marks; agreement between two photos of one formation.
- **Real, with truth:** documented man-made formations with a published
  plan or ground survey. None is in the project yet; they need sourcing.
- **Holdout:** the benchmark uses synthetic designs and exploration
  formations only. The code version is frozen and recorded before any
  holdout formation is traced.

Realistic targets, by tier:

| Metric | Clean synthetic at 11 px/m | Degraded synthetic | Real photos |
|---|---|---|---|
| Shapes found (over 1 m²) | at least 99% | at least 95% | reported, not targeted |
| Shapes invented | 0 | 0 | 0 in the two-photo check |
| Radius error | 0.05 m or 0.5% | 0.10 m or 1% | two photos agree within 0.15 m or 1% |
| Angular position | 0.1 m of arc | 0.2 m of arc | two photos agree within 0.3 m of arc |
| Flattened area | 2% | 4% | two photos agree within 5% |
| Asymmetric features kept | 100% | 100% | not applicable |

Thresholds per analysis: counts and incidence need only "shapes found";
concentric ratios need the radius tier; angles and roundness need a camera
fixed by more than the ring; absolute sizes are always quoted at 10%.

## 11. Phased roadmap

| Phase | Work | Effort |
|---|---|---|
| 0. Stop the harm | Analyses read measured geometry or refuse; site labels idealised drawings; correction records into the repository; no new traces accepted; today's fixes held | 1 to 2 days |
| 1. Benchmark | Synthetic generator with camera, tramlines and defects; asymmetry suite; repeatability and two-photo scores; baseline of the current pipeline | 1 to 2 weeks |
| 2. Evidence layer | Camera fit with stated assumptions and samples; probability map with unknown class; everything stored | 1 to 2 weeks |
| 3. Fitted layer | Bottom-up proposals; joint fit with model selection; sampled uncertainties; form-error harmonics | 3 to 4 weeks |
| 4. Relations and ideal | Tested relations; idealised layer built from them; analyses rewired by invariance class | 1 to 2 weeks |
| 5. Scale out | Quality tiers; automatic refusal; then the holdout protocol | 1 week, then ongoing |

Each phase is judged on the benchmark from phase 1, not by eye.

## 12. Effort and computing cost

These are estimates, not measurements.

- **Development:** 7 to 11 weeks of working sessions in total. Your time:
  agreeing the architecture, sourcing or approving a handful of ground-truth
  designs, and spot checks.
- **Per formation now:** 1 to 2 minutes on this Mac.
- **Per formation after:** a joint fit with a few hundred samples is likely
  10 to 30 minutes of CPU. A few hundred traceable formations is days of
  laptop time, or a small cloud bill.
- **GPU:** needed only to train a small segmentation model, which this Mac
  can do. No large training set is required if synthetic renders work; that
  is unproven for crop texture.
- **Coverage:** most of the 4,162 exploration formations will not reach a
  usable tier, because of photo angle and resolution. Accuracy over volume
  means accepting a sample in the low hundreds.

## 13. Limits that will remain

- A single photo cannot separate a slightly elliptical design from a
  slightly wrong camera. Only a second photo or independent ground evidence
  can.
- Edges are physically ragged at about 0.1 to 0.3 m. Small features will
  always carry large relative errors.
- Absolute scale rests on an assumed wheel gauge (about 10%).
- Ground that is not flat distorts everything, and we cannot see relief.
- Photos are taken days after a formation is made; visitors and weather
  change it.
- The traced sample is biased toward overhead, high-contrast, ring-bounded
  designs.
- Construction-error fingerprinting needs reference formations of known
  method. Without them, recurring error patterns can be described but not
  attributed to a technique or a maker.
- No peer-reviewed measurement of crop formations with stated accuracy was
  found, so there is no external standard to compare against.

## Sources consulted

Opened and read unless marked (search result only).

- Criminisi, Reid and Zisserman 1999, "A plane measuring device":
  https://www.microsoft.com/en-us/research/publication/a-plane-measuring-device/
- Liebowitz and Zisserman 1998, "Metric rectification for perspective
  images of planes" (search result only):
  https://www.robots.ox.ac.uk/~vgg/publications/1998/Liebowitz98/liebowitz98.pdf
- COLMAP FAQ: https://colmap.github.io/faq.html
- Leroy, Cabon and Revaud 2024, MASt3R: https://arxiv.org/abs/2406.09756
- Ravi et al. 2024, SAM 2: https://arxiv.org/abs/2408.00714
- Grompone von Gioi and Randall 2017, sub-pixel Canny/Devernay:
  https://www.ipol.im/pub/art/2017/216/
- Matsuoka 2014, JPEG and target measurement accuracy:
  https://isprs-annals.copernicus.org/articles/II-5/235/2014/
- Isack and Boykov 2012, PEARL (search result only):
  https://link.springer.com/doi/10.1007/s11263-011-0474-7
- Barath and Matas 2019, Progressive-X: https://arxiv.org/abs/1906.02290
- Pătrăucean, Gurdjos and Grompone von Gioi, ELSDc:
  https://github.com/viorik/ELSDc
- Li et al. 2020, diffvg: https://people.csail.mit.edu/tzumao/diffvg/
- Evans, Hocken and Estler 1996, self-calibration and error separation:
  https://www.nist.gov/node/744211
- JCGM 101:2008, GUM Supplement 1: https://www.bipm.org/doi/10.59161/JCGM101-2008
- Peterson, "Theorems in Wheat Fields" (on Hawkins; not peer-reviewed):
  https://www.bazaarmodel.net/Onderwerpen/Theorems-in-Wheat-Fields

## Phase 0 status (2026-12-21)

Agreed by James Greig on 2026-12-21, with one change: the site keeps
showing the intended design.

| Item | Done |
|---|---|
| Analyses read measured geometry or refuse | `shapes.measured()`; `features.py` reads only that layer; shape-matching symmetry and description length left blank (`features.NOT_MEASURED`); an idealised trace without its measured layer is refused |
| Site labels its drawings | idealised traces shown as "Intended design: symmetry and exact shapes inferred from the photo", the rest as "As traced from the photo" (`trace.drawing` in the site data) |
| Correction records in the repository | `data/geometry/rectify/` (20 records, 2 two-photo corrections in `pairs/`) and `data/geometry/photo_picks.csv` (reconstructed) |
| No new traces accepted | `trace.ACCEPT_PAUSED`; rejecting still works |
| Today's fixes held | patch in `~/research/crop-circles-cache/held_patches/` |

Found while doing it:
- The photo picks were never saved either; they are reconstructed from the
  correction records and marked as such.
- Three of the twenty corrections cannot be re-run by the current code (a
  tramline mark outside the photo), and one re-runs 0.8 px away; the saved
  corrections themselves are intact.
- The measured layer is still made round before tracing. That needs the
  rebuild (phase 2), not a patch.

Still to decide: three registered tests read columns now left blank or
changed (T-A4 and T-C2 use description length; T-M1d uses tangent and
concentric counts, which now come from the measured trace). Under the
frozen rule, a test whose data cannot support it is "not run". Recording
that in the change log of docs/hypotheses.md is for James to approve.

## Phase 1 status (2026-12-21)

The benchmark with known truth is built: `src/benchmark/`, documented with
its baseline in docs/benchmark.md. Twenty synthetic designs with probes,
photographed by a simulated camera with tramlines, lens, light and visitors'
damage, are scored on the ground for the vectoriser alone (stage A) and the
whole pipeline (stage B). The baseline confirms the review's main points with
numbers:
- the measured layer keeps every planted asymmetry, and the idealised layer
  erases every one;
- a 3% out-of-round design is traced round in every run, by the vectoriser's
  rounding (stage A) and before it, by the correction's circle assumption
  (stage B);
- design lying along a tramline is removed with the wheel tracks;
- trampled damage is traced as design (about 20 m² per formation in hard
  conditions).

Phase 1 was completed on 2026-12-22 with four seeds, repeatability on the
real exploration formations, and two-photo agreement (docs/benchmark.md):
- the wheel-gauge scale jumps by up to 22% when a click changes which
  tracks it is measured on, and uncorrected lens distortion biases it by a
  further +2–3%;
- the symmetry found flips with a click in four of nine formations;
- only 9 of the 20 saved corrections can be traced again from what is
  saved;
- one formation's two photos give traces 26% apart in size.

The benchmark's last section ranks what phase 2 must fix.

## Phase 2 plan (2026-12-22)

Phase 2 builds the evidence layer. Phase 1 found scale to be the weakest
link, so the camera comes first:

1. **Tracks as evidence.** Snapping keeps each wheel track's own points,
   not just one fitted line per tramline.
2. **A camera with a lens** (`src/geometry/camera.py`): a homography plus
   one radial distortion term. It is fitted to:
   - the tracks being straight on the ground (the plumb-line method, which
     fixes the lens and assumes nothing about the design);
   - all tracks being parallel;
   - every tramline's two tracks being the same gauge apart;
   - and, as stated assumptions only: tramlines evenly spaced, and the
     outer ring a circle.
3. **Fitted two ways,** with and without the ring assumed round. Parameters
   the data cannot fix (found from the fit's Jacobian) are reported as not
   measured. With tramlines in one direction only, the ring's stretch along
   them always is, so roundness is never measured from one photo. If the
   ring assumption pulls the camera away from what the tracks say, that is
   flagged.
4. **Scale per tramline.**
   - The gauge is measured on each tramline in ground units, with its own
     uncertainty.
   - Disagreeing tramlines are flagged, not folded into a median.
   - The 1.9 m gauge is an assumption in the ledger (about 5%).
5. **Uncertainty by sampling.** Marks and track points are redrawn within
   their measured noise and everything is refitted, giving a distribution
   for the camera and the scale.
6. **Scored on the benchmark.** The camera's ground map is compared with
   the synthetic truth (scale, stretch, lens, position error over the
   formation, and whether the stated uncertainty covers the truth), against
   the current correction.

Then the probability map with an unknown class (tracks, damage, shadow,
outside the photo), and an evidence record per formation that stores all
of it.

## Phase 2 status (2026-12-22)

Items 1–6 of the plan above are built and scored. Details and numbers are
in `docs/benchmark.md` ("The camera").
- `tramlines.snap` now returns each track's points (`tracks_px`), followed
  along a curve. The snapped line and saved corrections are unchanged.
- `camera.py` fits the lens and camera from the tracks, two ways, with a
  ledger of assumptions, a list of numbers not measured, per-tramline
  gauges with outliers left out and noted, and a combined uncertainty.
- On synthetic photos, the lens is recovered and the scale bias is gone.
  On real photos with two or more tramlines, a click moves the scale at
  most 1.6%, against up to 99.6% for the current correction. With one
  tramline the scale is reported as uncertain rather than guessed.

Wired in (2026-12-22): the correction and traces use the camera, with the
lens, and photos without tramline marks get the automatic marking's
tramlines as seeds (recorded). Results are in `docs/benchmark.md` ("The
camera wired in"). Seven of the eight formations without tramline marks now run.
Pair correction refuses a lens for now. Saved corrections have not been
re-solved.

Outline fix (2026-12-22): the smoothing step no longer turns a sliver
lying along a circle into the whole circle, and no longer collapses an
outline to a shape with no area. This fixes star/hard/seed 2 and
flower/typical/seed 1, the two runs where the trace filled a standing area.
No other synthetic run changed. See `docs/benchmark.md` ("The outline fix").

Probability map (2026-12-22): `src/geometry/cropmap.py`, evidence only
(the trace does not read it). Light "field" and "local" scored on 360
synthetic runs (`docs/benchmark.md`, "The probability map"). The field map
matches the threshold and its probabilities are calibrated to about 1
point. Local light is better everywhere except hard whole-pipeline photos.
The benchmark found that the tracer's learnt colour mix widens thin
flattened features by about a pixel each side on hard photos (traces of
concentric rings and spokes up to 40% too large), and that it nearly hides
CC-2020-GB-0023.

Colour-mix fix (2026-12-22): JPEG keeps colour at half resolution, so the
learnt mix's edges are soft. The trace now lets the mix decide which crop a
pixel is and brightness place the edges, within 2 px of them
(`vectorise.place_edges`). A second bias found on the way is also fixed:
circles and outlines were fitted to points half a pixel inside the edge
(`vectorise.edge_out`). Choosing brightness for the whole formation was
tried and rejected, because it loses crop in shadow. Across stages A and B,
overlap rose in 349 of 400 runs; median radius error is now 0.07–0.29%.
See `docs/benchmark.md` ("The colour-mix fix"). Thin rings, about 0.5–0.8 m,
remain a coin toss in the circle search; that was already so.

Thin-ring split (2026-12-23): each edge point records which way the crop
changes across it, and a circle down the middle of a thin ring, which takes
points of both kinds, is fitted again as the ring's two edges
(`vectorise.two_edges`). The search no longer depends on its seed for this:
9 of 400 benchmark runs changed, overlap rising in all; thin_outer_ring is
found in 14 of 20 runs (11 before), every clean run included. See
`docs/benchmark.md` ("The thin-ring split").

Ring arcs (2026-12-23, agreed with James): a thin ring whose two edges were
found but which two circles cannot explain, because it is not round after
correction or is broken in the map, is traced as arcs of at most 15
degrees, each with radii measured on its own stretch, and left open where
the map shows a gap (`vectorise.ring_arcs`). thin_outer_ring is found in 16
of 20 runs (14 before), and CC-2021-GB-0010's second photo now traces its
outer ring. See `docs/benchmark.md` ("Ring arcs").

Not done yet:
- replacing the saved corrections in `data/geometry/rectify` (solved again
  in scratch, `docs/benchmark.md`, "Pair correction with the lens"); seven
  need better ring marks first;
- the map reading the same edges as the trace (brightness placing the
  learnt mix's edges); then the choice of light;
- features under about 4 px wide in the photo, which the learnt colour mix
  loses because JPEG keeps colour at half resolution (thin_outer_ring hard
  seeds 3 and 4; not the camera, as first written here): brightness should
  show them;
- thin curves that are not rings are still turned into metres by fitting a
  circle through their own points, which fails on a very short curve;
- low contrast per area, not only for the whole map;
- the map reading the whole design, not only the largest ring's area;
- the evidence record per formation (the map stored with its hash).

## Probability map plan (2026-12-22)

Agreed 2026-12-22: the whole-field version first, with local light scored
beside it. The map replaces "one colour threshold" in section 6. It is evidence only: the trace does not read it
until it has been scored and agreed.

**What it is.** For each pixel of the corrected image, near the formation:
- `p_flat`, the probability the crop there is flattened;
- `unknown`, a reason code where the photo cannot say:
  - outside the photo: the corrected image has no photo behind it, found
    exactly from the correction and the lens;
  - wheel track: within 0.35 m of a track found in the field, where bare
    soil hides the crop;
  - low contrast: the two crops are too alike there to tell apart, for
    example under a deep shadow.

Visitors' damage is flattened crop, and the map says so. Whether a
flattened patch belongs to the design is a question for a later layer, not
for the map.

**The model.**
- The same colour mix the tracer learns now.
- Two classes, flattened and standing. Each is a normal distribution with
  one shared spread and even odds, refined from the current threshold
  (EM, six rounds).
- With one shared spread and even odds, the 50% line falls midway between
  the two crops, which is where a pixel half of each lies. Edges are
  therefore not pushed either way.
  - Tried and rejected: a spread per class. Flattened crop varies more, so
    every edge moved outward by about a pixel: on clean star, 1.48% of
    pixels wrong against the threshold's 0.23%, all on edges, all standing
    called flattened. That is invented geometry.
  - Even odds, because the share of flattened crop is what we measure; it
    must not be assumed.

**How it is scored** (new, in `src/benchmark/`):
- Stage A, against exact truth.
- Stage B, with truth carried back through the true camera, so correction
  errors are not charged to the map.
- Measures:
  - calibration: of pixels said to be 80% flattened, are 80% flattened?
    (expected calibration error);
  - Brier score;
  - error at 50% against today's threshold, on known pixels;
  - share of true wheel tracks marked unknown;
  - share of the area marked unknown.

**First results** (prototype, stage A, hard, seeds 2 and 3; % of known
pixels wrong at 50%):

| Design | Threshold now | Map, whole-field light | Map, local light |
|---|---|---|---|
| star | 2.0 / 2.2 | 2.0 / 2.2 | 0.9 / 0.9 |
| flower | 1.7 / 2.0 | 1.7 / 2.2 | 2.8 / 3.7 |
| spokes_one_missing | 2.1 / 2.3 | 2.1 / 2.3 | 1.9 / 1.8 |
| small_disc | 1.5 / 1.6 | 1.6 / 1.6 | 1.2 / 1.0 |

- On clean photos both versions match the threshold (star 0.23%).
- Calibration error is 1–2 points for the whole-field version and 1–3.4
  for the local one.
- Wheel tracks are 99–100% covered by `unknown`, apart from tracks the
  search misses.
  - concentric_rings/hard/2: 63%. The trace falls back to tracks 0.9 m
    either side of the marked line there; the map will do the same.

**The open choice: how to model light.**
- *Local light* means each class's brightness is estimated within about
  6 m. It handles gradients and cloud shadow, which is why star improves.
- It fails where flattened crop changes brightness with the direction it
  was laid. On the flower, petals laid away from the light come out
  darker, and the local model calls them standing.
- Variants that share one light level between the classes, or take it from
  standing crop only, did not fix the flower, and gave up most of the gain
  elsewhere.
- Recommendation:
  - Ship the whole-field version first. It is never worse than today's
    threshold, and its probabilities are honest.
  - Score the local version beside it on the full benchmark.
  - The lay-direction problem probably needs texture or orientation, not
    brightness alone. That is a later step.

**Stored:** maps go to the private cache next to the corrected image, with
a hash recorded. They become part of the evidence record.
