"""Open-top storage box, finger joints, from Simone's 3 mm acrylic offcut.

    python storage_box_v1.py      -> ../laser/storage_box_v1/*.svg, preview.png

The offcut has three clean areas (measured by Simone): A 315 x 180, B 160 x 160, C 120 x 100 mm.
Largest box that fits (storage_box_fit.py): outside 170 x 150 x 75 mm, no lid.
    area A: bottom, front, back        area B: left, right        area C: a small fit-test joint
Every file is drawn from its area's corner (3 mm margin), red = cut.
"""
import os

from shapely import affinity
from shapely.geometry import box as sbox
from shapely.ops import unary_union

OUT = os.path.join(os.path.dirname(__file__), "..", "laser", "storage_box_v1")
L, W, H = 170.0, 150.0, 75.0          # outside: length (x), width (y), height (z)
T = 3.0                               # sheet thickness: MEASURE and change if it isn't 3.0
KERF = 0.1                            # half the laser kerf: parts grow by this, so joints come out snug
SEG = 15.0                            # target finger width


def segs(length):
    n = max(3, int(round(length / SEG)))
    n += (n + 1) % 2                  # odd, so both ends belong to the same panel
    return [(length * i / n, length * (i + 1) / n) for i in range(n)]


SX, SY, SZ = segs(L), segs(W), segs(H)


def notches(along, band, owned_even, axis):
    """Cut-outs in an edge band: along = segments, band = (v0, v1) across the edge,
    owned_even = this panel keeps the even segments; axis 'u' = segments run along u."""
    out = []
    for i, (a, b) in enumerate(along):
        if (i % 2 == 0) != owned_even:
            out.append(sbox(a, band[0], b, band[1]) if axis == "u" else sbox(band[0], a, band[1], b))
    return out


def front():      # (u = x, v = z); also the back
    cuts = notches(SX, (0, T), True, "u")
    for u0, u1 in ((0, T), (L - T, L)):
        cuts += notches(SZ, (u0, u1), True, "v")
    return sbox(0, 0, L, H).difference(unary_union(cuts))


def side():       # (u = y, v = z); left and right
    cuts = notches(SY, (0, T), True, "u")
    for u0, u1 in ((0, T), (W - T, W)):
        cuts += notches(SZ, (u0, u1), False, "v")
    return sbox(0, 0, W, H).difference(unary_union(cuts))


def bottom():     # (u = x, v = y)
    cuts = []
    for v0, v1 in ((0, T), (W - T, W)):
        cuts += notches(SX, (v0, v1), False, "u")
    for u0, u1 in ((0, T), (L - T, L)):
        cuts += notches(SY, (u0, u1), False, "v")
    return sbox(0, 0, L, W).difference(unary_union(cuts))


def test_pair():
    """Two small pieces with three fingers, to try the fit before cutting the box."""
    s = [(0, 10), (10, 20), (20, 30)]
    a = sbox(0, 0, 30, 20).difference(unary_union(notches(s, (0, T), True, "u")))
    b = sbox(0, 0, 30, 20).difference(unary_union(notches(s, (0, T), False, "u")))
    return a, b


def check():
    """Put the panels together in 3D and make sure they fill the box shell exactly, with no overlaps."""
    import trimesh  # noqa: F401  (only to make sure the CAD venv is used)
    from manifold3d import CrossSection, Manifold

    from shapely.geometry.polygon import orient

    def slab(poly, t):
        return Manifold.extrude(CrossSection([list(orient(poly, 1.0).exterior.coords)[:-1]]), t)

    f, s, b = front(), side(), bottom()
    parts = {
        "front": slab(f, T).rotate([90, 0, 0]).translate([0, T, 0]),
        "back": slab(f, T).rotate([90, 0, 0]).translate([0, W, 0]),
        "left": slab(s, T).rotate([90, 0, 0]).rotate([0, 0, 90]).translate([0, 0, 0]),
        "right": slab(s, T).rotate([90, 0, 0]).rotate([0, 0, 90]).translate([L - T, 0, 0]),
        "bottom": slab(b, T),
    }
    names = list(parts)
    worst = 0.0
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            worst = max(worst, (parts[names[i]] ^ parts[names[j]]).volume())
    total = sum(p.volume() for p in parts.values())
    shell = L * W * H - (L - 2 * T) * (W - 2 * T) * (H - T)
    union = parts["front"] + parts["back"] + parts["left"] + parts["right"] + parts["bottom"]
    bb = union.bounding_box()
    print(f"largest overlap {worst:.3f} mm3 | panels {total:.0f} = shell {shell:.0f} mm3 | "
          f"assembled {bb[3] - bb[0]:.1f} x {bb[4] - bb[1]:.1f} x {bb[5] - bb[2]:.1f} | "
          f"inside {L - 2 * T:.0f} x {W - 2 * T:.0f} x {H - T:.0f} mm = {(L - 2 * T) * (W - 2 * T) * (H - T) / 1e6:.2f} L")
    return worst < 1e-6 and abs(total - shell) < 1.0


