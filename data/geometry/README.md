# Geometry

Which photo to trace for each formation, its perspective correction, and (later) the traced geometry.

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
the latest row per formation counts.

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
| `marks.tramlines` | sets of lines, each two points, parallel on the ground |
| `result.H` | 3 x 3 matrix: photo pixels -> pixels of the corrected image |
| `result.out_size` | the corrected image's width and height |
| `result.projective` | `full`, `partial` or `none` (stretch only): how much of the perspective the marks fix |
| `result.before`, `result.after` | how far each circle is out of round (% of radius) and each tramline set off parallel (degrees) |
| `result.noise_px` | marking noise left over, in photo pixels |
| `result.distance_error_pct` | likely largest error in a distance across the design (cautious; sloping ground not counted) |
| `status` | `solved`, then `accepted` or `rejected` by a person; `note` says why |

The scale in metres is the next step.
