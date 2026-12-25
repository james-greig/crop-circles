# Geocoding

Coordinates for formations whose archives give only a place name, matched
offline against two gazetteers by `src/geo/geocode.py`.

| File | What it holds |
|---|---|
| `geocodes.csv` | One row per formation: the place-name match, or why there is none |
| `calibration.csv` | How far matches fall from the coordinates archives give, by kind of match |
| `grid_refs.csv` | Grid references the source parsers missed (`src/geo/gridfix.py`) |
| `disagreements.csv` | Formations whose archive coordinates are over 100 km from a match their own county confirms, as `geocode.py` wrote it on 2026-12-19 (kept as it is: the frozen T-A3 and T-B3 scripts pin it) |
| `gazetteer_versions.csv` | Which gazetteer files the last run read |

`src/db/build.py` fills `formations.lat`/`lon` only where no archive gives
coordinates. Archive coordinates win unless they are known to be wrong
(below); then recovered grid
references (`location_method` `os_grid_ref_page`, or `os_grid_ref_inferred`
where the 100 km square letters were missing and were chosen to fit the
place name); then place-name matches (`gazetteer`), if the record's place
and region text is unchanged since geocoding.

## Wrong archive coordinates

Before anything is filled, `src/geo/apply.py` (`drop_errors`) clears
archive coordinates that cannot be right, so the formation falls back to
its place-name match, or to no coordinates:

1. **Placeholder points**: the same point (to 5 decimal places) given to
   formations in 3 or more different regions. Crop Decoder gives
   53.80065, -4.06494, in the Irish Sea, to seven formations in
   Nottinghamshire, Wiltshire, Hampshire, Dorset and Belgium. No other point
   in the index is shared that widely.
2. **Contradicted by the place name**: a match that the record's own county
   confirms (`geocodes.csv`, `checked = yes`) is more than 50 km from the
   archive's coordinates. Of 749 confirmed matches, 90% are within 3.3 km;
   the errors run to 46 km where the gazetteer picked a same-named hill (the
   archive kept), then jump to 98 km and beyond, where every case is the
   archive's mistake: a grid reference in the sea (Alton Priors, East
   Chinnock, Maple Cross), a county away (Ulley, Silbury Hill), or a default
   point in America (Bracciano, Italy).

On 2026-12-20 this moved 14 formations: 8 now take their place-name match
(`gazetteer`, 1.4 to 2.9 km), and 6 have no coordinates (their names match
nothing, or more than one place). Both rules read only coordinates and place
and region text. Formation IDs and the holdout split do not change.

## Coverage (2026-12-20)

Of 5,758 formations, 4,030 have coordinates (4,036 before the corrections
above):

| Precision | Formations | Usable for |
|---|---|---|
| 100 m or better | 421 | every location test, including alignments (T-M2) |
| 500 m or better | 1,235 | roads, footpaths, military sites (T-A3, T-A5, T-B3) |
| 5 km or better | 3,483 | weather (T-C1), regional clustering |
| 25 km or better | 3,971 | country and region counts only |

The 500 m tier includes Crop Decoder's coordinates, which the archive gives
without a precision: against Vigay's 100 m grid references for the 58
formations both list, they are a median 89 m and at the 90th percentile
353 m out, so they are recorded at 400 m (`src/ingest/cropdecoder_index.py`).
cropcirclesonline's coordinates (60) have no precision and no way to
measure it, so tests that need a precision leave them out.

Rerun on 2026-12-25 after the duplicate review: of 5,246 formations, 3,772 have
coordinates (421 to 100 m or better, 1,235 to 500 m, 3,188 to 5 km, 3,715 to
25 km). There are fewer because duplicates were merged.

Place names cannot reach 500 m: a village match is good to about 3 km.

## Status

| Status | Meaning |
|---|---|
| `resolved` | One place fits (places within 2 km count as one). `checked = yes` when the record's county, state or a nearby named place confirmed it |
| `ambiguous` | Several places fit and nothing in the record tells them apart; no coordinates given |
| `conflict` | The name was found, but not in the county or near the place the record names |
| `area_only` | Only a county, state or region could be matched: too coarse to use |
| `not_found` | No name in the record is in the gazetteers |
| `no_text`, `unknown_country` | Nothing to match |

## Precision

A gazetteer gives a village's centre, and a formation is in a field near
it. So precision is measured, not assumed. Every formation that also has
archive coordinates (grid reference or GPS, to 1 km or better) is geocoded
from its name alone, and each kind of match (village, hamlet, town, hill,
and so on; `+near` where the record says "nr") gets the 90th percentile of
those errors as its `precision_m`, at least 500 m. Kinds with fewer than 20
such formations use cautious defaults in `geocode.py`.

