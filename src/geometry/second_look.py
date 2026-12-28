"""The new layer (choose.py) as a second look at a trace: where a drawn line has no support from it, that stretch is listed for a person to look at.

Nothing is removed, moved or added: what comes out is a list of flags. A line without a flag is NOT proven: both layers read the same photo through the
same correction, and can share a mistake (docs/notes/second-look-2026-12.md).

What the new layer has at a point of a drawn line, the first that fits (what each is worth: the note):
    "supported"     a shape it accepts runs there, its flattened crop on the same side
    "undecided"     a shape it could not decide on runs there, or a measured edge that no accepted shape explains
    "unreadable"    the crop cannot be read there
    "nothing"       the crop can be read, and no edge was measured there
"""

import numpy as np
from scipy.spatial import cKDTree

NEAR_M = 0.45           # a line this near is the same one
FACING = 0.7            # ... if its flattened crop lies on the same side (cosine between the two)
LEAST_M = 1.0           # a stretch shorter than this is not flagged
JOIN_M = 1.5            # flagged stretches of one kind this near each other (the two sides of a path, say) are one place to look at
KINDS = ("undecided", "unreadable", "nothing")


def nearest(P, N, lines):
    """How far each point P (unit normals N into its flattened crop) lies from the nearest of lines [(points, normals or None)] that faces the same way."""
    out = np.full(len(P), np.inf)
    for X, M in lines:
        if len(X):
            d, i = cKDTree(X).query(P)
            out = np.minimum(out, d if M is None else np.where((M[i] * N).sum(1) >= FACING, d, np.inf))
    return out


def states(to_accepted, to_undecided, readable, near_m=NEAR_M):
    """The state of each point, from its distances to the two sorts of lines and whether its crop can be read."""
    return np.where(to_accepted <= near_m, "supported", np.where(to_undecided <= near_m, "undecided", np.where(readable, "nothing", "unreadable")))


def smooth(state, step, least_m=LEAST_M):
    """state with every stretch shorter than least_m given to what lies before it (the first: to what lies after). A line with none
    that long is all of its commonest state."""
    s = np.array(state, dtype=object)
    cuts = np.r_[0, np.nonzero(s[1:] != s[:-1])[0] + 1, len(s)]
    long = [(a, b) for a, b in zip(cuts, cuts[1:]) if (b - a) * step >= least_m]
    if not long:
        kinds, n = np.unique(s.astype(str), return_counts=True)
        s[:] = kinds[n.argmax()]
        return s
    out = np.empty(len(s), dtype=object)
    out[:] = s[long[0][0]]
    for a, _ in long:
        out[a:] = s[a]
    return out


def places(points, state, join_m=JOIN_M):
    """The flags: [(kind, indices of points)], one for each place where points of one kind lie within join_m of each other."""
    out = []
    for kind in KINDS:
        i = np.nonzero(state == kind)[0]
        if not len(i):
            continue
        root = np.arange(len(i))

        def top(a):
            while root[a] != a:
                root[a] = root[root[a]]
                a = root[a]
            return a
        for a, b in cKDTree(points[i]).query_pairs(join_m):
            root[top(a)] = top(b)
        tops = np.array([top(a) for a in range(len(i))])
        out += [(kind, i[tops == t]) for t in np.unique(tops)]
    return out
