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
number of `shapes` and the design's greatest width in metres (`across_m`:
a round design's diameter, a long one's length; flattened crop only).
`design` and `svg` are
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

## Evidence records

Everything needed to make a formation's correction and crop map again, and to
check them: step 0 of [phase-3-plan.md](phase-3-plan.md). Written and read by
`src/geometry/evidence.py`. Files, not tables: `src/db/build.py` does not load
them.

| File in `data/geometry/evidence/` | Holds |
|---|---|
| `<formation>/<date>-<hash>.json` | one record: plain JSON, never changed |
| `<formation>/edges-<hash>.json.gz` | measured edges (below); step 2 of the plan writes them |
| `index.csv` | which record is current: a formation's last row |
| `decisions.csv` | James's accept and reject decisions |

**Writing real records is off** (`evidence.PAUSED`) until OpenCV's corrected
images have been compared with those of `sips` on the Mac (below). Until then
`rectify.py` solves and saves as it did. Set it to `""` to switch it on: every
photo solved after that adds a record.

### What keeps a record as it was

- **The hash is the name.** It is the sha256 of the file's bytes; the name
  carries its first 16 characters and the index all 64. `read()` refuses a file
  whose bytes no longer give its hash.
- **Nothing is written over.** Solving again adds a record that names the one
  it replaces and says why (`replaces`: `record`, `sha256`, `why`). It must
  replace the record that is current at the time. Adding a map or edges does
  the same, with every other section carried over as it was.
- **Both lists only grow.** Each row holds the hash of the row before it
  (`src/analysis/ledger.py`), so a changed, dropped or reordered row shows.
  Going back to an earlier record is one more row (`make_current`).
- **Where records may be written.** Never for a holdout formation. In the
  repository's own folder: exploration formations only, and only from committed
  code, since a record names the commit that made it.
- **Numbers only.** The corrected image and the map are copied to the private
  cache under their hashes, `<cache>/evidence/<formation>/`.

### The record

