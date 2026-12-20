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
   Marks, the correction and its figures are saved per formation in
   `data/geometry/rectify/<id>.json`; the corrected image stays in the
   private cache.
3. **Set the scale**: from a surveyed diameter, the tramline spacing (the
   farmer's sprayer width), or the field boundary from mapping data.
   `src/geometry/trace.py` takes a given outer diameter (`--diameter`), else
   the evenly spaced tramline set marked for the perspective correction
   (`--tramline-spacing`, 24 m assumed if not given, the commonest sprayer
   width, with an 8% scale error to match).
4. to 6. **Segment, trace edges, fit shapes**: `trace.py trace <id>` works on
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
     neighbouring edges meet, so sharp points come out sharp. An outline
     needing more than 8 corners that is round to within 0.4 m is a circle.
     Standing patches are traced the same way, and which are kept depends
     on the ground: in a filled disc (more than half of the band at 0.80 to
     0.97 of the radius flattened, and flattened areas reaching the edge
     round at least 70% of it) every standing patch is a `standing`
     polygon; inside a ring, only standing patches mostly bordered by
     flattened areas are, not the standing ground or the crop between
     paths. The path search keeps 0.4 m off traced flattened areas, so
     their edges are not paths.
   - wheel tracks would split what they cross: within 3 m of a tramline, a
     pixel takes the class (flattened or standing) found 0.75 m either side
     of it when both sides agree. In a set marked evenly spaced, the
     tramlines not marked are predicted at every whole spacing; they are
     used for this, and drawn in the tramlines layer as "predicted from
     spacing", but a path along one is not taken for a wheel track unless
     the tramline was marked.
   Arcs (other than whole circles) and paths outside the outermost ring are
   not traced yet.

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
   crop (CC-2021-GB-0007), traced as scattered patches. Circles inside a
   design (other than one round area) and arcs are not fitted yet.

   On CC-2012-GB-0039 (the overhead photo, corrected with even tramline
   spacing) it found the same 32 paths as the hand-checked version 5 trace,
   one for one, with the wheel tracks in their own layer, in about a
   minute. 46 of the 64 ends are within 1 m of version 5's; the rest are
   1.2 to 8.1 m off, mostly where the tracer carries a line further than
   version 5 did, on evidence (the path shows along about half of the
   extra length, against at most a quarter on the control lines). Those
   are for the reviewer to judge.
7. **Rebuild and review**: the draft goes to `data/geometry/drafts/<id>.json`
   and `trace.py overlay <id>` draws it on the corrected photo (private
   cache): thick paths cyan, thin ones red, faint ones yellow, ends and rings green,
   tramlines dashed orange. A person checks it and runs `trace.py accept
   <id>` (or `reject <id> --note ...`); only an accepted trace is written
   to `data/geometry/<id>.json`, which the exploration analyses read.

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
