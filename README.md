# Crop circles: a worldwide open study

The aim is to build the most complete, best-sourced record of crop formations
worldwide, and to analyse it without deciding in advance what makes them.

The project starts from no assumed origin. Each formation is first recorded
only by what can be observed. Claims about who or what made it are recorded
separately, as data with a source and a date. Origin is scored last, against
several competing hypotheses, and only where the evidence supports one. A
formation the evidence cannot explain stays **unexplained**.

## Documents

| File | What it holds |
|---|---|
| [docs/hypotheses.md](docs/hypotheses.md) | The competing hypotheses on two separate questions, who or what made each formation (A–E) and whether the formations carry a message (M1–M4): what each predicts, and what would count against it. Fixed before analysis starts. |
| [docs/data-model.md](docs/data-model.md) | The three data layers (observations, claims, geometry), their fields and IDs |
| [docs/sources.md](docs/sources.md) | Survey of existing databases and archives, their coverage, formats and reuse terms |
| [docs/prior-work.md](docs/prior-work.md) | What earlier studies found about where, when and how formations appear (Northcote, Meaden, Hawkins, makers' build times), and which of our tests each bears on |
| [docs/vectorisation.md](docs/vectorisation.md) | Turning aerial photos into exact geometry (and image embeddings) for the mathematical analysis |
| [docs/analysis.md](docs/analysis.md) | Every analysis we run on the index, the photos and the geometry, its chance baseline, and the geometry file format |
| [docs/encoded-content.md](docs/encoded-content.md) | The rules for listing formations that may carry content (grids, rings, diagrams), fixed before the search |
| [docs/hosting.md](docs/hosting.md) | The public site at mowedbymartians.com: what is published, where it is hosted, and how it is rebuilt from the repo |

## Phases

### 0. Set up and pre-register
- Fix the hypotheses, their predictions and the scoring rules
  ([docs/hypotheses.md](docs/hypotheses.md)) before looking at results.
  Any later change is logged with its date and reason.
- Frozen 2026-12-20 (git tag `prereg-2026-12-20`) and registered on OSF,
  [osf.io/bgkd8](https://osf.io/bgkd8/), before any test was run on the
  sealed holdout.

### 1. Build the index
- Merge the existing archives ([docs/sources.md](docs/sources.md)) into one
  index of formations, worldwide, from the earliest reports (1600s
  woodcuts, 1800s reports) to the current season.
- Give every formation our own stable ID, keep every source's ID beside it,
  and record which archives list it.
- Collect records by scraping each archive's pages: check robots.txt first
  and fetch slowly. We do not contact archive owners.
- Store links to photos in the index. Copies are fetched into the private
  cache for tracing (`src/ingest/photo_fetch.py`) and are never committed.

### 2. Record observations and claims
- **Observations**: date found, location, crop, size, number of elements,
  symmetry, physical evidence, encoded content (raw, not decoded). Each with
  who reported it and whether anyone else confirmed it.
- **Claims**: every statement about who or what made it (makers,
  researchers, debunkers, press, officials), each with its date, source and
  the source's stake.

### 3. Vectorise the geometry
- Convert each well-photographed formation into exact geometry: circles,
  arcs and lines with real-world centres and radii
  ([docs/vectorisation.md](docs/vectorisation.md)).
- Also compute image embeddings for similarity search and clustering.

### 4. Analyse
1. **Information content**: decode binary, ASCII, number sequences and
   diagrams. Test whether any decoded content holds knowledge that was not
   available when and where the formation appeared.
2. **Geometry**: symmetry, ratios, fractals, Euclidean theorems, and how
   complexity changes over time and place.
3. **Logistics**: work needed for each formation against the darkness
   available on the night it appeared.
4. **Where and when**: clustering by roads, sites, makers' home areas,
   military and research sites, weather, and media events; and whether
   places (alignments, distances, bearings) or dates (solstices, eclipses,
   intervals) carry a message.
5. **Series and combinations**: whether formations build on each other or
   fit together into something larger, beyond what designers copying each
   other would produce.
6. **Physical evidence audit**: which anomaly claims were reproduced by
   someone without a stake in the result.
7. **Claim timing**: whether maker claims and debunking stories come before
   or after a formation's press attention, and whether they cluster around
   events.
8. **Scoring**: each formation scored against every hypothesis; then which
   hypothesis best fits each subset.

### 5. Publish
- A report of what each hypothesis's tests found, the decoded content, and
  the full dataset and code, so anyone can check or rerun it.
- The public site, mowedbymartians.com, rebuilt from this repo on each
  publish ([docs/hosting.md](docs/hosting.md)).

## Layout

```
data/
  index/        merged index: one CSV per table, id_map.csv (stable IDs);
                match_overrides.csv and source_corrections.csv (reviewed decisions);
                index.sqlite is rebuilt, not committed
  sources/      sources.csv (archives and their stance) and one folder per
                source with its facts-only records and a README
  geo/          geocodes.csv (place names matched to coordinates) and their measured precision
  geometry/     photo_candidates.csv and photo_picks.csv (which photo to trace);
                rectify/ (perspective correction per formation);
                evidence/ (records of how each was made, never overwritten; none written yet);
                drafts/ (automatic traces awaiting review); <id>.json, reviewed
                traces, one per formation
  analysis/     derived feature tables; split.csv and the idea, test and holdout ledgers;
                explore/ is the exploration bundle (rebuilt, not committed)
docs/
notebooks/      analysis (planned)
src/
  db/           schema.sql, build.py, stable IDs, normalising dates/countries/crops
  analysis/     sky on the night, symmetry, construction, ratio tests, feature rows
  geo/          British National Grid to WGS84; offline geocoding against OS Open Names and GeoNames
  geometry/     the geometry format, SVG rendering, area and boundary length; pick.py, the photo
                picker; homography.py and rectify.py, perspective correction; evidence.py, the
                permanent record of how each correction was made; trace.py, the tracer;
                vectorise.py, the vectoriser; construct.py, its construction lines and circles;
                cropmap.py, the flattened-crop probability map; review.py, the review editor
  ingest/       one collector and one loader per source; wayback.py for archived sites
  publish/      the site's catalogue data and geometry files, from the index database; coast.py, the globe's coastlines
  storage/      backup of the local cache to a private R2 bucket
site/           the public site: a Worker (wrangler.jsonc) serving public/; the home page is the
                searchable catalogue with its globe (src/publish/ builds its data)
tests/
```

Raw pages, free text and photos stay in a cache outside the repo
(`~/research/crop-circles-cache`, or `$CC_CACHE`), backed up to a private
R2 bucket. Photos are never committed or served.
See [docs/sources.md](docs/sources.md) for why.

## Running

Python 3.9+, standard library only.

```bash
python3 -m unittest discover tests
python3 src/db/build.py
python3 src/ingest/photo_fetch.py fetch    # photos into the cache; slow, resumable
python3 src/ingest/photo_fetch.py status
python3 src/geometry/pick.py rank          # rank fetched photos for tracing
python3 src/geometry/pick.py review        # confirm picks at http://127.0.0.1:8765
python3 src/geometry/rectify.py mark       # correct perspective at http://127.0.0.1:8766
python3 src/geometry/evidence.py list      # which corrections have an evidence record (docs/data-model.md)
python3 src/geometry/evidence.py check     # no record altered or missing
python3 src/geometry/trace.py trace <id>   # trace a corrected photo into a draft vector, with an overlay
                                           # (in the tracing environment below it uses the vectoriser)
python3 src/geometry/trace.py accept <id>  # after checking the overlay: write data/geometry/<id>.json
python3 src/publish/build.py               # the site's catalogue data and SVGs, from index.sqlite
```

### Tracing environment

Checking and correcting traces (`src/geometry/review.py`) needs numpy and
OpenCV, and its click-to-outline tool needs PyTorch and Hugging Face
transformers (SAM 2, Meta's `facebook/sam2.1-hiera-small` weights, about
180 MB, fetched once into `~/.cache/huggingface`). They live in their own
environment beside the repo, so everything else stays standard library only:

```bash
/opt/homebrew/bin/python3.11 -m venv ~/research/crop-circles-env
~/research/crop-circles-env/bin/pip install torch torchvision numpy opencv-python-headless scikit-image "transformers>=4.56" pillow
~/research/crop-circles-env/bin/python src/geometry/trace.py trace <id> # trace with the vectoriser
~/research/crop-circles-env/bin/python src/geometry/vectorise.py <id>  # re-vectorise an existing draft
~/research/crop-circles-env/bin/python src/geometry/cropmap.py <id>    # its probability map, into the cache
~/research/crop-circles-env/bin/python src/geometry/review.py serve    # review drafts at http://127.0.0.1:8767
~/research/crop-circles-env/bin/python -m unittest discover tests      # all tests, none skipped
```

(The `sam2` package on PyPI is not Meta's: SAM 2 comes through transformers.)
