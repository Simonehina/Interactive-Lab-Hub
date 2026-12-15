"""Butterfly v1: one servo, two wings, a gear pair, wing skeletons to cover with silk.

Layout (mm): X = across the butterfly, Y = out of the surface it is glued to, Z = up.
The back plate (y = 0) gets hot-glued to the acrylic. The servo stands upright with its
shaft at x = 0; gear A sits on the servo horn, gear B turns on a pin at x = 20 and meshes
with A, so the two wings open and close as mirror images.

    python butterfly_v1.py      -> ../stl/butterfly_v1/*.stl

Servo numbers come from the MS18 measured in Lab 4 (ears 32 wide, body 12 thick, shaft
5.1 mm from the near end). EAR_Z (ear height above the servo bottom) is the usual 9 g value
and should be checked on the real servo.
"""
import math
import os

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold

OUT = os.path.join(os.path.dirname(__file__), "..", "stl", "butterfly_v1")
SEG = 64

# ---- servo (MS18 / SG90 size)
BODY_X0, BODY_X1 = -5.1, 17.9      # body along x, shaft at x = 0
BODY_Y0, BODY_Y1 = 6.5, 18.5       # 12 thick, held 4.5 mm off the back plate so the gears clear the acrylic
BODY_TOP = 22.7
EAR_X0, EAR_X1 = 6.4 - 16, 6.4 + 16   # ears 32 wide, centred on the body
EAR_Z = 15.9                       # *check*: ear underside above the servo bottom
SHAFT_Y = (BODY_Y0 + BODY_Y1) / 2  # 8.0

# ---- gears
MODULE, TEETH = 1.25, 16           # pitch diameter 20 -> centre distance 20
CENTER = MODULE * TEETH
GEAR_A_Z0, GEAR_A_H = 29.2, 4.0    # sits on the horn (horn arms glued into its underside)
GEAR_B_Z0, GEAR_B_H = 27.2, 7.0    # taller, so a small height mismatch still meshes
PIN_D, BORE_D = 5.0, 5.5
BOSS_H = 8.0                       # wing socket height on top of each gear
SLOT_W, SLOT_R0, SLOT_R1 = 1.7, 3.4, 10.6   # wing tab slot (radial)

# ---- wings
WING_T = 1.4                       # print thickness of the skeleton
STROKE = 1.6                       # outline / vein width


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl(d, h, x=0, y=0, z=0, seg=SEG):
    return Manifold.cylinder(h, d / 2, d / 2, seg).translate([x, y, z])


def gear_profile(module, teeth, backlash=0.25, pressure=20.0):
    """2D involute spur gear outline as a CrossSection."""
    pa = math.radians(pressure)
    r = module * teeth / 2
    rb = r * math.cos(pa)
    ra = r + 0.9 * module          # slightly short teeth: more forgiving when printed
    rf = max(r - 1.25 * module, rb * 0.95)
    inv = lambda a: math.tan(a) - a
    half_tooth = math.pi / (2 * teeth) - backlash / (2 * r)   # half tooth angle at pitch circle
    pts = []
    for i in range(teeth):
        c = 2 * math.pi * i / teeth
        flank = []
        for k in range(8):
            rr = rb + (ra - rb) * k / 7
            a = math.acos(min(1.0, rb / rr))
            t = half_tooth + inv(pa) - inv(a)
            flank.append((rr, t))
        left = [(rr * math.cos(c - t), rr * math.sin(c - t)) for rr, t in flank]
        right = [(rr * math.cos(c + t), rr * math.sin(c + t)) for rr, t in reversed(flank)]
        root0 = c - half_tooth - inv(pa) - 0.02
        pts.append((rf * math.cos(root0), rf * math.sin(root0)))
        pts += left + right
        root1 = c + half_tooth + inv(pa) + 0.02
        pts.append((rf * math.cos(root1), rf * math.sin(root1)))
    return CrossSection([pts])