| Section | Holds |
|---|---|
| `format`, `version`, `formation_id`, `made_at`, `replaces` | what this is; UTC time; the record it replaces, or null |
| `photo` | address, hash and size of the file; `read_as`: per reader, the tool and the hash of the pixels it decoded (blue, green, red, row by row, no alpha), and what they were used `for` |
| `marks` | `circles`, `tramlines`, `even` as clicked; `made`: who or what made each mark and when; `snap`: whether they were looked for in the photo |
| `ring_edge` | whether the outer ring's edge was `found` (else `why` not), its figures and closed `outline`, `circles_used` (the points the correction used), version, settings |
| `tramlines` | the finder, its version and settings; `sets`: per set, per line, as in `result.snapped`, with `tracks_px`, the points of its two wheel tracks; `used`: the lines the correction kept |
| `homography` | the solve from circles and tramlines: `H`, its checks, weights and noise. Kept even where the camera's correction was used |
| `camera` | below |
| `correction` | what drew the image: `from` (`camera` or `homography`), `H`, `lens`, `px_per_m`; `steps`, in order, each with what it did; `image`: tool, size, hash of the pixels as drawn and of the file; settings |
| `map` | hash (`cropmap.digest`), version, light mode, colour weights, `unknown_pct` by reason, assumptions, `made_from` (corrected image, frame, ring, tramlines), settings; null until added |
| `edges` | the measured edges' `file`, its `sha256`, how many `edges` and `points`; null until added |
| `not_measured` | one list: `item`, `reason`, `effect`. Worked out from the rest of the record alone |
| `how_made` | one entry per run: the `sections` it made, when, the code (commit, files that differed from it, hash of each module's file), package versions, random `seeds` |

Versions and settings sit beside the section they made. A setting is any
constant in capitals in the module (`settings_of`).

`camera` holds `used`, or `why_not`. Wherever a camera was fitted, even one then
refused, it holds both fits whole, `tracks_only` and `ring_assumed` (the outer
ring assumed round):

| Field | Holds |
|---|---|
| `fits.<fit>` | `parameters` by name (lens `k`, stretch `a` and `b`, tilt `l1` and `l2`, `log_gauge`, a spacing if fitted), the full `covariance` in that order, the lens's centre and radius, what was held or `not_measured`, residuals, and lens and scale `at_formation` with their errors |
| `draws` | `seed`, `count` (200), `columns`, and per fit one row a draw: the wheel tracks' points redrawn within their noise and the camera fitted again. 7 significant digits |
| `leave_one_out` | the same columns, one row for each tramline left out; empty with fewer than three |
| `tramlines_offered`, `tramlines_fitted`, `gauges`, `ring_pull`, `notes`, `assumptions` | which lines were used, the wheel spacing each gives, how much assuming the ring round moved the fit, and what was assumed |

`marks.made` is kept in `rectify/<id>.json` too from now on, for new marks. Per
circle it lists runs of points in order (`points`, `by`, `at`: first and last
time); per tramline, `by` and `at`. Marks saved before this say `unknown`, with
no time. The marking page's name for whoever marks is set by
`rectify.py mark --by "<name>"`.

### Measured edges

Compressed JSON (gzip). The hash in the name is of the JSON inside, not of the
compressed file, because compressors differ. `evidence.edges_document`,
`write_edges`, `read_edges` and `add_edges` write and read it;
`edges_problems` says what is wrong with one.

| Field | Holds |
|---|---|
| `format`, `version`, `formation_id` | |
| `photo_pixels_sha256`, `map_sha256` | the photo as OpenCV decodes it, and the map the edges were found with |
| `coordinates` | always "photo pixels as stored, x right and y down, the top-left pixel's centre at 0, 0" |
| `method` | `name`, `version`, `settings` of what found them |
| `edges` | list of edges |

| Field of an edge | Holds |
|---|---|
| `id` | unique in the file |
| `closed` | true if the last point joins the first |
| `flattened_on` | `left` or `right`: the side the flattened crop is on, going along the points as seen in the photo |
| `map_px` | the points as the map places them, two or more |
| `map_sd_px` | the error of each, or null where not known |
| `photo_px` | the same points as the photo's brightness places them, or null in an unseen stretch |
| `photo_sd_px` | the error of each, null where the point is |
| `unseen` | stretches not seen: `from` and `to` (point numbers, both included) and `why` |

The four lists have one entry per point. A point has no photo position exactly
where it lies in an unseen stretch, so a gap is always stated and never filled.

**Half a pixel.** Two ways of counting pixels are in use. The ring's edge, the
wheel tracks, the benchmark and the edges' file put the *centre* of the top-left
pixel at 0, 0. The marking page, and `H` when it draws the corrected image
(`rectify.warp`), put its *corner* there. To take an edge's point through `H`,
add 0.5 to both numbers first, and take 0.5 off the result for the corrected
image's own pixel centres (`cropmap.photo_px` does this the other way). The
correction itself mixes the two: a shift of half a pixel over the whole photo,
which moves the image but hardly its shapes. It is written down here and not
changed.

### Checking a record

| Command (`python3 src/geometry/evidence.py ...`) | Does |
|---|---|
| `list` | every saved correction: its record, or `legacy` and what it lacks |
| `show <id>` | the current record in short |
| `check` | every record, edges file and list: nothing altered, missing or out of order |
| `map <id>` | adds the crop map of a formation traced on the record's correction |
| `again <id>` | solves again from the record and its photo, and compares. Changes nothing |

`map` and `again` need the tracing environment; `again` needs the photo in the
private cache.

With the same software every hash must match. With other versions or another
computer, points must agree within 0.05 px, and fitted numbers, draws and refits
within a tenth of their own stated error. The camera and the correction can also
be worked out again from the record alone, without the photo (`camera_again`,
`correction_again`).

### When the crop map's version changes

The map's code has a version (`cropmap.VERSION`, now 7; main went from 5 to 7), and
the same photo can give another map, with another hash, under each. So:

- **A record keeps the map it was made with.** Its hash, version and settings stay
  as written. `check` finds nothing wrong with it for being older.
- **An older map is not called a mismatch.** `map_again` makes a map again only
  where this code has the version and the settings the record names. Otherwise it
  refuses and says which differ, and at which commit the map was made; to check
  the map itself, use that commit. `map_differs` gives the reason alone, `show`
  gives the map's version, and `again`, which never makes the map again, says so.
- **A new map is a new record.** `map <id>` adds one beside the old and gives the
  reason: "crop map made again: the old one was made by map version 5, and this
  code makes version 7". Measured edges found with the old map stay with the old
  record and are not carried to the new one.

When version 7 came in, no evidence record had been saved in the repository, so none
was affected.

### Corrections with no record

The corrections saved before this are **legacy**. That is read off them
(`evidence.source`: no `evidence` field), with a list of what they lack. Nothing
is written into them or filled in. A trace names the record it was drawn from in
`source.evidence`, or says "legacy: no evidence record".

### Which tool reads the photo

`rectify.py` reads photos and saves the corrected image with macOS's `sips`
where there is one, else with OpenCV, which works anywhere. A Mac's default has
not changed; `CC_IMAGE_TOOL=opencv` asks for OpenCV there. The ring's edge and
the wheel tracks were always read with OpenCV, so `H` is the same either way.
What can differ is the corrected image.

**The two have not been compared on real photos.** That needs a Mac:

```bash
~/research/crop-circles-env/bin/python src/geometry/rectify.py compare
```

It prints, per saved correction, how far apart the two are as read, as drawn and
as saved (share of pixels, grey levels, shift in px), and saves nothing.

Measured without a Mac, on synthetic photos only (largest of the three colours,
levels 0–255):

| Compared | Difference |
|---|---|
| OpenCV against Pillow reading the same JPEG, colour at full or half detail | none |
| Corrected image as drawn against as saved (JPEG quality 90, colour at full detail) | mean 2.1–2.2 levels, largest 41–45, shift 0.002 px or less |
| The same with colour at half detail, which is not used | mean 2.6–2.7, shift 0.006 px or less |
| A 3600 px photo made 2400 px by OpenCV's area averaging against three other methods | mean 0.4–0.6 levels, largest 6, shift 0.003 px or less |
