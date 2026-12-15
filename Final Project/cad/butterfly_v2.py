"""Butterfly v2: same servo + gear mechanism as v1, new wings in a minimal-line style.

Wing style follows "Minimalist butterfly" by PediMR (MakerWorld 1885127): a few smooth,
thin loops that meet at the body and overlap each other. The shapes here are drawn new
for this mechanism (one loop pair per side, a straight spar on the hinge line).
Also adds a slim body + antennae that is glued to the front of the servo and hides the
gears.

    python butterfly_v2.py      -> ../stl/butterfly_v2/*.stl
"""
import math
import os

import numpy as np
from manifold3d import CrossSection, Manifold

import butterfly_v1 as v1

OUT = os.path.join(os.path.dirname(__file__), "..", "stl", "butterfly_v2")

LINE = 1.8          # line width of the loops
WING_T = 1.8        # print thickness (a bit thicker than v1: the loops are long and open)
ROOT = (1.5, 12.0)  # where all loops meet (u, v); v = 0 is just above the gear socket
v1.SLOT_W = WING_T + 0.3   # the gear sockets take the thicker v2 wing tab


def bezier(p0, p1, p2, p3, n=40):
    p0, p1, p2, p3 = (np.array(p, float) for p in (p0, p1, p2, p3))
    t = np.linspace(0, 1, n)[:, None]
    return ((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3).tolist()


def loop(tip, out1, out2, back1, back2):
    """Closed teardrop from ROOT out to tip and back."""
    pts = bezier(ROOT, out1, out2, tip) + bezier(tip, back1, back2, ROOT)[1:-1]   # closed later
    return [tuple(p) for p in pts]


# Right wing, u outward from the hinge, v up.
FOREWING = loop(tip=(47, 64), out1=(20, 12), out2=(52, 36), back1=(40, 76), back2=(6, 56))
INNER = loop(tip=(30, 50), out1=(14, 22), out2=(34, 36), back1=(24, 58), back2=(8, 40))   # second, smaller forewing line
# The hindwing dips below the socket only where it is clear of the gears (u > 13).
HINDWING = loop(tip=(36, -9), out1=(14, 2), out2=(22, -10), back1=(50, -6), back2=(34, 16))


def wing():
    frame = (v1.stroke_polyline(FOREWING, LINE, closed=True)
             + v1.stroke_polyline(HINDWING, LINE, closed=True)
             + v1.stroke_polyline(INNER, LINE * 0.8, closed=True))
    spar = CrossSection.square([2.4, ROOT[1] + 1.0]).translate([-0.6, 0.0])     # short stub from the socket to the root
    tab_h = v1.BOSS_H - 1.3
    tab = CrossSection.square([v1.SLOT_R1 - v1.SLOT_R0 - 0.4, tab_h + 0.5]).translate(
        [v1.SLOT_R0 + 0.2, -(tab_h + 0.5)])
    root_bar = CrossSection.square([v1.SLOT_R1 - 0.2 + 0.6, 2.2]).translate([-0.6, 0])
    return Manifold.extrude(frame + spar + tab + root_bar, WING_T)


# Body seen from the front: x across (0 = centre), z up from the servo bottom.
BODY_X = v1.CENTER / 2              # halfway between the two hinges
BODY_Y = v1.BODY_Y1                 # front face of the servo, where the body is glued
STANDOFF = 6.0                      # keeps the body in front of the gear teeth (they reach y = 23.75)
TOP = v1.GEAR_A_Z0 + v1.GEAR_A_H + v1.BOSS_H + 0.5     # wing v = 0


def body():
    """Abdomen, thorax, head and two antennae, printed flat (2 mm)."""
    outline = bezier((0, 2), (-8, 12), (-7, TOP), (0, TOP + 8)) + bezier((0, TOP + 8), (7, TOP), (8, 12), (0, 2))[1:-1]
    if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1])) < 0:
        outline.reverse()                                   # counter-clockwise, or it would be dropped
    abdomen = CrossSection([[tuple(p) for p in outline]])
    thorax = CrossSection.circle(5.5, 48).translate([0, TOP + 11])
    head = CrossSection.circle(3.6, 40).translate([0, TOP + 20])
    # antennae stay between the two hinge lines (|x| < 8), so the closing wings never touch them
    left = v1.stroke_polyline([tuple(p) for p in bezier((-1, TOP + 22), (-3, TOP + 32), (-5, TOP + 40), (-7.5, TOP + 45), 20)], 1.4)
    right = v1.stroke_polyline([tuple(p) for p in bezier((1, TOP + 22), (3, TOP + 32), (5, TOP + 40), (7.5, TOP + 45), 20)], 1.4)
    tips = CrossSection.circle(1.5, 20).translate([-7.5, TOP + 45]) + CrossSection.circle(1.5, 20).translate([7.5, TOP + 45])
    flat = Manifold.extrude(abdomen + thorax + head + left + right + tips, 2.0)
    # glue pad on the back, against the servo; clipped to the abdomen outline so no part of it
    # hangs in the air when the body is printed flat (overhangs there caused stringy first layers)
    pad_shape = abdomen ^ CrossSection.square([10, 16]).translate([-5, 4])
    pad = Manifold.extrude(pad_shape, STANDOFF + 0.01).translate([0, 0, -STANDOFF])
    return flat + pad


def assembly(open_deg=0.0):
    parts = [v1.cradle()]
    parts.append(v1.gear_a().rotate([0, 0, -open_deg]).translate([0, v1.SHAFT_Y, v1.GEAR_A_Z0]))
    parts.append(v1.gear_b().rotate([0, 0, open_deg]).translate([v1.CENTER, v1.SHAFT_Y, v1.GEAR_B_Z0]))
    w = wing().rotate([90, 0, 0]).translate([0, WING_T / 2, 0])
    parts.append(w.mirror([1, 0, 0]).rotate([0, 0, -open_deg]).translate([0, v1.SHAFT_Y, TOP]))
    parts.append(w.rotate([0, 0, open_deg]).translate([v1.CENTER, v1.SHAFT_Y, TOP]))
    parts.append(body().rotate([90, 0, 0]).translate([BODY_X, BODY_Y + STANDOFF + 2.0 + 0.2, 0]))
    servo = (v1.box(v1.BODY_X0, v1.BODY_X1, v1.BODY_Y0, v1.BODY_Y1, 0, v1.BODY_TOP)
             + v1.box(v1.EAR_X0, v1.EAR_X1, v1.BODY_Y0, v1.BODY_Y1, v1.EAR_Z, v1.EAR_Z + 2.5))
    return parts, servo


if __name__ == "__main__":
    v1.OUT = OUT
    os.makedirs(OUT, exist_ok=True)
    v1.save("cradle", v1.cradle().rotate([90, 0, 0]))
    v1.save("gear_a", v1.gear_a())
    v1.save("gear_b", v1.gear_b())
    v1.save("pin", v1.pin())
    v1.save("washer_1mm", v1.washer(1.0))
    v1.save("washer_2mm", v1.washer(2.0))
    v1.save("wing_right", wing())
    v1.save("wing_left", wing().mirror([1, 0, 0]))
    v1.save("body", body().mirror([0, 0, 1]).translate([0, 0, 2.0]))   # glue pad up, flat face on the bed