def gear(height, bore, boss_dir, tooth_phase=0.0, boss_h=BOSS_H):
    """Gear with a wing socket on top; boss_dir = -1 (wing points -x) or +1 (+x)."""
    g = Manifold.extrude(gear_profile(MODULE, TEETH), height).rotate([0, 0, tooth_phase])
    boss = box(min(boss_dir * 2.0, boss_dir * (SLOT_R1 + 0.6)),
               max(boss_dir * 2.0, boss_dir * (SLOT_R1 + 0.6)),
               -2.8, 2.8, height, height + boss_h)
    slot = box(min(boss_dir * SLOT_R0, boss_dir * SLOT_R1), max(boss_dir * SLOT_R0, boss_dir * SLOT_R1),
               -SLOT_W / 2, SLOT_W / 2, height + boss_h - BOSS_H + 1.0, height + boss_h + 0.1)
    part = (g + boss + cyl(9, boss_h, z=height)) - slot - cyl(bore, height + boss_h + 1, z=-0.5)
    return part


def gear_a():
    part = gear(GEAR_A_H, 3.0, -1)               # 3 mm hole: reach the horn screw through it
    hub = cyl(8.0, 2.0, z=-0.01)                  # horn hub recess (underside)
    arms = box(-8.6, 8.6, -2.9, 2.9, -0.01, 1.8)  # horn arms, trimmed to 17 mm long
    return part - hub - arms


def gear_b():
    # half a tooth turned, so with both wings open a gap of B faces a tooth of A
    # its socket top lines up with gear A's, so both wings sit at the same height
    boss_h = GEAR_A_Z0 + GEAR_A_H + BOSS_H - GEAR_B_Z0 - GEAR_B_H
    return gear(GEAR_B_H, BORE_D, +1, tooth_phase=180 / TEETH, boss_h=boss_h)


def cradle():
    plate = box(-14, 34, 0, 2, 0, 26)          # stops below the gears
    # ear pillars run back to the plate; a spacer block fills the 4.5 mm gap behind the servo
    left = box(EAR_X0 - 0.2, BODY_X0 - 0.3, 0, BODY_Y1, 0, EAR_Z)
    right = box(BODY_X1 + 0.3, EAR_X1 + 0.2, 0, BODY_Y1, 0, EAR_Z)
    spacer = box(BODY_X0 - 0.3, BODY_X1 + 0.3, 0, BODY_Y0 - 0.3, 0, 12)
    pilot = cyl(1.6, 10, x=EAR_X0 + 2.0, y=SHAFT_Y, z=EAR_Z - 9.99)   # servo screw, left ear
    bridge = box(13, 27, 0, 16, 24, 27)          # carries the pin for gear B, clears the servo top
    gusset = box(18.5, 21.5, 0, 6, 17, 24)        # stiffens the bridge against the back plate
    hole = cyl(PIN_D + 0.2, 4, x=CENTER, y=SHAFT_Y, z=23.5)
    return plate + left + right + spacer + bridge + gusset - pilot - hole


def pin():
    """Axle for gear B: glue the lower end into the bridge."""
    return cyl(PIN_D, 16) + cyl(8, 1.0, z=0)     # small flange at the bottom


def washer(t):
    return cyl(9, t) - cyl(BORE_D, t + 1, z=-0.5)


def stroke_polyline(points, width, closed=False):
    """Thick polyline as a CrossSection (round joints)."""
    pieces = []
    pts = points + ([points[0]] if closed else [])
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        quad = [(x0 - nx, y0 - ny), (x1 - nx, y1 - ny), (x1 + nx, y1 + ny), (x0 + nx, y0 + ny)]   # counter-clockwise
        pieces.append(CrossSection([quad]))
        pieces.append(CrossSection.circle(width / 2, 16).translate([x0, y0]))
    pieces.append(CrossSection.circle(width / 2, 16).translate(list(pts[-1])))
    out = pieces[0]
    for p in pieces[1:]:
        out = out + p
    return out


