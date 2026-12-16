"""Pi dock v2: box for the Pi 5 + Mini PiTFT, the two Qwiic buttons, the Servo pHAT and the APDS-9960,
with a small stand on the lid that holds the butterfly. Sits against the right side of desk_base_v1.

    python pi_dock_v2.py      -> ../stl/pi_dock_v2/{dock_box,dock_lid,butterfly_stand}.stl

Changes from v1:
  * v1 drew the Pi 5 mirrored. Real Pi 5, seen from above: GPIO and USB-C on opposite long edges,
    USB + Ethernet on the short edge at the right when GPIO is at the back. Here the Pi is turned so
    USB-C faces the back wall (power cable goes straight out the back), GPIO / PiTFT faces the front
    (screen near the user), and USB + Ethernet point left, into the box.
  * No joystick, no MPR121. The APDS-9960 looks up through a small window in front of the butterfly
    (hand near the butterfly = snooze).
  * Room for the Pi as Simone measured it: 100 x 67 x 30 mm with screen and ports.
  * Each button gets a 40 x 40 cell (board + Qwiic plugs).

Top view (mm), x to the right, y to the back. Outer 155 x 135 x 36.
    back left : butterfly stand on the lid, APDS window in front of it; inside, room for the camera's
                USB plug (it plugs into the Pi and the cable leaves through the back wall)
    back right: Pi 5, screen window over the PiTFT
    front     : Servo pHAT on the floor (left), green and red button (right)
"""
import os

import trimesh
from manifold3d import CrossSection, JoinType, Manifold

OUT = os.path.join(os.path.dirname(__file__), "..", "stl", "pi_dock_v2")
SEG = 64

W, D, H = 155.0, 135.0, 36.0
CORNER = 10.0
WALL, FLOOR = 2.4, 2.0
LID_T = 2.4
LID_LIP_H, LID_LIP_W, FIT = 4.0, 1.6, 0.3
BOX_H = H - LID_T                       # box walls end here; the lid sits on top

# Pi 5 board 85 x 56; holes 3.5 / 61.5 from the end WITHOUT the USB ports, 3.5 / 52.5 from the USB-C edge.
# px: from the no-USB end (here the right end), py: from the USB-C edge (here the back edge).
PI_L, PI_W = 85.0, 56.0
ENV_L, ENV_W, ENV_H = 100.0, 67.0, 30.0          # Simone's measurement: Pi + screen + ports
PI_XR = W - WALL - 4.0                           # board right end (micro SD side), 4 mm free for the card
PI_XL = PI_XR - PI_L
PI_YB = D - WALL - 1.5                           # USB-C edge
PI_YF = PI_YB - PI_W
PEG_H = 3.0
PI_Z0 = FLOOR + PEG_H                            # board underside
ENV_TOP = PI_Z0 - 2.0 + ENV_H                    # measurement includes ~2 mm of pins under the board
HOLES = [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)]
USBC_PX = 11.2


def pi_xy(px, py):
    return PI_XR - px, PI_YB - py


# Mini PiTFT on GPIO pins 1-24 (pin 1 at the no-USB end): window over the whole board
WIN_PX0, WIN_PX1, WIN_PY0, WIN_PY1 = 0.5, 42.0, 30.0, 58.5

# front strip: 40 x 40 button cells, holes for the button caps
BTN_Y, BTN_CELL, BTN_HOLE = 25.0, 40.0, 16.0
GREEN_X, RED_X = 90.0, 130.0

# Servo pHAT (65 x 30) lies on the floor, front left
PHAT = (5.0, 5.0, 70.0, 35.0)

# butterfly: stand on the lid, centred at x = 40, back edge 4 mm from the back
BF_X, STAND_W = 40.0, 52.0
FOOT_Y0, FOOT_Y1, FOOT_T = D - 27.0, D - 4.0, 3.0
PLATE_T, PLATE_H = 3.0, 27.0                     # cradle back plate is 48 x 27
APDS_WIN = (40.0, 96.0, 12.0, 8.0)               # centre x, y, size; board (25 x 18) glued under the lid
APDS_BOARD = (27.5, 87.0, 52.5, 105.0)
SERVO_SLOT = (5.0, 110.0, 13.0, 122.0)           # servo cable down into the box


