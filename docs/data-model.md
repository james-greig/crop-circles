# Data model

Three layers, kept apart so interpretation never mixes with observation.

1. **Observations**: what was seen and measured.
2. **Claims**: what anyone has said about who or what made it.
3. **Geometry**: exact shapes derived from photos and surveys.

No field anywhere records "man-made" or "genuine". Origin exists only as a
hypothesis score, computed at the end.

Stored as SQLite, with every table also exported to CSV for diffing and review.

## IDs

Each formation gets our own stable ID: `CC-<year>-<ISO country>-<nnnn>`, for
example `CC-2001-GB-0042`. Every archive's own ID and URL is kept in
`source_records`, so a formation can be traced back to every archive that
lists it.

## Tables

### `formations`
One row per formation.

| Field | Notes |
|---|---|
| `id` | our ID |
| `name` | common name, e.g. "Chilbolton Arecibo reply" |
| `date_found` | date, plus `date_precision` (day, month, season, year) |
| `country`, `region`, `place` | |
| `lat`, `lon`, `location_precision` | precision in metres, and how it was derived (GPS, grid reference, map estimate) |
| `crop` | wheat, barley, oilseed rape, maize, grass, other, unknown |
| `diameter_m`, `area_m2` | overall size |
| `element_count` | circles, rings, paths and other separate elements |
| `symmetry_order` | rotational symmetry, if any |
| `has_encoded_content` | whether the design appears to carry symbols, numbers or text |
| `status` | draft, reviewed |

### `source_records`
Each archive's record of a formation, as fetched.

| Field | Notes |
|---|---|
| `formation_id` | |
| `source` | e.g. crop_decoder, temporary_temples, iccra |
| `source_ref` | the archive's own ID or URL |
| `fetched_at` | |
| `raw` | the record as fetched (text and fields, no images) |

### `observations`
Facts reported about a formation, one per row.

| Field | Notes |
|---|---|
| `formation_id` | |
| `kind` | e.g. construction_mark, footprints, stem_bending, node_changes, soil_sample, magnetic, witness_light, witness_sound, time_window |
| `detail` | what was observed |
| `reported_by`, `reported_at`, `source_url` | |
| `confirmed_by` | other investigators who confirmed it independently, if any |
| `method` | how it was measured, so its reliability can be judged |

### `claims`
Statements about origin.

| Field | Notes |
|---|---|
| `formation_id` | |
| `claim` | e.g. made_by_named_team, commissioned, hoax, non_human, natural, government |
| `claimant` | who said it |
| `claimant_stake` | maker, researcher, believer group, debunker, press, government, landowner, other |
| `claimed_at` | when the claim was first made; vital for the timing tests |
| `evidence_offered` | plans, footage, photos from before the formation, none |
| `evidence_dated_before_formation` | yes, no, unknown |
| `source_url` | |

### `encoded_content`
| Field | Notes |
|---|---|
| `formation_id` | |
| `kind` | binary, ascii, digits, star_map, diagram, other |
| `raw` | the content as read, before decoding |
| `decoded` | the decoded result, with who decoded it |
| `knowledge_date` | earliest date the decoded knowledge was publicly available |

### `context`
Facts about the place and time, gathered by us.

| Field | Notes |
|---|---|
| `formation_id` | |
| `darkness_hours` | sunset to sunrise on the night it appeared |
| `weather` | |
| `distance_to_road_m`, `distance_to_site_m` | |
| `nearest_military_or_research_site`, `distance_m` | |
| `media_events` | press coverage and official statements in the surrounding weeks |

### `geometry`
One JSON and one SVG file per formation in `data/geometry/`, with a row here
pointing to them. See [vectorisation.md](vectorisation.md).

### `hypothesis_scores`
Filled in Phase 4 only. One row per formation and hypothesis, with each
supporting and weakening item listed.