def smooth(points, n=6):
    """Catmull-Rom through the points (closed), so the outline has soft curves."""
    out = []
    m = len(points)
    for i in range(m):
        p0, p1, p2, p3 = (np.array(points[(i + k) % m]) for k in (-1, 0, 1, 2))
        for s in range(n):
            t = s / n
            out.append(tuple(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                                    + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)))
    return out


# Right wing in its own plane: u outward from the hinge, v up. Forewing above, hindwing below.
FORE = [(0, 31), (6, 47), (18, 58), (34, 61), (45, 54), (42, 42), (28, 33)]
HIND = [(0, 29), (24, 29), (34, 20), (31, 8), (19, 1), (7, 2), (0, 9)]
VEINS = [[(1, 34), (40, 47)], [(1, 38), (28, 57)], [(1, 24), (31, 16)], [(1, 19), (19, 4)]]


def wing():
    fore, hind = smooth(FORE), smooth(HIND)
    frame = stroke_polyline(fore, STROKE, closed=True) + stroke_polyline(hind, STROKE, closed=True)
    for v in VEINS:
        frame = frame + stroke_polyline(v, 1.2)
    spar = CrossSection.square([3.0, 59]).translate([-0.6, 0.0])          # stiff edge along the hinge
    tab_h = BOSS_H - 1.3                     # stops 0.3 mm above the slot floor; wing sits 0.5 mm above the boss
    tab = CrossSection.square([SLOT_R1 - SLOT_R0 - 0.4, tab_h + 0.5]).translate([SLOT_R0 + 0.2, -(tab_h + 0.5)])
    root_bar = CrossSection.square([SLOT_R1 - 0.2 + 0.6, 2.2]).translate([-0.6, 0])   # ties spar, tab and hindwing together
    return Manifold.extrude(frame + spar + tab + root_bar, WING_T)


def save(name, part):
    mesh = part.to_mesh()
    tm = trimesh.Trimesh(vertices=mesh.vert_properties[:, :3], faces=mesh.tri_verts, process=True)
    tm.export(os.path.join(OUT, name + ".stl"))
    print(f"{name}.stl  {tm.bounds[1] - tm.bounds[0]}  watertight={tm.is_watertight}")
    return tm


def assembly(open_deg=0.0):
    """Everything placed together, for the preview. open_deg 0 = wings flat, 90 = closed."""
    parts = [cradle()]
    parts.append(gear_a().rotate([0, 0, -open_deg]).translate([0, SHAFT_Y, GEAR_A_Z0]))
    parts.append(gear_b().rotate([0, 0, open_deg]).translate([CENTER, SHAFT_Y, GEAR_B_Z0]))
    top = GEAR_A_Z0 + GEAR_A_H + BOSS_H
    w = wing().rotate([90, 0, 0]).translate([0, WING_T / 2, 0])          # wing plane -> x-z plane
    parts.append(w.mirror([1, 0, 0]).rotate([0, 0, -open_deg]).translate([0, SHAFT_Y, top + 0.5]))
    parts.append(w.rotate([0, 0, open_deg]).translate([CENTER, SHAFT_Y, top + 0.5]))
    servo = box(BODY_X0, BODY_X1, BODY_Y0, BODY_Y1, 0, BODY_TOP) + box(EAR_X0, EAR_X1, BODY_Y0, BODY_Y1, EAR_Z, EAR_Z + 2.5)
    return parts, servo


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    save("cradle", cradle().rotate([90, 0, 0]))                     # back plate on the bed
    save("gear_a", gear_a())
    save("gear_b", gear_b())
    save("pin", pin())
    save("wing_right", wing())
    save("wing_left", wing().mirror([1, 0, 0]))
    save("washer_1mm", washer(1.0))
    save("washer_2mm", washer(2.0))
