"""Desk base v1: sticky-note tray, a groove for small things, a seat for the pen holder,
and a round socket for the key lock. Simple rounded block, printed in one piece.

    python desk_base_v1.py      -> ../stl/desk_base_v1/desk_base.stl

Top view (mm), x to the right, y to the back:
    back row : pen-holder seat (round, 80)      sticky-note tray (80 x 80, for 76 mm notes)
    front row: groove for clips / erasers        key socket (32.4 hole, room for the encoder below)
"""
import os

import trimesh
from manifold3d import CrossSection, JoinType, Manifold

OUT = os.path.join(os.path.dirname(__file__), "..", "stl", "desk_base_v1")
SEG = 96

W, D, H = 200.0, 135.0, 30.0       # footprint and height
CORNER = 10.0                      # rounded corners

PEN_C, PEN_D, PEN_DEPTH = (52.0, 87.0), 80.0, 5.0         # pen-holder seat
NOTE_X, NOTE_Y, NOTE_S, NOTE_DEPTH = 102.0, 47.0, 80.0, 14.0
GROOVE_X0, GROOVE_X1, GROOVE_Y0, GROOVE_Y1, GROOVE_DEPTH = 8.0, 140.0, 8.0, 36.0, 22.0
KEY_C, KEY_HOLE = (170.0, 22.0), 32.4                      # fits the key-lock housing (Ø32 body, Ø40 flange)
KEY_CAVITY, KEY_TOP = 38.0, 4.0                            # open underneath for the encoder
CABLE_W, CABLE_H = 9.0, 7.0                                # underside channel to the back edge


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl(d, h, x=0, y=0, z=0):
    return Manifold.cylinder(h, d / 2, d / 2, SEG).translate([x, y, z])


def rounded_block(w, d, h, r):
    rect = CrossSection.square([w - 2 * r, d - 2 * r]).translate([r, r]).offset(r, JoinType.Round, 2.0, SEG)
    return Manifold.extrude(rect, h)


def desk_base():
    body = rounded_block(W, D, H, CORNER)

    pen = cyl(PEN_D + 0.8, PEN_DEPTH + 0.1, *PEN_C, z=H - PEN_DEPTH)

    tray = box(NOTE_X, NOTE_X + NOTE_S, NOTE_Y, NOTE_Y + NOTE_S, H - NOTE_DEPTH, H + 0.1)
    thumb = cyl(26, NOTE_DEPTH + 0.1, NOTE_X + NOTE_S / 2, NOTE_Y, z=H - NOTE_DEPTH)   # reach under the pad

    r = (GROOVE_Y1 - GROOVE_Y0) / 2                       # round-bottomed groove
    groove = box(GROOVE_X0 + r, GROOVE_X1 - r, GROOVE_Y0, GROOVE_Y1, H - GROOVE_DEPTH + r, H + 0.1)
    rod = Manifold.cylinder(GROOVE_X1 - GROOVE_X0 - 2 * r, r, r, SEG).rotate([0, 90, 0])
    groove = groove + rod.translate([GROOVE_X0 + r, (GROOVE_Y0 + GROOVE_Y1) / 2, H - GROOVE_DEPTH + r])
    for x in (GROOVE_X0 + r, GROOVE_X1 - r):              # round ends
        groove = groove + Manifold.sphere(r, SEG).translate([x, (GROOVE_Y0 + GROOVE_Y1) / 2, H - GROOVE_DEPTH + r])
        groove = groove + cyl(2 * r, GROOVE_DEPTH, x, (GROOVE_Y0 + GROOVE_Y1) / 2, z=H - GROOVE_DEPTH + r)

    key_hole = cyl(KEY_HOLE, KEY_TOP + 1, *KEY_C, z=H - KEY_TOP - 0.5)
    key_cavity = box(KEY_C[0] - KEY_CAVITY / 2, KEY_C[0] + KEY_CAVITY / 2,
                     KEY_C[1] - KEY_CAVITY / 2 + 2, KEY_C[1] + KEY_CAVITY / 2,
                     -0.1, H - KEY_TOP)
    cable = box(KEY_C[0] - CABLE_W / 2, KEY_C[0] + CABLE_W / 2, KEY_C[1], D + 0.1, -0.1, CABLE_H)

    return body - pen - tray - thumb - groove - key_hole - key_cavity - cable


def save(name, part):
    mesh = part.to_mesh()
    tm = trimesh.Trimesh(vertices=mesh.vert_properties[:, :3], faces=mesh.tri_verts, process=True)
    tm.export(os.path.join(OUT, name + ".stl"))
    print(f"{name}.stl  {tm.bounds[1] - tm.bounds[0]}  watertight={tm.is_watertight}  pieces={len(part.decompose())}")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    save("desk_base", desk_base())
