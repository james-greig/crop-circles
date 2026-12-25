-- Crop formation index. See docs/data-model.md.
-- No field anywhere records origin ("man-made", "genuine"): origin exists only
-- in hypothesis_scores, filled in Phase 4.

PRAGMA foreign_keys = ON;

-- Archives and other sources, with their stance recorded as data.
CREATE TABLE sources (
    source        TEXT PRIMARY KEY,          -- e.g. vigay_iccdb, crop_decoder
    name          TEXT NOT NULL,
    url           TEXT,
    owner         TEXT,
    stance        TEXT,                      -- in the owner's own words where possible
    terms         TEXT,                      -- copyright / reuse terms as stated
    robots        TEXT,                      -- robots.txt summary at collection time
    notes         TEXT
);

CREATE TABLE formations (
    id                  TEXT PRIMARY KEY,    -- CC-<year>-<ISO country>-<nnnn>
    name                TEXT,
    date_found          TEXT,                -- ISO date, truncated to its precision
    date_found_precision TEXT CHECK (date_found_precision IN ('day','month','season','year','unknown')),
    date_appeared       TEXT,                -- when it is said to have formed, if reported
    date_appeared_precision TEXT CHECK (date_appeared_precision IN ('day','month','season','year','unknown')),
    country             TEXT,                -- ISO 3166-1 alpha-2 (historical codes allowed, e.g. YU)
    region              TEXT,
    place               TEXT,
    lat                 REAL,
    lon                 REAL,
    location_precision_m REAL,
    location_method     TEXT,                -- gps, os_grid_ref, source_latlon, map_estimate, place_name, os_grid_ref_page, os_grid_ref_inferred, gazetteer (src/geo)
    crop                TEXT CHECK (crop IN ('wheat','barley','oilseed_rape','maize','grass','oats','rye','other','unknown')),
    crop_raw            TEXT,                -- as the source wrote it
    diameter_m          REAL,
    area_m2             REAL,
    element_count       INTEGER,
    symmetry_order      INTEGER,
    has_encoded_content TEXT CHECK (has_encoded_content IN ('yes','no','unknown')) DEFAULT 'unknown',
    status              TEXT CHECK (status IN ('draft','reviewed')) DEFAULT 'draft'
);

-- Each archive's record of a formation, as fetched.
CREATE TABLE source_records (
    formation_id  TEXT NOT NULL REFERENCES formations(id),
    source        TEXT NOT NULL REFERENCES sources(source),
    source_ref    TEXT NOT NULL,             -- the archive's own ID
    url           TEXT,                      -- where the record was read (e.g. Wayback capture)
    fetched_at    TEXT,
    raw           TEXT,                      -- JSON: the source's fields (facts; no images)
    PRIMARY KEY (source, source_ref)
);

