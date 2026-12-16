# Storage box v1 (laser-cut, 3 mm acrylic offcut)

An open-top box with finger joints, outside 170 × 150 × 75 mm (inside 164 × 144 × 72 mm, about 1.7 L). It is the largest box whose panels fit the three clean areas of the offcut. A version with a lid would only fit at 150 × 75 × 110 mm (1.06 L).

Source: `../../cad/storage_box_v1.py`. The search for the largest size is `../../cad/storage_box_fit.py`.

| File | Clean area on the sheet | Parts |
|---|---|---|
| `area_A_315x180.svg` | the 315 × 180 mm area | bottom, front, back |
| `area_B_160x160.svg` | the 160 × 160 mm area | left, right |
| `area_C_120x100.svg` | the 120 × 100 mm area | two small fit-test pieces |
| `layout.png` | how the parts sit in each area | |

All lines are red = cut through, drawn 1:1 in mm. Each file starts at the corner of its clean area, with 3 mm margin. In the laser software, place each file over its area (use the camera view if the laser has one), away from the old holes.

## Steps

1. **Measure the sheet thickness** with calipers. The files assume 3.0 mm. If it's different (for example 2.8 or 3.2), change `T` in `storage_box_v1.py` and run it again, or ask me.
2. **Cut area C first** (the two fit-test pieces), then push their fingers together:
   - Fits by hand with slight resistance: good. Cut A and B.
   - Too loose: raise `KERF` (0.1 → 0.15) and re-make the files.
   - Too tight / won't go in: lower `KERF` (0.1 → 0.05).
3. Cut areas A and B. Keep the protective paper on while cutting, peel it off afterwards.
4. Assemble: stand the four walls on the bottom so the fingers interlock (front and back are the 170 mm walls; left and right the 150 mm walls). Then glue the joints from the inside with acrylic cement (it wicks into the joint) or a thin line of super glue.

The size of the clean areas is Simone's measurement; the layout was checked to stay inside them, and the panels were checked in 3D to close the box with no gaps or overlaps.