def rrect(x0, y0, w, d, r):
    sq = CrossSection.square([w - 2 * r, d - 2 * r]).translate([x0 + r, y0 + r])
    return sq.offset(r, JoinType.Round, 2.0, SEG)


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl(d, z0, z1, x=0.0, y=0.0):
    return Manifold.cylinder(z1 - z0, d / 2, d / 2, SEG).translate([x, y, z0])


def gable_x(x0, x1, y0, y1, z0, z1):
    """Opening through a wall facing +/-y, with a 45 degree peaked top (no bridge)."""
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

    for px, py in HOLES:                                   # low pegs with locating pins
        x, y = pi_xy(px, py)
        b = b + cyl(6.0, FLOOR - 0.1, PI_Z0, x, y) + cyl(2.3, PI_Z0 - 0.1, PI_Z0 + 3.0, x, y)

    # back wall: Pi USB-C power (plug overmold about 12 x 8)
    ux, _ = pi_xy(USBC_PX, 0)
    b = b - gable_x(ux - 9.0, ux + 9.0, D - WALL - 1, D + 1, PI_Z0 - 1.5, PI_Z0 + 8.0)
    # back wall, left: camera USB cable (its plug passes through) + Qwiic cable from the key lock
    b = b - gable_x(8.0, 30.0, D - WALL - 1, D + 1, FLOOR, FLOOR + 11.0)
    # left wall, near the back: key-lock cable if the base sits right against the dock
    b = b - gable_y(-1, WALL + 1, D - 32.0, D - 18.0, FLOOR, FLOOR + 6.0)
    return b


def dock_lid():
    plate = Manifold.extrude(rrect(0, 0, W, D, CORNER), LID_T)
    o = WALL + FIT
    ring = rrect(o, o, W - 2 * o, D - 2 * o, CORNER - o)
    ring_in = rrect(o + LID_LIP_W, o + LID_LIP_W, W - 2 * (o + LID_LIP_W), D - 2 * (o + LID_LIP_W), CORNER - o - LID_LIP_W)
    lip = Manifold.extrude(ring - ring_in, LID_LIP_H).translate([0, 0, -LID_LIP_H])
    lid = plate + lip

    def through(cs):
        return Manifold.extrude(cs, LID_T + 2).translate([0, 0, -1])

    # screen window with a 45 degree bevel (wider at the top)
    x1, y1 = pi_xy(WIN_PX0, WIN_PY0)
    x0, y0 = pi_xy(WIN_PX1, WIN_PY1)
    lid = lid - through(rrect(x0, y0, x1 - x0, y1 - y0, 2.0))
    lid = lid - Manifold.hull(Manifold.extrude(rrect(x0, y0, x1 - x0, y1 - y0, 2.0), 0.01).translate([0, 0, LID_T - 1.2])
                              + Manifold.extrude(rrect(x0 - 1.2, y0 - 1.2, x1 - x0 + 2.4, y1 - y0 + 2.4, 3.2), 0.01).translate([0, 0, LID_T]))

    # vents over the Pi, left of the screen
    for i in range(5):
        x = PI_XL + 4.0 + i * 6.5
        lid = lid - through(rrect(x, PI_YF + 6.0, 3.0, PI_W - 14.0, 1.5))

    # buttons
    for x in (GREEN_X, RED_X):
        lid = lid - cyl(BTN_HOLE, -1, LID_T + 1, x, BTN_Y)

    # APDS-9960 window, servo cable slot
    cx, cy, w, d = APDS_WIN
    lid = lid - through(rrect(cx - w / 2, cy - d / 2, w, d, 2.0))
    x0, y0, x1, y1 = SERVO_SLOT
    lid = lid - through(rrect(x0, y0, x1 - x0, y1 - y0, 2.0))
    # outline groove (0.8 wide) where the stand's foot goes; a full recess would be a big bridge when printed
    seat = rrect(BF_X - STAND_W / 2 - 0.3, FOOT_Y0 - 0.3, STAND_W + 0.6, FOOT_Y1 - FOOT_Y0 + 0.6, 1.0)
    groove = seat - seat.offset(-0.8, JoinType.Miter)
    lid = lid - Manifold.extrude(groove, 1.0).translate([0, 0, LID_T - 0.6])
    return lid


