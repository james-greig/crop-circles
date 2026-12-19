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

## What goes online

- Our own records: formations, observations, claims, encoded content,
  context and, once Phase 4 is done, hypothesis scores.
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

1. Run the pipeline to build the SQLite database.
2. Run the checks: IDs unique, every row points to a real formation, no
   photo files or raw records in the output.
3. Export the published tables and load them into D1.
4. Upload geometry files and the dataset downloads to R2.
5. Deploy the site and tag the commit with the publish date, so each
   version of the site matches a commit.

## Domain and account

mowedbymartians.com was registered through Cloudflare Registrar on
2026-12-19 and renews automatically. It sits in its own Cloudflare account,
"Mowed by Martians" (mbm for short), apart from any other work.

The site is a Worker deployed from `site/` with `npx wrangler deploy`,
serving both the bare domain and www. For now it shows a holding page.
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
