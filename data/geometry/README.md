# Geometry

Which photo to trace for each formation, its perspective correction, and the traced geometry.

## photo_candidates.csv

Rebuilt by `python3 src/geometry/pick.py rank` from the photos fetched so far
(`src/ingest/photo_fetch.py`), so it grows as the fetch goes on. Up to 12
candidates per formation and role, best first. Only URLs and scores: the
photos stay in the private cache.

| Column | Meaning |
|---|---|
| `role` | `photo` (to trace) or `diagram` (a drawing, kept as a reference only) |
| `rank` | 1 is the best candidate in its role |
| `kind` | `overhead`, `drone`, `photo` (no evidence either way), `oblique`, `ground`, or `diagram` |
| `width`, `height` | pixels |
| `score` | higher is better for tracing; see `score()` in `src/geometry/pick.py` |
| `why` | the evidence behind the score |

## photo_picks.csv

A person's decisions from `python3 src/geometry/pick.py review`, appended;
the latest row per formation counts. The first twenty rows were
reconstructed on 2026-12-21 from the correction records: the photos were
picked by tracing scripts and the picks never saved, and each such row's
note says so.

| Column | Meaning |
|---|---|
| `verdict` | `picked`, or `none_usable` (no photo good enough to trace) |
| `photo_url` | the photo to trace |
| `diagram_url` | an optional drawing to check the tracing against |
| `note`, `reviewed_at` | free note; UTC time of the decision |

Review shows exploration formations only. `--holdout` adds the holdout:
looking at holdout designs before the confirmatory tests run weakens the
seal (docs/analysis.md).

## rectify/<formation id>.json

The perspective correction of the picked photo, from
`python3 src/geometry/rectify.py mark`. Only numbers: the corrected image
stays in the private cache.

| Field | Meaning |
|---|---|
| `photo_url`, `photo_sha256`, `photo_size` | the photo corrected, and its size in pixels |
| `marks.circles` | points clicked around each circle's edge, in photo pixels |
| `marks.tramlines` | sets of lines as clicked, each two points, parallel on the ground (rough clicks: they are snapped) |
| `marks.even` | per tramline set: true if its lines are the field's tramlines, evenly spaced on the ground (a missing one counts as a double gap) |
| `marks.extent` | optional: an outline drawn round the whole design, in photo pixels, where parts of it lie outside its main ring. It only tells the tracer where to look; the correction does not use it |
| `result.snapped` | per set, per line: the line snapped to the middle of its wheel-track pair (`line`, across the field), `source` (`marked`, or `found` by searching the field from a marked one), `ok` (false: not snapped, with `why`), and the snap's figures: `moved_px`, `turned_deg`, `half_width_px`, `channel` and `sign` the tracks showed in, `contrast`, `significance` (against the channel's own texture), `support` and `rms_px` per track |
| `result.tramlines`, `result.tramline_even` | the tramline sets the correction used (photo pixels), after the agreement check, and which are evenly spaced |
| `result.tramline_check` | `status` (`agree`, `fixed`: lines dropped or even spacing set aside, `partly used`: a set set aside, `disagree`), `steps` taken, the marking noise assumed for circles and per tramline set (px), the tolerances, how far out of round the circles were left against fitted alone, and the lines `used` |
| `result.H` | 3 x 3 matrix: photo pixels -> pixels of the corrected image |
| `result.out_size` | the corrected image's width and height |
| `result.projective` | `full`, `partial` or `none` (stretch only): how much of the perspective the marks fix |
| `result.before`, `result.after` | how far each circle is out of round (% of radius), each tramline set off parallel (degrees) and, for evenly spaced sets, its worst gap off the even spacing (%) |
| `result.spacing` | per evenly spaced set: the lines' order across the field and how many spacings each gap spans |
| `result.noise_px` | marking noise left over, in photo pixels |
| `result.distance_error_pct` | likely largest error in a distance across the design (cautious; sloping ground not counted) |
| `status` | `solved`, then `accepted` or `rejected` by a person; `note` says why |

