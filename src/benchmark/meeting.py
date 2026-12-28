"""Paths that meet, nearly in line: five designs (`--set meeting`), used by rough_bench.py.

They are alike but for how the second path of each pair lies: in line with the first, turned by 1 or 3 degrees about the place they meet, or set over
by 10 or 20 cm. Each has the same six pairs, side by side, one for each way of meeting (JOINTS).

Only the designs are here. The code that reads whether a flaw came out right belongs to the unfinished new layer and is on the local branch
geometry/false-lines.
"""

import math

import numpy as np

from benchmark import designs

WIDTH, ARM_M, WAY = 0.8, 12.0, 23.0         # each path, and the direction they all run in: along no side of the picture
# (name, how far the pair lies from the middle, half of what parts the two paths along their line, the radius of a disc there, which way a flaw goes)
JOINTS = (("touch", -20.0, 0.0, None, 1), ("large disc", -12.0, 3.5, 3.5, -1), ("crossed", -4.0, 0.0, None, 1),
          ("gap of 0.6 m", 4.0, 0.3, None, -1), ("middle disc", 12.0, 2.2, 2.2, 1), ("small disc", 20.0, 1.0, 1.0, -1))
CROSS_W, CROSS_M, CROSS_DEG = 1.5, 6.0, 60.0        # the path that crosses a pair: its width, its length, its angle to them
FLAWS = {"meeting_neat": ("none", 0.0), "meeting_bend_1": ("bend", 1.0), "meeting_bend_3": ("bend", 3.0),
         "meeting_step_10cm": ("step", 0.10), "meeting_step_20cm": ("step", 0.20)}
INSIDE_M = 0.2          # a path starts this far inside the disc it leaves


def _frame():
    a = math.radians(WAY)
    u = np.array([math.cos(a), math.sin(a)])
    return u, np.array([-u[1], u[0]])


def cases():
    """The five designs. "joints": [{"name", "at", "a", "b" (places of the two paths in the design's shapes), "flaw", "size"}]"""
    out = []
    u, n = _frame()
    for name, (flaw, size) in FLAWS.items():
        shapes, joints = [designs.ring(*designs.OUTER)], []
        for joint, over, part, disc, sign in JOINTS:
            J = over * n
            t = math.radians(sign * size) if flaw == "bend" else 0.0
            v = np.array([u[0] * math.cos(t) - u[1] * math.sin(t), u[0] * math.sin(t) + u[1] * math.cos(t)])
            K = J + (sign * size * n if flaw == "step" else 0.0)
            near = part - INSIDE_M if disc else part
            if disc:
                shapes.append(designs.circle(*J, disc))
            if joint == "crossed":
                c = math.radians(WAY + CROSS_DEG)
                w = CROSS_M / 2 * np.array([math.cos(c), math.sin(c)])
                shapes.append(designs.path([J - w, J + w], CROSS_W))
            shapes += [designs.path([J - (part + ARM_M) * u, J - near * u], WIDTH), designs.path([K + near * v, K + (part + ARM_M) * v], WIDTH)]
            joints.append({"name": joint, "at": J.tolist(), "a": len(shapes) - 2, "b": len(shapes) - 1, "flaw": flaw, "size": sign * size})
        out.append(dict(designs.case(name, "meeting paths", shapes, tags=["meeting"]), joints=joints))
    return out
