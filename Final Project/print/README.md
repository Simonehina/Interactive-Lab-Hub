# Print files (re-sliced 2026-12-14 against spaghetti)

Two versions of each set: `_H2S_` for The Room (Bambu Lab H2S) and `_X1C_` for The Allee / The Forecourt / The Bust (Bambu Lab X1 Carbon). Both use a 0.4 mm nozzle, Bambu PLA Basic and the Textured PEI plate. On the lab website, choose a printer that matches the file name.

These are the **slow** versions: from layer 2 up, walls print at 100 / 150 mm/s instead of 200 / 300, infill at 200 instead of 350, and acceleration is halved (5000 instead of 10000). So small, tall parts like the butterfly pin are less likely to be knocked over. The first layer is the same as before: 30 mm/s at 500 acceleration.

| File | Layer | Time (H2S / X1C) | Filament | Parts |
|---|---|---|---|---|
| `butterfly_v6_slow_H2S_PLA.gcode.3mf` / `butterfly_v6_slow_X1C_PLA.gcode.3mf` | 0.16 mm | ~69 / 65 min | 17 g | Printed butterfly v2: cradle, 2 gears, pin, 4 washers, 2 wings, body |
| `desk_base_v4_slow_H2S_PLA.gcode.3mf` / `desk_base_v4_slow_X1C_PLA.gcode.3mf` | 0.20 mm | ~4 h 29 / 4 h 30 min | 189 g | Desk base (same shape as v1) |
| `pi_dock_keylock_v4_slow_H2S_PLA.gcode.3mf` / `pi_dock_keylock_v4_slow_X1C_PLA.gcode.3mf` | 0.20 mm | ~3 h 31 / 3 h 28 min | 109 g | Pi dock box + lid, key-lock housing, floor disk, 2 rotors |

Earlier slices are not kept in this repo. The ones (every slice before butterfly v5 / base v3 / dock v3, including the butterfly that failed on Dec 7 and Dec 14) start with a generic printer start-up routine instead of Bambu's own. Bambu Studio 2.x keeps the printer-specific start, layer-change and end code in separate template files that are pulled in through an `include` list, and the profile export used for the earlier slices skipped that list. So the printer never ran its own nozzle wipe, bed levelling or first-layer height correction, and held the nozzle at 205 °C. The first layer was not pressed onto the plate, the parts never stuck, and that caused the spaghetti. The current files carry Bambu's real start-up code; each one was checked.

**If you build the laser-cut shell (`../laser/shell_v1/`), you don't need the desk base or the Pi dock / key lock.** The shell replaces them. The butterfly is printed either way.

## What changed against spaghetti

"Spaghetti" means a part came loose from the plate (or was printed in mid-air), so the nozzle keeps extruding into nothing. Every part was checked for faces printed over nothing and for small contact with the plate:

| Part | Problem found | Fix |
|---|---|---|
| Butterfly body | The glue pad stuck out past the body outline: about 35 mm² printed in mid-air at 2 mm height | Pad trimmed to the body outline (no overhang left) |
| Butterfly wings | 1.8 mm line loops, long and thin: easy to lift at the tips | Brim inside and outside the loops (3 mm), 3 walls |
| Pin, washers | Very small contact (40–50 mm²); the 16 mm pin is tall and thin | Brim |
| Pi dock box | The USB / Ethernet opening was a 53 mm flat bridge, the power opening 44 mm | The USB / Ethernet opening is now open to the top (the lid closes it); the others have 45° peaked tops, so there are no bridges |
| Desk base, Pi dock lid | Large flat parts: corners can lift | 5 mm brim |
| Everything | | First layer slower (30 mm/s instead of 50), plate 60 °C instead of 55 °C |

**Supports: none, on purpose.** After these fixes no part has an area printed over nothing. The only overhangs left are short bridges (under 40 mm) and 45° slopes, which Bambu printers handle without supports. Supports on thin parts like the wings and antennae would be hard to remove and would leave marks.

Things the slicer can't fix (ask lab staff if a print still fails):
- **Clean plate.** Fingerprint grease is the most common reason PLA lets go. Wash the textured plate with dish soap and water, or wipe it with isopropyl alcohol, before printing.
- **Right plate.** These files expect the Textured PEI plate. If the printer has a different plate, re-slice for that plate.
- Watch the first layer. If a part's first layer doesn't stick, stop the print right away.

Brims peel off by hand; clean the edge with a fingernail or a craft knife.

Sources: STLs in `../stl/`, CAD in `../cad/`.
