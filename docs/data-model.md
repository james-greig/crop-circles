# Data model

Three layers, kept apart so interpretation never mixes with observation.

1. **Observations**: what was seen and measured.
2. **Claims**: what anyone has said about who or what made it.
3. **Geometry**: exact shapes derived from photos and surveys.

No field anywhere records "man-made" or "genuine". Origin exists only as a
hypothesis score, computed at the end.

Stored as SQLite, with every table also exported to CSV for diffing and review.
The schema is [src/db/schema.sql](../src/db/schema.sql). The database is
rebuilt from the source files by `python3 src/db/build.py`; only the CSV
exports in `data/index/` are committed.
This is the master copy. The public site serves a copy rebuilt from it; see
[hosting.md](hosting.md).

## IDs

Each formation gets our own stable ID: `CC-<year>-<ISO country>-<nnnn>`, for
example `CC-2001-GB-0042`. Every archive's own ID and URL is kept in
`source_records`, so a formation can be traced back to every archive that
lists it.

`data/index/id_map.csv` maps every (source, source ID) to our ID and is
committed, so a rebuild never changes an ID. When two archives' records are
matched as the same formation, both map to one ID. Unknown year is `0000`,
unknown country `XX`; historical country codes (e.g. `YU`, `CS`) are kept as
the source gave them.

## Tables

### `sources`
One row per archive or document collection, from `data/sources/sources.csv`:
name, URL, owner, the owner's **stance** in their own words where possible,
reuse terms and robots.txt status. Stance is data for weighing claims, not a
judgement.

### `formations`
One row per formation.

| Field | Notes |
|---|---|
| `id` | our ID |
| `name` | common name, e.g. "Chilbolton Arecibo reply" |
| `date_found`, `date_found_precision` | ISO date cut to its precision (day, month, season, year, unknown) |
| `date_appeared`, `date_appeared_precision` | when a source says it formed, if different from when it was found; needed for the darkness test |
| `country`, `region`, `place` | ISO country code |
| `lat`, `lon`, `location_precision_m`, `location_method` | WGS84; precision in metres; method: gps, os_grid_ref, source_latlon, map_estimate, place_name (no coordinates), os_grid_ref_page or os_grid_ref_inferred (grid references the parsers missed), or gazetteer (matched from the place name); see [data/geo/README.md](../data/geo/README.md) |
| `crop`, `crop_raw` | wheat, barley, oilseed_rape, maize, oats, rye, grass, other, unknown; `crop_raw` keeps the source's word ("corn" stays `other`, since it means maize in North America but any cereal in Britain) |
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
| `source_ref` | the archive's own ID |
| `url` | where the record was read (for recovered archives, the Wayback capture) |
| `fetched_at` | |
| `raw` | the source's fields as JSON: facts only. Free text (descriptions) stays in the local cache outside the repo |

### `photos`
Every photo URL an archive gives for a formation (`src/ingest/photos.py`
reads the cached pages; Crop Decoder lists its photos itself). Links only:
photos are never stored in the repo.

| Field | Notes |
|---|---|
| `formation_id`, `source`, `source_ref` | which archive record the photo came from |
| `photo_url` | |
| `how` | `img` shown on the page, `link` a linked full-size image, `listed` from the archive's own photo list |
| `credit` | photographer, where the archive names one |
| `page_url` | the archive page it was found on |

Layout graphics are dropped, and so is any image file shown for 5 or more
records. On pages that list several formations, an image is given to a
record only when its filename names that record (Vigay's `uk1995eosm.jpg`
is `uk1995eo`).

### `observations`
Facts reported about a formation, one per row.

| Field | Notes |
|---|---|
| `formation_id` | |
| `kind` | construction_mark, stem_bending, node_changes, soil_sample, magnetic, radiation, witness_light, witness_sound, animal_behaviour, equipment_failure, time_window, report_basis (a report with no field investigation), other |
| `negated` | 1 when it was looked for and not found ("no footprints"): an absence is evidence too |
| `detail` | what was observed, in our words |
| `reported_by`, `reported_at`, `source_url` | |
| `confirmed_by` | other investigators who confirmed it independently, if any |
| `method` | how it was measured, so its reliability can be judged |
| `reviewed_by` | who confirmed the row from the review queue ([data/review](../data/review/README.md)) |

