# Phase 3 plan: the evidence record and the fitted layer

Proposed 2026-12-23. **James agreed all eight decisions below, as recommended, on
2026-12-23.** Step 0, the evidence record, is built (2026-12-25); writing real
records stays off until one check on the Mac (section 2.9). Step 1, the new
scores, is built (2026-12-25). It follows sections 6–12 of
`vectoriser-review-2026-12.md`.

## The plan in one page

**What is proposed**

1. *An evidence record for each formation.* One permanent file holding
   everything needed to make a result again and check it: which photo, the
   marks, how the camera was worked out, what was assumed, and what could not be
   measured. Records are added, never overwritten.
2. *A new way of turning edges into shapes (phase 3).* Today's tracer adds
   shapes one after another, and some steps quietly tidy the result. The new one
   first records the edges the photo shows. It then finds the set of circles,
   arcs, lines and free curves that explains all of them together. Each shape is
   free of the others, and every number has an honest margin of error.

**Why**

Today's *measured* layer still tidies. I ran its code on a ring whose hole was
25 cm off centre. It came back as a ring with one shared centre, so the fact we
would want to study was gone. It also gives no margin of error for a shape.

**What it will tell us**

- Sizes relative to each other, positions and angles, with margins of error.
- How far each edge departs from a true circle or line, and where.
- What was flattened but not explained, and what the photo could not show.

**What it will not tell us**

- Whether the outer ring is truly round. One photo cannot separate an oval ring
  from a tilted view. It can show that one ring is more oval than another.
- Exact size in metres. That rests on an assumed tractor wheel spacing, so sizes
  stay quoted at 10%. Ratios do not depend on it.
- Whether a flattened patch is design or damage, or what the maker intended.

**Decisions (all agreed as recommended)**

| | Question | Recommendation, agreed |
|---|---|---|
| 1 | Keep evidence records for good, adding a new one each time a photo is solved again? | Yes. Numbers in the repository; photos, corrected images and maps in the private cache, identified by hash. |
| 2 | Put the measured edges (numbers, not pictures) in the repository? | Yes, about 35–70 KB a formation. Without them nobody can check the shapes. |
| 3 | Which approach, and what are shapes fitted to? | Approach B of the three in section 2.8: fit to the measured edges, which are found with the probability map and then placed using the photo itself. |
| 4 | May the design's shapes adjust the camera? | No. Camera first, from tramlines and the outer ring only. In my test, fitting both together hid real ovalness. |
| 5 | How are shapes chosen? | Every shape pays the same price per number it needs. No credit for symmetry, shared centres or equal sizes. Near ties are kept and shown. |
| 6 | What happens to damage? | Keep it, labelled "flattened, origin unknown". The software does not judge. |
| 7 | How cautious should the margins be? | Slightly too wide rather than too narrow. No new sizes in metres are published until the wheel-track fault below is fixed. |
| 8 | Are the pass marks and stop rules in section 2.7 right? | Yes, fixed before building starts. Today's tracer stays until the new one passes, and the site's drawings do not change in this phase. |

---

**How to read the numbers.** [M] = I measured it for this plan, on synthetic
photos only, with throwaway code that is not in the repository. [D] = from the
project's documents or benchmark files. [E] = my estimate. Nothing here has been
tried on a real photo. Synthetic edges are sharp; real ones are ragged.

## Part 1. The evidence record

### 1.1 What is stored

| Item | Today | To add |
|---|---|---|
| Photo | address, file hash, size | hash of the decoded pixels (two JPEG readers can differ slightly) |
| Marks | positions | who or what made each mark and when; "unknown" for old ones |
| Outer ring's edge | points, share seen, how far off the marks were | settings and version |
| Tramlines | lines, spacing, checks | the wheel-track points themselves, which are dropped before saving |
| Camera | rounded summary, assumptions, list of what was not measured | both fits (ring assumed round; tracks only) in full: parameters, covariance, 200 draws, and the refits leaving one tramline out |
| Correction | the transform and lens | hash of the corrected image; the ordered list of steps |
| Map | nothing: hash, version and settings are only printed | hash, version, settings, light mode, colour-mix weights, share unknown by reason |
| Measured edges | nothing | see 2.1; a separate file, named by hash |
| Not measured | scattered, or only in notes | one list: item, reason, effect (for example "stretch along the tramlines: one direction only; absolute roundness untestable") |
| How it was made | date only | code commit, package versions, every setting, random seeds |

The 20 saved corrections predate the new camera. They have none of its results,
no ring edge and no lens [M, by reading them].

### 1.2 Format, size and place

