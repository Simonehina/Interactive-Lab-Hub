"""Key lock v2: Simone's flat key (3 x 19 x 38 mm) goes 30 mm deep into a slot and turns the rotary encoder.
Changes from v1: slot 3.4 x 19.6 x 31 deep (was 2.7 x 9.4 x 10), so the rotor rises 23 mm above the
turret as a Ø30 tower; the lip inside the turret is gone, so the rotor drops in from the top and is
held by the encoder shaft. The rotor prints upside down (tower on the plate), so it has no overhangs.

Original v1 notes:
A regular house key turns the rotary encoder. No stops: the key turns
freely both ways and the encoder's detents give the click. Fits the Ø32.4 key hole of
desk_base_v1 as printed, so the base does not need to be reprinted.

    python key_lock_v1.py      -> ../stl/key_lock_v1/*.stl

Heights are in desk-base coordinates (desk = 0, top of the base = 30).

    turret (Ø40, z 30-37) sits on top of the base; the sleeve (Ø32) goes down through the hole
    rotor: key slot on top, D-hole for the encoder shaft, rests on the floor disk
    floor disk: the encoder bushing goes up through it and the encoder nut clamps it;
                the disk is pushed into the bottom of the sleeve from underneath

Encoder: Adafruit I2C QT Rotary Encoder (seesaw, 0x36) with a PEC11-type encoder,
6 mm D shaft, 15 mm from the mounting surface, threaded bushing about 7 mm (check).
"""
import os

import trimesh
from manifold3d import CrossSection, Manifold

OUT = os.path.join(os.path.dirname(__file__), "..", "stl", "key_lock_v2")
SEG = 96

BASE_TOP = 30.0
HOLE = 32.4                       # hole in desk_base_v1

SLEEVE_OD = 32.0
TURRET_D, TURRET_TOP = 40.0, 37.0
LIP_TOP, LIP_H, LIP_ID = TURRET_TOP, 2.0, 20.6
BORE = 25.8
DISK_Z0, DISK_H, DISK_D = 13.0, 2.5, 27.0    # floor disk; encoder mounting surface = DISK_Z0
DISK_SEAT = 27.4                              # sleeve bore at the bottom, where the disk goes in

BUSHING_HOLE = 9.6                # clears M7 or M9 bushings
SHAFT_LEN = 15.0                  # from mounting surface (check)
BUSHING_LEN = 7.0                 # (check)

ROTOR_D, ROTOR_TOP_D = 25.0, 30.0                 # Ø25 inside the sleeve, Ø30 tower above the turret
ROTOR_Z0 = DISK_Z0 + DISK_H + 0.3                 # just clear of the disk
ROTOR_STEP = TURRET_TOP + 0.6                     # tower starts 0.6 above the turret
NUT_RECESS_D = 14.0
NUT_RECESS_TOP = DISK_Z0 + BUSHING_LEN + 1.0      # clears bushing + nut
KEY_W, KEY_L, KEY_DEPTH = 3.4, 19.6, 31.0         # Simone's key: 3 x 19 mm, goes in 30 mm
SLOT_BOTTOM = DISK_Z0 + SHAFT_LEN + 1.0           # 1 mm above the encoder shaft tip
ROTOR_TOP = SLOT_BOTTOM + KEY_DEPTH


def cyl(d, z0, z1, x=0.0, y=0.0):
    return Manifold.cylinder(z1 - z0, d / 2, d / 2, SEG).translate([x, y, z0])


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def d_hole(d, flat, z0, z1):
    """D-shaped hole: a circle cut by a flat at distance `flat` from the far side."""
    circle = CrossSection.circle(d / 2, SEG)
    keep =CrossSection.square([d + 2, flat]).translate([-d / 2 - 1, -d / 2])
    return Manifold.extrude(circle ^ keep, z1 - z0).translate([0, 0, z0])


