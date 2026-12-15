# Butterfly v2: print and assembly

One MS18 / SG90-size servo drives two wings through a pair of gears. The wing frames are covered with silk afterwards; the back plate of the cradle is hot-glued to the acrylic. Source: `../../cad/butterfly_v2.py` (mechanism from `butterfly_v1.py`). Wing style after "Minimalist butterfly" by PediMR on MakerWorld (model 1885127); the shapes are redrawn for this mechanism.

## Print (PLA or PETG, no supports)

| File | Qty | Orientation | Notes |
|---|---|---|---|
| `cradle.stl` | 1 | as exported (back plate on the bed) | 3 walls, 20 % infill |
| `gear_a.stl`, `gear_b.stl` | 1 each | flat, socket up | 0.12–0.16 mm layers for clean teeth, 4 walls |
| `pin.stl` | 1 | upright, flange down | 100 % infill |
| `wing_left.stl`, `wing_right.stl` | 1 each | flat | 1.8 mm thick line loops, 100 % infill |
| `body.stl` | 1 | flat face on the bed, glue pad up | body + antennae; the 6 mm pad goes against the servo front so the body clears the gears |
| `washer_1mm.stl`, `washer_2mm.stl` | 2 each | flat | used to line gear B up with gear A |

## Assembly

1. **Check the turning direction first.** With only the horn on the servo (servo on channel 0 of the Servo pHAT, Flutter stopped), run `~/venv/bin/python ~/flutter/wing_test.py sweep`: going from open to closed, the horn must turn **clockwise seen from above**. If it turns the other way, swap `WING_OPEN` and `WING_CLOSED` in `hardware.py`, otherwise the wings would swing into the acrylic.
2. Run `wing_test.py open` so the servo holds the open angle, then trim the double-arm horn to 17 mm total length and glue it into the pocket under gear A, with the wing socket pointing left (away from where gear B will be).
3. Slide the servo into the cradle so its ears rest on the two pillars; screw the left ear down (servo screw).
4. Fix the horn + gear A to the shaft with the horn screw (reach it through the 3 mm hole in gear A).
5. Glue the pin into the hole in the bridge. Put washers on the pin until gear B's teeth sit level with gear A's, then gear B, socket pointing right, teeth meshing.
6. Push the wing tabs into the sockets (left wing on gear A, right wing on gear B) and glue them.
7. Hot-glue the body's pad to the front of the servo, centred between the two wings.
8. Cover the wing loops with silk; hot-glue the back plate to the acrylic.

Dimensions marked "check" in the script (servo ear height) come from a typical 9 g servo; measure the real one if the gear heights don't line up.
