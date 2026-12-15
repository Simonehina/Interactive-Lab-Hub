"""Flutter shell v1: one laser-cut body that holds every part.

A "pebble" of 11 stacked 3 mm acrylic layers (290 x 145 x 33 mm) with a twisted pen vessel
rising from its back-left corner, in the spirit of stacked-ring vessels (e.g. Ibbini Studio's
paper vessels) and layered laser-cut organizers. Every part sits in or on the stack:

    pen vessel     24 rotated "petal" rings on top + a bore through the body (pens stand ~100 mm deep)
    butterfly      the servo hangs from the top plate in front of the vessel; acrylic butterfly on the horn
    touch          copper foil under the engraved wing mark (MPR121 reads through the acrylic)
    key lock       encoder panel-mounted in the top plate; a stacked-disc key cylinder on the shaft
    notes          79 x 79 pocket, 6 mm deep, for 76 mm sticky notes
    Pi 5 + PiTFT   inside, screen through a window; USB/Ethernet out of the right side, power out the back
    buttons        joystick, green, red through the top plate (boards glued underneath on spacer rings)
    NFC            three tags under the engraved marks (focus, status, bedtime)

    python shell_v1.py      -> ../laser/shell_v1/sheet_*.svg, parts.csv, ../cad/preview_shell_v1.png

Units: mm. Body x 0-290 (left to right), y 0-145 (front to back), z up from the desk.
SVG colours: red = cut through, blue = engrave / score.
"""
import math
import os

import numpy as np
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "laser", "shell_v1")

T = 3.0                     # sheet thickness (measure: 1/8" sheets are 3.175)
W, D = 290.0, 145.0         # body footprint
N = 11                      # body layers L0 (bottom) .. L10 (top)
WALL = 6.0                  # ring wall

# --- where things are (top view) ---------------------------------------------------------
PEN = (54.0, 86.0)          # pen vessel centre
BORE_R = 34.0               # pens go in here
BORE_WALL = 5.0
TOWER_N, TOWER_R, TOWER_WAVE, TOWER_TWIST = 20, 44.0, 2.5, 3.0    # rings, mean radius, petal depth, deg/layer
ROD_R, ROD_HOLE = 38.5, 3.2                                         # 3 alignment rods through the vessel wall

SERVO = (62.0, 24.0)        # butterfly servo (9 g), long side along x
SERVO_HOLE = (23.4, 12.8)
SERVO_SCREWS = 27.5         # ear hole spacing
TOUCH = (101.0, 26.0)       # engraved wing mark, copper foil underneath
KEY = (128.0, 34.0)         # encoder bushing
KEY_BUSHING = 7.2           # M7 bushing; drill out to 9.2 if yours is M9
NOTE = (104.0, 56.0, 79.0)  # x0, y0, size
NOTE_DEPTH_LAYERS = 2

PI_X0, PI_Y1 = 192.0, 118.0                       # Pi 5: x along the body, USB-C edge at the back
PI_HOLES = [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)]
PI_STANDOFF_LAYERS = 2                            # spacer rings under the Pi
SCREEN = (192.0, 58.0, 235.0, 88.0)               # window over the Mini PiTFT
JOY, JOY_HOLE = (208.0, 34.0), 28.0
GREEN, RED, BTN_HOLE = (241.0, 28.0), (267.0, 49.0), 16.0
NFC = [(142.0, 28.0, "focus"), (160.0, 28.0, "status"), (178.0, 28.0, "bedtime")]
BOLTS = [(22.0, 18.0), (186.0, 9.0), (270.0, 126.0), (92.0, 134.0), (16.0, 110.0)]
BOLT_HOLE, BOLT_BOSS = 3.4, 6.0

POEM = "不知周之梦为胡蝶与，胡蝶之梦为周与"       # Zhuangzi (public domain). Change freely.
POEM_FONT = "/System/Library/Fonts/Supplemental/Songti.ttc"
POEM_POS, POEM_H = (80.0, 6.5), 4.6

SEG = 96


def pi_xy(px, py):
    return PI_X0 + px, PI_Y1 - py


