"""Pi dock v1: a box for the Raspberry Pi 5 that sits against the right side of desk_base_v1.
Same depth (135), height (30) and corner radius (10) as the base, so the two read as one block.

    python pi_dock_v1.py      -> ../stl/pi_dock_v1/{dock_box,dock_lid}.stl

Top view (mm), x to the right, y to the back:
    front strip (y 0-70): joystick, green button, red button through the lid (boards hot-glued underneath)
    back part: Pi 5 on four pegs, USB-C / HDMI at the back wall, USB + Ethernet at the right wall,
               the Mini PiTFT shows through a window, vent slots over the Pi
Inside, left of and in front of the Pi: room for the Servo pHAT, MPR121 and Qwiic cables.
"""
import os

import trimesh
from manifold3d import CrossSection, JoinType, Manifold

OUT = os.path.join(os.path.dirname(__file__), "..", "stl", "pi_dock_v1")
SEG = 64

W, D, H = 110.0, 135.0, 30.0
CORNER = 10.0
WALL, FLOOR = 2.4, 2.0
LID_T = 2.4
LID_LIP_H, LID_LIP_W, FIT = 4.0, 1.6, 0.3
BOX_H = H - LID_T                       # box walls end here; the lid sits on top

# Raspberry Pi 5 (85 x 56, holes 58 x 49, 3.5 from the edges). Pi x runs along dock x,
# the Pi's GPIO edge faces the front, its USB-C / HDMI edge faces the back wall.
PI_L, PI_W = 85.0, 56.0
PI_X0 = W - WALL - 0.5 - PI_L           # USB / Ethernet stick into the right wall
PI_Y1 = D - WALL - 1.0                  # USB-C edge
PI_Y0 = PI_Y1 - PI_W
PEG_H = 6.0                             # Pi board bottom at FLOOR + PEG_H
PI_Z0 = FLOOR + PEG_H
HOLES = [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)]   # (pi x, pi y), pi y from the USB-C edge


def pi_xy(px, py):
    return PI_X0 + px, PI_Y1 - py


# Mini PiTFT (38.6 x 24.5) on GPIO pins 1-24: window over the whole board, buttons included
WIN_PX0, WIN_PX1, WIN_PY0, WIN_PY1 = 0.5, 42.0, 30.0, 58.5

# controls in the front strip (centres). Hole sizes are generous; boards are glued under the lid.
CTRL_Y = 36.0
JOY_X, JOY_HOLE = 28.0, 28.0
GREEN_X, RED_X, BTN_HOLE = 66.0, 92.0, 16.0


def rrect(x0, y0, w, d, r):
    sq = CrossSection.square([w - 2 * r, d - 2 * r]).translate([x0 + r, y0 + r])
    return sq.offset(r, JoinType.Round, 2.0, SEG)


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl(d, z0, z1, x=0.0, y=0.0):
    return Manifold.cylinder(z1 - z0, d / 2, d / 2, SEG).translate([x, y, z0])


def gable_x(x0, x1, y0, y1, z0, z1):
    """Opening through a wall facing +/-y: rectangle with a 45 degree peaked top, so the
    printer never has to bridge across it."""
    w = x1 - x0
    prof = CrossSection([[(x0, z0), (x1, z0), (x1, z1), (x0 + w / 2, z1 + w / 2), (x0, z1)]])
    return Manifold.extrude(prof, y1 - y0).rotate([90, 0, 0]).translate([0, y1, 0])


def gable_y(x0, x1, y0, y1, z0, z1):
    """Same, for a wall facing +/-x."""
    w = y1 - y0
    prof = CrossSection([[(y0, z0), (y1, z0), (y1, z1), (y0 + w / 2, z1 + w / 2), (y0, z1)]])
    return Manifold.extrude(prof, x1 - x0).rotate([90, 0, 0]).rotate([0, 0, 90]).translate([x0, 0, 0])


