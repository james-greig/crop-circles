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
   full perspective; one circle alone fixes only the stretch. Each result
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
4. **Segment**: separate flattened crop from standing crop.
5. **Trace edges**: extract the boundaries between flattened and standing
   crop.
6. **Fit shapes**: fit circles, arcs and straight lines to the edges (robust
   fitting such as RANSAC), giving centres, radii and angles, each with an
   error estimate.
7. **Rebuild**: combine the fitted shapes into the full design and compare it
   with the photo. A person reviews every result before it is marked
   reviewed.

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