Sixteen records were replaced on 2026-12-25; see "Re-traces of 2026-12-25"
below. What follows is about the twenty as first saved (2026-12-21): they are
those every draft in `drafts/` was traced from, matched by homography; until
then they existed only in a temporary folder. Each photo is in the private cache with the same sha256.
Re-solved from their marks with the code of 2026-12-21: fifteen give the
same correction (to 0.8 px, all but one to 0.02 px); three
(CC-2021-GB-0001, CC-2021-GB-0014, CC-2021-GB-0015) are refused because a
tramline mark runs outside the photo; two were corrected from two photos
together and are in `pairs/`.

## rectify/pairs/<formation id>.json

A correction made from two photos together (`src/geometry/pair.py`):
`second` is the second photo's own record (as above), `joint` the joint
solution; `joint.h_out1` is the `result.H` of `rectify/<formation id>.json`.

The scale in metres is the next step.

## drafts/<formation id>.json

What `python3 src/geometry/trace.py trace <id>` made from an accepted
perspective correction, before a person has checked it.

| Field | Meaning |
|---|---|
| `status` | `draft`, `accepted` or `rejected` |
| `note`, `traced_at`, `reviewed_at` | the reviewer's note and the times |
| `review` | from the review editor: `seconds` of active review in all, `sessions` (saves), `edits` counted by kind (`added`, `deleted`, `moved`, `changed`, `snapped`, `segmented`), `saved_at` |
| `work` | how to map the design back onto the corrected image: `px_per_m` (8), `scale_from_corrected`, `centre_px` (the outermost ring's centre), `round_affine` (when the vectoriser made the outer ring round: corrected px to rounded px, undone last; metres are in the rounded frame), `h_out` (photo to corrected image) and the image's place in the private cache; also `method` (`mask` or `lines`), and from the vectoriser `vectorise` (how far out of round, tramlines whose tracks were not found, circles kept, construction lines and circles found, shared lines and arcs, median edge rms, `disagree_pct`: how much of the disc the shapes and the flattened-crop map disagree on), `construction` (the construction lines, each by the stretch its edges cover, and circles, in metres, with `used_m` and `rms_m`) and `lines_tracer_shapes` |
| `design` | the vector, in the format in docs/analysis.md, with the tramlines in their own layer |

The website shows each trace with status `draft` whose formation has no accepted
trace, marked as a new draft with its `note` as its known faults
(`src/publish/build.py`; at James's word of 2026-12-30, so that he can look at new
drawings there). A draft never enters the index, its counts or any test. To take one
off the site, set its status to `rejected`.

The first ten came from a trial on 2026-12-30: photos chosen by eye before any was
traced, corrected and traced by main 05eeecd. In CC-2020-GB-0009, CC-2020-GB-0020,
CC-2020-GB-0030 and CC-2023-GB-0003 whole parts are missing because the tracer reads
nothing outside the outermost marked ring. Their corrections were not reviewed by a
person and are kept in the private cache only (`trial_2026-12-30_ten`).

Those four were traced again the same day with an extent marked round the whole
design (`docs/notes/outside-ring-2026-12.md`), on the same corrections, and their
drafts replaced.

The drafts of CC-2020-GB-0009 and CC-2021-GB-0009 were then corrected and traced again
with the tractor tracks found by version 2 of the finder
(`docs/notes/missed-tracks-2026-12.md`): their main rings went from 61.7 to 54.2 m and
from 70.2 to 64.8 m across.

The drafts of CC-2020-GB-0009, CC-2020-GB-0030, CC-2021-GB-0009 and CC-2023-GB-0003 were
corrected and traced again on 2026-12-31 by main 631baed, which draws bending paths as curves
(`docs/notes/keep-curves-2026-12.md`) and states wider size errors
(`docs/notes/sure-sizes-2026-12.md`). The petals of CC-2020-GB-0030 are now curves; the tidied
drawings of the two numbered 0009 look the same, and CC-2023-GB-0003 is no better overall.
No main ring changed by more than 0.1%.

Nine more were added on 2026-12-31, from overhead photos of 600 to 799 px on the shorter side, chosen by eye before any was
traced (`docs/notes/small-photos-2026-12.md`), and traced by main 4ec7b14: CC-2013-GB-0029, CC-2015-GB-0008, CC-2017-GB-0006,
CC-2023-GB-0013, CC-2023-GB-0023, CC-2024-GB-0006, CC-2024-GB-0007, CC-2026-GB-0009 (with an extent marked) and CC-2026-GB-0013.
Their corrections were not reviewed by a person and are kept in the private cache only (`trial_2026-12-31_small`).

The drafts of CC-2020-GB-0009, CC-2020-GB-0011 and CC-2023-GB-0019 were traced again on 2026-12-31 by main
207b067, on the same corrections. It leaves out standing pieces that are only a shade in flattened crop
(`docs/notes/wobbly-outlines-2026-12.md`): two, two and three false patches went and nothing else changed.

The drafts of CC-2023-GB-0023, CC-2024-GB-0007 and CC-2021-GB-0009 were traced again the same day on the same corrections, with a tidying that
keeps parts it used to drop (`docs/notes/kept-parts-2026-12.md`): a small ring, six thin paths and the end of one spiral arm came back. Their
measured layers and sizes are the same.

Fourteen more were added on 2026-12-31, traced by main b90a487 from overhead photos of 600 px or more, chosen by eye before any was
traced (`docs/notes/second-batch-2026-12.md`): CC-1995-GB-0130, CC-2012-GB-0039, CC-2013-GB-0014, CC-2015-GB-0013,
CC-2015-GB-0021, CC-2015-GB-0025, CC-2016-GB-0038, CC-2018-GB-0007 and CC-2023-GB-0008 (both with an extent marked),
CC-2019-GB-0005, CC-2019-GB-0009, CC-2019-GB-0018, CC-2020-GB-0003 and CC-2025-GB-0002.
Their corrections were not reviewed by a person and are kept in the private cache only (`trial_2026-12-31_batch2`).

Four more were added that day, corrected from a circle inside the design with an extent marked round the whole (same note, "Four more"), and traced by main
2af5f10: CC-2020-GB-0035, CC-2022-GB-0013, CC-2022-GB-0014 (measured layer only) and CC-2025-XX-0001. Their corrections are kept in the private cache only
(`trial_2026-12-31_sixteen`).

CC-2026-GB-0012, not usable in the second batch, was added on 2027-01-01 from the same correction, by a tracer that evens out light changing across the
field (`docs/notes/light-on-laid-crop-2026-12.md`).

Five more were added on 2027-01-01, corrected from a circle inside the design (`docs/notes/second-batch-2026-12.md`, "Five more") and traced by main 828187c:
CC-2018-GB-0030, CC-2023-GB-0017, CC-2024-GB-0004, CC-2024-GB-0008 (measured layer only) and CC-2026-GB-0008. Their corrections are kept in the private cache only
(`trial_2027-01-01_inner`).

CC-2016-GB-0009 (measured layer only) was added on 2027-01-02, once the finder could use the tractor tracks marked on it (`docs/notes/refused-tracks-2027-01.md`), traced by main
6e21f2d. Its correction is kept in the private cache only (`trial_2027-01-02_two`).

CC-1996-GB-0001 and CC-2020-GB-0037, not usable in the second batch, were added the same day from the same corrections, by a tracer that tells dull flattened crop from standing
where flattened crop shines unevenly (`docs/notes/uneven-shine-2027-01.md`).
The drafts of CC-2012-GB-0039, CC-2015-GB-0025 and CC-2023-GB-0008 were traced again by it, on the same corrections, and replaced at James's word.

## <formation id>.json

An accepted trace: the `design` of its draft, with `source.reviewed` true
(and, when it went through the review editor, `source.edited_in` if anything
was changed and `source.review_seconds`).
This is what the exploration analyses read; nothing else goes here.
An idealised trace (with an `idealised` record) has symmetry, shared radii
and exact copies inferred into its `shapes`: that is the intended design,
which the site shows. `measured.shapes` is the trace before that, and is
the only layer the analyses read (`shapes.measured`,
docs/vectoriser-review-2026-12.md).

Accepting is paused (`trace.ACCEPT_PAUSED`) while the vectoriser is rebuilt:
no trace is added or replaced until there is a benchmark to judge it by. James
made exceptions on 2026-12-25, 2026-12-27, 2026-12-28 and 2026-12-29 (next four sections).

## Re-traces of 2026-12-25

Eighteen formations were traced again, with the tracer at `398eae9`, on
corrections worked out on 2026-12-24 (camera fitted to the wheel tracks, the
ring's edge found in the photo). James saw each beside its saved trace and had
eleven replaced, corrections and traces together:

- CC-2020-GB-0007, CC-2020-GB-0014
- CC-2021-GB-0004, CC-2021-GB-0007, CC-2021-GB-0010 (joint, so its record in
  `rectify/pairs/` too), CC-2021-GB-0014, CC-2021-GB-0015, CC-2021-GB-0021
- CC-2022-GB-0004, CC-2022-GB-0012
- CC-2023-XX-0002, whose earlier trace had been rejected

The clicked marks are unchanged, except that in CC-2021-GB-0014 and
CC-2021-GB-0015 the tramline marks that ran outside the photo are cut off at
its edge.

Seven were held back at first: in CC-2020-GB-0005, CC-2020-GB-0021,
CC-2020-GB-0024, CC-2021-GB-0017 and CC-2022-GB-0011 the new idealised layer
lost or merged parts, or fitted worse; CC-2022-GB-0007 and CC-2023-GB-0005 were
not good enough. CC-2020-GB-0023 and CC-2021-GB-0001
were not traced again then, as their corrections needed a closer look.

CC-2020-GB-0007's trace was replaced twice more that day, on the same
correction, as the idealised layer had lost the thin ring round the centre disc
(docs/benchmark.md, "Parts lost by the tidying"): with the tracer at `9bf5bab`
the ring came back with 12 straight sides, and with the tracer at `c203eaa` its
inner edge is round. The measured layer is unchanged.

Three of the seven were replaced later that day, corrections and traces
together, once the tracer kept those parts; James saw each beside its saved
trace. They are traced with the tracer at `c203eaa`:

- CC-2020-GB-0005 (joint, so its record in `rectify/pairs/` too): the idealised
  layer fits the crop map no better than the old one (0.652 against 0.659), the
  measured layer does (0.766 against 0.650); two of its twelve half-discs are
  misshapen
- CC-2020-GB-0021: three of its six curves are copied round from the three the
  photo gave; the short thin lines near the crescents are missing
- CC-2021-GB-0017: four of its eight linking arcs are missing

CC-2020-GB-0024 followed the same day, once the tracer drew its second ring
round (`round_outline`; docs/benchmark.md, "Parts lost by the tidying"). James
saw it beside the photo and its rejected draft, and had it accepted with its
correction. It fits the crop map better than that draft (measured layer 0.879
against 0.793, idealised layer 0.846 against 0.793). The thin lines from the
petals' round tips to the ring are missing, and the tips have corners. Its
outer ring is 72.8 m across, give or take 10%, by the wheel tracks. That does
not agree with Crop Decoder's 200 ft (61 m), a round figure of unknown source.
At this scale the tramlines are about 19 m apart; at 61 m they would be 16 m.

CC-2020-GB-0023 came last that day, with the tracer at `7557b6b`, on the
correction held back on 2026-12-24. James saw it beside the saved trace, was
told of the faults below, and had both replaced. It fits the crop map better
than the saved trace (measured layer 0.770 against 0.672, idealised layer 0.693
against 0.676) and has many more of the thin paths. Known faults:

- the idealised layer has a ragged edge, false pieces outside the ring, and a
  circle where the photo shows a pentagon at the centre
- the measured layer has no outer ring, only the pieces along it, and cuts into
  the shaded upper-left edge; 47 of its path widths are uncertain
- the tracer found the outline 2.79% out of round on this correction, against
  1.24% on the earlier one, and only two tramlines were found, so the
  uncertainty in its size can be too small
- the idealised ring is 64.6 m across; the index's 67.66 m counts the false
  pieces outside it

The trace on the earlier correction was not used: its idealised layer took on
10-fold symmetry, lost the straight paths and gained a ring the photo doesn't
show (0.640).

The other three of the seven, and CC-2021-GB-0001, kept their earlier records then
(CC-2022-GB-0011 was replaced on 2026-12-29).

## Re-traces of 2026-12-27

Seventeen saved designs were traced again on 2026-12-26, on the same corrections,
with the tracer now on main at `fbb0160`: it turns the idealised layer about the
design's own centre and keeps out false arcs and pieces
(docs/notes/tidied-centre-2026-12.md, docs/notes/false-pieces-2026-12.md).
James saw each beside its saved trace and had these twelve replaced:

- CC-2020-GB-0007, CC-2020-GB-0014, CC-2020-GB-0021, CC-2020-GB-0024
- CC-2021-GB-0004, CC-2021-GB-0010, CC-2021-GB-0015, CC-2021-GB-0017,
  CC-2021-GB-0021
- CC-2022-GB-0004, CC-2022-GB-0012
- CC-2023-XX-0002

The drawing the site shows fits the crop map better on eleven, by 0.001 to 0.030 of
overlap; CC-2022-GB-0004 is level (0.001 lower). The measured layer is the same
on six. On the other six it changes a little: CC-2020-GB-0024 fits 0.005 worse
(0.879 to 0.873), CC-2022-GB-0012, which has no idealised layer, 0.001 better, and
the rest are within 0.001. The corrections did not change. Known faults:

- CC-2022-GB-0012: a narrow strip of standing crop (`path35`) runs 1 m past the
  outer circle, where it can't be seen in the drawing. The index's width counts
  flattened crop only, so it is the circle's own, 69.64 m
- CC-2020-GB-0014: a tiny false neck below the central pentagon
- CC-2021-GB-0017: linking arcs are still missing, and the ones drawn may be too narrow
  (docs/notes/false-pieces-2026-12.md)

Three were held back: CC-2020-GB-0005 (a small false gap at one corner of each long
cell), CC-2020-GB-0023 (the new idealised layer loses most of the straight paths) and
CC-2022-GB-0011 (to be traced on its correction of 2026-12-24 instead).
CC-2021-GB-0007 and CC-2021-GB-0014 came out the same but for tiny differences and were left.

Two of those left out were replaced later that day at James's word, on the same corrections and with the same
tracer, but traced in the cloud, where the photo is read with OpenCV and not `sips`. He saw both beside the saved
traces. Overlap with the crop map is measured there too:

- CC-2020-GB-0005: idealised layer 0.663 to 0.717, measured layer 0.781 to 0.791. This trace does not have the false
  corner gaps of the one held back
- CC-2021-GB-0007 (no idealised layer): 0.887 to 0.893. The gap at the bottom of the ring is closed. The smallest
  discs at the top are still ragged pieces, and one stray piece lies beside the centre disc

CC-2020-GB-0023 was replaced last, also at James's word after seeing both, on the same correction and also traced in the
cloud, once the tracer had been mended for it (docs/notes/outline-and-thin-crop-2026-12.md). It has no idealised layer:
averaging lost most of its thin paths. So the site shows it as traced. Its measured layer overlaps the crop map 0.807,
where the old measured layer had 0.795 and the old idealised one 0.714. Most of the false pieces outside the ring are
gone, and the index's width goes from 67.66 m to 65.73 m. Known faults:

- two of the ten small pentagons are drawn as discs
- some shaded paths at the top are missing or broken
- the ring has a few short slits, a thin sliver just outside it on the left and a small lump on the right, and hairline
  arcs show along its inner edge
- its size still rests on only two tramlines

## Re-traces of 2026-12-28

The seventeen were traced again on the same corrections and photos, with the tracer
on main at `7fa613c`: it finds the centre of the turning more finely and keeps thin bars
of the tidied design apart (docs/notes/finer-centre-2026-12.md, docs/notes/thin-bars-2026-12.md).
James saw each beside its saved trace and had these four replaced. Overlap of the drawing the
site shows with the crop map, before and after:

- CC-2020-GB-0014: 0.843 to 0.845. Rounder curves, and small false notches gone. Known faults: the
  tiny false neck below the central pentagon is still there, and one notch has moved from right to left
- CC-2020-GB-0021: 0.869 to 0.868. The crescents' edges are smooth, as in the photo, not faceted
- CC-2020-GB-0024: 0.857 to 0.857. Sharper petal tips and rounder round ends
- CC-2022-GB-0004: 0.850 to 0.851. The false knobs at the inner points are gone. Known fault: the
  outer corners are very slightly clipped

Their measured layers, symmetry orders, mirror lines and corrections did not change, and no index width
moves by more than 0.01 m.

Seven were held back, because the new drawing has faults the saved one does not: CC-2020-GB-0005,
CC-2021-GB-0004, CC-2021-GB-0010, CC-2021-GB-0015, CC-2021-GB-0017, CC-2022-GB-0011 and CC-2023-XX-0002.
The other six showed no real change and were left.

## Re-traces of 2026-12-29

The seventeen were traced again with the tracer on main at `548ed8a`, which keeps one copy's
flaw from being spread to every repeat of the tidied design (docs/notes/held-drawings-2026-12.md).
James saw each beside its saved trace and had these eight replaced. Overlap of the drawing the site
shows with the crop map, before and after:

- CC-2020-GB-0014: 0.845 to 0.844. The false neck below the central pentagon is gone
- CC-2020-GB-0024: 0.856 to 0.855. The petals' round ends are rounder
- CC-2021-GB-0004: 0.876 to 0.872. The false notches round the central shape are gone
- CC-2021-GB-0010: 0.883 to 0.881. The small bumps round the central disc are gone
- CC-2021-GB-0021: 0.932 to 0.931. The central disc is round, not many-sided
- CC-2022-GB-0004: 0.851 to 0.849. Cleaner inner points
- CC-2023-XX-0002: 0.824 to 0.824. The points and the thin gaps inside the ring are cleaner
- CC-2022-GB-0011: 0.881 to 0.889, each against the map of its own corrected photo, so the two do
  not compare exactly (measured layer 0.912 to 0.908). Traced on its correction of 2026-12-24, which
  replaces the earlier one. The inner triangles come out whole. The index's width goes from 69.17 m
  to 69.46 m. Known faults: small kinks where some triangles meet, and some narrow tips are cut short

The drawings were chosen by eye: the overlap falls slightly on most, as a clean point fits a slightly
blunted map a little worse. On the other seven the corrections and measured layers did not change,
and no index width moves by more than 0.07 m.

Three were held back: CC-2020-GB-0005 (a gap at one corner of each long cell), CC-2021-GB-0015 (a false
strip at the left) and CC-2021-GB-0017 (eight of the sixteen cells get one round end where the photo is
square). The other six showed no real change and were left.

## Re-trace of 2026-12-31

CC-2020-GB-0023 was traced again on the same correction with main 207b067, which leaves out standing pieces that
are only a shade in flattened crop (docs/notes/wobbly-outlines-2026-12.md), and replaced at James's word. Three
false bites out of the outer ring are gone (about 24 m2). The saved trace had been made in the cloud by an older
tracer and this one was made on the Mac, so small things differ besides: one thin path at the lower left, about
4 m2 and probably real, is no longer drawn, and a few thin paths moved a little. The index's width goes from
65.73 m to 65.82 m. Its other known faults (broken thin paths) are unchanged.

## The index and the site

`python3 src/db/build.py` also loads each accepted trace into the index
database's `geometry` table, with the SVG drawn from it (docs/data-model.md), and the
site shows that SVG (`src/publish/build.py`).