# --- outlines ---------------------------------------------------------------------------
def pebble(inset=0.0, n=3.6):
    """Superellipse outline of the body, shrunk by `inset` (used to round the top and bottom edges)."""
    pts = []
    for t in np.linspace(0, 2 * math.pi, 360, endpoint=False):
        c, s = math.cos(t), math.sin(t)
        x = W / 2 + W / 2 * math.copysign(abs(c) ** (2 / n), c)
        y = D / 2 + D / 2 * math.copysign(abs(s) ** (2 / n), s)
        pts.append((x, y))
    p = Polygon(pts)
    return p.buffer(-inset, quad_segs=24) if inset else p


INSETS = {0: 1.5, 9: 1.2, 10: 3.0}       # bottom and top layers step in -> soft, pebble-like edges


def circle(c, r):
    return Point(c).buffer(r, quad_segs=SEG // 4)


def rrect(x0, y0, x1, y1, r):
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=12)


def petal(i):
    rot = math.radians(TOWER_TWIST * i)
    pts = []
    for t in np.linspace(0, 2 * math.pi, 240, endpoint=False):
        r = TOWER_R + TOWER_WAVE * math.sin(6 * (t + rot))
        pts.append((PEN[0] + r * math.cos(t), PEN[1] + r * math.sin(t)))
    return Polygon(pts)


ROD_ANGLES = (90.0, 210.0, 330.0)
RODS = [(PEN[0] + ROD_R * math.cos(math.radians(a)), PEN[1] + ROD_R * math.sin(math.radians(a))) for a in ROD_ANGLES]


def holes_common():
    h = [circle(b, BOLT_HOLE / 2) for b in BOLTS]
    return unary_union(h)


def bore():
    return circle(PEN, BORE_R)


def cavity():
    c = pebble(WALL)
    c = c.difference(circle(PEN, BORE_R + BORE_WALL))
    for b in BOLTS:
        c = c.difference(circle(b, BOLT_BOSS))
    return c


# --- body layers --------------------------------------------------------------------------
def layer(i):
    """Returns (cut polygon, engrave geometry list) for body layer i."""
    outline = pebble(INSETS.get(i, 0.0))
    engrave = []
    cut = outline.difference(holes_common())
    if i == 0:                                                       # bottom: pen-cup floor, Pi screws, vents
        for px, py in PI_HOLES:
            cut = cut.difference(circle(pi_xy(px, py), 1.35))
        for k in range(6):
            x = PI_X0 + 14 + k * 9
            cut = cut.difference(rrect(x, PI_Y1 - 46, x + 3.5, PI_Y1 - 10, 1.75))
        return cut, engrave
    cut = cut.difference(bore())
    if i < N - 1:                                                     # ring layers
        cav = cavity()
        if i == N - NOTE_DEPTH_LAYERS - 1:                            # L8: floor of the note pocket
            cav = cav.difference(box(NOTE[0] - 3, NOTE[1] - 3, NOTE[0] + NOTE[2] + 3, NOTE[1] + NOTE[2] + 3))
        cut = cut.difference(cav)
        z0 = i * T
        pi_z0 = T * (1 + PI_STANDOFF_LAYERS)
        if z0 + T > pi_z0 and z0 < pi_z0 + 18.5:                      # right side: USB + Ethernet
            cut = cut.difference(box(PI_X0 + 60, PI_Y1 - 55, W + 1, PI_Y1 - 1))
        if z0 + T > pi_z0 and z0 < pi_z0 + 9:                         # back: USB-C power + micro HDMI
            cut = cut.difference(box(PI_X0 + 2, PI_Y1 - 2, PI_X0 + 48, D + 1))
        if i >= N - NOTE_DEPTH_LAYERS:                                # L9 (and L10 below): note pocket
            cut = cut.difference(box(NOTE[0], NOTE[1], NOTE[0] + NOTE[2], NOTE[1] + NOTE[2]))
        if i >= N - 4:                                                # rod holes, 12 mm into the body
            for r in RODS:
                cut = cut.difference(circle(r, ROD_HOLE / 2))
        return cut, engrave
    # top plate
    for r in RODS:
        cut = cut.difference(circle(r, ROD_HOLE / 2))
    cut = cut.difference(box(NOTE[0], NOTE[1], NOTE[0] + NOTE[2], NOTE[1] + NOTE[2]).buffer(0.01))
    sx, sy = SERVO
    cut = cut.difference(box(sx - SERVO_HOLE[0] / 2, sy - SERVO_HOLE[1] / 2, sx + SERVO_HOLE[0] / 2, sy + SERVO_HOLE[1] / 2))
    cut = cut.difference(circle(KEY, KEY_BUSHING / 2))
    cut = cut.difference(rrect(*SCREEN, 2.5))
    cut = cut.difference(circle(JOY, JOY_HOLE / 2))
    for c in (GREEN, RED):
        cut = cut.difference(circle(c, BTN_HOLE / 2))
    vents = vent_slots()
    cut = cut.difference(vents)
    engrave += top_engraving(cut)
    return cut, engrave