- **Format.** Plain JSON for the record. Compressed JSON for the edges.
- **Names.** `data/geometry/evidence/<formation>/<date>-<hash>.json`, with the
  edges beside it. The hash is of the content, so any change shows.
- **Size** [M, synthetic]. Record 40–60 KB; edges 33–67 KB compressed. For 300
  formations that is roughly 20–40 MB [E]; `data/` is 44 MB now.

| Repository | Private cache (backed up) |
|---|---|
| records, edges, fitted shapes, decision logs | photo, corrected image (about 0.3 MB), map (0.7–1.5 MB), any picture made from them |

### 1.3 When something is solved again

- A new record is added. It names the one it replaces and says why. Nothing is
  edited or deleted.
- An append-only list, `evidence/index.csv`, says which record is current. Your
  accept and reject decisions go in a second append-only list, not in the record.
- Every trace names the evidence record it read, so an old trace still leads to
  its own evidence.
- The 20 saved corrections stay as they are, marked "legacy". They are not
  filled in afterwards with guesses.
- No records are made for holdout formations until the code is frozen.

### 1.4 How someone checks a result

1. *Same software versions:* every hash matches exactly.
2. *Other versions or another computer:* the numbers agree within a stated
   tolerance (proposed: 0.05 px for edges, one tenth of the stated error for
   shapes).

One obstacle: `rectify.py` reads and corrects photos with `sips`, which exists
only on a Mac. It must move to OpenCV, or no one else can remake the image.

## Part 2. Phase 3, the fitted layer

### 2.1 What shapes are fitted to

**Recommended: the measured edges.** The map finds them, because it knows what is
flattened, what is unknown and what is only light. The photo then places each
one: the position is where brightness is halfway between the crop just inside and
just outside, at that spot. Both positions are stored, in photo pixels, with
their spread and any stretch not seen.

*Test 1: which source gives the best radii?* [M] Correct list of shapes given,
all fitted at once; typical error with overall size taken out.

| Fitted to | Typical photos (32 radii) | Hard photos (45 radii) | Time per fit |
|---|---|---|---|
| Map's edges | 3.9 mm | 13.7 mm | 1.2–1.5 s |
| Whole map | 3.5 mm | 11.1 mm | 8–13 s |
| Whole photo | 2.3 mm | 99.7 mm: one ring ran 0.66 m astray | 8–13 s |

The photo is sharpest but can run away. The edges are quick, and the leftovers
can be seen and checked.

*Test 2: are the edges in the right place?* [M] 4 m discs that are truly round,
39 in each condition. Crop laid in a swirl catches the light unevenly, and the
map then reads a round disc as oval. Placing the edge from the photo nearly
cures it.

| False ovalness | Map's edge | Placed in the photo |
|---|---|---|
| Typical, middle value (largest) | 26 mm (37) | 4 mm (9) |
| Hard, middle value (largest) | 87 mm (150) | 9 mm (96) |

Planted departures of 5–20 cm were still read within 2 cm. This test started
from the correct disc positions, and two of the 39 hard discs still failed.

### 2.2 Proposing, fitting, accepting

1. **Camera first.** It is fixed from the tramlines and outer ring, then never
   touched by the design.
   - *Test 3* [M], 12 simulated cameras: outer ring round, inner ring built 3%
     oval. Camera first read 0.0% and 3.0%. Camera and shapes together read 0.6%
     and 2.4%: the fit bent the camera to make the inner ring rounder.
   - This narrows the agreed phrase "a joint fit through the camera". Shapes are
     fitted jointly and compared in photo pixels through the camera, but do not
     alter it.
   - If the outer ring is itself oval, the camera hides that and gives the inner
     rings the opposite ovalness. Only the difference is measured. The record
     says so, and both camera fits are reported.
2. **Propose.** Today's detectors suggest shapes from the edges. A proposal has
   no standing: it only gives the fit somewhere to start.
3. **Fit all together.** The basic element is one *edge*: circle, arc, line or
   free curve, each with its own numbers. A "ring" is two edges with two centres.
   A path has a width at each end.
4. **Change the list.** Try adding, removing, splitting, merging, or changing the
   kind of an element. Refit, and keep the change if the score improves (2.4).
5. **Report** each candidate as *accepted*, *undecided* or *rejected*, with its
   score. Undecided ones are listed, never dropped.

A straight path crossing a faint or hidden stretch is offered as one line and as
two. The stretch not seen is recorded either way.

### 2.3 Margins of error

Each number's error combines five sources:

