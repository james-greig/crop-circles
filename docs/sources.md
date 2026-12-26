# Sources survey

First survey 2026-12-19; completed the same day with UK and US researcher
archives, national archives outside the UK and USA (searched in their own
languages), the Internet Archive copy of Paul Vigay's database, and official
and declassified records.

No archive offers a bulk export, an API or a data licence. No country outside
the UK has a maintained national database with GPS. The index will be built by
scraping archive pages (see [Collection rules](#collection-rules)); we do not
contact archive owners.

Each archive's **stance** is recorded as data, in its own words where
possible, so the claims layer can weigh it. It is not a judgement of the
archive.

## Collection order

Suggested order for Phase 1, largest and best-structured first.

| # | Source | Why | Est. records |
|---|---|---|---|
| 1 | Crop Decoder | Aggregates five archives, has GPS, sitemap | 2,982 (collected) |
| 2 | Vigay's ICCDB, from the Internet Archive | Worldwide 1954–2008, grid refs, crop, dates; no other copy exists | 1,623 (recovered) |
| 3 | Crop Circle Archives / Connector year pages | UK 1978–2026 and international 1990–2026 | 2,502 (collected) |
| 4 | cropcirclesonline.com | Worldwide 1983–2013; GPS only for 2012–13 | 1,320 (collected) |
| 5 | ICCRA | USA 1847–~2005 | 556 of its stated 559 (collected) |
| 6 | KPUFO Agrosymboly | Czech 1970–2018, stable case codes, measured sizes | ~hundreds |
| 7 | CCCRN, from the Internet Archive | Canada 1920s–2013 | 254+ report pages |
| 8 | Basterfield catalogue | Australia 1927–2004, lat/lon where known | ~25–30 relevant |
| 9 | Smaller national lists | Kosmopoisk, DCCA, Kornkreise Schweiz, Campaniolo, Wylatowo, ALSACAT | tens each |
| 10 | Temporary Temples | UK 1994–now, measurements and geometry drawings | not counted |

CCRA (2,850+ formations, mostly scanned paper) and BLT Research are cross-checks
and evidence sources, not bulk sources.

## Formation archives: UK and worldwide

| Archive | Coverage | Fields | Format | Maintained | Terms and robots.txt | Stance |
|---|---|---|---|---|---|---|
| [Crop Decoder](https://cropdecoder.com/about/) | Aggregator of Crop Circle Connector, Crop Circle Archives, Temporary Temples, Lucy Pringle and CCRA; about 2,980 formations, 1927–2026 | date, place, crop, size, photos, link back to source; OS grid refs converted to GPS | HTML and map; sitemap.xml | Yes (2026) | Photos stay the photographer's; no data licence. robots.txt allows all except `/api/` | Not recorded |
| [Crop Circle Connector](https://www.cropcircleconnector.com/) | Largest photo archive, worldwide, by year | photos, write-ups, diagrams, reconstructions | HTML | Yes | [Image policy](https://www.cropcircleconnector.com/anasazi/ImageUsePolicy2004.html): copyright stays with photographers; research use "encouraged", web/commercial use needs permission. robots.txt blocks only `/forum/` | Not recorded |
| [Crop Circle Archives](https://www.cropcirclearchives.co.uk/archives/ccarchives.htm) | The Connector's historical archive (Mark Fussell, Stuart Dike). Year pages 1978–2013; 2014–2021 link out to the Connector; international section 1990–2012; Claudio Dall'Aglio's statistics (2006) | place and county; date and crop only sometimes; no grid ref or size ([1986 example](https://www.cropcirclearchives.co.uk/archives/1986/1986.html)) | static HTML + JPG | Mostly frozen; 2022–26 entries are unlinked text | Was members-only until ~2017, now open. No robots.txt (404) | Not determined |
| [Temporary Temples](https://temporarytemples.co.uk/?p=51) | UK, 1994 to now | photos, map links, approximate measurements, geometry drawings | HTML (WordPress) | Yes | Photos copyright, reuse by permission (sometimes a fee); says the designs are not theirs to own. robots.txt blocks only `/wp-admin/` | Not recorded |
| [cropcirclesonline.com](https://www.cropcirclesonline.com/crop-circles-database.htm) | Worldwide, 1980s–2013 | date, country, place, photo, detail page; GPS in the 2012–13 tables only (detail pages are a photo and caption) | HTML, RSS, summary table, sitemap | No (last record 2013) | Citation allowed with source named; long reuse by permission. robots.txt allows all | Holds its own lightning theory |
| [ICCRA](https://iccra.org/byyear/usaformations-byyear.htm) | USA, 1847–~2005, counts per year | state, county, date, crop; report pages with descriptions, witness and lab notes, and origin claims (kept in the cache) | HTML | No (2015) | © ICCRA, no licence. robots.txt allows all | Not recorded |
| [International Crop Circle Database](https://ccdb.cropcircleresearch.com/) (Paul Vigay, d. 2009) | Worldwide, 1954–2008; see [below](#vigays-database-in-the-internet-archive) | full record fields | was a CGI database | Dead (DNS failure) | © Paul Vigay; later pages claim database right. 2005 robots.txt disallowed `/cgi-bin` and image folders | Not recorded |
| [CCRA, Crop Circle Research Archive](https://circleresearcharchive.com/mast/the-database/) (Barry Reynolds, Andy Thomas) | "Nearly 17,000 pieces of information" on 2,850+ formations, 1927 to early 2000s: 1,300+ surveys, 10,000+ photos, 3,000+ shadow diagrams. Holds Michael Green's CCCS papers (donated May 2023), CCCS branch newsletters and the CCCS Bulletin | not stated | scanned paper and web pages; no download seen | Yes (update 14 Dec 2026) | No terms stated. Standard WordPress.com robots.txt | No position on origin; seeks "purpose and/or meaning" |
| [Lucy Pringle](https://cropcirclephotographs.co.uk/) (lucypringle.co.uk redirects here) | Photos 2015–2026; 1990–2014 said to be on a "previous site", not found | photos, letters; no structured data | WordPress HTML | Yes (Dec 2026) | "All content Copyright"; photos sold. robots.txt allows all. **Pages carry injected spam links: the site may be compromised** | Physiological-effects researcher (hormones, "alpha blocking", 800+ personal reports, grain protein, germination), no methods or papers cited; on origin, "no definite answer" ([source](https://cropcirclephotographs.co.uk/crop-circle-research-uk-lucy-pringle-latest-findings/)) |
| [Colin Andrews](https://www.colinandrews.net/) | Narrative pages 1983–1994 and 2009–2016; no database. *The Andrews Catalog* (2011, ISBN 9780983442707), a book of patterns 1983–2003, publisher cites 10,000+ formations | narrative | HTML; book | No (posts moved to Facebook) | "All photos and graphics are the copyright of Colin Andrews". robots.txt unrestricted. No evidence of a donated archive | 1999–2000 assessment: "approx 80%" man-made at that time; in 1989 said "the answer rests in nature" |
| [Crop Circle Archive](https://cropcirclearchive.com/) | A few curated records (CCA-001 onwards) | name, place, date, type, geometry, history, sources | HTML (Shopify) | Yes | Not stated. robots.txt allows all | Not recorded |
| [Decoding the Codes](https://cropcircle-q54xdfym.manus.space/about) | Claims 4,739 formations from Connector, ICCRA, BLT and Colin Andrews | unknown | unknown | unknown | Refused our request (403). Says some images are AI reconstructions. Cross-check only | Not recorded |
| [GCE predictor CSV](https://digitaleuan.github.io/gce_predictor/) | ~22 UK formations, 2024–2026 | full structured fields incl. lat/lon, crop, diameter, solar data | CSV | Yes | None stated. Field-design reference | Not recorded |

## Formation archives outside the UK and USA

| Country | Archive | Coverage | Fields | Format | Maintained | Terms and robots.txt | Stance |
|---|---|---|---|---|---|---|---|
| Czech Rep. | [KPUFO "Agrosymboly"](https://www.kpufo.cz/oblasti/agr/agro.htm) (Klub psychotroniky a UFO, Plzeň) | Year tables 1970–2015 at `/oblasti/agr/cc/cc/ccYYYY.htm`; case list to 2018; grass cases; one Slovak case; [chart 1972–2009](https://www.kpufo.cz/oblasti/agr/cc/ccweb/graf_cr.htm) | stable code (e.g. `CC.2018.07.07.CZ.LI`), district, place, date found, shape with measured sizes, location, crop; some marked "padělek" (fake); no GPS | static HTML framesets, cp1250 | Section last updated 2015 | "(c) Klub psychotroniky a UFO". No robots.txt | "A clear anomalous phenomenon" |
| Russia, Belarus | [Kosmopoisk cereology](https://kosmopoisk.org/cereology/index.html) | Own circle catalogue (~20 years), codes like `N 2009-8-СКт`; yearly season summaries ([2009](https://kosmopoisk.org/articles/itogi_geoglificheskogo_sezona-2009_1244.html)); incl. snow and grass | date, place, size, confirmed or not | HTML articles | Last post June 2018 | robots.txt allows these sections | Some evidence "speaks for UFO involvement"; also files many cases as wind or hail |
| Netherlands | [Dutch Crop Circle Archive](https://www.dcca.nl/nieuw.htm) (Robert Boerman) | 2005–2012, numbered yearly lists (2012: 16) | place, province, date, photos | HTML | Frozen 2012 | No robots.txt; no contact page found | Neutral-sceptical; openly asks whether van den Broeke is genuine |
| Netherlands | Robbert van den Broeke archive | 2009–2015 pages, Wayback only | per-formation pages | HTML | Dead (404) | **robots.txt blocks all crawlers: do not collect** | Claims personal involvement |
| Netherlands | Dutch Centre for Crop Circle Studies (dccs.nl) | — | — | — | Lost; domain sold | — | — |
| Switzerland | [Kornkreise Schweiz](https://kornkreiseschweiz.ch/) (Lindenberg Energie GmbH) | Year pages 2019, 2022, 2025, 2026; map of "around 80" Swiss formations in progress | per-formation pages | HTML | Yes (June 2026) | "© 2026 All rights Reserved". robots.txt allows all. Sells books | "Some clearly man-made; for others no clear answer" |
| Germany | [FGK](https://www.fgk.org/) (Frank & Anke Peters) | Year pages 2020–2025; Germany, Poland, France, England | per-formation | JavaScript-loaded | Yes | **robots.txt `Disallow: /`: do not collect** | Not recorded |
| Germany | kornkreise-forschung.de (Andreas Müller) | To 2015 | — | Wayback only | Dead; Müller now posts on [grewi.de](https://www.grewi.de/) | — | Not recorded |
| Germany | [kornkreise.info](http://www.kornkreise.info/schwochow/texte/text03.html) (Jan Schwochow) | National figures: ~330 German formations 1991–2004, peak 63 in 2003 | counts | HTML | No | — | Sceptic; says makers known for 70% |
| Italy | [Margherita Campaniolo](https://www.margheritacampaniolo.it/crop%202004/database_crop_italy_2004.htm) | Year tables 2003–2005 (2004: 12 formations) | dates created and found, town, province, region, crop, photo, report | HTML | No (2005) | Copying needs "explicit prior agreement". No robots.txt | Case by case |
| Italy | [CICAP crop section](https://www.cicap.org/crops/) | Case archive size unknown | — | HTML | — | Behind a Cloudflare bot check (403). robots.txt: max 1 request per 5 s, 01:00–06:45 UTC only | Sceptic association; makes demonstration formations |
| Italy | [cerchinelgrano.info](https://www.cerchinelgrano.info/) | Reports page, no database | — | HTML | No (2015) | robots.txt allows all | Not recorded |
| Poland | [Wylatowo portal](https://wylatowo.pl/tag/agroglify/) | Wylatowo formations 2000–2010 | dimensions, photos, witness reports | HTML | No | robots.txt allows all | Local; reports an unclaimed 2008 prize for proof of human making |
| France | [ALSACAT](https://ufology.patrickgross.org/alsacat/2019-06-17-blaesheim.htm) (Patrick Gross) | Alsace cases | GPS with uncertainty radius, sources, file history | HTML | — | No robots.txt | Sceptical |
| Canada | CCCRN, Canadian Crop Circle Research Network (Paul Anderson) | 254 formation report pages, 1920s–2003 (peak 25 in 1990), year pages to 2013, plus "randomly downed areas" | field reports, photos, diagrams | [Wayback only](https://web.archive.org/cdx/search/cdx?url=www.cccrn.ca/*); 2001–03 bulletins mirrored at [ufobc.ca](https://ufobc.ca/Supernatural/Cropcircles/) | Dead (domain parked) | — | Not captured |
| Australia | [Basterfield, "A Catalogue of Australian Physical Trace Cases"](https://project1947.com/kbcat/kbtrace0505.htm) | 1927–2004, ~150 entries, ~25–30 flattened or swirled areas and "nests" | number, date, place, state, time, trace-type code, lat/lon where known, description, sources | HTML | No (2005) | "Compiled and copyright © 2005" | Records UFO context and ordinary explanations alike |

**No archive found:** Belgium, Ukraine, Hungary, Sweden, Norway, Denmark,
Slovakia, Austria (a museum only), Japan, Spain, Portugal, Brazil, Mexico,
Argentina, Chile, India, China, New Zealand. These countries have news reports
and individual cases only; see [Cases with official
involvement](#cases-with-official-involvement).

## Vigay's database in the Internet Archive

- **Holdings**: 1,665 URLs on `ccdb.cropcircleresearch.com` (captured
  2005–2019) and 9,698 across the whole domain. The database also ran on
  `www.cropcircleresearch.com/cgi-bin/CCdb` and `CCdb2` (2001–02).
- **Records**: 1,415 distinct formation IDs (UK 1,211, Canada 41, Australia
  40, Germany 30, USA 23, France 14, others), 1954–2008. About 1,227 have a
  full-detail capture; summary rows bring that to about 1,406. The live
  database probably held 2,000–3,000, so this is roughly half to two thirds.
- **IDs**: country, year, letters, e.g. `uk2001ab` (2-digit years such as
  `uk01ab` normalise to 4 digits).
- **Usable URL forms**: `cgi-bin/CCdb?d=<id>` and `CCdb2?d=<id>` (2001–02,
  full); `info.cgi?d=<id>` (2011–15, full); `?d=x&k=<id>` (2006–08,
  summaries); ~290 list pages of 50 rows each. `?d=<id>` captures from
  2005–06 hit a paid-account login wall and are useless.
- **Fields**: ID, location, country, county, dates created and reported,
  description, odd effects, notes, crop, OS grid ref, farm, contact, diagram,
  photo and report links. Visitor comments hold names and emails: drop them.
- **No other copy** found (web, GitHub, the Connector).
- **Risk**: one timestamp returned "excluded from the Wayback Machine";
  access could change, so recover soon.
- **Recovered (2026-12-19)**: 1,623 formations, 1954–2008, from 1,251 full
  record pages and 3,126 list rows (2,097 fetches; 2 refused). 247 of them
  appear only on list pages. 29 IDs seen in the index could not be
  recovered, mostly UK 2003–04. 436 have an OS grid reference. Facts only
  in `data/sources/vigay_iccdb/records.csv`; see its README.

## Dated claims and press reports

Makers' own sites, blogs and newspaper sites, with their access rules and likely
yield, are surveyed in [evidence-collection.md](evidence-collection.md#sources-surveyed-2026-12-25).

## Physical-evidence research

Studies of where, when and how formations appear are in
[prior-work.md](prior-work.md).

- **[BLT Research](https://www.bltresearch.com/)** (Burke, Levengood,
  Talbott; non-profit since 1999 with Rockefeller funding; Nancy Talbott
  president): about 300 formations sampled in 7 countries. 20 lab reports
  online (mostly 1995–2003, 2010–11), 6 field reports (2006–09). Node
  elongation, expulsion cavities, germination, magnetic particles. Dormant
  since about 2013–16. Stance: board-flattening is "inadequate" as an
  explanation and man-made circles are "relatively small" in number.
  **robots.txt blocks AI crawlers and signals `ai-train=no, use=reference`:
  cite its reports, do not bulk-collect.**
- **Peer-reviewed papers**: Levengood 1994, *Physiologia Plantarum*
  92:356–363; Levengood & Burke 1995, *J. Scientific Exploration* 9(2):191–199;
  Levengood & Talbott 1999, *Physiol. Plant.* 105:615–624.
- **Critiques and replications**:
  - Grassi, Cocheo & Russo (CICAP), "Balls of Light: The Questionable Science
    of Crop Circles", *JSE* 19(2), 2005: the data show only node differences
    between flattened and standing plants; faults in sampling, statistics and
    controls. Haselhoff replied; authors answered in *JSE* 21(3):576–582, 2007.
  - Haselhoff 2001, comment in *Physiol. Plant.* 111:123–125, supporting a
    point-source ("ball of light") model (not yet checked against the
    journal).
  - Haselhoff, Boerman & Bobbink 2014, [*JSE* 28(1)](https://journalofscientificexploration.org/index.php/jse/article/view/701):
    a man-made control circle "could not reproduce" the Hoeven 1999 node
    anomalies.
  - Note for scoring: the replications come from researchers inside the
    field and the critiques from a sceptics' organisation; neither is
    independent in the sense of [hypotheses.md](hypotheses.md).
- Ohtsuki & Ofuruton, *Nature* 350:139 (1991): laboratory plasma fireballs
  linked to circle patterns.
- Patrick Gross's English pages on node analysis (ufology.patrickgross.org).

## Geometry and construction sources
- Bert Janssen's construction-line analyses on Crop Circle Connector.
- Crop Circle Connector reconstruction pages (e.g. Hackpen Hill 2017, Cocum
  Farm 2019): step-by-step constructions.
- Andrew Glassner, "Crop Art", IEEE Computer Graphics and Applications, 2004:
  how makers lay out lines, circles and arcs.

## Official and declassified records

Overall: very little. **No document found links named makers, debunking
efforts or media campaigns to any agency.** Several documents explicitly deny
involvement or say no records exist. For hypothesis B, both facts are data:
absence in released files is not the same as absence of involvement, but
explicit denials are recorded as claims with a government stake.

### USA
- **CIA reading room**: one hit, a STARGATE-collection monograph
  ([CIA-RDP96-00792R000400300004-7](https://www.cia.gov/readingroom/document/cia-rdp96-00792r000400300004-7)),
  whose only mention is a footnote calling Ralph Noyes "a former Ministry of
  Defence official who is involved with UFOs and Crop Circles".
- **FBI Vault**: no hits.
- **NSA**: its [FOIA page](https://www.nsa.gov/Helpful-Links/NSA-FOIA/Frequently-Requested-Information/UFO-and-Other-Paranormal-Information/)
  lists "Crop Circles" among terms where "no responsive material has been
  located".
- **NARA catalogue**: 49 incidental hits for "crop circle"; none in the 2023
  UAP Disclosure Act collection (RG 615). Worth reading: Air Force "Roswell
  Report Source Files" letter (naId 40989210); a Project Blue Book case file
  (naId 302544075); National Security Council record 9506127 (1995, partly
  restricted); Clinton White House "Subject Files on Outer Space" (case
  243544).
- **AARO historical report Vol. I (2024)**, DIA, DoD, USDA: nothing found.
- **The Black Vault**: "Enigma Penetration: Crop Circles – Psi Tech Final
  Project Report", June 1992, 12 pages; private collection, no agency named.

### UK
- **Hansard written answers, 1989** (Open Parliament Licence), all found:
  - 11 Jul, Agriculture: no arrangements for recording circles.
  - 11 Jul, MoD: not investigating; satisfied they are not caused by service
    helicopters.
  - 21 Jul, Agriculture: most likely wind plus soil-fertility effects on
    lodging-prone cereals.
  - 26 Jul, Home Office: Hampshire and Wiltshire police made no
    investigations.
  - 17 Oct, MoD: [not aware of any official assistance](https://api.parliament.uk/historic-hansard/written-answers/1989/oct/17/cornfield-circles)
    by service personnel to civilian investigators.
- **MoD UFO files (TNA, DEFE 24)**, 2008–13 releases: DEFE 24/1970 (the
  1989–90 PQs); DEFE 24/2038 (Swedish students' enquiry); a ~2006 FOI response
  on the Army's alleged role in Operation Blackbird, bundled in DEFE 24/2065
  ([Black Vault copy](https://documents.theblackvault.com/documents/ufos/UK/defe-24-2065-1.pdf),
  OCR unreadable). Some files are viewable only in person.
- **TNA Discovery**: two non-TNA holdings: Museum of English Rural Life,
  D CSSM/C26 (1989–90 notes and photos); Goldsmiths, ORAM/6/1/048 (Daphne
  Oram notebook 1990–91).
- **Operation Blackbird**, July 1990, Wiltshire: Colin Andrews' watch,
  funded mainly by the BBC and Nippon TV, with Army help. The circles that
  formed held a board game and a crucifix and Andrews conceded a hoax. Claims
  that the Army staged it have no named source so far; the FOI file above is
  the place to check.
- Wiltshire Police and Council: no FOI disclosures found.

### Other countries
- **France, GEIPAN** (CNES): case database of ~3,400 cases with free Excel
  exports; hosts the [Rapport VECA](https://geipan.fr/sites/default/files/Rapport_VECA.pdf)
  (Gilles Munsch, 1993) on a 1991 study trip to English formations.
- **Canada, Library and Archives Canada** UFO files (~10,000 pages): the 1967
  Duhamel, Alberta circles were listed as unsolved in a November 1967 memo
  (secondary sources; database returned 403).
- **Australia, National Archives**: A703, 580/1/1 Part 5 (1965–66) and
  J63 5/40/Air Part 1 reportedly hold the 1966 Tully "nests" material.
- **Brazil**: Air Force UFO collection at the National Archive (740+ items,
  login needed): no crop-circle items visible.
- Chile, Uruguay, Italy, New Zealand, Germany, Japan, Russia: nothing found.

## Cases with official involvement

Useful for the claims layer: each is a claim with a government, police or
scientific stake.

| Year | Place | Body | Finding |
|---|---|---|---|
| 1966 | Tully, Queensland, AU | Police; RAAF / Dept of Air; Univ. of Queensland | RAAF: "willy willies" or waterspouts; university: no unusual radioactivity ([Chalker](https://project1947.com/forum/bctully.htm)) |
| 1967 | Duhamel, Alberta, CA | Defence scientist | Inconclusive; listed unsolved |
| 1969 | Glenorchy, Tas; La Perouse, NSW, AU | Police; RAAF | Judged hoaxes ([Basterfield](https://project1947.com/kbcat/kbtrace0505.htm)) |
| 1970, 1995 | Boggabri; Bonny Glen, AU | CSIRO | See Basterfield |
| 1973 | Bordertown, SA, AU | Police forensic squad | Could not explain the marks |
| 1990 | Yoshinogari, Saga, JP | Police | Investigated as a malicious prank |
| 1990 | Sasaguri, Fukuoka, JP | Physicist Y. Ohtsuki | Called it plasma; 12 students later confessed (Oct 1991) |
| 2008 | Ronda, ES | Police; lab in Seville | Concluded human-made ([Caravaca](http://caravaca.blogspot.com/2015/09/circulos-de-la-cosechas-en-espana.html)) |
| 2011 | Sleman, Yogyakarta, ID | Indonesian Air Force | Sent a helicopter ([Jakarta Post](https://www.thejakartapost.com/news/2011/01/25/mysterious-crop-circle-found-farmer-yogyakarta.html)) |
| 2012 | Jimo, Qingdao, CN | Local weather bureau | Suggested a tornado |
| n.d. | Boskovice, CZ | Police | Investigated as criminal damage ([Novinky](https://www.novinky.cz/clanek/krimi-v-polich-u-boskovic-se-objevil-zahadny-obrazec-233621)) |
| — | Argentina | INTA (agricultural institute) | Farmer asked for sample testing; result unknown |
| 2008– | Ipuaçu, Santa Catarina, BR | Town council; UFSC; Epagri | Council promotes the site; university and agency only commented in the press |

## Per-year counts for cross-checking

- Germany: ~330 formations 1991–2004, peak 63 in 2003 (Schwochow).
- Czech Republic: KPUFO chart 1972–2009; 1998: 26 rows in its table (a
  secondary page says 29).
- Canada: CCCRN report pages by year (peak 25 in 1990; 16–23 a year in
  1998–2003).
- Italy 2004: 12 (Campaniolo). France 2019: about 6. Russia 2009: 8
  (Kosmopoisk); Krasnodar about 40% of Russian cases (Interfax, 2015).
- Switzerland: about 80 known formations in total; none reported in 2025.
- UK: Vigay ICCDB gives 40–100 a year 1990–2008.

## The merged index (2026-12-19)

Built by `python3 src/db/build.py` from five sources. Exports are in
`data/index/`.

| Source | Records | Notes |
|---|---|---|
| Vigay's ICCDB | 1,623 | loaded first, so its values win |
| Crop Decoder | 2,982 | joined to Vigay through Lucy Pringle codes; 44,529 photo links (two thirds credited) and 4,327 report links |
| Crop Circle Connector | 2,502 | listing pages only: 2,165 UK, 306 international, 31 rumours; 1980s–2026 |
| cropcirclesonline | 1,320 | GPS for 2012–13 only |
| ICCRA | 556 | USA; most are new to the index |
| **Index** | **5,246 formations** | 2,355 merges by the de-duplication pass, 549 of them settled by review; 33 wrong joins split; 289 pairs reviewed and kept apart (`match_overrides.csv`) |

- 2,426 formations are in two or more sources; 1,046 of them have coordinates from an archive.
- GB 3,296, US 633, DE 231, IT 213, NL 156, CA 133, CZ 72; 44 have no country.
- Connector UK pages name a county, so those records' country is GB
  "inferred from a UK page" (`country_from = uk_page`).
- **Crop Decoder oddities**: a few of its entries are text fragments rather
  than formations (e.g. "Several people", "The crew of the American plane").
  They are kept as the source gives them and need review, not deletion.
- **Ambiguous pairs reviewed** (December 2026): all 435 pairs the rules
  left apart, in 114 clusters, were decided from the cached archive pages,
  Crop Decoder's own links to the Connector and Lucy Pringle pages, and the
  cached photos. 265 pairs are the same formation (188 merges), 87 are
  different and 83 stay apart for lack of evidence ("unsure"). Each decision
  and its evidence is a row of `data/index/match_overrides.csv`, which the
  build applies; a "same" needs evidence beyond date and place (a link, a
  matching description, size, grid reference or photo).
- **Duplicates inside one source** (December 2026): 35 pairs of records
  from one archive describe one formation and are merged by a reviewed
  "same" (de-duplication's own rules never merge two records of one
  source). Most are Crop Decoder: one record from Lucy Pringle or Temporary
  Temples, often with a slipped date or misspelt place ("Yateley" for
  Yatesbury, 21 June for 21 July), and one linked to the Connector page.
  A few are cropcirclesonline (a table row and a photo page) and Vigay.
- **Wrong joins split** (December 2026): an override marked "different"
  whose records are one formation is split before loading (`dedupe.split`).
  Nine were: two merges by the rules (the Avebury 2005 necklace had been
  joined to an East Kennett wheel; Clifford's Hill 2007 to Cannings Cross),
  and seven Crop Decoder records joined to the wrong Vigay record by their
  Lucy Pringle code (the two Yatesbury 2007 fields carry each other's code;
  also Etchilhampton grid 1997, Lockeridge 2000, Uffington Castle 2006,
  Cannings Cross 2007 and Yatesbury 2008). Each split-off record joined
  its right formation by a reviewed "same".
- **Duplicates found while collecting press reports** (2026-12-25): 34 cases
  where two or more records looked like the formation a press report named
  were compared by place, date, design, links and photos. 28 of 31 pairs were
  one formation; West Kennett 2002, Uffington 2006 and Yatesbury 2008 were
  two each. Checking them also settled three groups (South Field 2008 is one
  formation made over two nights) and turned up a third Lion's Gate 2024
  record, a Beckhampton 2001 pair and a Cley Hill 2020 pair. Four more wrong
  joins were split: a Crop Decoder page about the Milk Hill 2001 galaxy sat
  on Browns Lane, a photo of the Farley Mount tree sat on the Crabwood 2002
  face, and the two Chilbolton 2001 formations held each other's Connector
  page, because the two archives number them the other way round. Long
  Hanborough 1997 is the weakest merge (medium confidence, no photo).
- **Pairs linked by Crop Decoder reviewed** (2026-12-25): all 344 pairs of
  records where a Crop Decoder page linked a Connector page on another record
  were compared by text, date, links and photos, so that no formation gains
  sources only because a press report led to it. James Greig approved the
  result ("Yes, approve all").
  - **243 are the same formation** and are merged. Most rest on the Crop
    Decoder page having been built from that one Connector page. 27 are medium
    confidence, mostly because the dates differ and no photo exists on both
    sides.
  - **87 are different**, 13 are pages that cover several formations, and one
    cannot be told (Renesse and Scharendijke 1996).
  - **20 wrong joins were split.** 15 Crop Decoder pages sat on the wrong
    formation and moved to the one they are named for. The two Ipuacu 2013
    pages were on each other's records. `CC-2004-GB-0064` mixed a twin spiral
    with a serpent. Two cropcirclesonline photos left records they do not
    show: Winterbourne Bassett 2009 (`crop-circle-photo-1274`) joined the right
    one, and Honey Street 2008 (`crop-circle-photo-1109`) stands alone.
  - Hill Barn 2003 (`CC-2003-GB-0159`) and Lurkeley Hill 2003
    (`CC-2003-GB-0122`) may be one formation. They stay apart as "unsure".
- **Wrong values corrected** (2026-12-25): Crop Decoder takes its dates and
  names from Connector page titles, which were often left over from another
  page, and the first source loaded wins. `data/index/source_corrections.csv`
  gives a reviewed value for one field of one record, and the value it
  replaces. The archive's own value stays in `data/sources/` and in the raw
  record, and the build stops if it no longer matches. It holds 84 values for
  46 records: 17 dates (Uffington Castle 2006 is 8 July, not 8 June; Wilbur is
  2009, not 2008), 12 names, one country (Kordyshevka 2011 is in Ukraine), and
  54 fuller place texts from the Connector, so that merged formations can be
  located. Els Omellons 2000 lost its location rightly: it was for a place in
  the Netherlands. Stonehenge 2010 lost its because a bare "Stonehenge" is
  matched too loosely to use.
- **Records that cover two formations**: 109 records, mostly Crop Decoder,
  describe or link two or three formations at once (Endery 1996, West
  Lavington 1995, Avebury Avenue 1995, Wickham Green 2010, Longirod 2008,
  "Milk Hill 1 and 2"). They are listed in `data/index/lumped_records.csv`
  and left as they are: each is joined to at most one formation.
- **Review next**: the merges made on place names alone, and a check of a
  sample of the rule-made merges (the review found two wrong ones in the
  clusters it read).

## Unverified leads and follow-ups
- Lucy Pringle's 1990–2014 photo site.
- CCRA's record fields, download options and reuse terms.
- Contents of the Operation Blackbird FOI file, DEFE 24/1970 and 24/2038.
- Japanese Diet records (kokkai.ndl.go.jp) for ミステリーサークル; German
  Bundestag papers (DIP) for "Kornkreis"; the LAC database for "Duhamel".
- NAA Tully file conclusions; GEIPAN cases filtered for ground traces.
- A 1992 Hungarian court case over two students (Székesfehérvár): no source
  found.
- "Operation White Crow": not verified.
- Mexican waves (Tequixquiac 2012, Texcoco, Huejotzingo 2021), Argentine
  sites (Villa María 2014; four sites mapped by Flores & Giop, 2024) and the
  Brazilian Prudentópolis 2015 lab report: news only.

## Collection rules
- Scrape archive pages; we do not contact archive owners (decided
  2026-12-19).
- Read robots.txt first and obey it. Sources whose robots.txt forbids
  collection are listed above; cite them, do not collect from them. Do not
  get round bot checks (e.g. CICAP's Cloudflare check).
- Fetch slowly (one request every few seconds), cache every page, and never
  fetch the same page twice.
- Every record keeps its source, source ID, URL and fetch date.
- Never commit photos. Store each photo's URL and owner. Keep any local copy
  used for vectorisation outside the repo.
- The local cache (raw pages and photos) is backed up to the **private** R2
  bucket `crop-circles-private` on the project's Cloudflare account (mbm),
  with `python3 src/storage/r2_backup.py sync`. It is a backup only: never
  give it a public r2.dev URL or a custom domain, and never link to it from
  the site. The script refuses to sync if public access is on.
- Take facts (dates, places, crop, sizes, grid refs). Do not copy long
  descriptions or diagrams; drop personal data such as visitor comments.
- Our own measurements and traced geometry are our work and are published.
- **Before publishing the merged index (Phase 5)**: UK and EU database right
  protects against copying a substantial part of a database even where the
  facts themselves are free. Check this for each source that makes up a large
  share of the index (Crop Decoder, Vigay, the Connector).