def vent_slots():
    """Curved slots over the Pi, like the lines of a wing."""
    slots = []
    for k in range(5):
        x0 = 244 + k * 6.5
        line = LineString([(x0 + 4 * math.sin((y - 70) / 14), y) for y in np.linspace(70, 112, 30)])
        slots.append(line.buffer(1.4, quad_segs=8))
    return unary_union(slots)


def text_polys(s, pos, height, font=POEM_FONT):
    fp = FontProperties(fname=font)
    tp = TextPath((0, 0), s, size=height, prop=fp)
    polys = [Polygon(p) for p in tp.to_polygons() if len(p) > 2]
    geom = Polygon()
    for p in polys:                                       # even-odd fill
        geom = geom.symmetric_difference(p.buffer(0))
    return affinity.translate(geom, *pos)


def wing_mark(c, s=1.0):
    """Small butterfly silhouette (engraved) marking the touch pad."""
    x, y = c
    pts_r = [(0, 2), (4, 9), (10, 11), (12, 7), (8, 2), (11, -2), (9, -7), (4, -6), (0, -2)]
    right = Polygon([(x + px * s, y + py * s) for px, py in pts_r])
    left = affinity.scale(right, -1, 1, origin=(x, y))
    return unary_union([right, left, rrect(x - 0.8, y - 7, x + 0.8, y + 6, 0.8)])


def nfc_mark(c, kind):
    x, y = c
    ring = circle(c, 7.5).exterior
    if kind == "focus":
        inner = [circle(c, 4.2).exterior, circle(c, 1.2)]
    elif kind == "status":
        inner = [LineString([(x - 4, y + k), (x + 4, y + k)]) for k in (-3, 0, 3)]
    else:
        moon = circle(c, 4.5).difference(circle((x + 2.2, y + 1.6), 4.0))
        inner = [moon]
    return [ring] + inner


def top_engraving(top):
    g = []
    keep_out = unary_union([
        circle(PEN, TOWER_R + TOWER_WAVE + 3), circle(KEY, 16), rrect(*SCREEN, 2.5).buffer(3),
        circle(JOY, JOY_HOLE / 2 + 3), circle(GREEN, 11), circle(RED, 11),
        box(NOTE[0] - 3, NOTE[1] - 3, NOTE[0] + NOTE[2] + 3, NOTE[1] + NOTE[2] + 3),
        box(SERVO[0] - 25, SERVO[1] - 13, SERVO[0] + 25, SERVO[1] + 13), circle(TOUCH, 15),
        vent_slots().buffer(3), unary_union([circle(b, 6) for b in BOLTS]),
        unary_union([circle(n[:2], 10) for n in NFC]),
        box(POEM_POS[0] - 2, POEM_POS[1] - 2, POEM_POS[0] + 90, POEM_POS[1] + POEM_H + 2),
    ])
    # ripples: the outline of the pen vessel repeated outwards, like rings on water / contour lines,
    # cut off wherever a part or a mark sits
    field = pebble(INSETS[10] + 4).difference(keep_out)
    for k in range(1, 12):
        ripple = petal(0).buffer(4.0 + 9.0 * k, quad_segs=24).exterior
        line = ripple.intersection(field)
        if not line.is_empty:
            for seg in getattr(line, "geoms", [line]):
                if seg.length > 12:                       # drop tiny leftovers
                    g.append(seg)
    g.append(wing_mark(TOUCH, 1.0))
    for n in NFC:
        g += nfc_mark(n[:2], n[2])
    # ON / OFF arrows around the key
    for a0, a1 in ((20, 70), (110, 160)):
        g.append(LineString([(KEY[0] + 13 * math.cos(math.radians(a)), KEY[1] + 13 * math.sin(math.radians(a)))
                             for a in np.linspace(a0, a1, 20)]))
    g.append(rrect(*SCREEN, 2.5).buffer(1.8).exterior)            # frame around the screen
    try:
        g.append(text_polys(POEM, POEM_POS, POEM_H))
    except Exception as e:                                     # font missing: skip the poem
        print("poem skipped:", e)
    return g