def housing():
    outer = cyl(SLEEVE_OD, DISK_Z0, BASE_TOP + 0.01) + cyl(TURRET_D, BASE_TOP, TURRET_TOP - 1.0)
    outer = outer + Manifold.cylinder(1.0, TURRET_D / 2, TURRET_D / 2 - 1.0, SEG).translate([0, 0, TURRET_TOP - 1.0])
    inner = cyl(BORE, DISK_Z0 + DISK_H - 0.01, TURRET_TOP + 1)          # no lip: the rotor drops in from the top
    inner = inner + cyl(DISK_SEAT, DISK_Z0 - 1, DISK_Z0 + DISK_H)
    return outer - inner


def disk():
    return cyl(DISK_D, DISK_Z0, DISK_Z0 + DISK_H) - cyl(BUSHING_HOLE, DISK_Z0 - 1, DISK_Z0 + DISK_H + 1)


def rotor(bore=6.2, flat=4.7, mark=False):
    r = cyl(ROTOR_D, ROTOR_Z0, ROTOR_STEP) + cyl(ROTOR_TOP_D, ROTOR_STEP - 0.01, ROTOR_TOP)
    r = r - cyl(NUT_RECESS_D, ROTOR_Z0 - 1, NUT_RECESS_TOP)
    slot_bottom = SLOT_BOTTOM
    r = r - d_hole(bore, flat, NUT_RECESS_TOP - 0.1, slot_bottom + 0.01)
    r = r - box(-KEY_L / 2, KEY_L / 2, -KEY_W / 2, KEY_W / 2, slot_bottom, ROTOR_TOP + 1)
    r = r - box(-KEY_L / 2 - 0.6, KEY_L / 2 + 0.6, -KEY_W / 2 - 0.6, KEY_W / 2 + 0.6, ROTOR_TOP - 1.0, ROTOR_TOP + 1)  # lead-in
    if mark:                                   # small dot = the looser bore
        r = r - cyl(1.6, ROTOR_TOP - 0.6, ROTOR_TOP + 1, x=0, y=9.0)
    return r


def save(name, part, flip=False):
    if flip:                                   # print upside down
        part = part.rotate([180, 0, 0])
    b = part.bounding_box()
    part = part.translate([0, 0, -b[2]])
    mesh = part.to_mesh()
    tm = trimesh.Trimesh(vertices=mesh.vert_properties[:, :3], faces=mesh.tri_verts, process=True)
    tm.export(os.path.join(OUT, name + ".stl"))
    print(f"{name}.stl  {tm.bounds[1] - tm.bounds[0]}  watertight={tm.is_watertight}  pieces={len(part.decompose())}")


def check():
    """Clearances between the parts in their assembled position."""
    h, d, r = housing(), disk(), rotor()
    print("housing/rotor overlap", (h ^ r).volume(), " housing/disk overlap", (h ^ d).volume(),
          " rotor/disk overlap", (r ^ d).volume())
    print("shaft top", DISK_Z0 + SHAFT_LEN, " key slot bottom", ROTOR_TOP - KEY_DEPTH,
          " bushing top", DISK_Z0 + BUSHING_LEN, " nut recess top", NUT_RECESS_TOP,
          " shaft grip", round(SLOT_BOTTOM - NUT_RECESS_TOP, 1), " rotor top", ROTOR_TOP,
          " above turret", ROTOR_TOP - TURRET_TOP)
    for z in (ROTOR_TOP - 1.5, SLOT_BOTTOM + 1):
        sec = r.slice(z)
        print(f"rotor wall at z={z}: slot ends {(ROTOR_TOP_D - KEY_L) / 2:.1f} mm, sides {(ROTOR_TOP_D - KEY_W) / 2:.1f} mm, area {sec.area():.0f}")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    check()
    save("key_housing", housing(), flip=True)
    save("key_floor_disk", disk())
    save("key_rotor_6.2", rotor(), flip=True)
    save("key_rotor_6.4_dot", rotor(6.4, 4.9, mark=True), flip=True)
