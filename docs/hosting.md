# Hosting

The public site is **mowedbymartians.com**. Visitors only read: they
browse formations, view geometry and download the dataset. Only our pipeline
writes data.

## Master copy and published copy

- **Master copy**: the SQLite database and its CSV exports in this repo
  ([data-model.md](data-model.md)). All changes are made here, through the
  Python pipeline, and reviewed as git diffs.
- **Published copy**: what the site serves. It is rebuilt from the master
  copy on each publish and is never edited by hand, so the site can always
  be rebuilt from the repo.

## Pieces (Cloudflare)

| Piece | Holds | Why |
|---|---|---|
| D1 | The published tables | It is SQLite, so the same schema and queries work unchanged |
| R2 | Geometry SVG and JSON files, and the dataset downloads | File storage with no charge for downloads |
| Workers (or Pages) | The website and any query endpoints | Reads from D1 and R2 |

At this scale (around 10,000 formations, no photos) we expect to stay within
the free tier. Check current limits before launch.

If the site needs no live search or filtering, a simpler option is to build
every page as a static file at publish time and skip D1.

**Chosen for now (2026-12-21): static files.** The catalogue, which is the
home page, loads one JSON file of every formation (about 3 MB, 0.4 MB
compressed) and searches it in the browser, so D1 is not needed yet. It
has a list view and a globe that marks each located formation with an ×;
clicking one shows the record and its traced SVG. The SVGs and trace JSON
are served from `site/public/geometry/` as static assets. Move them to R2 if
the file count nears the Workers static asset limit (20,000 files on the
free plan; two files per traced formation).

## What goes online

- Our own records: formations, observations, claims, encoded content,
  context and, once Phase 4 is done, hypothesis scores. The catalogue leaves
  out records reviewed as not crop formations (the `scope` table in
  [data-model.md](data-model.md#scope)); they stay in the index.
- Our derived geometry (SVG and JSON).
- For each formation, links to every archive that lists it.
- The full dataset as versioned downloads (SQLite and CSV), each with its
  publish date.

What does not go online:

- **Photos.** Never served. Each formation links to the archive's own photo
  page instead ([sources.md](sources.md)).
- **Raw fetched records** (`source_records.raw`). Only the source name, its
  ID and URL are shown.

## Publishing

1. Run the pipeline to build the SQLite database (`python3 src/db/build.py`),
   which loads the accepted traces and their SVGs into the `geometry` table.
2. Build the site's files from it (`python3 src/publish/build.py`). The build
   refuses to run if IDs repeat or a row points to a formation that is not
   there, and it publishes only listed columns: no raw records, no photo URLs.
3. Upload the dataset downloads to R2 (planned).
4. Deploy the site (`cd site && npx wrangler deploy`) and tag the commit with
   the publish date, so each version of the site matches a commit.

The globe's coastlines (`site/public/data/coast.json`) are Natural
Earth 1:50m, public domain, made by `src/publish/coast.py`; they are
committed and need rebuilding only if that input changes.

## Domain and account

mowedbymartians.com was registered through Cloudflare Registrar on
2026-12-19 and renews automatically. It sits in its own Cloudflare account,
"Mowed by Martians" (mbm for short), apart from any other work.

The site is a Worker deployed from `site/` with `npx wrangler deploy`,
serving both the bare domain and www. The home page is the catalogue; it
replaced the animated holding page on 2026-12-21 (the holding page is in git
history). Any unknown path, `/formations/` included, serves the home page.
`/about` (`site/public/about.html`) explains the project in plain language,
with its stages and results so far. It is written by hand, not built from the
index: update its numbers, checklists and "progress as of" date when a stage
moves on or a test is run.
Each finding on it links to a result page, `/results/<slug>`
(`site/public/results/`), written by `src/publish/results.py`. Their numbers
come from the committed ledgers (`data/analysis/holdout_results.csv`,
`registry.csv`, the T-D2 review tables, `data/reference/timed_builds.csv`)
and their verdicts are recomputed and checked against the words, but the
words are in the script: when a test is run or a decision changes, edit the
script and rerun it (`src/publish/build.py` also reruns it).
Wrangler's login must include the Mowed by Martians account.

A private R2 bucket, `crop-circles-private`, is planned in the same account
to back up the files that never go in git. R2 is not switched on in that
account yet. This bucket is separate from the public R2 storage described
above.

## Later

If visitors ever need to write (send in new formations, suggest
corrections, comment), add accounts and a write path then. Supabase, or D1
behind a sign-in, would both work. Anything sent in goes to a review queue
and enters the master copy only through the pipeline.