### `claims`
Statements about origin.

| Field | Notes |
|---|---|
| `formation_id` | |
| `claim` | made_by_named_team, commissioned, hoax, non_human, natural, government, not_human_made, not_natural, other |
| `claimant` | who said it |
| `claimant_stake` | maker, researcher, believer group, debunker, press, government, landowner, other |
| `claimed_at` | when the claim was first made; vital for the timing tests |
| `evidence_offered` | plans, footage, photos from before the formation, none |
| `evidence_dated_before_formation` | yes, no, unknown |
| `source_url` | |
| `detail` | short note in our words |
| `reviewed_by` | as for observations |

### `press_reports`
One row per dated press report about a formation. The first press date is the
earliest row: the earliest report **known**, so a claim dated before it shows
nothing. Rules: [evidence-collection.md](evidence-collection.md#press-reports).

| Field | Notes |
|---|---|
| `formation_id` | |
| `publication` | newspaper, magazine, agency, or radio or television news |
| `published_at` | the full day; a report without one is not entered |
| `says_origin` | what it says about origin, in our words; "not known" when only its date is on record |
| `source_url` | where the report and its date were found |
| `reviewed_by` | as for observations |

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
One row per accepted trace. `data/geometry/<id>.json` is the committed master
copy; `src/db/build.py` loads each into this table with the design JSON
(`design`) and the SVG drawn from it (`svg`), plus `method`, `reviewed`, the
number of `shapes` and the design's width (`across_m`). `design` and `svg` are
left out of the CSV export, which would otherwise repeat the JSON files. See
[vectorisation.md](vectorisation.md).

### `scope`
Formations reviewed by hand as outside the study, from
`data/review/scope.csv`. A formation with no row here is in scope. Rows are
kept rather than deleted, so each judgement and its evidence stay visible,
and an analysis that wants only crop formations leaves these out by name.

| Field | Notes |
|---|---|
| `formation_id` | |
| `verdict` | `not_crop_formation` |
| `kind` | `not_in_plants` (ice, snow, sand, bare ground), `no_formation_pictured` (a landscape or monument photo filed as a formation), `commentary_page` (an article, not a report), `mistaken_report` (the source says there was no formation) |
| `reason` | in our own words |
| `evidence` | what was looked at: source and reference |
| `reviewed_by`, `reviewed_at` | |

The rule: a crop formation is a mark in growing plants of any sort (crops,
grass, reeds, trees). Who or what made it is never a reason to leave it out, so
hoaxes, adverts, commissions, mazes and suspected fungus rings stay in: that is
what the study tests. `crop_raw` alone is not enough either: Crop Decoder
says ice, snow or sand for British formations whose photos show ordinary crops.

### `hypothesis_scores`
Filled in Phase 4 only, by `src/analysis/score.py`, which writes the CSV;
`build.py` loads it back. One row per formation and hypothesis, with each
supporting and weakening item listed. `hypothesis` is A–E (who or what made it) or
M1–M4 (whether it carries a message); see [hypotheses.md](hypotheses.md).

| Field | Notes |
|---|---|
| `score` | sum of the items' signed weights (blank for E) |
| `verdict` | A–D: `fits`, `does not fit` (another fits), `unexplained`, `unexplained (no evidence)`; M1–M4: `evidence of a message`, `evidence against`, `not settled`; E: assessed across subsets, not per formation |
| `supporting`, `weakening` | JSON lists of the items counted: input (`claim:<id>`, `obs:<id>` or a holdout test), rule, weight, source, reason |
| `scored_at` | date of the scoring run |

Every input, including those that score nothing (neutral, or waiting on
something we do not have yet), is listed in `data/analysis/score_items.csv`; the
formations each confirmed dataset result counted are in
`data/analysis/result_members.csv`.