# --- small parts ------------------------------------------------------------------------
def tower_ring(i):
    ring = petal(i).difference(circle(PEN, BORE_R))
    for r in RODS:
        ring = ring.difference(circle(r, ROD_HOLE / 2))
    return ring


def key_discs():
    """Key cylinder on the encoder shaft, from the top plate up:
    2 x nut discs (clear the nut), 2 x D discs (grip the 6 mm D shaft), 4 x slot discs, 1 crown."""
    o = (0.0, 0.0)
    nut = circle(o, 13).difference(circle(o, 7.6))
    def dd(d, flat):
        return circle(o, 13).difference(circle(o, d / 2).intersection(box(-d, -d / 2, d, -d / 2 + flat)))
    slot = circle(o, 13).difference(box(-4.7, -1.35, 4.7, 1.35))
    crown = circle(o, 11).difference(box(-4.7, -1.35, 4.7, 1.35))
    return ([("key_nut_disc", nut)] * 2 + [("key_D_disc_6.0", dd(6.0, 4.5))] * 2 +
            [("key_D_disc_6.2_spare", dd(6.2, 4.7))] * 2 + [("key_slot_disc", slot)] * 4 + [("key_crown", crown)])


def servo_cap():
    """Two leaf-shaped plates that hide the servo ears; the servo top pokes through."""
    leaf = Polygon([(-25, 0), (-14, 9), (6, 11), (24, 4), (25, -1), (12, -9), (-10, -10)]).buffer(2.5, quad_segs=8)
    hole = box(-SERVO_HOLE[0] / 2, -SERVO_HOLE[1] / 2, SERVO_HOLE[0] / 2, SERVO_HOLE[1] / 2)
    return leaf.difference(hole)


def spacer_ring(od, idia):
    return circle((0, 0), od / 2).difference(circle((0, 0), idia / 2))


def small_parts():
    parts = []
    for i in range(TOWER_N):
        parts.append((f"vessel_ring_{i + 1:02d}", affinity.translate(tower_ring(i), -PEN[0], -PEN[1])))
    parts += key_discs()
    parts += [("servo_cap", servo_cap())] * 2
    parts += [("pi_standoff", spacer_ring(6.5, 2.8))] * (4 * PI_STANDOFF_LAYERS)
    parts += [("button_spacer", spacer_ring(22, 17))] * 4
    parts += [("joystick_spacer", spacer_ring(40, 31))] * 2
    return parts


# --- sheets -----------------------------------------------------------------------------
SHEET = (600.0, 300.0)


def geom_to_path(g):
    """SVG path data for polygons (cut) and lines (engrave)."""
    out = []
    geoms = getattr(g, "geoms", [g])
    for p in geoms:
        if p.is_empty:
            continue
        if isinstance(p, Polygon):
            for ring in [p.exterior] + list(p.interiors):
                c = list(ring.coords)
                out.append("M" + " L".join(f"{x:.3f},{SHEET[1] - y:.3f}" for x, y in c) + " Z")
        elif hasattr(p, "geoms"):
            out.append(geom_to_path(p))
        else:
            c = list(p.coords)
            out.append("M" + " L".join(f"{x:.3f},{SHEET[1] - y:.3f}" for x, y in c))
    return " ".join(out)


