# Collecting dated claims and press reports

Rules for adding origin claims, their dates, and dates of press coverage.
Written and committed on 2026-12-25, **before any entry was collected under
them**. A later change gets a dated line under [Changes](#changes).

They exist because of what the tests need:

- **T-B1** asks whether hoax and maker stories fall within 14 days after an
  event, so it can only use a claim dated **to the day**. On 2026-12-25 the
  index held 78 such claims (`hoax`, `made_by_named_team`); 16 had a date and 3
  had one to the day.
- **T-B2**, and the B part of scoring rule Q5, compare a claim's date with the
  formation's first press coverage. The index held no press dates at all.

## Rules

### Which sources and pages

1. **Sources are chosen by what they hold, not by what they conclude.** The
   survey below lists each one with its stance. A source is taken up or passed
   over for its dates, its access rules and its size, and the reason is given.
2. **Whole sections, not picked pages.** Within a source, a section (for
   example every post on a season's formations) is read in full or not at all.
   Posts whose title says "hoax" are not read ahead of the others.
3. **Every origin claim on a page is entered**, whichever hypothesis it
   favours: made by a named team, commissioned, hoax, natural, non-human, not
   human-made, not natural. So is every denial of one.
4. **The split is never looked at.** `data/analysis/split.csv` is not read while
   collecting, and nothing is counted or compared by split. Formations on both
   sides are read by the same rules (seal log, [analysis.md](analysis.md#sealed-holdout)).
5. **robots.txt.** A page is fetched only if robots.txt allows both our own
   user agent and `Claude-User`, since Claude does the reading. A site that also
   shuts out `ClaudeBot` is not crawled: only single pages that another source
   cites are read. A site that answers with a bot check or a block page is left
   alone, and no archived copy is used to get round a refusal.
6. **Slowly and once.** At least 3.5 seconds between requests to a host; every
   page is cached outside the repo and never fetched twice.

### What counts as a claim

7. **One claim** is one person or body saying one thing about one formation's
   origin. The same claim repeated later, or by another outlet quoting it, is
   not a second claim; the earliest dated statement is kept.
8. **It must be about an identified formation.** The place, the date and, where
   given, the design must fit exactly one formation in the index. If two fit, or
   none does, it is not entered; it is counted as unmatched.
9. **General remarks are not claims** ("most circles are man-made"), nor are
   doubts that reach no view, jokes, or a design merely looking like a logo.
10. **`claimant`** is who says it, not who repeats it. **`claimant_stake`**
    follows the claimant's own published position, and is the same for all of
    that claimant's rows.

### Dates

11. **`claimed_at` is the day the claim was made public**, as the source states
    it: the date of the newspaper issue, broadcast, dated news item or dated
    post. It is cut to the precision given (day, month or year).
12. **These are never used as a claim date:** the formation's own date, a web
    page's "last updated" line, a Wayback capture date, or "the next day" worked
    out by us. Without a stated date the field stays empty.
13. **An existing claim gets a date** only from a source that dates that same
    claim. If a later-found source shows it was made earlier, the earlier date
    replaces it and the detail says so.

### Evidence offered

14. **`evidence_dated_before_formation = yes`** needs the source to say that
    plans, a commission, permission or filming existed before or while the
    formation was made. Being announced afterwards as a commission is not
    enough: that is `unknown`.
15. **`evidence_offered = footage`** needs film or photographs of that formation
    **being made**. Pictures of the finished design are `photos`.
16. **`no`** needs a source saying no earlier evidence exists, or a claim that is
    itself shown to be false. Silence is `unknown`.

### Press reports

17. **A press report** is an item about an identified formation in a newspaper,
    general magazine, news agency, or radio or television news, or on their
    websites. Specialist newsletters (*MUFON UFO Journal*, *The Cerealogist*),
    archives, makers' sites and blogs are not press.
18. **It is entered only with a publication date to the day** and the outlet's
    name. "Reported in the local paper" with no date is not entered, and is
    counted.
19. **Our earliest report is the earliest known, not the first ever.** A claim
    dated after it came after press coverage. A claim dated before it shows
    nothing, because an earlier report may exist.
20. **All reports found are entered**, not only the earliest, since T-B1's event
    list needs the formations with the most press.
21. **Every formation is searched in the same sources in the same way.** Report
    counts must reflect the press and not our searching. A source is therefore
    searched for the whole index at once, with the same words and the same
    reading, or not used for press reports at all. Nobody looks up extra reports
    for a formation because it is famous, disputed or already has some, and a
    report met by chance is not entered. (Condition set by James Greig, 2026-12-25.)
22. **T-B1's list of the 20 formations with the most press is fixed before T-B1
    is run**: written down and committed first, from the reports held then, and
    not changed afterwards. (Condition set by James Greig, 2026-12-25.)

### What is stored

23. Facts in our own words: who, what, when, where it can be read. No headlines,
    quotations, page text or photographs. No private person's name unless they
    made the claim publicly under it, and never a name for anyone described as
    a minor.
24. **Every row has a `source_url`**, a reviewer and a date.

## What the cache already held (counted before entering anything)

The first review of claims read ICCRA's and Vigay's text only. On 2026-12-25
all five cached archives were searched for claim words and press names.

| | Formations |
|---|---|
| With a claim word in some cached text | 183 |
| of which with no hoax, maker or commission claim in the index | 97 |
| With a press outlet named | 114 |
| of which with a day date in the same sentence | 44 |

A further 97 pages that name no single formation (mostly the Connector's rumour
and country pages) hold claim words or press names. These are keyword hits:
many turn out to be general remarks, and the rules above decide. Of the 101
people-made claims in the index, 80 have no date.

## Sources surveyed (2026-12-25)

Yield is a guess made before collecting.

| Source | What it holds | Access | Reuse | Likely yield | Decision |
|---|---|---|---|---|---|
| Our cache: Connector, Crop Decoder, ICCRA, Vigay | Field reports, news cuttings, rumour pages, notes | Already held | Facts only | 40–60 claims, few dated to the day; 25–35 press dates | First batch |
| [circlemakers.org](https://circlemakers.org/new_documents.html) (John Lundberg's team) | Day-dated news 1999–2025 on commissions and stunts, linking the press coverage | No robots.txt (404); older pages in the Wayback Machine | No licence stated; facts only | 20–40 dated claims, many of them in grass, sand or abroad and so not in the index | First batch |
| [The Croppie](https://thecroppie.com/) | Day-dated post on almost every English formation 2016–2025; names hoaxes and commissions | robots.txt allows all but `/wp-admin/` | No licence stated; facts only | 40–80 dated claims | First batch |
| [BBC News](https://news.bbc.co.uk/) | Dated reports from 1997 | Allows `Claude-User`, not `ClaudeBot` | BBC copyright; facts only | 10–30 press dates | Single cited pages only |
| [Deseret News](https://www.deseret.com/), [Los Angeles Times](https://www.latimes.com/), [UPI](https://www.upi.com/) | Dated US reports; Deseret covers the Utah formations of 1996–2004 | Allow `Claude-User`, not `ClaudeBot` | Copyright; facts only | 5–15 | Single cited pages only |
| [Telegraph](https://www.telegraph.co.uk/), [Independent](https://www.independent.co.uk/) | Dated reports, 1990s on | robots.txt allows us; many pages are paywalled | Copyright; facts only | 10–20 | Later batch |
| [Trove](https://trove.nla.gov.au/) | Australian newspapers, mostly to 1954 with some later | Allows `Claude-User`, not `ClaudeBot`; has a free API that needs a key | Varies by title | 5–10 | Later; James would need to get the key |
| [Library of Congress newspapers](https://www.loc.gov/) | US papers, mostly to 1963 | 5 s crawl delay; `/search` closed | Mostly public domain | Few: ends before most US formations | Not now |
| Guardian, Daily Mail, AP, New York Times; Newsquest titles (Gazette & Herald, Wiltshire Times, Swindon Advertiser, Salisbury Journal, Hampshire Chronicle) | The best local coverage of Wiltshire and Hampshire | **robots.txt shuts out Claude** | Copyright | High (100+) | Not collected. A person could read them |
| [Weird Wiltshire](https://www.weirdwiltshire.co.uk/) | Transcribed, dated Wiltshire cuttings | **Blocks automated requests** | Not known | High for 1990–91 | Not collected. A person could read it |
| British Newspaper Archive, Newspapers.com | Scanned local papers | Subscription; the first answers with a block page, the second shuts out Claude | Licensed | Very high (hundreds) | Not collected. Best route to T-B1's numbers, with a person searching |

## Changes

Made on 2026-12-25 while the first batch was being read. None of them was
chosen for what it does to a hypothesis, and each was applied to every row,
whichever way the row leans.

| Change | Why |
|---|---|
| **The cache search was widened in both directions.** The counts above came from a search for hoax, maker and commission words. It missed pages that only call a formation genuine, natural or not made by people: 66 more Connector pages. All 350 Connector pages with a claim word of any kind, or a press word, were then read in full | The first search could only find claims that favour A |
| **Rule 11, writing dates.** A report or message that states the day it was written or sent is dated to that day | The rule named dated posts and news items, but not signed letters and field reports |
| **Rule 7, blogs that quote.** A blog post's date is used for the blog's own claim. A claim it quotes from someone else is dated only if the post says when that person made it | Otherwise a quotation would get the date of the repeat |
| **Rule 8, two records for one formation.** The index holds some formations twice. If the source page belongs to one of the records, the claim goes there; otherwise it is left out and counted | The rule says "exactly one". Merging records is a separate job |
| **Rule 9, additions.** A claim that people only added something to a finished formation is not a claim about its origin | It says nothing on who made the rest |
| **Rule 10, roles.** A claimant known only by a role is written as "unnamed" | The frozen scoring gives an unnamed source less weight and reads the word |
| **Rules 21 and 22 were added** and the storage rules after them renumbered | James Greig's two conditions for the `press_reports` table. One report found outside a whole-index search, a BBC page on `CC-2000-RU-0001`, was taken out under rule 21; the claims it dates stay |
| **Rule 13, evidence.** A later source may also complete the evidence fields of an existing claim, under rules 14–16 | The rule covered only the date |

| **Rule 23, names.** The Croppie's later posts accuse people by name of making formations. The claim is entered and the name is left out | They did not make the claim themselves. The blog is openly hostile to them |

**How the reading was done.** The Connector, Croppie and makers' pages were read
by Claude agents working from the rules above, who had to copy the words behind
every row. A script checked each of those quotations against the page, and
another Claude reviewed every row and decided it. The quotations stay outside
the repo. No person has checked the rows yet.

## Results of the first batch (2026-12-25)

Collected from the caches of the Connector (350 pages read), Vigay, ICCRA and
Crop Decoder, from The Croppie (all 291 posts) and from the makers' own site,
circlemakers.org (198 archived pages, 29 of them copies of its news page), plus
one BBC page. Every row has its source URL.

| | Before | After |
|---|---|---|
| Origin claims | 116 | 432 |
| Formations with an origin claim | 106 | 280 |
| `hoax` | 55 | 168 |
| `made_by_named_team` | 23 | 67 |
| `commissioned` | 23 | 66 |
| `not_human_made` | 5 | 66 |
| `non_human` | 2 | 27 |
| `natural` | 5 | 15 |
| `not_natural` | 2 | 6 |
| `other` | 1 | 17 |
| Hoax, maker and commission claims | 101 | 301 |
| of which dated (any precision) | 21 | 107 |
| of which dated to the day | 6 | 83 |
| Dated press reports | 0 | 96 |
| Formations with a first known press date | 0 | 78 |

316 claims are new, in `data/review/dated_claims.csv`. Six claims from the first
review gained a date or evidence, and their notes name the source. The 96 press
reports are in `data/review/press_reports.csv`. (The count of formations with a
claim was 281 until the merges below joined two that each had one.)

**Left out of the pages read:** 517 claims and 165 press reports that fit no
index record, or more than one; 107 passages with no clear view on origin; 87
press mentions with no day date; 43 repeats of a claim already held; 6 claims
about a later addition only; 6 matches that were too weak; 3 reports whose outlet
was not named; and 2 that are not press.

**What to be careful of**

- **Nobody on the project has seen the plans or films.** The sources say they
  exist. A claim with evidence dated before the formation is only as good as that
  statement.
- **Two sources supply most of the dates.** Of the 57 formations with a hoax or
  maker claim dated to the day, 28 are dated only by The Croppie, usually within
  days of the formation being reported. Its author holds strong views on some
  makers. Much of the rest comes from the Circlemakers, who gain from being
  believed.
- **Press reports are not yet a measure of press coverage.** They are what the
  archives happened to cite, and no formation has more than 3. Rule 21 is met for
  the pages we hold, but the archives themselves did not note the press evenly.

- **A few rows are on records that are not crop formations.** The
  [scope review](data-model.md#scope), done separately, marks 50 records. One
  claim and four press reports sit on three of them (`CC-1998-US-0012`,
  `CC-1977-US-0003`, `CC-1990-US-0022`). They are kept, and an analysis that
  leaves those records out leaves these rows out too.

## Rows held back by duplicate records (2026-12-25)

The first batch left out rows that fitted two or more records of what looked
like one formation. The duplicates were then reviewed
([sources.md](sources.md#the-merged-index-2026-12-19)), and James asked for the
rows to be entered. They were judged by the same rules as the first batch. This
was first counted as 98 rows. Going through every case the review settled or
told apart gave 123:

| What became of them | Claims | Press reports |
|---|---|---|
| Entered | 19 | 4 |
| No day date (rule 18) | | 39 |
| No clear view on origin, or about circles in general (rule 9) | 30 | |
| Repeats of a claim already held or just entered (rule 7) | 15 | |
| Still fit no single record (West Kennett 2002) | 6 | 5 |
| Not news, outlet not named, or only announced for the next day | | 5 |

- **Most of the press could never have been entered.** Milk Hill 2001 has some 18
  outlets named and a day for one of them.
- **Two earlier claims gained a date and evidence** from the repeats: the
  Mitsubishi car (`CC-1998-GB-0089`) and the HTV formation (`CC-2001-GB-0057`).
- **Told apart by design.** The "Arecibo Reply" report goes to `CC-2001-GB-0091`,
  which Vigay describes as the message, and the "3D towers" report to
  `CC-2006-GB-0008`, Vigay's "sky-scraper".
- **West Kennett 2002 stays out.** The makers call the Weetabix design 300 by
  400 ft and their most complex. The photos of `CC-2002-GB-0025` and `-0026` show
  two rough circles and a plain plug shape, so neither clearly fits.
- **One date was wrong and is removed.** Rod Dickinson's claim about
  `CC-1996-GB-0025` carried the day of the interview, 27 October 1996. Rule 11 asks
  for the day it was made public, which the page does not give.

| | First batch | Now |
|---|---|---|
| Origin claims | 432 | 451 |
| Formations with an origin claim | 280 | 290 |
| Hoax, maker and commission claims | 301 | 313 |
| of which dated to the day | 83 | 88 |
| Dated press reports | 96 | 100 |
| Formations with a first known press date | 78 | 82 |

Another 344 pairs of records showed a similar sign of duplication. All were
reviewed the same way on 2026-12-25 and 243 were merged
([sources.md](sources.md#the-merged-index-2026-12-19)), so the formations met
while collecting press no longer have an advantage over the rest. The counts
above did not change: no two merged records each had a claim or a press report.
The formations with the most press still cannot be listed, because there are too
few reports to rank them (below).

## Can T-B1 reach 30 groups in each split?

**Not from the sources we may collect from**, so on 2026-12-29 T-B1 was recorded as
not run ([notes/t-b1-definitions.md](notes/t-b1-definitions.md)). This counts
only groups, and does not look at which split any of them is in.

| | Groups |
|---|---|
| With a hoax or maker claim dated to the day, before | 3 |
| The same, now | 59 |
| Needed overall for about 30 in the holdout (about 28% of groups) | about 107 |
| Expected in the holdout now | about 17 |
| With a hoax or maker claim of any date, or none | 194 |

- Exploration probably passes 30 already. The holdout is about half way.
- A claim dated to the month or year is no use to a 14-day window.
- What is left to collect automatically (Telegraph, Independent, single cited
  pages, Trove) might add 10 to 20 groups, a guess. That gives roughly 70 to 80:
  still short. Settling the duplicates added 3 groups, not the 9 hoped for.
- The makers' own news page is no longer a source of growth. It dates 88 more
  hoax and maker claims, but on formations the index does not hold, or that
  cannot be told apart.
- **A person searching the British Newspaper Archive and the Wiltshire and
  Hampshire papers could reach it.** 135 groups already have a hoax or maker claim
  without a day date; about 50 of them would have to be dated.

**Two problems that more data would not fix**

1. **The event list cannot be drawn up yet.** It needs the 20 formations with the
   most press, and 100 reports with at most 3 on any formation cannot rank them.
   Under rule 22 it must be fixed before T-B1 is run.
2. **Settled: the null model could have made T-B1 pass for the wrong reason.** It
   shifted the events by a random number of days within the year, while
   formations, press and hoax stories all fall in summer: 42 of the 63 day-dated
   claims then held were from June to August. James changed it on 2026-12-25, before any run:
   see [notes/t-b1-baseline.md](notes/t-b1-baseline.md).