def grow(p):
    return p.buffer(KERF, join_style=2, mitre_limit=3)


def svg(name, area, polys, labels):
    w, h = area
    paths = []
    for p in polys:
        for ring in [p.exterior] + list(p.interiors):
            pts = " ".join(f"{x:.3f},{y:.3f}" for x, y in ring.coords)
            paths.append(f'<polyline points="{pts}" fill="none" stroke="#FF0000" stroke-width="0.1"/>')
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">\n'
           f'<!-- {name}: red = cut through. Parts: {", ".join(labels)}. Origin = corner of the clean area. -->\n'
           + "\n".join(paths) + "\n</svg>\n")
    with open(os.path.join(OUT, name), "w") as fh:
        fh.write(doc)


def place(p, x, y, rot=False):
    if rot:
        p = affinity.rotate(p, 90, origin=(0, 0))
        b = p.bounds
        p = affinity.translate(p, -b[0], -b[1])
    return affinity.translate(p, x, y)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    ok = check()
    f, s, b = front(), side(), bottom()
    M, G = 3.0, 2.0
    A = [place(grow(b), M, M, True), place(grow(f), M + W + G, M, True), place(grow(f), M + W + G + H + G, M, True)]
    B = [place(grow(s), M, M), place(grow(s), M, M + H + G)]
    ta, tb = test_pair()
    C = [place(grow(ta), M, M), place(grow(tb), M + 30 + G, M)]
    areas = {"A": ((315, 180), A, ["bottom", "front", "back"]),
             "B": ((160, 160), B, ["left", "right"]),
             "C": ((120, 100), C, ["fit test A", "fit test B"])}
    for k, (area, polys, labels) in areas.items():
        x1 = max(p.bounds[2] for p in polys)
        y1 = max(p.bounds[3] for p in polys)
        fits = x1 <= area[0] - M + 0.01 and y1 <= area[1] - M + 0.01
        clash = any(polys[i].intersects(polys[j]) for i in range(len(polys)) for j in range(i + 1, len(polys)))
        print(f"area {k} {area}: parts reach {x1:.1f} x {y1:.1f}, inside the margin: {fits}, parts touching: {clash}")
        ok = ok and fits and not clash
        svg(f"area_{k}_{area[0]}x{area[1]}.svg", area, polys, labels)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.6), gridspec_kw={"width_ratios": [315, 160, 120]})
    for ax, (k, (area, polys, labels)) in zip(axs, areas.items()):
        ax.add_patch(plt.Rectangle((0, 0), *area, fc="#f4efe6", ec="0.4", ls="--"))
        for p, lab in zip(polys, labels):
            x, y = p.exterior.xy
            ax.fill(x, y, fc="#fff", ec="r", lw=0.8)
            c = p.centroid
            ax.text(c.x, c.y, lab, ha="center", va="center", fontsize=8)
        ax.set_title(f"area {k}: {area[0]} x {area[1]} mm", fontsize=9)
        ax.set_xlim(-5, area[0] + 5); ax.set_ylim(area[1] + 5, -5)
        ax.set_aspect("equal"); ax.axis("off")
    fig.suptitle(f"Storage box {L:.0f} x {W:.0f} x {H:.0f} mm, open top, 3 mm acrylic (red = cut)", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "layout.png"), dpi=110)
    print("all checks passed" if ok else "CHECK FAILED")