def write_svg(name, cuts, engraves, labels):
    w, h = SHEET
    body = [f'<path fill="none" stroke="#0000FF" stroke-width="0.025" d="{geom_to_path(e)}"/>' for e in engraves if not e.is_empty]
    body += [f'<path fill="none" stroke="#FF0000" stroke-width="0.025" d="{geom_to_path(c)}"/>' for c in cuts]
    body += [f'<!-- {t} -->' for t in labels]
    svg = (f'<?xml version="1.0" encoding="UTF-8"?>\n'
           f'<!-- Flutter shell v1, 1:1 in mm. RED = cut through, BLUE = engrave/score. Sheet {w:.0f} x {h:.0f} mm, 3 mm acrylic. -->\n'
           f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">\n'
           + "\n".join(body) + "\n</svg>\n")
    open(os.path.join(OUT, name), "w").write(svg)


def pack():
    """Body layers 4 per sheet. Everything else (vessel rings, discs, spacers) is nested into the
    waste of those layers (their cut-out cavities and bores) or into empty slots; a new sheet only
    if something does not fit."""
    slots = [(5.0, 152.5), (300.0, 152.5), (5.0, 2.5), (300.0, 2.5)]
    sheets, regions = [], []          # regions: (sheet index, polygon where parts may go)
    for i in range(N):
        if i % 4 == 0:
            sheets.append(dict(cuts=[], eng=[], labels=[]))
        sh = sheets[-1]
        ox, oy = slots[i % 4]
        cut, eng = layer(i)
        sh["cuts"].append(affinity.translate(cut, ox, oy))
        sh["eng"] += [affinity.translate(e, ox, oy) for e in eng]
        if i < N - 1:                                   # layer number, on the front wall (hidden once stacked)
            tag = text_polys(f"L{i}", (140.0, 2.2 + INSETS.get(i, 0.0)), 3.0)
            sh["eng"].append(affinity.translate(tag, ox, oy))
        sh["labels"].append(f"L{i} at ({ox}, {oy})")
        waste = pebble(INSETS.get(i, 0.0)).difference(cut.buffer(2.0))
        for w in (waste.geoms if isinstance(waste, MultiPolygon) else [waste]):
            if w.area > 300:
                regions.append([len(sheets) - 1, affinity.translate(w, ox, oy)])
    for k in range(N % 4, 4) if N % 4 else []:
        x, y = slots[k]
        regions.append([len(sheets) - 1, box(x, y, x + W, y + D)])
    items = sorted(small_parts(), key=lambda p: -p[1].convex_hull.area)
    left = []
    for name, g in items:
        for reg in regions:
            spot = find_spot(reg[1], g)
            if spot is None:
                continue
            gg = affinity.translate(g, *spot)
            sheets[reg[0]]["cuts"].append(gg)
            if name.startswith("vessel_ring"):          # engrave the ring number on its front wall
                num = text_polys(name[-2:], (-2.6, -(BORE_R + 6.0)), 3.2)
                sheets[reg[0]]["eng"].append(affinity.translate(num, *spot))
            sheets[reg[0]]["labels"].append(f"{name} (sheet {reg[0] + 1})")
            rest = reg[1].difference(gg.convex_hull.buffer(2.5))
            reg[1] = max(rest.geoms, key=lambda p: p.area) if isinstance(rest, MultiPolygon) else rest
            break
        else:
            left.append((name, g))
    while left:
        sheets.append(dict(cuts=[], eng=[], labels=[]))
        before = len(left)
        left = shelf(sheets[-1], box(5, 2.5, SHEET[0] - 5, SHEET[1] - 2.5), left)
        if len(left) == before:
            raise SystemExit("part too big for a sheet: " + left[0][0])
    return sheets


def find_spot(region, g, step=2.5):
    if region.is_empty:
        return None
    minx, miny, maxx, maxy = region.bounds
    gx0, gy0, gx1, gy1 = g.bounds
    hull = g.convex_hull
    for y in np.arange(miny - gy0, maxy - gy1, step):
        for x in np.arange(minx - gx0, maxx - gx1, step):
            if region.contains(affinity.translate(hull, x, y)):
                return x, y
    return None