| Source | How it is carried |
|---|---|
| Scatter along the edge | Neighbouring edge points err together, so they count as about a tenth as many |
| Edge placement | a floor of 0.05 px, plus the gap between map and photo positions |
| Camera | 200 stored draws, each carried through the fit: about 6 s in all [M] |
| Choice of shapes | the spread across near-tied readings |
| Wheel spacing | metres only; cancels in ratios |

*Test 4: how often the truth lies within the stated two-sigma margin* (it should
be about 95%) [M]. The settings came from 26 scenes. The last column is five hard
cameras not used to set them (45 radii).

| Method | Typical | Hard | Hard, unseen |
|---|---|---|---|
| Ratios: points treated as independent | 45% | 44% | 20% |
| Ratios: neighbours linked, plus floor | 100% | 97% | 98% |
| Metres: camera's error as stated now | 100% | 61% | 73% |
| Metres: plus a 0.10 px wheel-spacing floor | 100% | 98% | 100% |

*Test 5: why hard photos read small* [M]. On ten hard cameras the size was
typically 0.55% small, and small in nine of the ten. Given the exact wheel-track
positions, the same camera fit was about 0.03% small. So the lean comes from
where `wheeltracks.py` places the tracks, not from the camera fit. It should be
fixed there. Until then the floor covers it. Ratios are not affected.

### 2.4 Choosing the number and kind of shapes

- **Score** = how much better the map and edges are explained, minus a price for
  each free number. The price is set from the photo itself: the same search is
  run on the field around the formation, where there is no design. A shape must
  beat what chance produces there.
- **Never used:** symmetry, shared centres, equal radii, even spacing, round
  numbers, or whether other shapes were found nearby.
- **A leaning that remains.** A circle needs fewer numbers than an oval, so any
  price slightly favours the simple shape when evidence is thin. Two guards: the
  measured departure from round or straight is always reported, whatever the
  label; and phase 4 must test those measurements, never the label.
- **Near ties** are kept as alternative readings.

*Test 6* [M], 36 scenes. On typical photos the weakest true shape scored +3,312,
and no chance patch scored above zero. On hard photos chance patches reached
+573, and 4 of 155 true shapes fell below that. All four were thin spokes laid
away from the light: visible in the photo, lost by the map. So thin features need
a second look in the photo, and "undecided" must be a real answer.

### 2.5 Damage, unknown areas and imperfection

- Visitors' damage scored 5,700–8,800, as strongly as design [M]. The photo
  cannot tell them apart, so damage is kept as free outlines, "flattened, origin
  unknown".
- Every square metre is one of: explained, flattened but unexplained, standing
  where a shape says flattened, or unknown. All four are stored as areas.
- Crop hidden under wheel tracks is "unknown". It is no longer filled in.
- For every edge: the departure along its length, its 2- to 6-fold waves with
  errors, and the share seen. Two-fold (oval) is always marked as mixed with the
  camera. Nothing is replaced by the fitted shape.
- Hard-photo discs may be called "not round" only beyond an allowance measured on
  the benchmark. With today's map edge, 12 of 18 truly round edges were wrongly
  called not round, even with the neighbour correction [M].

### 2.6 What happens to today's steps

| Step (in `vectorise.py`) | Fate | Reason |
|---|---|---|
| `find_circles`, `two_edges`, `thin_ring_pairs`, `ring_arcs`, `small_discs`, `large_discs` | Kept as proposers | suggest only |
| `thin_paths`, `thin_curves`, `standing_walls`, `outline_edges` | Kept as proposers | paths gain a width at each end |
| `concentric_edges` | Retired | looks harder around centres already found, so favours concentric designs |
| `paint_circles`, `choose_circles` | Retired | replaced by the score |
| `_rings` | Retired; pairing becomes a phase 4 claim | averages two centres within 0.3 m |
| `round_up` | Retired | makes the outer ring round |
| `smooth`, with `construct.find_elements` | Split: outlines become free curves; shared lines and circles move to phase 4 | can put separate edges on one line or circle [by reading; not shown in a test] |
| `extend_ends`, `join_corners` | Retired; joins become phase 4 claims | add length not seen, up to 2–2.5 m |
| `clean`, `leftover_pieces` | Retired; everything is listed as unexplained | drop small pieces |
| `remove_tracks` | Retired | fills in crop hidden by wheel tracks; it becomes unknown |
| `find_tracks`, `threshold`, `colour_image` | Moved to `cropmap.py`, unchanged | the map still uses them |
| `place_edges`, `edge_out` | Retired | 2.1 places the edges |
| `symmetry_centre`, `choose_symmetry`, `symmetrise`, `symmetrise_bands`, `replicate`, `exact_symmetry`, `exact_arcs`, `drop_straight` | Moved to phase 4 and the idealised drawing | they impose or tidy |
| `disagreement` | Retired | the tracer marking its own work |
| `trace.py` set-up (scale, centre, tramline layer) | Kept, reading the evidence record | |

