# A design's own path taken for a tramline (December 2026)

Map version 5 (`src/geometry/cropmap.py`). It follows
`docs/notes/map-faults-2026-12.md`, whose fix for unmarked tramlines had this
fault. The map is still evidence only: the trace does not read it. The default
light is still `field`.

**Not yet run on the real photos.** See "To check on the Mac".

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
- **CC-2020-GB-0005: not confirmed.** The line did not come back when the saved
  trace was drawn in the photo's own framing, with grain added, so its angle is not
  known here. Its tramlines are marked, so the line goes if it is more than 2° off them.

## What it costs

- One unmarked tramline alone, running through a disc and showing as a single
  strip, is followed again, as before version 4.
- If the marked tramlines run one way and an unmarked set another, the
  unmarked set is followed again.
- A path that happens to run within 2° of the marked tramlines, from edge to
  edge of the photo, can still be taken for one.

## To check on the Mac

- CC-2020-GB-0005, field light: the false line gone, its tramlines still listed.
- CC-2022-GB-0007: its low contrast must stay near 20% in field light, not go
  back to 97%. No tramline is marked, and its poor correction leaves them far from
  parallel, so a real one could be left out.
- CC-2020-GB-0007: still 11% beyond the ring, with six lines listed.

## Tests

`test_a_designs_own_path_is_not_a_line_across_the_field` fails on version 4,
with and without marked tramlines. All 556 tests pass in the venv, and with
plain `python3` (207 skipped there, as they need the packages).
