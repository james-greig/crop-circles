# Geometry

Which photo to trace for each formation, and (later) the traced geometry.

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
