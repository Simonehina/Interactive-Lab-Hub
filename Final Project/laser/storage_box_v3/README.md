# Storage box v3 (laser-cut, 3 mm acrylic, lift-off lid)

A finger-joint box with a flat lid that lifts off. Box outside 138 × 58 × 35 mm; with the lid on, 138 × 58 × 38 mm. Inside 132 × 52 × 32 mm, about 0.22 L.

It is the largest lidded box whose parts fit the three clean areas Simone measured on the second offcut: A 158 × 125, B 225 × 45, C 145 × 80 mm. The lid needs a second full-size plate, and only area A can hold two plates of a useful size, which is what keeps the box this small. The same areas without a lid would fit about 138 × 108 × 36 mm (about 0.44 L).

Source: `../../cad/storage_box_v3.py`.

| File | Clean area on the sheet | Parts |
|---|---|---|
| `area_C_test_cut_first.svg` | the 145 × 80 mm area | two small fit-test pieces (cut these first) |
| `area_A_158x125.svg` | the 158 × 125 mm area | bottom, lid, 2 short lid rims |
| `area_B_225x45.svg` | the 225 × 45 mm area | front, left |
| `area_C_145x80.svg` | the 145 × 80 mm area | back, right, 2 long lid rims |
| `layout.png` | how the parts sit in each area | |

All lines are red = cut through, drawn 1:1 in mm. Each file starts at the corner of its clean area, with 3 mm margin. The test file uses the same corner as `area_C_145x80.svg`, so its pieces land in the space the C parts leave free.

## Steps

1. **Measure the sheet thickness** with calipers. The files assume 3.0 mm. If it's different, change `T` in `storage_box_v3.py` and run it again.
2. **Cut `area_C_test_cut_first.svg`**, then push the two pieces' fingers together:
   - Fits by hand with slight resistance: good, go on.
   - Too loose: raise `KERF` (0.1 → 0.15) and re-make the files.
   - Too tight / won't go in: lower `KERF` (0.1 → 0.05).
3. Cut `area_C_145x80.svg` (same position as the test), then A and B. Keep the protective paper on while cutting and peel it off afterwards.
4. **Box:** stand the four walls on the bottom so the fingers interlock (front and back are the 138 mm walls, left and right the 58 mm walls). Glue the joints from the inside with acrylic cement, or a thin line of super glue.
5. **Lid rims:** the four 6 mm strips go under the lid and stop it sliding off. Easiest way to place them:
   - Stand each strip inside the box against the middle of its wall, flush with the top edge (long strips on the long walls, short strips on the short walls). Slip a sheet of paper between strip and wall for a little play.
   - Put a small drop of glue on the top edge of each strip, set the lid on the box, and let it cure.
   - Lift the lid off: the strips stay on the lid. Remove the paper.
   - Use as little glue as possible so it doesn't run down onto the walls and glue the lid shut.

The panels were checked in 3D: they close the box with no gaps or overlaps, and each rim sits 0.3 mm inside its wall.