Nothing is removed until the new layer passes. The idealised drawing keeps using
today's code until phase 4 replaces it.

### 2.7 Pass marks and stop rules

Settings are tuned on seeds 1–10 only. The final score is run once, on seeds
101–108. "Today" is the whole pipeline's measured layer, 76 runs per condition,
without the pictogram (`field-B-2026-12-23.csv`) [D]. The pictogram is scored
too, but on its own.

| Measure | Today: typical / hard | Pass: clean and typical | Pass: hard |
|---|---|---|---|
| True shapes found | 99.8% / 96.6% | 99.8% | 97% |
| Missed shapes listed as undecided or in an unknown area | not recorded | all | all |
| Invented area | 0 / 0.12 m² | 0 | no more than today |
| Middle radius error | 0.05% / 0.28% | no worse | no worse |
| Radii within tolerance | not recorded | 95% within 0.05 m or 0.5% | 95% within 0.10 m or 1% |
| Truth within the two-sigma margin (radii, centres, angles, ratios, metres, each on its own) | no margins given | at least 93% | at least 93% |
| Margins not padded: stated error against real error | – | at most 2.5 times | at most 2.5 times |
| Planted departures of 5–20 cm recovered | not recorded | within 2 cm | within 4 cm |
| Truly round edges called not round | not recorded | at most 5% | at most 5% |
| Size in metres, middle lean | −0.07% / −0.57% | within 0.2% | within 0.2% (needs the track fix) |

**Change to the marks, 2026-12-27: short arcs.** James decided that from step 5
on, short arcs are judged by how close the drawn edge lies to the true edge, not
by radius. Whole circles keep the radius marks above.

- *Short arc*: a true circular edge that the design draws for less than half a
  circle (under 180 degrees). The design's own angle counts, not how much of the
  edge the photo shows or how a tracer drew it, so a circle partly hidden is still a
  circle. An arc of 180 degrees or more keeps the radius mark, with the circles.
- *Why half a circle*: a shorter arc holds no full width of its circle, so its
  radius has to be worked out from how much it bends. A small error in the edge
  then becomes a large one in the radius: about 2 times at 120 degrees and 17
  times at 40. The arcs in the test designs run from 40 to 119 degrees, so all of
  them are short, and none is near the limit.
- *Distance*: the root mean square distance on the ground between the drawn edge
  and the true one, along what can be seen of the true edge (`apart` in
  `src/benchmark/fit_bench.py`, on the step 4 and 5 branches).

| Short arcs | Pass: clean and typical | Pass: hard |
|---|---|---|
| Middle distance, over the arcs both tracers found | no worse than today | no worse than today |
| Arcs found that lie close enough | 95% within 0.05 m | 95% within 0.10 m |

Both must pass, for each kind of photo on its own. "Today" is today's tracer on
the same photos and the same machine. An arc not found counts against "True shapes
found", as a circle does. Edges planted as not truly round stay under "Planted
departures". The two figures are the plan's own radius marks carried over to
distance, without the allowance of 0.5% or 1% of the radius; none was chosen from
a result.

The short arcs' radius error, today's beside it, is still reported in every table,
marked "not a mark". The middle radius mark is then taken over whole circles and
arcs of 180 degrees or more.

*What stays as it was.* Step 4's middle radius error on clean photos, 0.031%
against today's 0.015%, stays a miss.

*What was known when this was written.* Step 5 had already been scored once, on
seeds 9 and 10 (2026-12-26), with short arcs under the old radius mark. The writer
had not opened its result tables, but knew its headline figures from project notes,
among them that on clean photos the arcs' middle distance was 2.0 mm, the same as
today's. So this rule is fixed in advance only for photos not yet scored. Seeds 9 and
10 read again under it can be reported, but not counted as a check.

Also:
- **Neutrality.** Pairs of designs alike but for one flaw: centres 10–30 cm
  apart, one radius 2–5% off, one spoke missing or turned, an edge made oval. The
  neat and the flawed one must be found equally often (within 2 points), and the
  flaw recovered within its margin at least 95% of the time.
- **Same answer** whatever the random seed.
- **Time:** at most 10 minutes a formation on one core [E; the documents allow
  10–30].
- **Real exploration photos:** nudged marks and second photos agree no worse than
  today.