-- Photo URLs from each archive (src/ingest/photos.py). Links only: photos are never stored.
CREATE TABLE photos (
    formation_id  TEXT NOT NULL REFERENCES formations(id),
    source        TEXT NOT NULL REFERENCES sources(source),
    source_ref    TEXT NOT NULL,
    photo_url     TEXT NOT NULL,
    how           TEXT,                      -- img (shown on the page), link (linked full size), listed (the archive's photo list)
    credit        TEXT,                      -- photographer, where the archive names one
    page_url      TEXT,                      -- the archive page it was found on
    PRIMARY KEY (source, source_ref, photo_url)
);

CREATE TABLE observations (
    obs_id        INTEGER PRIMARY KEY,
    formation_id  TEXT NOT NULL REFERENCES formations(id),
    kind          TEXT NOT NULL,             -- construction_mark, stem_bending, node_changes, soil_sample,
                                             -- magnetic, radiation, witness_light, witness_sound, animal_behaviour,
                                             -- equipment_failure, time_window, report_basis, other
    negated       INTEGER NOT NULL DEFAULT 0, -- 1: looked for and not found ("no footprints")
    detail        TEXT,
    reported_by   TEXT,
    reported_at   TEXT,
    source_url    TEXT,
    confirmed_by  TEXT,
    method        TEXT,
    reviewed_by   TEXT                       -- who confirmed the row from the review queue (data/review)
);

CREATE TABLE claims (
    claim_id      INTEGER PRIMARY KEY,
    formation_id  TEXT NOT NULL REFERENCES formations(id),
    claim         TEXT NOT NULL,             -- made_by_named_team, commissioned, hoax, non_human, natural, government,
                                             -- not_human_made, not_natural, other
    claimant      TEXT,
    claimant_stake TEXT CHECK (claimant_stake IN ('maker','researcher','believer_group','debunker','press',
                                                  'government','landowner','other','unknown')),
    claimed_at    TEXT,
    evidence_offered TEXT,                   -- plans, footage, photos_before, none
    evidence_dated_before_formation TEXT CHECK (evidence_dated_before_formation IN ('yes','no','unknown')),
    source_url    TEXT,
    detail        TEXT,                      -- short note in our words
    reviewed_by   TEXT
);

CREATE TABLE press_reports (                 -- one row per report; a formation's first press date is its earliest row
    report_id     INTEGER PRIMARY KEY,
    formation_id  TEXT NOT NULL REFERENCES formations(id),
    publication   TEXT NOT NULL,             -- newspaper, agency, or radio or television news
    published_at  TEXT NOT NULL,             -- the full day
    says_origin   TEXT,                      -- what the report says about origin, in our words
    source_url    TEXT NOT NULL,             -- where the report and its date were found
    reviewed_by   TEXT,
    UNIQUE (formation_id, publication, published_at)
);

CREATE TABLE encoded_content (
    content_id    INTEGER PRIMARY KEY,
    formation_id  TEXT NOT NULL REFERENCES formations(id),
    kind          TEXT CHECK (kind IN ('binary','ascii','digits','star_map','diagram','other')),
    raw           TEXT,
    decoded       TEXT,
    decoded_by    TEXT,
    knowledge_date TEXT
);

CREATE TABLE context (
    formation_id  TEXT PRIMARY KEY REFERENCES formations(id),
    darkness_hours REAL,
    weather       TEXT,
    distance_to_road_m REAL,
    distance_to_site_m REAL,
    nearest_military_or_research_site TEXT,
    distance_m    REAL,
    media_events  TEXT
);

CREATE TABLE geometry (                    -- accepted traces, loaded from data/geometry/<id>.json
    formation_id  TEXT PRIMARY KEY REFERENCES formations(id),
    json_path     TEXT,                      -- the committed master copy
    method        TEXT,
    reviewed      TEXT CHECK (reviewed IN ('yes','no')) DEFAULT 'no',
    shapes        INTEGER,                   -- number of shapes in the design
    across_m      REAL,                      -- the design's width, centre to furthest edge x 2
    design        TEXT,                      -- the trace JSON (not in the CSV export)
    svg           TEXT                       -- the drawing the site shows (not in the CSV export)
);

CREATE TABLE hypothesis_scores (
    formation_id  TEXT NOT NULL REFERENCES formations(id),
    hypothesis    TEXT NOT NULL CHECK (hypothesis IN ('A','B','C','D','E','M1','M2','M3','M4')),
    score         REAL,
    verdict       TEXT,                      -- fits / does not fit / unexplained (no evidence) / evidence of a message ...
    supporting    TEXT,                      -- JSON list of items with reasons
    weakening     TEXT,
    scored_at     TEXT,
    PRIMARY KEY (formation_id, hypothesis)
);

-- Records reviewed by hand as outside the study's scope (data/review/scope.csv, src/ingest/review.py).
-- A formation with no row here is in scope. Rows are kept, not deleted, so the judgement is visible.
CREATE TABLE scope (
    formation_id  TEXT PRIMARY KEY REFERENCES formations(id),
    verdict       TEXT NOT NULL CHECK (verdict IN ('not_crop_formation')),
    kind          TEXT NOT NULL CHECK (kind IN ('not_in_plants','no_formation_pictured','commentary_page','mistaken_report')),
    reason        TEXT NOT NULL,             -- in our own words
    evidence      TEXT,                      -- what was looked at (source and reference)
    reviewed_by   TEXT,
    reviewed_at   TEXT
);
