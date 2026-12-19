# Paul Vigay's International Crop Circle Database (recovered)

Recovered from the Internet Archive's Wayback Machine on 2026-12-19. The live
site (`ccdb.cropcircleresearch.com`, earlier
`www.cropcircleresearch.com/cgi-bin/CCdb`) has been offline since some time
after Paul Vigay's death in 2009, and no other copy was found.

## Files

| File | In repo | What it holds |
|---|---|---|
| `records.csv` | yes | One row per formation: facts only |
| `<cache>/vigay_iccdb/records.jsonl` | no | Same records plus free text (description, odd effects, notes, farm and contact details) |
| `<cache>/vigay_iccdb/raw/`, `manifest.jsonl` | no | Every page as fetched, with Wayback timestamp, URL and fetch date |

`<cache>` is `~/research/crop-circles-cache` (set `CC_CACHE` to change it).

## Columns of `records.csv`

| Column | Notes |
|---|---|
| `vigay_id` | Vigay's ID with a 4-digit year, e.g. `uk2001ab` (printed as `uk01ab` on 2001 pages) |
| `year` | year as the record states it |
| `id_year` | year in the ID; differs from `year` for a few records |
| `id_country_code` | country prefix of the ID (`uk`, `as` = Austria, `au`, `ca`, ...) |
| `country`, `county`, `place` | as the record states them |
| `date_created`, `date_reported` | as printed, e.g. `11th May`; often a month only, or blank |
| `crop` | as printed |
| `os_grid_ref` | UK Ordnance Survey grid reference where given |
| `has_description`, `has_odd_effects` | whether the local record holds that text |
| `record_page` | where the fields came from: `info` (2011–15 page), `ccdb2`/`ccdb` (2001–02 page) or `list` (a row in a list or search page) |
| `capture_timestamp`, `wayback_url` | the capture used, so every row can be checked |

## How it was collected

`src/ingest/vigay.py` queries the Wayback index (CDX) for every capture of
the database's pages, picks the best page for each formation (the 2011–15
record page, then the 2001–02 pages, then search-result rows) and fetches it
once, one request every 3.5 seconds, with backoff. It then fetches every
captured list page. `src/ingest/vigay_parse.py` parses the pages; fields from
a full record page win over list rows.

## Caveats

- **Not complete.** The Wayback Machine captured only part of the database;
  formations never captured are missing.
- **Fields are the database's, not ours.** Dates, places and crops are as
  Vigay or his contributors entered them. Nothing here has been checked
  against other archives yet.
- **Descriptions contain claims.** Some say who made a formation (e.g. an
  artist, a TV commission). They belong in the claims layer, with Vigay's
  database as the source, not in the observations.
- **Copyright.** Text and diagrams are © Paul Vigay or their contributors,
  and the site claimed database right. This CSV holds facts only; free text
  and diagrams stay out of the repo. Check database right before publishing
  (see `docs/sources.md`).
- **Personal data.** Visitor comments (names, emails) are cut off before
  parsing and never stored in parsed form. Farm and contact details stay in
  the local file.