def butterfly_stand():
    """L bracket: foot glued into the seat on the lid, the butterfly cradle's back plate glued to the
    front of the upright plate. A 45 degree fillet stiffens the corner."""
    y0, y1 = FOOT_Y0, FOOT_Y1
    prof = CrossSection([[(y0, 0), (y1, 0), (y1, FOOT_T + PLATE_H), (y1 - PLATE_T, FOOT_T + PLATE_H),
                          (y1 - PLATE_T, FOOT_T + 6.0), (y1 - PLATE_T - 6.0, FOOT_T), (y0, FOOT_T)]])
    part = Manifold.extrude(prof, STAND_W).rotate([90, 0, 0]).rotate([0, 0, 90])
    return part.translate([BF_X - STAND_W / 2, 0, LID_T + BOX_H])


def save(name, part, rot=None):
    if rot is not None:
        part = part.rotate(rot)
    bb = part.bounding_box()
    part = part.translate([0, 0, -bb[2]])
    mesh = part.to_mesh()
    tm = trimesh.Trimesh(vertices=mesh.vert_properties[:, :3], faces=mesh.tri_verts, process=True)
    tm.export(os.path.join(OUT, name + ".stl"))
    print(f"{name}.stl  {(tm.bounds[1] - tm.bounds[0]).round(1)}  watertight={tm.is_watertight}  pieces={len(part.decompose())}")


def check():
    b, lid = dock_box(), dock_lid().translate([0, 0, BOX_H])
    print("box/lid overlap", round((b ^ lid).volume(), 3), " stand/lid overlap", round((butterfly_stand() ^ lid).volume(), 3))
    env = box(PI_XR + 4.0 - ENV_L, PI_XR + 4.0, D - WALL - ENV_W, D - WALL, PI_Z0 - 2.0, ENV_TOP)
    print("Pi envelope inside the box:", round((env - b).volume() / env.volume(), 4) == 1.0,
          " envelope top", ENV_TOP, " lid underside", BOX_H, " lid lip bottom", BOX_H - LID_LIP_H)
    print("Pi board x", PI_XL, "-", PI_XR, " y", PI_YF, "-", PI_YB, " z", PI_Z0)
    x1, y1 = pi_xy(WIN_PX0, WIN_PY0)
    x0, y0 = pi_xy(WIN_PX1, WIN_PY1)
    print("screen window x", round(x0, 1), "-", round(x1, 1), " y", round(y0, 1), "-", round(y1, 1))
    for name, (x, y) in (("green", (GREEN_X, BTN_Y)), ("red", (RED_X, BTN_Y))):
        cell = box(x - BTN_CELL / 2, x + BTN_CELL / 2, y - BTN_CELL / 2, y + BTN_CELL / 2, FLOOR + 1, BOX_H - 0.1)
        print(f"{name} cell clear of walls:", round((cell ^ b).volume(), 2) == 0)
    print("APDS board clear of Pi envelope:", APDS_BOARD[2] < PI_XR + 4.0 - ENV_L)
    print("pHAT clear of button cells:", PHAT[2] <= GREEN_X - BTN_CELL / 2 or "under them (fine, it is on the floor)")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    check()
    save("dock_box", dock_box())
    save("dock_lid", dock_lid(), rot=[180, 0, 0])                 # top face on the bed
    save("butterfly_stand", butterfly_stand(), rot=[-90, 0, 0])   # upright plate's back on the bed
