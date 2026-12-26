# Finding formations that may carry content

Rules for listing the formations that T-M1c (grids and rings of segments),
T-M1e (diagrams against the sky) and T-D1 (knowledge nobody had) could use.
Written and committed on 2026-12-25, **before any photo or page was searched
under them**. A later change gets a dated line under [Changes](#changes).

The tests are frozen in [hypotheses.md](hypotheses.md#test-settings). These
rules only fill in what the frozen text leaves open: which designs qualify.
Listing a formation says its design has a certain shape. It does not say it
means anything.

## Which formations may be looked at

1. **Exploration formations only.** The change-log entry of 2026-12-21 says
   that which designs qualify for T-M1c, and which are marked as diagrams for
   T-M1e, is worked out on exploration items. The search reads the exploration
   bundle (`split.py --out`), and the photos and pages of its formations.
2. **The holdout is not searched.** Only holdout items count for T-M1c and
   T-M1e, so it has to be searched one day, with these rules as they then
   stand and no changes after. That is a separate step and needs James
   Greig's go-ahead and a seal-log entry. T-D1 may use both sides, but
   its items are the same designs, so it waits for the same step.
3. **Pages about one formation only.** Lists, year pages and blog posts can
   describe holdout formations too, so they are not read.
4. **The same search for all.** Every formation in the bundle is searched in the same way.
   None is added because it is famous. One known beforehand is listed only if
   the search finds it, and if the search misses it, the note says so.
   Records marked out of scope (`scope.csv`) are left out.

## What counts

A **cell** is one place in a regular layout that can be in one of two or more
states: crop flattened or standing, or marks of clearly different size or shape.

5. **Grid** (`grid`): at least 8 cells of equal size at equal spacing in
   straight rows. One long row counts. Cells may touch or be apart.
6. **Ring** (`ring`): at least 8 cells at equal angles in a band around one
   centre. Several bands with the same centre are one ring design. Marks
   of any shape count if they stand in such places.
7. **The cells must differ.** At least two states must occur. A ring or grid
   of identical marks at even steps (petals, spokes, a plain chequerboard) is
   left out: no cell departs from the layout, so there is nothing to read.
   This leaves out a great many ordinary designs and is the choice that most
   affects the list.
8. **Decoration stays in, marked.** If the pattern of states repeats around
   the ring, or the grid is a mirror image of itself, the design is listed
   with `repeats = yes`. It is not dropped, because the frozen text does not.
9. **Diagram** (`diagram`): a design showing separate things in positions
   that are not just its own symmetry. One of:
   - `orbits`: at least two rings around one centre, with a separate mark
     sitting on at least two of them;
   - `stars`: at least 5 separate marks, scattered with no symmetry or regular
     spacing;
   - `phases`: a disc shown at least three times with different parts covered
     (moon, eclipse, transit);
   - `other`: a picture of a thing with labelled or countable parts, such as
     a molecule, a circuit or a map. Pictures of animals, faces, logos and
     plain symbols are not diagrams.
10. **Other** (`other`): a source says the design holds a text, number, code or
    date, but it is none of the above. Listed so the claim is on record. It
    is in no test's sample.
11. A design that is two of these gets one row for each.

## Marking designs for T-M1e

12. **The mark comes from the shape alone.** A diagram is marked for T-M1e if it is
    `orbits`, `stars` or `phases`, and at least two bodies have positions that can be
    read. `other` diagrams are never marked.
13. **Photos first, words second.** All photos are gone through, and the results committed,
    before any page is searched for words. A design marked from
    its photo cannot then have been marked because someone matched it to a date.
    `found_by` says which search found it. A formation found by words alone is
    judged by the same rules on its photo.
14. **No sky is checked.** No planet, star, moon or eclipse position is
    looked up or worked out, and no date is compared, until the list is agreed.
    If a source names a date or a planet, that is entered as a claim only. It never
    changes the mark.

## The search

15. **Photos.** For each formation with a cached photo at least 100 pixels on
    its shorter side and listed for no other formation, the two best by
    `embed.shortlist` (filename, credit and size; the picture is not looked at)
    are shown as thumbnails. Anything that might qualify is looked at again at
    full size, with the formation's other photos.
16. **Words.** The cached single-formation pages are searched for one fixed
    list of words (`src/analysis/encoded.py`), and each hit is read in context.
17. **Doubt goes in.** A design that might qualify is listed with
    `certainty = doubtful`, not dropped.

## What is recorded

One row per formation and kind in `data/review/encoded_candidates.csv`:
its `cells` where they can be counted (for a diagram, the marks), what was looked at, and:

18. **`photo`** says how well the best cached picture could be read:
    `readable` (every cell or mark, and its state, can be told apart),
    `partial` (some cannot), `poor` (the layout shows but not the states), or
    `none`. A drawing is noted as a drawing, since it is somebody's reading.
19. **Claims are kept apart.** `claimed_reading` is what somebody else says the
    design means, in our words, with `claimed_by` and `claim_url`. It starts with
    "Claim:". It is not checked and says nothing about whether it is right.
20. **Nothing is decoded.** Cells are counted, not read: no bit string, letter
    or number read from a design by us is entered anywhere.
21. No photo, quotation or page text is stored.

## Changes

**2026-12-25, during the photo search and before any page was searched.** The
photos raised cases the rules did not settle. These readings were applied to
every formation, and none adds a kind or changes a number:

- `stars`: the marks must be compact. Weather-like patches do not count, nor do
  chains of touching discs or marks joined by lines (those are `other` at
  most). A design with some touching discs and some apart is doubtful.
- `orbits`: one ring with marks on it is not enough, as rule 9 says.
- `phases`: the covered share must differ. Copies of one shape turned round a
  centre are left out.
- `ring`: discs in a chain that grow steadily in size do not stand at equal
  angles and are left out. So are rims of one repeated key pattern.
- Bodies on a photo marked `poor` do not count as readable for rule 12.
- Plain writing, numbers and sign-like marks that fit no kind wait for the
  word search, since `other` needs a source's claim (rule 10).