def dock_box():
    outer = Manifold.extrude(rrect(0, 0, W, D, CORNER), BOX_H)
    inner = Manifold.extrude(rrect(WALL, WALL, W - 2 * WALL, D - 2 * WALL, CORNER - WALL), BOX_H).translate([0, 0, FLOOR])
    b = outer - inner

    for px, py in HOLES:                                   # pegs with locating pins
        x, y = pi_xy(px, py)
        b = b + cyl(6.0, FLOOR - 0.1, PI_Z0, x, y) + cyl(2.3, PI_Z0 - 0.1, PI_Z0 + 3.0, x, y)

    top = PI_Z0 + 1.6
    # right wall: USB x2 + Ethernet (Pi y 2-54)
    b = b - box(W - WALL - 1, W + 1, PI_Y1 - 54.5, PI_Y1 - 1.5, top - 1.0, BOX_H + 1)  # open to the top: the lid closes it, no bridge
    # back wall: USB-C + 2 micro HDMI (Pi x 4-46)
    b = b - gable_x(PI_X0 + 3.0, PI_X0 + 47.0, D - WALL - 1, D + 1, PI_Z0 - 1.0, top + 2.0)
    # back wall, left: cable slot for the servo, encoder and touch wires
    b = b - gable_x(12.0, 26.0, D - WALL - 1, D + 1, FLOOR, FLOOR + 5.0)
    # left wall, near the back: cable from the key lock in the desk base
    b = b - gable_y(-1, WALL + 1, D - 30.0, D - 16.0, FLOOR, FLOOR + 5.0)
    return b


def dock_lid():
    plate = Manifold.extrude(rrect(0, 0, W, D, CORNER), LID_T)
    o = WALL + FIT
    ring = rrect(o, o, W - 2 * o, D - 2 * o, CORNER - o)
    ring_in = rrect(o + LID_LIP_W, o + LID_LIP_W, W - 2 * (o + LID_LIP_W), D - 2 * (o + LID_LIP_W), CORNER - o - LID_LIP_W)
    lip = Manifold.extrude(ring - ring_in, LID_LIP_H).translate([0, 0, -LID_LIP_H])
    lid = plate + lip

    # lip cut-outs above the wall openings, so the lid drops over the plugs
    lid = lid - box(W - WALL - 3, W, PI_Y1 - 54.5, PI_Y1 - 1.5, -LID_LIP_H - 1, 0.01)

    # screen window with a 45 degree bevel (wider at the top)
    x0, y1 = pi_xy(WIN_PX0, WIN_PY0)
    x1, y0 = pi_xy(WIN_PX1, WIN_PY1)
    win = Manifold.extrude(rrect(x0, y0, x1 - x0, y1 - y0, 2.0), LID_T + 2).translate([0, 0, -1])
    lid = lid - win
    lid = lid - Manifold.hull(Manifold.extrude(rrect(x0, y0, x1 - x0, y1 - y0, 2.0), 0.01).translate([0, 0, LID_T - 1.2])
                              + Manifold.extrude(rrect(x0 - 1.2, y0 - 1.2, x1 - x0 + 2.4, y1 - y0 + 2.4, 3.2), 0.01).translate([0, 0, LID_T]))

    # vents over the Pi, right of the screen
    for i in range(6):
        x = PI_X0 + 48.0 + i * 6.0
        lid = lid - Manifold.extrude(rrect(x, PI_Y0 + 6.0, 3.0, PI_W - 12.0, 1.5), LID_T + 2).translate([0, 0, -1])

    # controls
    lid = lid - cyl(JOY_HOLE, -1, LID_T + 1, JOY_X, CTRL_Y)
    for x in (GREEN_X, RED_X):
        lid = lid - cyl(BTN_HOLE, -1, LID_T + 1, x, CTRL_Y)
    return lid


def save(name, part, flip=False):
    if flip:
        part = part.rotate([180, 0, 0])
    bb = part.bounding_box()
    part = part.translate([0, 0, -bb[2]])
    mesh = part.to_mesh()
    tm = trimesh.Trimesh(vertices=mesh.vert_properties[:, :3], faces=mesh.tri_verts, process=True)
    tm.export(os.path.join(OUT, name + ".stl"))
    print(f"{name}.stl  {tm.bounds[1] - tm.bounds[0]}  watertight={tm.is_watertight}  pieces={len(part.decompose())}")


def check():
    b, lid = dock_box(), dock_lid().translate([0, 0, BOX_H])
    print("box/lid overlap", round((b ^ lid).volume(), 3))
    print("Pi board x", round(PI_X0, 1), "-", round(PI_X0 + PI_L, 1), " y", round(PI_Y0, 1), "-", round(PI_Y1, 1),
          " z", PI_Z0, "-", PI_Z0 + 1.6, " lid underside", BOX_H)
    x0, y1 = pi_xy(WIN_PX0, WIN_PY0)
    x1, y0 = pi_xy(WIN_PX1, WIN_PY1)
    print("screen window x", round(x0, 1), "-", round(x1, 1), " y", round(y0, 1), "-", round(y1, 1))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    check()
    save("dock_box", dock_box())
    save("dock_lid", dock_lid(), flip=True)          # top face on the bed
