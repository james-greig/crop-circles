# A design's own path taken for a tramline (December 2026)

Map version 5 (`src/geometry/cropmap.py`). It follows
`docs/notes/map-faults-2026-12.md`, whose fix for unmarked tramlines had this
fault. The map is still evidence only: the trace does not read it. The default
light is still `field`.

**The real-photo check was run on James's Mac on 25 December 2026, and passed.** See
"Real photos".

## The fault

To keep out of tramlines nobody marked, the map finds narrow lines that cross
the whole photo and does not follow them (`field_lines`). It took such a line
in any direction, so a design's own path could pass for one:

- **pictogram/hard/5, whole pipeline:** the photo is cropped to one disc, and the
  design's paths leave it on both sides. The map lost 5% of the design.
- **CC-2020-GB-0005, field light:** the check on real photos found a line that
  runs slantwise through the design, along its radial paths. It did no harm.

## The fix

Tramlines run side by side. That is evidence from the field, and assumes
nothing about the design.

- **Where tramlines are marked,** a line must run within 2° of one of them
  (`TRACK_TURN_DEG`, as `unmarked_tracks` already asks). On the 12 saved traces
  with tramlines marked, they agree within 1.7°.
- **Where none is,** a line with no other beside it that runs into broad flattened
  crop near the design is left out: it may be the path to it. Another counts as
  beside it when it runs the same way at least 1 m off, as a tramline's
  other wheel track does.

## Result

Version 4 → 5, both lights, each pair of maps from the same input.

| Seeds | Runs | Maps that changed |
|---|---|---|
| 1–6 (stages A and B, all conditions of the last write-up) | 1,280 | 2: pictogram/hard/5, both lights |
| 7–8 (hard, typical, two pale scenes, faint, 40% shadow overhead; hard and typical through the whole pipeline) | 320 | none |

pictogram/hard/5: covered 95.1 → 100% in both lights; wrong 0.72 → 0.71%
(field) and 0.79 → 0.77% (local). Every other map scores exactly the same.
Reports: `maps-lines-2026-12-25` (version 5, seeds 1–6; compare with
`maps-faults-new-…` and `maps-faults-check-new-…`) and
`maps-lines-check-2026-12-25` (seeds 7–8, the same for both versions).

- **Tramlines are still kept out:** no map strays along the pale unmarked
  tramlines, on seeds 1–4 or 7–8.
- **Nothing scored worse.**

Seed 5 showed the fault, so it is no longer an untouched check. Seeds 7–8 were
made for this one, with `main` at `4a55a97`, and looked at only once the code
was final. They hold no case of the fault as the benchmark runs them, so there they show
only that nothing broke. As a harder trial, ten whole-pipeline pictogram photos
were mapped again with their tramlines not marked. One of them, on seed 8, had a
false line in version 4 (34°, where the tramlines run at 127°), and version 5
leaves it out. No design lost cover, and the true tramlines version 4 found
there (seeds 4 and 6) are still found.

## How sure

- **pictogram/hard/5:** certain, as it is that exact photo.
- **CC-2020-GB-0005: confirmed on the photo.** The false line runs at 105°, the
  marked tramlines at 99°. It is gone, and the four real wheel tracks stay.

## What it costs

- One unmarked tramline alone, running through a disc and showing as a single
  strip, is followed again, as before version 4.
- If the marked tramlines run one way and an unmarked set another, the
  unmarked set is followed again.
- A path that happens to run within 2° of the marked tramlines, from edge to
  edge of the photo, can still be taken for one.

## Real photos

The 20 traced formations, versions 4 and 5, both lights, on two sets of
corrections and corrected photos: those from before the re-trace of 25 December
(the set version 4 was checked on, pull request 73), and those on `main` at
`7557b6b`. On the earlier set version 4 gave exactly the uncertain and
beyond-the-ring figures and line counts of that check.

**All 80 maps are the same in both versions, pixel for pixel.** Only the lines listed
differ. On the earlier set, field light:

| Formation | Asked for | Version 4 | Version 5 | |
|---|---|---|---|---|
| CC-2020-GB-0005 | false line gone, tramlines still listed | 5 lines, one false | 4 lines, all real | pass |
| CC-2022-GB-0007 | low contrast near 20% | 19.65% | 19.65% | pass |
| CC-2020-GB-0007 | 11% beyond the ring, six lines | 10.88%, six | 10.88%, six | pass |

On today's corrections CC-2020-GB-0005 has no false line in either version.

**Three real wheel tracks are no longer listed,** all in local light, with no
tramline marked:

- **CC-2021-GB-0021** (earlier set), one line at 150°: a tramline that showed as
  one line and runs through broad flattened crop, the first cost above. Its
  tramlines are marked in today's correction, and there version 5 lists it.
- **CC-2022-GB-0007** (both sets), a pair at 112° and 119°: the two tracks of one
  tramline, which the poor correction leaves 7° apart, so neither counts as
  beside the other.

This changes no map here. On another photo the map could follow such a tramline
out of the design.

## Tests

`test_a_designs_own_path_is_not_a_line_across_the_field` fails on version 4,
with and without marked tramlines. All 556 tests pass in the venv, and with
plain `python3` (207 skipped there, as they need the packages).
