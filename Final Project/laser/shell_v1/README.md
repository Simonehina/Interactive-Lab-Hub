# Flutter shell v1 (laser-cut)

One stacked-acrylic "pebble" that holds every part of Flutter, with a twisted pen vessel rising from its back-left corner. It replaces the 3D-printed desk base and Pi dock: the whole body is laser-cut, so there is nothing big to 3D print.

- Body: 290 × 145 × 33 mm, 11 layers of 3 mm acrylic (L0 bottom … L10 top). The top and bottom layers are a little smaller, so the edges look rounded.
- Pen vessel: 20 "petal" rings, each turned 3° from the one below, stacked on the top plate. It is 93 mm tall from the desk, and pens stand 90 mm deep.
- References for the look: stacked-ring vessels such as [Ibbini Studio's paper vessels](https://www.thisiscolossal.com/2021/01/ibbini-studio-paper-vessels/), layered laser-cut organizers such as the [Adirondack Life desk organizer](https://www.instructables.com/Adirondack-Life-Desk-Organizer), and stacked acrylic cases with no side walls such as the [Low Power Lab Pi gateway case](https://lowpowerlab.com/blog/2014/06/18/laser-cut-case-for-raspberrypi-gateway/). [Makezine](https://makezine.com/article/digital-fabrication/laser-cutting-digital-fabrication/laser-cutting-enclosure-compare-3d-printing-milling/) warns that stacked cases can look like "sandwiches gone wrong". That is why the layers here follow one soft outline instead of being plain rectangles.

Files:

| File | What |
|---|---|
| `sheet_1.svg`, `sheet_2.svg`, `sheet_3.svg` | Cut files at 1:1 in mm, each for a 600 × 300 mm (24 × 12 in) sheet of 3 mm acrylic. **Red** = cut through, **blue** = engrave (top plate only). |
| `sheets_preview.png` | The three sheets drawn with thick lines, to check them by eye |
| `preview.html` | 3D model: drag to rotate. Open it through a local server; it is too big to open from Finder in some browsers. |
| `render.jpg` | A screenshot of the 3D model |
| `parts.csv` | Which part sits on which sheet |
| `../butterfly_acrylic_v1.svg` | The acrylic butterfly and its horn discs. The shell holds the servo, so that file's servo shelf and back plate aren't needed. |

Source: `../../cad/shell_v1.py`. Change the numbers at the top and run it again (for example `T` if your sheets are 1/8" = 3.175 mm, or `POEM`).

## Where everything goes

| Part | How it's held |
|---|---|
| Pi 5 + Mini PiTFT | On 4 M2.5 screws through the bottom layer, with 2 acrylic spacer rings under each corner. The screen shows through the window in the top plate. USB / Ethernet come out of a slot on the right side; USB-C power comes out of a slot at the back. |
| Butterfly servo (9 g) | Drops into the rectangular hole in the top plate from above, ears resting on the plate. The 2 leaf-shaped servo caps go over the ears, and the acrylic butterfly goes on the horn. |
| Touch (snooze) | Copper foil stuck under the top plate, below the engraved butterfly, wired to an MPR121 pad. Capacitive touch works through 3 mm acrylic. |
| Key lock | The encoder's threaded bushing goes up through the 7.2 mm hole and the nut tightens it from above. Then stack the key-cylinder discs on the shaft (see below). |
| Sticky notes | 79 × 79 pocket, 6 mm deep, for 76 mm notes. |
| Joystick, green, red buttons | Through the three holes. Each board is glued under the top plate, with 0, 1 or 2 spacer rings so the cap sticks out the right amount. |
| NFC tags (focus / status / bedtime) | Stuck under the top plate below the three engraved circles. The phone reads them through the acrylic. |
| MPR121, Servo pHAT, Qwiic cables | Loose inside the body, in the space under the note pocket. |

## What to buy or borrow

- 3 sheets of 3 mm acrylic, 600 × 300 mm (white or frosted hides the wires; clear shows them).
- 5 × M3 × 40 mm screws + nuts (hold the body together) and 4 small rubber feet.
- 4 × M2.5 × 12 mm screws + nuts (Pi).
- 3 × 3 mm rods, about 70 mm long (steel, acrylic or even bamboo skewers) to line up the vessel rings, plus acrylic cement or super glue.
- Copper foil (you have it) and 3 NTAG215 stickers.

## Assembly

1. Peel the paper and stack L0 to L9 in order. Each layer has its number (L0, L1, …) engraved small on its front edge, and the numbers are hidden once the layers are stacked. Push the 5 M3 screws down through the corner holes. The layers don't need glue, so you can still open the body.
2. Pi: screw it to L0 through the spacer rings, before stacking the layers above it.
3. Top plate (L10): fit the encoder, glue the joystick and button boards under their holes, then stick the copper foil and the NFC tags underneath. Drop the servo in from the top.
4. Put the top plate on, then tighten the nuts under L0 and add the rubber feet.
5. Vessel: push the 3 rods into the holes around the pen opening of the top plate. Thread the rings on in order, 01 first; each ring has its number engraved on its front. Glue each ring to the one below. Every ring is cut 3° further round, so the stack twists by itself.
6. Key cylinder on the encoder shaft, from the plate up: 2 nut discs (they clear the nut), 2 D discs (flat side to the shaft's flat), 4 slot discs, then the crown. Glue them into one stack. If the D discs are loose, use the `6.0` pair; if they won't go on, use the `6.2_spare` pair.
7. Servo caps over the servo ears, then the acrylic butterfly on the horn.

## Check before cutting

These sizes come from product listings, not from your parts:
- Pi 5: 85 × 56 mm, holes 58 × 49.
- Mini PiTFT: 38.6 × 24.5 mm.
- 9 g servo body: 23 × 12.5 mm.
- Encoder bushing: M7; drill the hole out to 9.2 mm if yours is M9.
- Encoder shaft: 6 mm D.
- Sticky-note size.

The joystick and button holes are generous. Most important: **measure your acrylic sheet thickness**. If it isn't 3.0 mm, set `T` in `shell_v1.py` and run it again; the heights inside depend on it.