The calibration set is mostly English formations from about 1990 on, the
ones with grid references and GPS. Precision elsewhere may be worse.

Gazetteer coordinates are never used to group formations for the holdout
split (`src/analysis/split.py`), because they are kilometres out and change
when the geocoder is rerun.

## Not matched

`area_only` (728) is mostly UK sites the gazetteers do not name (Barbury
Castle, Liddington Castle, farms, white horses). `ambiguous` (588) and
`conflict` (438) need a closer look by hand, or a better gazetteer for
historic sites; see `geocodes.csv` for each record.

## Rerunning

The gazetteers live in the cache, never in the repo:

```
$CC_CACHE/gazetteer/os_open_names/opname_csv_gb.zip     OS Open Names, CSV, Great Britain
$CC_CACHE/gazetteer/geonames/<CC>.zip                    GeoNames, one per country
$CC_CACHE/gazetteer/geonames/admin1CodesASCII.txt
$CC_CACHE/gazetteer/geonames/admin2Codes.txt
```

```bash
python3 -I src/geo/geocode.py    # place names (about 2 minutes)
python3 -I src/geo/gridfix.py    # missed grid refs; needs geocodes.csv
python3 src/db/build.py
```

Running all three again changes nothing, except that `geocode.py` rewrites
`disagreements.csv`, which must stay as it is. Restore it after each run:
`git checkout HEAD -- data/geo/disagreements.csv`.

## Roads and footpaths (for T-A3, T-A5, T-M2a)

Both stay in the cache (`$CC_CACHE/context/`), not the repo; each folder
has a `manifest.jsonl` with source, licence and checksums.

| Layer | Source | In the cache |
|---|---|---|
| Roads | OS Open Roads, GB, October 2026 release (shapefile) | `context/os_open_roads/raw/oproad_essh_gb.zip` |
| Footpaths | OpenStreetMap, Geofabrik extract `united-kingdom-261201.osm.pbf` (data as of 2026-12-01 20:58 UTC) | the extract, and `context/osm/footpaths-2026-12-01.tsv.gz` |

`src/geo/footpaths.py` keeps the ways the frozen definition counts as
footpaths (change log, 2026-12-20) and writes one row per way with its
coordinates. The 2026-12-01 run kept 3,203,206 ways, with no node missing;
counts by `highway` tag are in `footpaths_summary.json`. About 71,000 of
them carry a road `highway` tag (residential, service, unclassified...)
or none, and count only because they have a public right-of-way
`designation`, as the definition says.

```bash
python3 -I src/geo/footpaths.py   # about 7 minutes, 3 GB of memory
```

Geofabrik's and the other OSM hosts' robots.txt disallow automated
downloads of extracts, so the file was downloaded by hand.

## Military and research sites (for T-B3)

`sites.csv` is T-B3's fixed site list: one row per OpenStreetMap feature,
with its category, tags, name and mean position. The geometry stays in the
cache (`context/osm/sites-2026-12-01.json.gz`); the list is fixed by the
sha256 of that file's uncompressed contents, recorded in the change log of
[docs/hypotheses.md](../../docs/hypotheses.md) (2026-12-20):
`e719340fd3e7e73553e709de3c7fdc436306dbe6336ec82b3fdbb3c5ef59335b`.

| Category | Features | What |
|---|---|---|
| military | 2,173 | `landuse` = military, or `military` = airfield, barracks, base, danger_area, naval_base, range or training_area; not disused, abandoned or historic |
| military;research | 12 | Military land that is also one of the 14 named research sites |
| research | 4 | Fort Halstead, GCHQ Cheltenham, QinetiQ Malvern, Farnborough Airport (former RAE) |

The research sites' features are pinned in `src/geo/sites.py`
(`RESEARCH_IDS`), chosen from the name matches by identity: the
establishment's own outline, not the villages, shops or works that share
its name. A site's distance is to its outline, or 0 inside it.

```bash
python3 -I src/geo/sites.py extract   # three passes over the extract, about 9 minutes
python3 -I src/geo/sites.py build     # the list; prints the checksum
```

## Licences and attribution

- **OS Open Names**: Contains OS data © Crown copyright and database right
  2026. Open Government Licence v3.0.
  <https://www.ordnancesurvey.co.uk/products/os-open-names>
- **GeoNames**: geonames.org, Creative Commons Attribution 4.0.
  <https://download.geonames.org/export/dump/>

- **OS Open Roads**: Contains OS data © Crown copyright and database right
  2026. Open Government Licence v3.0.
- **OpenStreetMap**: © OpenStreetMap contributors, Open Database License
  1.0. <https://www.openstreetmap.org/copyright>

Only the coordinates, names and IDs of matched places are stored here;
road and footpath data stays in the cache.