**Stop or change course if:**
- any neutrality test fails after one attempt to fix it: stop and come back to
  you;
- the truth lies within the margins less than 85% of the time after step 6:
  publish no margins, and rethink;
- the size lean is not fixed: ratios only, no metres;
- fewer than 95% of shapes are found on hard photos after step 5: fall back to
  alternative A;
- real edges prove so ragged that map and photo positions differ by more than
  their stated errors on most exploration photos: stop before step 4.

### 2.8 Alternatives

| | What it is | Cost | For and against |
|---|---|---|---|
| A. Mend today's tracer | Take out the steps that tidy; add margins afterwards | Least: steps 0–2 and 6 below, plus the removals | Quick. Shapes are still chosen one at a time in a fixed order, so competing readings are never compared and the margins miss that |
| **B. Edges, then a joint fit (recommended)** | This plan | All steps below; 3–4 weeks in the review [D] | Checkable at each stage; fast fits. Depends on edge quality, hence the second look in the photo |
| C. Fit a drawn picture to the photo itself | Model crop, light and lay; adjust until it matches | Most: B's search plus a model of light and lay; fits 6–8 times slower [M] | Sharpest on typical photos; one bad failure in five hard scenes; relies most on assumptions about light |

B can move towards C later, because it already reads the photo at each edge. A is
B's fallback, and shares its first steps.

### 2.9 Build order

New files are in `src/geometry/` unless shown. Each step brings its own tests.

| Step | What it gives on its own | Files | Can run beside |
|---|---|---|---|
| ✓ 0. Evidence record (built 2026-12-25) | Results can be remade and checked; no Mac-only step | new `evidence.py`; `rectify.py`, `rectify_page.html`, `cropmap.py` (settings out) | 1, T |
| ✓ 1. New scores (built 2026-12-25) | Today's tracer marked on neutrality, margins, planted flaws and empty fields. Also corrects the test pictures, which draw shapes 7–30 mm too large [M] | `src/benchmark/`: `designs.py`, `render.py`, `score.py`, new `twins.py` | 0, 2, T |
| 2. Measured edges | A useful record without any shapes | new `boundaries.py` | 1, T; after 0's file format is fixed |
| T. Wheel-track placement | Removes the size lean | `wheeltracks.py`, `track_bench.py` | everything |
| 3. Proposers | Today's detectors, able only to suggest | new `propose.py`; `vectorise.py` read, not changed | 4 |
| 4. Joint fit, shapes given | Accurate numbers for a known list of shapes | new `fit.py` | 3 |
| 5. Choosing shapes | The new layer's first full traces | new `choose.py` | – |
| 6. Margins | Margins for every number | new `uncertainty.py` | 7 |
| 7. Leftovers and imperfection | Every square metre accounted for; departures from round | new `leftover.py` | 6 |
| 8. Side by side, then switch | Final score, your decision, then removals | `run.py`, `trace.py`, `vectorise.py`, `docs/benchmark.md` | – |

Step 1's baseline is in `benchmark.md`, "Corrected pictures and new scores". The
"Today" column in 2.7 was measured on the oversized pictures; read "no worse than
today" against that baseline.

Come back to you after steps 2, 5 and 8. `cropmap.py`, `wheeltracks.py`,
`rectify.py` and `vectorise.py` are being changed by other sessions, so steps 0, T
and 8 must be timed with them.

**Step 0 as built.** `src/geometry/evidence.py`; the format is in
[data-model.md](data-model.md), "Evidence records". What differs from the text
above, or is still open:

- **Off until checked.** `sips` runs only on a Mac, so its images could not be
  compared with OpenCV's where this was built. `rectify.py compare` does it. Until
  then a Mac keeps using `sips`, and no real record is written
  (`evidence.PAUSED`).
- **Size** [M, synthetic]. 87, 90 and 118 KB on three photos, before a map is
  added; 1.2 says 40–60 KB. The draws are 47–49 KB of it, and the wheel tracks'
  points 12–38 KB. For 300 formations that is about 25–35 MB [E], edges not counted.
- **Time** [M, synthetic]. The 200 draws take about a minute a photo on a cloud
  machine. Today's correction uses 30, and still does while records are off.
- **Two photos together.** Records cover one photo. `pair.py`'s corrections have
  none yet.

### 2.10 What I have not settled

- Real, ragged edges. Step 2 must look at exploration photos before step 4.
- How long the full search takes. I timed single fits, not the search.
- Whether the thin spokes the map loses are better mended in the map or by the
  second look. The second look is planned either way.
- The price per number (2.4) is a method, not yet a tested value.