def shelf(sh, area, parts, gap=2.5):
    x0, y0, x1, y1 = area.bounds
    x, y, row_h = x0, y0, 0.0
    left = []
    for name, g in parts:
        bx0, by0, bx1, by1 = g.bounds
        w, h = bx1 - bx0, by1 - by0
        if x + w > x1:
            x, y, row_h = x0, y + row_h + gap, 0.0
        if y + h > y1:
            left.append((name, g)); continue
        sh["cuts"].append(affinity.translate(g, x - bx0, y - by0))
        sh["labels"].append(name)
        x += w + gap
        row_h = max(row_h, h)
    return left


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.startswith("sheet_") and f.endswith(".svg"):
            os.remove(os.path.join(OUT, f))
    sheets = pack()
    rows = []
    for k, sh in enumerate(sheets, 1):
        write_svg(f"sheet_{k}.svg", sh["cuts"], sh["eng"], sh["labels"])
        rows.append((k, len(sh["cuts"]), "; ".join(sh["labels"])))
        print(f"sheet_{k}.svg  {len(sh['cuts'])} cut groups")
    with open(os.path.join(OUT, "parts.csv"), "w") as f:
        f.write("sheet,cut groups,contents\n")
        for r in rows:
            f.write(f'{r[0]},{r[1]},"{r[2]}"\n')
    check()


def check():
    """Sanity checks: parts inside the body, nothing overlapping, wall thicknesses."""
    outline_top = pebble(INSETS[10])
    ok = True
    pi_rect = box(PI_X0, PI_Y1 - 56, PI_X0 + 85, PI_Y1)
    cav = cavity()
    feats = {
        "servo": box(SERVO[0] - 16.5, SERVO[1] - 6.5, SERVO[0] + 16.5, SERVO[1] + 6.5),
        "note pocket": box(NOTE[0], NOTE[1], NOTE[0] + NOTE[2], NOTE[1] + NOTE[2]),
        "key board": box(KEY[0] - 13, KEY[1] - 13, KEY[0] + 13, KEY[1] + 13),
        "joystick board": box(JOY[0] - 19, JOY[1] - 19, JOY[0] + 19, JOY[1] + 19),
        "green board": box(GREEN[0] - 12.7, GREEN[1] - 12.7, GREEN[0] + 12.7, GREEN[1] + 12.7),
        "red board": box(RED[0] - 12.7, RED[1] - 12.7, RED[0] + 12.7, RED[1] + 12.7),
        "Pi (without ports)": box(PI_X0, PI_Y1 - 56, PI_X0 + 80, PI_Y1),
        "screen window": rrect(*SCREEN, 2.5),
    }
    for n, g in feats.items():
        inside = g.difference(cav).area
        if inside > 1.0 and n not in ("note pocket",):
            print(f"  ! {n}: {inside:.0f} mm2 outside the cavity"); ok = False
    names = list(feats)
    for a in range(len(names)):
        for b in range(a + 1, len(names)):
            if names[a] in ("Pi (without ports)", "note pocket") or names[b] in ("Pi (without ports)", "note pocket"):
                continue          # these live at different heights from the boards
            ov = feats[names[a]].intersection(feats[names[b]]).area
            if ov > 0.5:
                print(f"  ! {names[a]} overlaps {names[b]} by {ov:.0f} mm2"); ok = False
    vessel = petal(0).buffer(0)
    if not outline_top.contains(vessel):
        print("  ! pen vessel hangs over the top edge"); ok = False
    top, _ = layer(N - 1)
    thin = top.buffer(-1.2).buffer(1.2)
    if top.area - thin.area > 15:
        print(f"  ! top plate has slivers thinner than 2.4 mm ({top.area - thin.area:.0f} mm2)")
    print("checks", "passed" if ok else "FOUND PROBLEMS",
          f"| body {W:.0f} x {D:.0f} x {N * T:.0f} mm, vessel top at {N * T + TOWER_N * T:.0f} mm,"
          f" pen depth {(N - 1) * T + TOWER_N * T:.0f} mm")


if __name__ == "__main__":
    main()
