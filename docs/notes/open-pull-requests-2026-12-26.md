# Four open pull requests, checked on 26 December 2026

Pull requests 73, 84, 85 and 91, each merged with `main` at `b9aac8c` in a trial
copy. Nothing in the pull requests was changed. James decides every merge.

| Pull request | What it does | Verdict | Main reason |
|---|---|---|---|
| [73](https://github.com/james-greig/crop-circles/pull/73) | Real-photo check of map version 4 | **Fix first** (two small edits) | Still worth having: `main` says this check was never run. One fault it lists as open was fixed by map version 5. |
| [84](https://github.com/james-greig/crop-circles/pull/84) | Counts 21 timed builds towards T-A1 | **Fix first**, and merge only with 91 | The count follows the rule, but only 10 of the 21 can be used in the model. The site says "enough". |
| [91](https://github.com/james-greig/crop-circles/pull/91) | Measures those ten builds | **Fix first** | One source is not recorded, the ranges are not what the text says, and the site page overstates two things. |
| [85](https://github.com/james-greig/crop-circles/pull/85) | Lists designs that may carry content | **Fix first** | It stays on the exploration side. Three formation ids are out of date, and two log entries are missing. |

**Afterwards, the same day:** James Greig agreed to the fixes, and 73, 91 (with 84 in it) and 85 were
merged in that order. The rest of this note describes them as they were before the fixes. His answers to the questions below:
Ulsnis counts; an outside witness's time comes first, then one with a start and a finish, then the makers'; and rule 7 is
accepted. All three are in the change log of `docs/hypotheses.md`. Still open: how much work to count at Poynings
(TB06), and how the size ranges enter the fit.

None should be closed. **Suggested order: 73, then 84 and 91 together, then 85.** 73 and
85 share no file with the others, so they can go in at any time.

**84 and 91 are one piece of work.** 91 already contains 84's only commit
(`800356a`). The easiest way is to make the fixes for both on 91's branch, point 91 at
`main`, and merge it with a merge commit. 84 then has nothing left to add. A squash
merge would lose that link, and 84 would have to be closed by hand.

**For James to decide**

1. Is Ulsnis (TB34) in or out? Without it 9 builds can be used, and the frozen rule then says T-A1 is not run.
2. Which build time is used where accounts differ (TB03, TB22, TB33)? This should be fixed before any fit.
3. Is rule 7 of 85 (cells must differ) accepted as part of T-M1c?

## Merging and tests

There were no conflicts, alone or together. 84 then 91, 91 then 84, and 91 alone all
give the same files (tree `41eceb4`).

**Every test passes in the tracing environment, with none skipped:**

| Copy | Tests run |
|---|---|
| `main` alone | 780 |
| with 73 | 780 |
| with 84 | 782 |
| with 91 (holds 84) | 787 |
| with 85 | 787 |
| with all four | 794 |

With this machine's plain Python (3.13), four tests stop with an error in every copy, `main` included, because scipy is not
installed there (three in `test_drawings`, one in `test_embed`). The pull requests did not cause that. The rest pass or
are skipped for want of the tracing packages.

`src/publish/results.py` was run in the copies of `main`, 84, 91 and all four together. Each time
it rebuilt all nine result pages exactly as committed, `one-night.html` included.
`about.html` is written by hand. Its lines on this test (464, 536 and 537) agree with
the built page in both 84 and 91.

## 73: real-photo check of map version 4

**Claim.** On the 20 traced formations, version 4 mends the tramline fault, only partly
mends the local-light fault, and `field` should stay the default light.

**Has `main` overtaken it? In part.** Version 5 gives the same map as version 4 on all 20
photos, pixel for pixel (`docs/notes/map-false-lines-2026-12.md`), so the map figures still
hold. That note relies on this check, but its figures are not on `main`, where
`docs/notes/map-faults-2026-12.md:6` still says "The real-photo check has not been run".

**Fix first**, in `docs/notes/map-faults-2026-12.md` (line numbers after merging):

- Line 321 lists as still open that `field_lines` can take a design's path for a tramline.
  Version 5 fixed the case it names, CC-2020-GB-0005. Lines 49-53 should say so too.
- Near line 6, say that version 5 followed, and link its note.

**Figures.** Checked against `data/benchmark/maps-real-2026-12-25.csv`, and right:

- the table of three formations;
- version 3 equal to the 24 December file (200 of 200 values);
- lines listed on 8 of 20 formations, 24 in field light and 23 in local;
- less uncertain in local light on 18 of 20;
- which formations moved by more than 0.05 points in field light.

**Not checked:** anything needing the photos or maps. Some figures are in the text only, with no
data file: the 3.2 and 12.1 points past the ring (line 39), the share of the ring read
(around line 60), and the share of the traced design read (around line 64).

## 84: 21 timed builds count

**Claim.** 21 of 49 builds meet the rule for T-A1, so the minimum of 10 is met.
**Has `main` overtaken it? No.** `main` still has 9 of 22.

**Figures.** These match `data/reference/timed_builds.csv`: 49 builds, 21 counted, 11 from one
night, nine of the other ten by one team, six of those ten in daylight. The
formation ids all still exist on `main`.

### Against the rules fixed in advance

- **The rule was not changed.** It was fixed on 20 December (`docs/hypotheses.md:429`), before
  these builds were added. Applying it is where judgement comes in.
- **The minimum is met on paper only.** The frozen test (`docs/hypotheses.md:284`) asks for 10 builds
  "to fit the model". The 11 competition builds have no size, so they cannot be fitted. That
  leaves exactly ten, with none to spare.
- **Changes made after looking at the sources:** Careytown (TB07) from yes to no, Balerno (TB19) and
  Winton (TB22) from no to yes, and the competition window from 5 to 5.5 hours. All four are
  stated openly, and no model had been fitted. The Careytown change follows the rule's own words.

**Counts that rest on judgement** (rows in `timed_builds.csv`):

| Build | Line | The judgement |
|---|---|---|
| Ulsnis, TB34 | 35 | Filmed for about the first hour of 3.5. The finish time is the makers' own. |
| East Field, TB04 | 5 | The makers' page says visitors heckled later in the day and security kept them out. That they watched the build is a reading of it. The client's filming began the next day. |
| Poynings, TB06 | 7 | Entered as 8 people for 4 hours. The makers' page says the three makers stopped once the layout was done, and the five band members then flattened much of it. The eight did not all work throughout. |
| TB04, 05, 06, 08 and 22 | 5, 6, 7, 9, 23 | The rule needs a standing field crop, and these rows say "not stated". The index gives wheat for TB04 and TB06, and the makers' pages say TB08 and TB22 were harvested afterwards. Nothing found settles TB05. |
| Balerno, TB19 | 20 | The show that filmed it is also the outside witness, and its producer helped flatten crop. The crew is given as 6, and could be 7. |
| Beckhampton, TB05 | 6 | "A couple of hours" is entered as 2. |
| Silbury Hill, TB08 | 9 | The 5 hours include "lots of breaks" for filming, of unknown length. |

**Fix first**

1. **Winton's disputed time is missing.** `docs/prior-work.md:432` gives about 6 hours, from a critic. The
   row (TB22) mentions only the makers' 4 hours and a rumoured 8, and the README's list of
   differing times leaves Winton out.
2. **Differing times are already chosen in the data.** `duration_h` holds 2.5 for TB03 (a watcher says about
   3) and 5.5 for TB33 (another page says 4.5). A script would use them without asking. Settle the choice in the
   change log first. Longer times make people look slower, and so make more formations look impossible in one night.
   The 5.5-hour window works the same way.
3. **The crop is not checked by the tests.** `tests/test_timed_builds.py` refuses only grass, sand and paint,
   so "not stated" passes. Fill in what is known, and list the rest in the README as a judgement.
4. **No seal-log entry** (`docs/analysis.md:274`). The competition formation is in the holdout, and TB33's was
   put there too (it is now left out, after a merge of duplicates). The entry of 24 December covers the
   competition for T-D2 only. The log is where such reading is recorded.
5. **TB05's date is a day out.** The row (line 6) says 1 July 2002. Both makers' pages it cites say 2 July. The error is on `main` already.
6. **Poynings' crew needs a rule** (TB06, above): 8 people for 4 hours is 32 person-hours, more than were worked if the makers stopped partway.
7. **Say that builds used in the fit are never scored by T-A1.** No rule says so yet.

**If 84 were merged without 91**, the site would say the 21 builds "still have to be measured"
(`one-night.html:33`), though 11 of them cannot be at present.

**Checked at source:** ten makers' pages, for TB03, 04, 05, 06, 08, 09, 19 and 22. Apart from the points above, the crew, size and
witness in those rows match them, as do the times those pages give.
**Not checked:** all other sources: the archived pages, the 1992 magazine, the newspapers and the German site. So the times for TB19
and TB22 (that page gives only the planned time), and everything on TB33, TB34 and the competition, were not checked.

## 91: sizes of the ten builds

**Claim.** Area and edge, with ranges, for the ten counting builds that have a size. No model was fitted.
**Has `main` overtaken it? No.**

**Figures**

- The README table matches `data/reference/build_sizes.csv` in every value.
- **The script gives all ten rows again, all six values each.** TB06, TB19 and TB33 are measured from pictures, which were
  downloaded again from the makers' site for this check and not kept in the repository. The other seven have their shapes written into the script.
- **Not checked:** whether those seven sets of shapes match the photos they were drawn from.

### Against the rules fixed in advance

- **"Edge" was defined after the ten builds were measured** (`docs/hypotheses.md:443`). The entry says so, and says it came before
  any fit. That is allowed, but it is a choice made after seeing data, and must be described that way in any result.
- **"Area" has no entry.** The README defines it (flattened crop, tramlines left out), but the change log does not. It
  needs one for the same reason edge did.
- **How the ranges enter the fit is not fixed.** TB05's edge could be 41% lower and TB19's 53% lower. That should be
  settled before fitting.

**Fix first**

1. **TB33's source is not recorded.** `src/geometry/build_sizes.py:284` reads `imptriangle.gif`. That file is not among the row's
   `geometry_urls`, although the README and the script (line 21) say the pictures are listed there. It is one of
   only two builds marked "good". The file is still on the makers' site.
2. **The ranges are not the widest.** The README (line 68) and the script (line 13) say they are. For
   several builds the script changes the outline or the scale, but not both together. Doing both widens six of the ten:

   | Build | Area in the table, m² | Outline and scale together, m² |
   |---|---|---|
   | TB03 | 1,040–1,960 | 945–1,960 |
   | TB04 | 1,790–2,300 | 1,720–2,300 |
   | TB08 | 1,750–2,130 | 1,590–2,330 |
   | TB09 | 2,200–2,480 | 2,120–2,570 |
   | TB19 | 3,730–4,380 | 3,520–4,380 |
   | TB33 | 5,080–5,650 | 4,880–5,880 |

   Edge ranges widen too, for example TB03 from 967–1,360 to 866–1,360 m. Either widen the ranges or change the wording.
3. **The site says "We have enough timed builds"** (`src/publish/results.py:513`, `site/public/about.html:464`). Exactly ten can be
   used, one of them filmed only in part. The page should say so, as the pull request itself does. The README should too.
4. **The site says speeds come "from real builds, not from makers' own claims"** (`results.py`, in "Why we're waiting"). The README
   says the ten times are "as reported, mostly by the makers". Someone else was there, but in most cases did not time it. This claim is stronger
   than its sources. The first half is on `main` already; 91 adds "and we now have them".
5. **"Ten" is typed into the page**, not read from `build_sizes.csv` (`results.py:513`, `530` and `542`). If a build is dropped, the page will still
   say ten.
6. **TB05 is marked "good"** although its edge range is 286–493 m. Give area and edge separate marks, or lower it.

## 85: designs that may carry content

**Claim.** 217 rows for 211 exploration formations that T-M1c, T-M1e or T-D1 could use. Nothing was decoded.
**Has `main` overtaken it? In part:** the duplicate review it was waiting for is now on `main`.

### Does it stay on the exploration side? Yes, on the evidence here

- All 211 formations are on the exploration side in `split.csv`, and still are after `main`'s merges.
- No candidate is grouped with a formation now in the holdout.
- Eight candidates have since absorbed a record that was in the holdout. By the repository's rules they stay on the
  exploration side and the holdout record is gone, so nothing leaks.
- Every formation named in the rows' notes is on the exploration side.
- The search code refuses any bundle but the exploration one (`embed.require_explore`), and nothing on `main` reads the new list.
- The rules were committed first, and the word list did not change after that. The photo list was committed before the words were added.
  This rests on the commit order, which cannot show what was opened when.

**Two ways holdout material was touched.** Both are small, and the first is stated in the note:

- Some pictures seen in the search show other formations, some perhaps in the holdout
  (`docs/notes/encoded-content-candidates.md:70`).
- The word search reads the web addresses of every record, both sides, to leave out shared pages
  (`src/analysis/encoded.py:153`).

### Fix first

1. **Three formation ids have been merged away:** CC-2007-GB-0074 (now -0051), CC-2010-GB-0128 (now -0060) and CC-2013-NL-0012 (now -0007),
   at lines 110, 155 and 187 of `data/review/encoded_candidates.csv`. The last two then repeat rows already there. The tests do not notice, because
   they check ids against `split.csv`, which keeps old ones. The counts become:

   | | Rows | Formations | Clear and readable |
   |---|---|---|---|
   | All | 217 → 215 | 211 → 209 | |
   | T-M1c | 81 → 80 | 81 → 80 | 24 → 24 |
   | T-M1e | 99 → 98 | 97 → 96 | 30 → 29 |
   | T-D1 | 206 → 204 | 200 → 198 | 57 → 56 |

   Update the note's table and text, and add a test that every id is in the index.
2. **Add a seal-log entry** in `docs/analysis.md` for the two points above. Reading the full index was logged before, on 23 December.
3. **Add a change-log entry** in `docs/hypotheses.md`. The frozen T-M1c takes any regular grid or ring of at least 8 cells (line 314). Rule 7
   (`docs/encoded-content.md:41`) leaves out those whose cells do not differ, and rule 12 (line 67) leaves out some diagrams from T-M1e. Working
   this out on the exploration side is allowed (line 436), but the frozen section changes only by a dated entry. It must be in place
   before the holdout is searched.
4. **One sentence is wrong.** The note (line 66) says the T-M1e marks were made "before any page was read". CC-2001-GB-0067 was found by the word search and
   marked afterwards, and its page likens it to a solar system design. Mark it as not blind, or leave it out of T-M1e.

**Decided after seeing data, and stated openly:** the six readings under "Changes" (`docs/encoded-content.md:110`) were made during the photo search. That
is allowed on the exploration side. The holdout must be searched with them as they now stand.

**Before the holdout is searched:** a design can be in the index twice without being linked, once on each side. Any holdout design that matches one on this
list should be left out.

**Figures.** Every count in the note's table, and the counts of drawings, repeats, claims, doubtful rows and how each was found, match the file.
**Not checked:** the photos and pages, so neither the judgement on any design nor the search totals (2,607 formations looked at, 5,108 pages, 1,444 sentences).

## How this was checked

- To rerun 91, `www.circlemakers.org` was added to the cloud environment's allowed sites, with approval. The site has no robots.txt. Three pictures and ten pages were fetched slowly.
- The tracing copies used Python 3.11 with numpy, OpenCV, scipy and scikit-image, on a cloud machine.
- Checking 84, 85 and 91 against the split meant reading `split.csv`, and the name, date, place and crop of the formations those pull requests
  point to, some of them in the holdout. A search for the builds with no formation id read the same few fields for nearby records. The drawing of TB33, whose formation was put in the holdout, was also opened. Nothing was counted or compared by side beyond
  the checks above, and no test was run. If James wants that logged, it belongs in the seal log.
