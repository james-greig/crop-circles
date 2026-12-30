# Vectorisation

Two kinds of vectors, for two jobs.

1. **Geometric vectors**: the formation redrawn as exact shapes (circles,
   arcs, lines, polygons) in real-world metres. This is what the mathematical
   analysis runs on: ratios, symmetry, constructions, encoded content and the
   work needed to make it.
2. **Image embeddings**: a numeric fingerprint of each photo or drawing, for
   finding similar formations, clustering designs and spotting families of
   designs across years and countries.

## 1. Geometric vectors

### Pipeline
0. **Fetch the photos**: `src/ingest/photo_fetch.py` copies every photo in
   the index into the private cache, one slow worker per site, with the
   Wayback Machine's copy where the live one is gone. The manifest records
   each photo's pixel size, for picking the best ones.
1. **Pick the best photos**: near-vertical aerial or drone shots.
   `src/geometry/pick.py rank` scores every fetched photo from its filename
   and credit (overhead, drone, ground shot, thumbnail), a few pixel
   statistics (a horizon in the top rows, a drawing's few colours) and its
   size, and collapses copies of one picture at different sizes. A person
   confirms each pick on a local review page (`pick.py review`).
   Drawings and ground survey diagrams are kept beside the photo as a
   reference, not traced: they are reconstructions, and tracing them would
   make layouts look more accurate than they are.
2. **Correct perspective**: estimate the homography that turns the photo into
   a top-down view, using the formation's circles (which appear as ellipses)
   and the field's parallel tramlines. On a local page
   (`src/geometry/rectify.py mark`) a person clicks points around circle
   edges and along tramlines; `src/geometry/homography.py` finds the
   correction that makes the circles round and the tramlines parallel
   (pure Python, Nelder-Mead over four numbers: a stretch and the
   perspective). Two circles, or one circle and a set of tramlines, fix the
   full perspective; one circle alone fixes only the stretch.

   A catch, found on CC-2012-GB-0039: most designs' rings share a centre,
   or nearly, and concentric circles barely constrain a tilt; nor do
   parallel tramlines constrain a tilt across themselves, which keeps them
   parallel and only squeezes their spacing from one side to the other. So
   rings plus one set of parallel tramlines can come out round and parallel
   and still be several percent wrong (that formation's square came out
   10 degrees off true in one photo and bent differently in another). The
   fix uses the field, not the design: tramlines are laid at the sprayer's
   boom width, so a set of consecutive tramlines, marked one line each
   through the middle of its pair of wheel tracks, is evenly spaced on the
   ground (a missing tramline counts as a double gap). On the page that is
   key `e`. On synthetic photos of nearly concentric rings with 0.7 px of
   noise, even spacing cut the error from 2.5 to 9% down to 0.2 to 0.4%.
   On the formation's two photos, corrected separately, the square's
   corners now agree to 1 m RMS (3.3 m before) and each is within 0.7 m of
   a true square; the square was never part of the correction. The search
   also no longer pulls towards "less perspective" once the marks fix it:
   that pull hid the weak direction from the error estimate. Each result
   reports how round the circles came out, the marking noise in pixels, and
   a likely error for distances across the design, found by jittering the
   clicks by that noise and solving again. On synthetic photos the estimate
   was at or above the true error, never below it (1.2 to 2.7 times); with
   0.7 px of marking noise on a strong oblique view the true error was
   about 2%. It does not count sloping ground: the person rejects those.
   Tramlines are snapped, not trusted as clicked (`src/geometry/tramlines.py`,
   standard library only). Clicks are rough, so each marked line is moved to
   the middle of its pair of wheel tracks: the pair is searched for within
   3 degrees and 30 px of the click, in brightness and in two colour
   channels (green-red, excess green: tan tracks in green wheat show only in
   colour), each track is then placed to a fraction of a pixel along its
   length and fitted as a line, and the midline is their average. A snap
   counts only if the tracks stand clear of the field's own texture
   (significance 4 or more, measured against the drill rows), cover at least
   30% of the line and fit a line within 2.5 px. On an evenly spaced set
   the rest of the field's tramlines are then found from the best one
   (same direction within 6 degrees, same track width and channel), so a
   reviewer can mark two and get five. Snapped tramlines are placed to
   0.3-1.5 px, clicked circle points to a pixel or two, so each term of the
   solve is weighted by how precisely its marks were placed and the
   tramlines count for more. The stretch is capped (1.5), which stops the
   search flattening everything onto a line where any lines are parallel.
   Then the marks are checked against each other: lines that disagree with
   the rest (off parallel, or off the even spacing, by more than four times
   their placement error) are dropped, at most two, then even spacing or a
   whole set is set aside, whichever helps most. The record says what was
   dropped and why (`result.tramline_check`), and the page draws snapped,
   found and failed lines.

   Marks, the correction and its figures are saved per formation in
   `data/geometry/rectify/<id>.json`; the corrected image stays in the
   private cache. That file is replaced each time. The permanent record of how
   a correction was made is its evidence record (data-model.md, "Evidence
   records").
3. **Set the scale**: from a surveyed diameter, the tramlines, or the
   field boundary from mapping data. `src/geometry/trace.py` takes a given
   outer diameter (`--diameter`), or the evenly spaced tramline set at a
   given spacing (`--tramline-spacing`); else the **wheel gauge**: the
   distance between a tramline's two wheel tracks, 1.9 m assumed (the
   tractors and sprayers that make tramlines run on about 1.8 to 2.0 m),
   measured on the snapped tramlines through the correction, about 10%
   uncertain. Only without a snapped tramline does it fall back on the
   spacing at 24 m, 30% uncertain: sprayers are 12 to 36 m wide
   ("Automatic scale", below). Tramlines need not be marked by hand:
   `src/geometry/automark.py` finds them.
4. to 6. **Segment, trace edges, fit shapes**: two methods. Run in the
   tracing environment (README.md), `trace.py trace <id>` uses the
   **vectoriser** (`src/geometry/vectorise.py`, `--method mask`), which
   starts from the whole map of flattened crop and explains it with the
   fewest shapes:
   - **Map**: the per-photo colour mix (below) thresholded inside the ring;
     flipped if the marked ring comes out standing.
   - **Round**: the outermost ring's outer edge fitted with an ellipse; when
     it is out of round (the correction never is perfect: 0.3-5% on the
     test photos) an area-keeping affine map makes it round, the same rule
     as the correction itself. Kept as `work.round_affine`; the photo is not
     redrawn.
     It is undone where a circle then holds clearly less of the outermost
     edge than before (`rounding_helps`, 2026-12-27; `info.rounding_undone`):
     on a broken ring the ellipse can be fitted to the wrong edge and stretch
     a round design (docs/notes/outline-and-thin-crop-2026-12.md).
   - **Wheel tracks**: each tramline's two tracks are searched for over the
     whole photo within 6 degrees and 3.5 m of the marked line (marks were up
     to 4 degrees and a metre off), with a filter that only answers to thin
     lines (a step between flattened and standing crop scores nothing). Along
     each track the crop is taken from just beyond it where both sides agree,
     so a design path running along a track survives.
     One machine makes a field's tramlines, so their tracks are turned alike
     from the marks. A pair found over 1 degree from the turn that two or
     more others agree on (within 0.5) is looked for again near that turn
     (`all_tracks`, since 2026-12-25): on a benchmark design a spoke 6 degrees
     off had been taken for the track. If nothing is there it stays as found,
     its place in doubt, and a thin curve lying along it is not drawn
     (`info.tracks_looked_for_again`, `info.curves_on_tracks`).
     Since 2026-12-28 a thin curve must also run 4 m clear of every track that
     was found: on rough crop the edges of a track read as long false bows
     (docs/notes/false-lines-2026-12.md).
   - **Symmetry (idealising)**: designs are laid out from a few repeated
     elements, so a break or a stray patch in one copy should not survive
     when the others show the copy whole. The map, inside the outer ring,
     is compared with itself turned about the centre (every 0.5 degrees,
     copies allowed 0.4 m of give) and mirrored; the overlap at each
     rotation order is put on a scale from chance (the median overlap over
     all turns, 0) to a perfect match (1). The design's centre is searched
     for within 1.2 m of the marked one (0.3 m, then 0.1 m steps), since
     turning about a point a metre off moves every copy off its partner.
     Once an order is taken, the centre is followed on in 5, 2 and 1 cm
     steps to where that order's turns match best (`finer_centre`,
     2026-12-27); the order and the mirror line are settled before that, so
     a finer centre can't add a symmetry.
     An order counts if it scores 0.4 and at least 0.8 of the best order's
     score (a 5-fold star whose points alternate big and small
     scores well at 10, but well short of 5); the highest order that counts
     is taken. A mirror line is taken only with a rotation, on 0.6 (a swirl
     has none), and only if the map averaged over the turns alone does not
     contradict it: no patch of 1 m² or more may be surely flattened there
     and surely standing in its mirror image (`mirror_denied`, 2026-12-27;
     `info.symmetry.mirror_refused`). When an order is taken, the map (and the colour map the
     paths are joined on) is averaged over the turns and mirror images and
     every later step runs on that, unless the average has lost over half of
     the thin crop the map showed (paths that shade hides in most turns):
     then there is no tidied layer (`thin_kept`, 2026-12-27;
     `info.symmetry.not_tidied`). The trace before averaging is kept as
     `design.measured.shapes`, and `design.idealised` records the order,
     mirror line, centre and scores. **The symmetry analysis reads the
     measured trace** (`features.py`; `symmetry_imposed` gives the order put
     in), so a symmetry found is not just one put in.
     On the test formations: CC-2021-GB-0010 5-fold with mirrors,
     CC-2021-GB-0004 7-fold with mirrors, CC-2020-GB-0014 5-fold with
     mirrors, CC-2020-GB-0005 12-fold, CC-2020-GB-0021 6-fold (a swirl, no
     mirrors), CC-2020-GB-0023 2-fold only (its finer pattern scores too low
     at this photo size), CC-2022-GB-0012 and CC-2021-GB-0007 none (each has
     a mirror line but no rotation).
     **Ring centres:** the inner part of a design can turn about a point a
     few tenths of a metre from the outer part's (the makers' centre moved,
     or the ground is not one plane), and averaging small shapes about the
     wrong point smears them (CC-2021-GB-0004's centre disc came out as a
     toothed blob: its inner 12 m turns about a point 0.5 m from the rest).
     So the disc is split into three rings, and each ring's best centre is
     looked for within 0.8 m. A ring is averaged about its own centre only
     if its centre is 0.25 m or more from the design's (closer is within the
     search's precision) and it makes the averaged map match the map as
     seen on at least 0.3% more of the disc (rings moved one at a time,
     best first); the rings'
     averaged maps are blended over 1.5 m at their boundaries, and each
     shape is made exact about the centre of the ring it lies in.
     A ring's copies often match a little better about another point, but
     shapes crossing into the next ring then get averaged about two
     centres, so the test is on the whole map: of the test formations only
     CC-2021-GB-0004 moves (its inner ring, by 0.5 m; its trace's mismatch
     fell from 8.6% to 7.8% and the centre is a disc ringed by triangles,
     as photographed). Moving its middle ring 0.1 m as well matched the
     map slightly better but broke the trace into small pieces. `info.symmetry.ring_centres` lists them.
     **Ring orders** (2026-12-25): a part of a design can repeat less often
     than the rest, and one order for the whole disc outvotes it: the two
     triangles in the middle of CC-2021-GB-0017, four-fold elsewhere, are in
     half the copies, and vanished. Each of the three rings is averaged over a
     lower order dividing the design's where that order is plainly seen in the
     ring (0.4) and the turns it lacks score under half of it
     (`band_symmetries`): -0.06 of it round those triangles. Damage lowers
     them too, but not so far: 0.70 in a damaged ring of the benchmark's
     six-fold pinwheel, which a looser rule took for two-fold.
     A ring where no order scores keeps the design's. This only ever averages
     over fewer copies, never more. `info.symmetry.ring_orders` lists them.
     An element with no copy at all is still outvoted, as damage is: the two
     cannot be told apart here, and the measured trace keeps both.
     **Thin rings about another centre** (2026-12-25): turned about the
     design's centre such a ring falls beside itself. Where the average keeps
     under 0.7 of one, it is laid aside and put back as it was seen
     (`rings_off_centre`, `lay_aside`; CC-2021-GB-0017's outer ring, 1 m wide
     and 0.9 m off, of which the average kept 0.47).
     `vectorise.py --measured` skips it.
   - **Exact shapes** (after the shapes are fitted, only when a symmetry
     was taken): shapes that are copies of one another under the symmetry
     (same type and fill, areas within 30%, outlines within 0.6 m once
     turned) are replaced by turned copies of one of them, and an area that
     goes round the centre is cut into its repeats and rebuilt from one.
     Each copy is tried as the one copied, and the one that fits the map
     best is kept, only if it fits at least as well as the shapes did.
     For areas (since 2026-12-29) "fits" leaves out the map near the
     copy's own corners, which averaging blunts, and of copies that can't
     be told apart the one with fewest corners is taken (`copy_price`):
     before, one copy's false knob could be spread to all of them.
     Then every corner, curved edge's middle and circle centre is put
     exactly where the symmetry puts it (copies within 0.5 m are averaged
     and turned back round; circles about the centre get it exactly; two
     points of one shape are never put in one place, or a bar under 0.5 m
     wide would lose its ends), and
     corners within 0.12 m of a straight line between their neighbours are
     dropped. `info.exact` records how many points the design has and how
     many it takes to draw them (CC-2021-GB-0010: 185 and 18;
     CC-2020-GB-0021: 52 and 12). `disagree_pct` is now measured against
     the map before averaging, so it compares across steps; exact shapes
     changed it by -0.3 to +0.2 points on the test formations
     (CC-2020-GB-0005 11.1 to 10.8, CC-2021-GB-0004 8.8 to 8.6,
     CC-2021-GB-0010 7.1 to 6.9, CC-2020-GB-0021 5.2 to 5.4).
     (CC-2021-GB-0004 went to 7.8% once its inner ring got its own
     centre.)
   - **Circles**: found from triples of edge points and refitted; kept only
     while each explains more than a band 0.3 m wide along it would cost.
     A fit that runs down the middle of a thin ring is split into the ring's
     two edges. A thin ring's other edge is often missed (its edge points are
     broken where paths or blobs join it), and one edge alone explains
     nothing, so for each circle found the crop is read along circles about
     its centre, and the first radius within 4 m on its flattened side where
     the crop turns standing nearly all the way round (from at least 70%
     flattened to at most 30%, within 1 m) is added as that edge. Only that
     one per circle found: reading every such radius added circles where a
     checkerboard's corners lie at one radius (CC-2020-GB-0014 went from 3.6%
     to 15.6% of the disc wrong). Bands between kept circles take their
     majority fill.
     A circle kept is then compared with straight sides on the map's own edge, and
     dropped where they explain it clearly better, each number either uses
     costing the same (`drop_sided`, 2026-12-26). An oval is not a sided edge,
     and doubt leaves the circle. The edge is then traced from its outline.
     `info.circles_sided` lists the circles dropped, `info.circles_not_judged`
     those with too little edge showing. Sixteen sides or more mostly still
     read as a circle (`docs/notes/sided-rings-2026-12.md`).
   - **Small discs** (`small_discs`): a small flattened disc sitting on a
     ring merges with it into one outline whose edge points go to the ring,
     so no circle was found for it and the part the ring doesn't cover was
     traced as a half disc (CC-2020-GB-0005's twelve). Each candidate is the
     centre of the largest disc that fits in the flattened crop there, radius
     1.3-4 m (smaller is where walls up to 1.3 m wide cross: the joins on
     -0005 and -0023 read 1.0-1.2 m). A circle is fitted to the map's edge
     near it, away from painted crop (0.5 m: the map rounds the corner where
     a disc meets a ring), and must lie on it (0.15 m rms) round 35% of it at
     least. Where less than 60% of the rim shows, the fit is loose (on -0005
     it came out 2.86 m against the photo's 2.15 m), so the disc is taken as
     the largest that fits; that is only for a disc on a circle (a quarter of
     its rim on painted crop) reaching out from it by 1.2 radii at least
     (-0005's: about 1.4; a stretch of ring the map shows wider than the
     circle painted for it, as on -0021's measured trace, reaches out less).
     Its rim, where it can be read, must be standing 0.3 m outside (80%, or
     55% for a disc on a circle; -0005's read 62-89%, the points between
     walls 30-36%) and flattened 0.3 m inside (60%). A disc is drawn after the
     circles, and an area it explains (less than 1 m² of it left once the
     discs are taken out) is dropped; an area it doesn't is kept whole, disc
     and all (CC-2020-GB-0023's triangles' points meet at its circles). Paths
     are found as before, without the discs.
     A disc down to 0.8 m radius is taken where its rim shows 85% of the
     way round and stands clear all round (CC-2022-GB-0012's eight in its
     standing band, r 1.2-1.4 m, were small polygons); the joins of walls,
     which made the 1.3 m floor, have walls leaving their rims. Such a disc
     must also lie clear of the wheel tracks: where a track cuts walls off,
     what is left can look round (one on CC-2020-GB-0023, r 1.0 m). Edges are
     left out of the fit near a painted circle's *edge*, not anywhere on it:
     -0012's outline is one flattened circle painted whole, inside which
     every disc was otherwise out of reach. A hole a disc fills (70%) in an
     area traced round it is left to the disc, drawn after the area.
     A small or large disc is sized from the pixels its outline runs through
     only (`on_outline`); with the diagonal ones used to find it, it came out
     0.14 px small (docs/benchmark.md, "Small discs read too small").
   - **Large discs** (`large_discs`, found before the small ones): a laid
     disc's edge is ragged in the map (CC-2021-GB-0007's eight: 0.17-0.20 m
     rms), more than the circle search's tolerance (about 0.12 m), and discs
     that touch share one outline, which a circle fitted to all of it does
     not follow; only one of -0007's eight was found, the rest traced as
     jagged areas. About each centre of the largest disc that fits in the
     flattened crop (3 m at least, holes under 0.6 m closed), a circle is
     sought among the edge points near it (not on painted crop) that has
     points within 0.35 m of it round most of it (a touching disc's points
     lie off it), and refitted to those. It is kept if they go 70% of the
     way round (-0007's: 83-94%), the disc 0.5 m in from its rim is 85%
     flattened, and the edge shows no corners: the edge's distance from the
     circle has no harmonic 3-12 above 0.25 m (a regular polygon's corners
     show at its number of sides; -0007's raggedness reaches 0.10-0.23 m).
     Below 3 m a six- or eight-sided area is within the raggedness of a
     circle and can't be told from one (CC-2020-GB-0023's centre, 2.6 m).
     A large disc is painted like a found circle; anything left wholly within
     1 m of its rim, and anything under 3 m² in it or touching its rim (holes
     in its lay, spikes of its edge: -0007's 0.5-2.9 m²), is dropped. On the
     eight formations only -0007 changes: eight discs where there was one,
     areas 31 → 23. Its mismatch with the map rises 3.16 → 4.01%, as the
     circles no longer follow the map's ragged edges.
   - **Specks** (`leftover_pieces`, `SPECK_M2`): where the photo is faint
     the map's threshold splits crop of one kind into both, and the bits
     were traced as areas: CC-2021-GB-0007's outer ring, faint on its left,
     came out as a band with notches and teeth. A piece under 5 m² whose
     colour reads mid-way between the standing and the flattened crop within
     3 m of it (0.25-0.75 of the way from one to the other) is dropped as
     the threshold's speckle. -0007's ring pieces read 0.30-0.71; real
     standing crop reads 0-0.2, the notches along the ring's outer edge
     0-0.17 (kept). On -0007, 13 dropped, areas 23 → 10, mismatch with the
     map 4.01 → 4.28% (the speckles are in the map, not the photo's
     design); on CC-2022-GB-0012, two small pieces (1.5 and 2.3 m²),
     5.86 → 5.94%. The other six test formations' traces did not change.
   - **Shades** (`only_shade`): flattened crop that is only darker than the
     rest was traced as an island of standing crop. In the measured layer, a
     standing piece whose edge steps under half as far as the photo's two
     crops lie apart, whose colour lies between them and which is no more
     uneven than the crop round it is left out, and listed in the record
     (`shades_dropped`). See notes/wobbly-outlines-2026-12.md.
   - **Thin paths**: flattened crop narrower than 1.3 m that the circles leave
     is a path, a centre line and a width, not an outline. Such a path is a
     few pixels wide and the map loses it in places, so as outlines the walls
     between blocks (CC-2020-GB-0005) came out as ragged pieces with gaps.
     The crop is thinned to its centre lines; straight runs are taken one at
     a time, longest first, each claiming the centre-line pixels along it (so
     a wall is found once); pieces on one line are joined across a break of
     up to 3.5 m where the map, read across it, still stands out from the
     crop on both sides by at least 35% as much as along the pieces. A path
     is at least 2 m long and about as wide all along (its width measured
     away from breaks, where the centre line tapers). Each end is carried on,
     2 m at most, to the ring, path or area it runs into, where the map
     along the way stands out as the path does. A path is kept only if one
     end comes within 2 m of a ring or another path: streaks in a noisy map
     lead nowhere, and the neck where two triangles' points touch meets only
     areas. One that meets neither is kept too, since 2026-12-28, where the
     map leaves no doubt of it: at least 6 m long, flattened along 80% of it,
     bowing no more than 0.15 m off straight, and not running from one wide
     area to another. The middle of the crop may stray no more than 0.17 m
     (rms) from the straight line: a trodden trail is more crooked than that,
     though one that is straight for 6 m still passes. Nor may the crop reach
     0.26 m past both its edges at once, averaged over 1.2 m and looked for to
     1 m past its ends: one path would hide a small disc lying on it. On fresh rough
     photos 26 such discs had a line round them, against 32 before
     (`docs/notes/missed-shapes-2026-12.md`). Before, it came out as a ragged
     outline. A slit along a ring's edge (over half its length within 0.4 m of
     the ring) is the ring's, not a path. Nor are paths laid end to
     end round a circle the search found, where the map's edge beside them lies
     1.5 times closer (rms, over all of them together) to that circle than to a
     straight line each (`round_sided`, 2026-12-25; CC-2020-GB-0007): the crop
     is left to the areas. A ring with straight sides keeps its paths. The areas then leave the paths
     alone, so a joined break is not cut open again. No angle or spacing is
     assumed.
     **Corners** (`join_corners`): where walls meet, the corner is wider than
     either wall (their bands overlap and the map rounds it), so the centre
     lines stop short of it and each end runs into crop too wide to be a
     path. On CC-2020-GB-0005 the block ends and cross walls, whose both
     ends are corners, were dropped as meeting nothing and traced as areas
     with stubs of the side walls on them, and the side walls stopped short:
     gaps at every corner. An end that meets nothing is now carried to where
     its line crosses another path's, within 2.5 m past it, at 25° or more,
     over flattened crop (80%): onto the other path if the crossing is on it
     (a T), and both ends to the crossing if it is past the other's end too
     (an L; drawn with round ends, the two fill the corner). Closest first,
     each end once. On -0005 the paths went from 51 to 67 and the areas
     from 40 to 24.
     With the small discs, -0005's mismatch went from 10.8% to 10.9% and
     -0023's from 12.7% to 13.5%: the map, coarser than the photo, rounds
     walls into corners and discs into rings, so the paths and circles that
     match the photo better cover a little less of it. The other six test
     formations' traces did not change.

     **Standing walls**: the same search on the map turned over, in standing
     crop a circle painted flattened leaves unexplained, finds standing walls
     in flattened crop, the dark lines of CC-2022-GB-0012's star; they were
     ragged areas. They are paths with `"fill": "standing"`, drawn after the
     flattened shapes they cut (the review editor draws them in the standing
     colour), 5 m long at least: a laid band's ragged edge leaves standing
     specks a few metres long (CC-2021-GB-0007's outer ring, 2.4-4.9 m;
     -0012's walls run 5-14 m). On -0012, 37 walls and nine discs; areas
     51 → 35. Its mismatch with the map went from 4.8% to 5.9%: the map
     shows the walls narrower in places and ragged, where a wall is drawn
     straight and even. A few of the star's walls on its left are still
     areas. Of the other seven test formations, only CC-2020-GB-0005's centre
     disc changed: found by the disc search now, r 3.85 m against 3.92 m
     traced from its outline, the mismatch unchanged.
     A shorter wall is kept where an end of it meets a kept wall (within
     1 m), as a chevron's short arm does, and a standing piece under 3 m²
     lying mostly (70%) within 1 m of a wall's edge is the wall's ragged
     edge in the map, dropped (`standing_walls`, `WALL_SPECK_M2`). On -0012,
     walls 37 → 42, areas 33 → 31, mismatch 5.94 → 5.92%; the other seven
     unchanged. What is left ragged on -0012's left is in the map: its walls
     merge there with the standing triangles beside them, and a tramline
     crosses. -0012 is mirrored left to right (0.69) but not turned. Taking
     a mirror line on its own was tried (from 0.65) and left out: two copies
     can't outvote each other, and averaged and thresholded at a half they
     give their union, so every standing detail either side loses is lost
     (-0012's ring circles, walls and the triangle's edges went; mismatch
     5.9 → 10.0%, with the best mirror line only 0.2 m from the one used).
     Rotations of three or more copies outvote a bad one; a mirror can't.
   - **Thin curves** (`thin_curves`): a curved path 0.3 m wide is two or
     three pixels in these photos and never reaches the flattened-crop map
     (its colour is coarser than the path), so CC-2020-GB-0021's six curved
     lines across its blades were missing. They are looked for on the colour
     map itself. A line filter (Hessian, widths 0.2-0.45 m) marks thin bright
     lines in standing crop, in units of the standing crop's own noise; it is
     not read within 0.35 m of flattened crop (it answers an edge too) nor
     within 0.6 m of a wheel track. Each short stretch of it proposes circles
     through its ends and a third ridge point 2.5-14 m away; each circle is
     scored along its own length: the ridge, averaged over a metre, must stay
     1.2 noise units above what bare standing crop reads, carrying on across
     wheel tracks (unread) and dips of up to 1.5 m, and stopping at
     flattened crop and the photo's edge. The best circle for each stretch is
     refitted through the ridge's peaks, and curves are kept strongest first,
     each wiping out the ridge it explains. A curve must be at least 10 m
     long, average 3 noise units, bow at least 0.3 m off straight (straighter
     lines are paths), have radius 3-80 m, and carry on (4 m at most) to
     flattened crop at one end at least. One running alongside flattened
     crop (over a quarter of it within 1.2 m) is the halo of an edge or a
     shadow: on the eight test formations the real curves have 10-16% of
     their length there, at their ends, and every halo 39% or more. Shorter
     thin arcs (5-9 m) were all noise or the halos of small circles on
     CC-2020-GB-0005, so curves under 10 m are not traced. On a map averaged
     over the symmetry the wheel tracks are smeared out with the rest, so
     there the ridge under them is read. A curve is an `arc` shape (a band
     `r_in`-`r_out` about its circle's centre); its width is the area its
     cross-profile stands out by over its height. Curves are drawn after the
     areas, and left out of `disagree_pct`, since the map can't show them.
     When idealising, arcs that are copies under the symmetry (ends and
     middles within 1 m of each other's copies) become exact copies of their
     mean (`info.exact.arcs_made_exact`).
     On CC-2020-GB-0021 the idealised trace has all six curves (radius
     41.4 m, 0.33 m wide), exact copies; the single photo shows three
     clearly enough (the other three run almost along the wheel tracks). No
     curve is found on the other seven test formations, and none of their
     traces changed.
     On the corrections of 2026-12-24 that stopped working: the curves' copies
     lie up to 0.6 m out of place, twice their width, so the average smears
     them, and all six came out 12 m long instead of 25. Since 2026-12-25 the
     tidied trace starts from the curves seen on the map before averaging, and
     adds a copy only where the photo shows one too (`curve_copies`): a piece
     half its length or more was seen, or the ridge there stands out more than
     anywhere the curve is turned to between its copies. A curve with no copy
     in the photo is dropped as a stray; the measured trace keeps it.
     `info.curves_seen` and `info.curves_copied` count them.
     Since 2026-12-25 two more rules keep out curves that averaging makes
     itself (docs/notes/false-arcs-2026-12.md). The wheel tracks are painted
     out with the crop beside them before the colour map is averaged for this
     search (`fill_tracks`); before, each track left a faint copy at every
     turn, and those read as curves on designs with none. And a curve found
     on the averaged map only is drawn only where the photo bears it out: at
     more than half its places round the design, the ridge must be twice what it
     is at the places in between (`in_photo`; the middle value along the
     curve, so that a few bright spots, such as the edges of discs it passes,
     do not count for the whole) and 2.3 times the noise. Mirror images do not count
     towards that: averaging over a mirror line gives a curve that has no
     mirror image a false one. Curves refused so are counted in
     `info.curves_not_in_photo`; on grainy crop some may be real.
     Since 2026-12-26 three rules keep false pieces out of the tidied trace
     (docs/notes/false-pieces-2026-12.md): a standing wall is broken where
     the crop is flattened right across it for 0.8 m (`split_walls`), a
     circle is kept only if the crop changes across it along a third of it
     (`seen_circles`), and a line read twice is drawn once (`once_each`).
   - **The rest**, flattened or standing, is traced from its outline: corners
     by Douglas-Peucker (0.25 m), holes as shapes of the other fill.
     A simplified outline must still enclose what was traced (`strays`, since
     2026-12-25): if a piece over 6.25 m² (more than dropping a bump may) and
     wider than the 0.8 m an edge may move is taken in or left out, the outline
     is drawn on every edge it was traced with instead
     (`info.outlines_kept_plainer`); from 1 m² it is not made a circle. An arc goes round its circle the way its own points go. Before,
     a disc joined to a flattened band by a neck a few pixels wide could be
     painted over (CC-2022-GB-0012's largest inner disc).
     Shapes are drawn in order, and a hole is drawn over its area, so a
     hole round the middle (a ring of blades about an inner ring and disc)
     painted out circles already right; a circle, ring or path that a later area
     covers whole (an area may itself have been made a circle; 0.25 m of give)
     is drawn after it, where that matches the map better
     (CC-2020-GB-0021 went from 7.1% to 2.3% of the disc wrong, its inner
     ring and disc back).
   - **Construction lines and circles** (`src/geometry/construct.py`):
     formations are laid out from long straight lines and circles, one
     triangle's side carrying on as another's across the design. Every
     point on the map's edges votes for lines (by direction and offset) and
     for circles (triples of nearby points); greedily, the line or circle
     covering the most edge not yet covered is chosen, none covering under
     2 m. A circle has three numbers to a line's two, so it must cover twice
     as much, and only stretches too curved for a line to follow count.
     Each is then refitted to the edge points nearest it. No symmetry,
     angle or spacing is assumed: edges share a line only when the photo
     puts them within 0.25 m of it. Kept in the draft as
     `work.construction`: each line by the stretch its edges cover, each
     circle, with `used_m` and `rms_m`.
     (Splitting the whole disc along every line and filling each piece from
     the map was tried first: where one line was missed, whole areas filled
     wrongly, so the traced regions stay and their edges are put on the
     lines.)
   - **Smoothing**: every edge is put on a construction line or circle when
     90% of it lies within 0.4 m of one; otherwise fitted to the fewest
     shared supports.
     Straight edges within 2 degrees and 0.25 m of one line share it, refitted
     to all their outline points, so edges of different shapes along one
     construction line become one line; curved edges likewise share circles;
     a short straight edge between two others (under 1 m, or under 2.5 m
     when it lies on no construction line and both neighbours do: the notch
     left where two shapes touch at a point) is a bump and goes; pieces
     under 1 m² go; each corner is put where its two edges' supports
     cross. No angle,
     length or symmetry is assumed. Each shape keeps `err`, the rms distance
     of its outline from its supports.
     An outline lying on a circle that the search found and the circle choice
     dropped (90% of it within 0.4 m, 90% of the way round), and that would
     otherwise come out with corners, is made a circle only if one fitted to
     it explains it clearly better than straight sides do, each number either
     uses costing the same (`round_outline`, 2026-12-25;
     CC-2020-GB-0024's second ring). `info.outlines_round` counts them. An
     edge with 9 or 12 straight sides keeps them; on a ragged edge, about 16
     sides or more can't be told from a circle.
   On the 12 test formations it takes 4-8 s each. Results below, after the
   line tracer's.

   Under plain python3, or with `--method lines`, the line tracer works on
   the corrected image at 8 px per metre:
   - each marked circle is refitted to its rising and falling edges (a ring,
     or a disc when only one edge is there); a bright disc at the centre is
     found too.
   - every straight bright path inside the outermost ring is found by a
     Hough search over ridge pixels, refitted from brightness profiles
     across it, and kept only if it shows along 10 m of its length and
     clearly more than on lines 1 m either side. Ridge pixels no path
     explains are searched again, so faint lines are not missed.
   - a candidate along a marked tramline (within 4 deg and 2.5 m) is a
     wheel track: it goes in a separate `tramlines` layer, never into the
     design, and traced tracks are masked so that crossing one is no
     evidence for a path.
   - each path is one continuous cut from where it first clearly shows to
     where it last does, bridging faint stretches (shadow, crossings,
     leaning crop); it is split into pieces only across 10 m or more that
     show it no more than the control lines either side (on
     CC-2012-GB-0039, such stretches on real lines reach 8 m, the gaps
     inside the star 17.5 m). Each piece is refitted on its own, so a piece
     bent off its partner keeps its own direction. Each end carries on
     outward through stretches that still show the path more than the
     controls. A path seen along under 60% of its length is marked
     `faint`; one lying along a wider or longer path (a shadow strip) is
     dropped.
   - flattened areas wider than a path (filled triangles, a centre disc)
     are traced as shapes before any path is searched for: crop more than
     1 m from any standing crop is an area's core, so paths (narrower) have
     none; areas that touch only at a narrow neck (star points meeting) are
     split there. Each outline is cut into straight edges, each edge
     refitted to the sub-pixel boundary across it, and the corners put where
     neighbouring edges meet, so sharp points come out sharp. An edge, or a
     run of edges, is an arc instead when it is at least 2.5 m long, a
     circle of radius 1.5 m or more fits its sub-pixel boundary within
     0.7 px, and a straight line fits it at least twice as badly (the metre
     at each end is left out of that test, so a rounded point is no arc):
     the polygon then carries the curve as a point on it (`mids`). A whole
     outline that one circle fits is a circle; so is one needing more than
     8 corners that is round to within 0.4 m.
     Standing patches are traced the same way, and which are kept depends
     on the ground: in a filled disc (more than half of the band at 0.80 to
     0.97 of the radius flattened, and flattened areas reaching the edge
     round at least 70% of it) every standing patch is a `standing`
     polygon; inside a ring, only standing patches mostly bordered by
     flattened areas are, not the standing ground or the crop between
     paths. The path search keeps 0.4 m off traced flattened areas, so
     their edges are not paths.
   - rings and arcs round the centre are found before the patches: along
     720 rays from the centre, a radius where many rays cross from one crop
     to the other (over 40 degrees of the round and 6 m of its length) is
     an edge circle, refitted to sub-pixel crossings and kept if centred
     within 1.5 m; between two such edges, crop of one kind over a run of
     angles is an arc, all round a ring (from the centre, a disc or a
     sector). Gaps under 2 m along a band (a tramline across it) are
     bridged. The rays start from the centre about which the edges line up
     most sharply, searched within 4 m of the outer ring's (rings inside
     are often set out from a slightly different peg). A standing C cut
     into a flattened disc comes out as the flattened arcs either side of
     it, the disc inside it and the gap; standing bands are drawn only
     where the ground is flattened.
   - thin curved paths: after the straight search, stretches of ridge
     pixels nothing explains are fitted with circles (radius 2 to 80 m),
     refitted to the ridge across the circle, followed along it across gaps
     under 10 m, and kept when they show more than circles 1 m either side.
     A run of straight sides (a U, a key shape) is not a curve: where a
     third of the sweep would bow 2 px or more, its thirds must not fit
     straight lines better than the whole fits the circle. A curved path is
     an `arc` shape with `seen`.
   - wheel tracks would split what they cross: within 3 m of a tramline,
     the offsets from it where pixels differ from the crop 0.75 m either
     side over at least 30% of the tramline's length are its wheel tracks,
     and there a pixel takes the class found either side (a thin band
     crossing the tramline is no track, and is kept). In a set marked evenly spaced, the
     tramlines not marked are predicted at every whole spacing; they are
     used for this, and drawn in the tramlines layer as "predicted from
     spacing", but a path along one is not taken for a wheel track unless
     the tramline was marked.
   Paths outside the outermost ring are not traced by this step; the vectoriser reads there
   within a marked extent (docs/notes/outside-ring-2026-12.md).

   Flattened and standing crop are told apart on two images, both learnt
   from the photo itself. Areas are traced on a colour map: the mix of red,
   green and blue that best separates the band where the outer ring was
   marked from the crop around it (Fisher's discriminant), scaled so that
   flattened crop is bright. Paths are traced on brightness, turned over
   when flattened crop is the darker, because a JPEG stores colour at half
   resolution and thin paths are sharper in brightness; only where
   brightness cannot separate the two at all (under 0.25 standard
   deviations) are paths traced on the colour map too. Both are smoothed
   (3 x 3 mean) against crop texture.

   On CC-2021-GB-0010 (a star of filled triangles round a centre disc) this
   traces every triangle with sharp corners and the centre as a circle; one
   wheel track marked 4 degrees out is still taken for a path. On
   CC-2021-GB-0001 (oilseed rape, flattened crop green, standing yellow,
   about equally bright: 0.3 standard deviations apart in brightness, 1.35
   in colour) it finds 10 to 16 paths, with all 8 spokes, depending on
   changes of scale as small as 0.2%: the thin lines there are at the edge of
   what the photo shows, and the trace needs the most review. It also marks
   small patches inside the ring at the bottom as flattened areas; the photo
   cannot settle whether they are.
   Tried on five formations it had not seen (marks read by eye, scale from
   an assumed 24 m tramline spacing): the stripes cut into a filled disc
   (CC-2021-GB-0015) and the spiral of standing triangles in a filled disc
   (CC-2022-GB-0011) come out recognisably, though stripes break where
   tramlines and the diagonal path cross them and triangles under 2 m
   across are missed; the layered star (CC-2021-GB-0004) comes out in its
   outer parts but its centre is muddled. Two fail: a disc packed with
   small standing triangles separated by 1 m lanes (CC-2020-GB-0023),
   where the disc's edge is taken for a ring and the lanes for paths, and
   overlapping circles in a ring that barely differ in colour from the
   crop (CC-2021-GB-0007), traced as scattered patches.

   With curves (five more formations, built mostly of arcs): the C cut into
   a filled disc (CC-2021-GB-0014) comes out as arcs with the right gap,
   and the centre disc and ring of CC-2020-GB-0021 as a circle and a ring;
   several of that formation's long curved lines are found as arcs. Still
   short: petals bounded by gentle arcs (CC-2020-GB-0014) bow under 0.15 m
   over a side and come out straight-sided; the rings of CC-2020-GB-0005
   come out in part, a thin standing ring inside one keeping the band from
   counting as one crop; the overlapping circles of CC-2021-GB-0007 are
   found only where small and clear; the key shapes of CC-2021-GB-0014 are
   short paths with right-angle turns, which nothing traces yet.

   On CC-2012-GB-0039 (the overhead photo, corrected with even tramline
   spacing) it found the same 32 paths as the hand-checked version 5 trace,
   one for one, with the wheel tracks in their own layer, in about a
   minute. 46 of the 64 ends are within 1 m of version 5's; the rest are
   1.2 to 8.1 m off, mostly where the tracer carries a line further than
   version 5 did, on evidence (the path shows along about half of the
   extra length, against at most a quarter on the control lines). Those
   are for the reviewer to judge.
   **With construction lines** (same 12): the shapes disagree with the map
   on 2.9-7.0% of the disc (2.2-7.0% before, the price of dropping specks
   and notches), with edges straighter and shared. The lines and circles
   themselves come out recognisably: the triangle star's long sides, the
   checkerboard's overlapping circles, the layered star's nested
   triangles. 4 to 160 per formation; where one edge in the photo does not
   lie on one straight line within 0.25 m (a slightly bent cut, or the
   correction's leftover distortion) it gets two near-parallel lines.

   **Checked against a second photo** (8 of the 12; a different shot, often
   another photographer or day). Each second photo was marked and corrected
   on its own, then the two traces were lined up by a rotation, scale and
   shift only (rotation started from the tramlines) and compared:
   - *Both photos near overhead* (CC-2021-GB-0010, CC-2020-GB-0014,
     CC-2021-GB-0004, CC-2020-GB-0021): edges agree to a median 0.16-0.26 m
     (90% within 0.5-1.4 m); the maps differ on 9-14% of the disc; matched
     lines agree to a median 0.7-0.8 degrees and 0.15-0.26 m; circle radii
     to about 0.1 m. That is the precision to assume for a good trace.
   - *Second photo at a slant* (CC-2020-GB-0005, CC-2022-GB-0012,
     CC-2020-GB-0023): the maps differ on 30-35%, with the inner design
     shifted 1-2 m against the outer ring. Both photos had been corrected
     from the outer ring alone, which cannot remove that (see step 2).
     Adding the second photo's tramlines, marked evenly spaced, halved it on
     CC-2020-GB-0005 (35% to 22%; edges 0.50 to 0.30 m; angles 2.1 to 0.5
     degrees). On CC-2022-GB-0012 the tramlines marked did not agree with
     each other (still 1 degree apart after correction) and the trace got
     worse, so marks need that check. CC-2020-GB-0023's tiny triangles did
     not match at all; CC-2021-GB-0007's second photo was too faint to trace.
   - *Snapped tramlines in every correction* (Dec 2026; both photos
     re-corrected with snapped, found and checked tramlines, from the same
     rough marks). Pairs that got better: CC-2021-GB-0010 (maps 9.3% to
     6.2%, edges 0.25 to 0.15 m median, 97% within 0.5 m; lines 0.6
     degrees and 0.13 m), CC-2020-GB-0005 (22% to 18%, edges 0.30 to 0.27
     m), CC-2022-GB-0012 (30% to 27%, 0.49 to 0.43 m). Pairs that got worse:
     CC-2020-GB-0014 (11.6% to 16.5%, 0.16 to 0.27 m), CC-2021-GB-0004 (14%
     to 15%, 0.26 to 0.36 m), CC-2020-GB-0021 (edges 0.25 to 0.38 m).
     CC-2020-GB-0023 and CC-2021-GB-0007 still do not match. Two causes are
     visible. Where a photo shows only two tramlines (CC-2020-GB-0014,
     CC-2020-GB-0021 and CC-2022-GB-0012 photo 2, CC-2020-GB-0023 both)
     there is no even spacing and a tilt across the tramlines stays
     unfixed: CC-2020-GB-0014's outer ring comes out 0.9 m off-centre
     against the star between its photos. And where tramlines and ring are
     both well marked they can disagree beyond their marking error (the
     ring left up to 1.3% out of round), which each correction's own error
     figure (0.2-1.3%) does not count.

     Lens distortion is not the cause. Measured on all 16 photos by the
     plumb-line method (the wheel tracks are straight on the ground; one
     radial term about the photo's middle, fitted to about 300-1,800 track
     points per photo), it is small and of no consistent sign: it moves the
     photo's corners 0-13 px, changes sizes across the design by about 0.1%,
     and straightens the tracks only from about 1.0 to 0.95 px rms. Most
     tracks are straight to about 1 px; the few that bow 4-5 px do so as
     both tracks of one tramline while their neighbours stay straight, so
     that tramline itself bends (the field or the ground), not the lens. So
     no distortion correction was added. What is left: photos with too few
     tramlines, single tramlines that bend, and the rough ring marks of the
     first photos.

     *Correcting both photos together* (`src/geometry/pair.py`, Dec 2026,
     tracing environment). Each photo is corrected on its own first; the two
     corrected images are then lined up on the design (outer rings for
     centre and size, a search over turns, then a homography refined by ECC
     on the edges, which does not care whether flattened crop is lit
     brighter or darker). If both corrections were right that homography
     would be a similarity, so how far it is not measures their
     disagreement directly on the photos, with no tracing in between. Then
     both photos' rings and tramlines go into one checked solve; a ring or
     tramline both photos show counts once (one circle with both photos'
     points, one line fitted through both), and photo 2's correction is the
     same one carried back, so the two corrected images share one frame.
     Many designs line up almost as well turned by one of their
     symmetries (it happened on 3 of the 8 pairs: 30 deg, about 104 deg,
     about 117 deg off), so the turn is settled by the field's tramlines:
     of the two turns that line their directions up, the one whose
     tramlines also land on photo 1's spacing wins, and the pair is refused
     unless the carried tramlines land within 3 deg and a tenth of a
     spacing. That check uses lines well outside the design, so it also
     tests the registration where it was not fitted. Without tramlines in
     both photos the pair is refused unless no other turn scores 0.7 of the
     best.

     | Formation | Own corrections disagree | Tramlines carried across (worst) | Joint moved photo 1 / 2 | Joint error estimate |
     |---|---|---|---|---|
     | CC-2021-GB-0010 | 0.7% | 0.39 deg, 0.15 m | 0.35% / 0.34% | 0.6% |
     | CC-2020-GB-0005 | 3.1% | 0.69 deg, 0.94 m | 2.0% / 0.8% | 0.6% |
     | CC-2021-GB-0004 | 3.4% | 0.80 deg, 0.66 m | 2.4% / 1.5% | 0.7% |
     | CC-2020-GB-0021 | 15.1% | 0.22 deg, 0.15 m | 1.5% / 9.7% | 2.4% |
     | CC-2022-GB-0012 | refused: tramlines land 1.4 m off (both photos show only two) | | | |
     | CC-2020-GB-0014 | refused: the design lines up, its tramlines 3.5 deg off; the inner star does not line up at that turn | | | |
     | CC-2020-GB-0023, CC-2021-GB-0007 | refused: the design does not line up (fine detail; faint circles) | | | |

     What this shows: a single photo's correction is much less certain
     than its own error estimate says (0.2-1.3% estimated, 0.7-15% between
     the two photos), mostly where a photo shows only two tramlines
     (CC-2020-GB-0021 photo 2 moved 9.7%). After the joint correction the
     traced pairs agree better (flattened maps differ 6.2 / 18 / 15 / 10.8%
     before, 4.8 / 13.9 / 11.3 / 4.2% after; median edge gap 0.15 / 0.27 /
     0.36 / 0.38 m before, 0.11 / 0.30 / 0.25 / 0.18 m after), but that is
     partly by construction (the two photos now share one perspective), so
     it measures the tracing, not the correction. The joint correction's
     own accuracy cannot be checked from two photos: the outer ring, as
     traced, comes out 0.6-3.5% out of round after it (0.6-4.7% before),
     and on CC-2020-GB-0005 and CC-2021-GB-0004 a tramline both photos show
     lands up to 0.9 m apart from the two photos, which suggests ground
     that is not one flat plane over the tramlines' length. (These figures predate the lens;
     docs/benchmark.md, "Pair correction with the lens", has the later ones.) Not yet wired into rectify.py's
     records or marking page: the pairs here were run from scratch records.
   - *Near-parallel line pairs*: of 29, the other photo showed 2 as two
     lines and 9 as one line (the rest fell where the photos disagree). So
     they are mostly one photo's noise, not the design.
   The vectoriser's flattened/standing check was also fixed on the way: it
   compared a thin band on the ring with a threshold, and a ring 1% out of
   round put half that band on the field and turned a trace inside out. It
   now compares the ring band with the field just outside it.

   **The vectoriser on the 12 test formations** (marks read by eye, scale
   from assumed 24 m tramlines; nothing reviewed): the C with key shapes
   (CC-2021-GB-0014), the triangle stars (CC-2021-GB-0010, -0004), the curved
   checkerboard (CC-2020-GB-0014) and the disc packed with triangles
   (CC-2022-GB-0011) trace close to the photo, every shape there, edges
   within about 0.05-0.07 m of their fitted lines; the stripes (-0015) and
   the star with circles (-0012) mostly. Still poor: the oilseed rape
   (-0001, the colours barely differ), the radial blocks (-0005, one side
   merges), the overlapping circles (-0007, the circles barely show), the
   curved blades (-0021) and the disc of small triangles (-0023, too fine
   for the photo). Wheel tracks were found along 43 of 50 tramlines.
7. **Rebuild and review**: the draft goes to `data/geometry/drafts/<id>.json`.
   A person checks it in the review editor (`src/geometry/review.py serve`,
   in the tracing environment: README.md), which shows the corrected photo
   with the draft on top: flattened areas magenta, standing ones cyan, paths
   yellow (dashed when faint), tramlines dashed orange. Shapes can be kept,
   deleted, moved and reshaped by their handles; paths, curved paths,
   circles, rings, areas and tramlines added by clicking; a wheel track
   moved between the design and the tramline layer; and a polygon's edge
   curved by dragging its midpoint.
   - **Snap** pulls a roughly placed shape onto the photo: each edge (or a
     ring's or disc's rim) onto where the crop changes fastest within half
     a metre, but only the way the shape says it changes (flattened inside
     a flattened area, standing outside), on the colour mix the tracer
     learnt for that photo; a path onto the band of its width that stands
     out most from its sides. Ends and arc angles stay put. On a synthetic
     photo with noise and uneven light, shapes moved up to 0.4 m come back
     within 0.1 m (tests/test_review_editor.py); a very sharp point (under about
     20 degrees) less well, as a small error in either edge moves the
     point several times as far.
   - **Click area** outlines an area from clicks inside it (and, to trim,
     outside it) with SAM 2, a general segmentation model, through Hugging
     Face transformers on the Mac's GPU: about 5 s for a photo's first
     click, under a second after. SAM sees the photo at 1024 px, so a small
     outline is made again from a close-up crop around it; several inside
     clicks are outlined one by one and joined (together, SAM fills in what
     lies between them). The outline becomes a circle when one fits it
     within 1%, otherwise a polygon (corners within about 0.08 m), and holes
     in it become shapes of the other fill. On CC-2021-GB-0014 one click in
     the flattened disc gives the disc with the C cut out, and one click on
     each arm of the standing C gives the C, with the gap where a tramline
     crosses it. Thin paths and small key shapes come out less well: they
     are better drawn with the path tool and snapped.
   The page times the review (active time only: a pause of more than a
   minute between actions is not counted) and counts the edits by kind;
   both are kept in the draft. Accepting writes the reviewed design to
   `data/geometry/<id>.json`, which the exploration analyses read
   (`trace.py accept <id>` still does the same from the command line).
   The accepted traces, with their review times, are also the reference
   set the tracer is to be scored against.

### Batches traced so far
- **First batch (8):** the exploration formations the vectoriser was
  developed on. Perspective from the outer ring and tramlines marked by
  eye and snapped; scale at first from an earlier, rougher correction's
  tramline spacing (24 m assumed), since replaced (below).
- **Second batch (12 tried, 7 accepted, 2026-12-21):** three left over
  from the first round (CC-2021-GB-0014, -0015, CC-2022-GB-0011, corrected
  then) and the eight best-scoring overhead photos whose outer ring was
  found automatically (Hough circle, then the ring's edges fitted). These
  were corrected from the ring alone: tracks found automatically were
  mostly crop texture, photo edges or watermarks, and a seed snapped by
  hand found no partners. Their scale was at first Crop Decoder's stated
  size ("200ft in diameter"), a rounded figure, recorded as 30% uncertain
  (`scale_rel_err`); since replaced (below). Accepted: CC-2020-GB-0007,
  CC-2021-GB-0017, -0021, CC-2022-GB-0004 and the three above. The five
  rejected are kept in `drafts/` with the reason, and are the gaps to work
  on next:
  - thin dark lines in oilseed rape (CC-2021-GB-0001);
  - a grey, low-contrast photo: rings and curves ragged (CC-2023-GB-0005);
  - thin outer rings missed (CC-2023-XX-0002; CC-2021-GB-0017's in part);
  - drill rows across the field: edges ragged (CC-2020-GB-0024);
  - two close concentric rings mislead a ring-only correction
    (CC-2022-GB-0007);
  - and scale, since solved for these fifteen (below).

### Automatic scale (2026-12-21)
`src/geometry/automark.py` (tracing environment) finds a photo's tramlines
with no marks but the circle: thin dark and light lines (black-hat and
top-hat) are projected along every direction (0.25 degree steps) over the
photo less its border and less the formation; a track is a row that stands
out from its neighbours along 0.3 of the photo or more; the direction with
the most track response is the tramlines', and each tramline is its
strongest track with the next one beside it (the other wheel). The seeds
go to rectify's snapping, which finds the set's other tramlines and drops
lines that disagree; two seeds on one tramline count once, and a line
whose wheel tracks are 25% closer or wider than the set's is dropped (one
machine makes a field's tramlines). On the 15 traced photos it corrected
fully (perspective and tilt) on 11, partly on 3, and found one usable
tramline on the last (CC-2020-GB-0023).

The scale is taken from the **wheel gauge**, not the spacing. The spacing
is the sprayer's width, which varies: measured in gauges, the tramlines of
these fields are 18.5 to 49 m apart (most 22-26 m or 34-35 m), so a flat
24 m was out by 0.67 to 1.29 against Crop Decoder's sizes, and a missed
or extra tramline halves or doubles it. The gauge is the same whatever the
sprayer, needs one tramline, and is measured where the line passes nearest
the formation. Against Crop Decoder's rounded sizes (14 formations) the
gauge gave a median ratio of 1.02 and a spread of 0.09; on the first
eight photos, whose tramlines were also marked by hand, the automatic and
hand-marked gauges agree to within 3.5%. The 1.9 m gauge was assumed
beforehand, not fitted to these sizes.

| Formation | Was (m) | 24 m spacing | Wheel gauge (lines) | Hand-marked | Crop Decoder | Spacing at gauge |
|---|---|---|---|---|---|---|
| CC-2020-GB-0005 | 75.1 | 52.1 | 63.2 (2) | 62.3 | 61.0 | – |
| CC-2020-GB-0007 | 61.0 | – | 65.2 (3) | – | 61.0 | 34.9 |
| CC-2020-GB-0014 | 57.9 | 55.4 | 59.9 (3) | 59.9 | 61.0 | 25.6 |
| CC-2020-GB-0021 | 78.4 | 78.8 | 60.6 (4) | 60.3 | 61.0 | 18.5 |
| CC-2020-GB-0023 | 40.4 | – | 69.9 (1) | 67.7 | 61.0 | – |
| CC-2021-GB-0004 | 68.3 | 64.8 | 59.8 (4) | 61.5 | – | 22.2 |
| CC-2021-GB-0007 | 78.2 | 75.3 | 70.6 (6) | 69.9 | 61.0 | 22.3 |
| CC-2021-GB-0010 | 67.5 | 62.3 | 67.4 (5) | 67.1 | 76.2 | 26.0 |
| CC-2021-GB-0014 | 46.1 | – | 59.3 (2) | – | 61.0 | – |
| CC-2021-GB-0015 | 73.5 | 70.1 | 72.2 (3) | – | 61.0 | 49.2 |
| CC-2021-GB-0017 | 73.2 | 62.2 | 76.7 (3) | – | 73.2 | 29.4 |
| CC-2021-GB-0021 | 61.0 | – | 65.1 (2) | – | 61.0 | – |
| CC-2022-GB-0004 | 61.0 | 42.3 | 60.8 (3) | – | 61.0 | 34.5 |
| CC-2022-GB-0011 | 49.1 | 49.2 | 69.2 (3) | – | 73.2 | 34.0 |
| CC-2022-GB-0012 | 68.5 | 67.5 | 68.7 (3) | 69.3 | 73.2 | 24.3 |

Diameters in metres: "was" is the outer diameter the trace used; the
others are the marked circle's, "24 m spacing" from the same automatic
correction scaled the old way. The fifteen accepted traces were rescaled
to the gauge (`trace.py rescale`: every length times a factor, the review
kept), 10% uncertain, 15% for CC-2020-GB-0023 (one tramline). Their shapes
are still the ones traced on the earlier corrections; tracing them again
on the automatic corrections, full where the earlier ones were partial or
none, is next.

Weak points: the seeds depend on which direction wins, and on two photos
(CC-2020-GB-0014, CC-2022-GB-0012) a small change in how many tracks are
weighed switched the result between three tramlines and two; the snapping
and the agreement check catch most bad seeds, but not all. A field without
visible tramlines (grass, rape late in the season) has no automatic scale.

### Paused for a rebuild (2026-12-21)

A critical review (docs/vectoriser-review-2026-12.md) found that the
vectoriser imposes the properties the research is meant to measure:
symmetry averaging removes and invents elements, the outer ring is made
round twice, and most analyses read the idealised trace. Until the
vectoriser is rebuilt as a measuring instrument and benchmarked:
- no trace is accepted or replaced (`trace.ACCEPT_PAUSED`), except the sixteen
  re-traces James approved on 2026-12-25, one of them replaced again that day,
  the fifteen he had replaced on 2026-12-27, the four on 2026-12-28 and the
  eight on 2026-12-29
  (data/geometry/README.md);
- the analyses read the measured layer only, and leave blank what it cannot
  support (docs/analysis.md);
- the site keeps showing the intended design (the idealised trace), labelled
  as inferred, and the as-traced drawing where nothing was idealised;
- the correction records and photo picks behind every draft are in the
  repository (data/geometry/README.md).

Five changes made on 2026-12-21 for the re-trace's failures (a symmetry
check, rings from chord pieces, a disc's rim drawn late, holes filled in
large discs, extra tramlines) are held as a patch in the private cache
(`held_patches/vectoriser-fixes-2026-12-21.patch`), not merged: two of them
add idealising rules.

Every change to tracing is now judged by the benchmark (docs/benchmark.md):
synthetic photos of designs known exactly, scored on the ground.

### Output, one per formation
- `data/geometry/<id>.json`: every shape with its parameters in metres, its
  fit error, and the photo and method it came from.
- `data/geometry/<id>.svg`: the redrawn design, for viewing.

### What it makes possible
- Exact ratios between radii and distances, and tests for whole-number and
  musical ratios, golden ratio, pi and other constants, with an honest
  chance baseline (how often a random design of the same kind hits them).
- Symmetry order and the simplest construction that reproduces the design.
- Bit-level reading of binary, ASCII and number patterns.
- Total path length and flattened area, for the logistics test (work per
  hour of darkness).
- Accuracy of the layout: how closely the shapes match a perfect
  construction, compared with known human-made formations.

## 2. Image embeddings
- Compute an embedding for each photo and each geometry SVG with an
  open image model.
- Use them to find near-duplicate records across archives (the same
  formation listed twice), to cluster designs into families, and to see how
  families spread across time and countries.
- Embeddings do not prove anything on their own: they point to formations
  worth comparing with the geometric data.

## Photos and copyright
Photos are used only to derive geometry and kept outside the repo, never
committed. Only our derived geometry and embeddings are published.
