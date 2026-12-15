"""Preview of shell v1: 3D view of the stacked body + vessel, and a 1:1-style top view of the top plate."""
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch
from matplotlib.path import Path
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from manifold3d import CrossSection, Manifold
from shapely.geometry.polygon import orient
from shapely.geometry import Polygon

import shell_v1 as s


def polys(g):
    return [p for p in getattr(g, "geoms", [g]) if isinstance(p, Polygon) and not p.is_empty]


def extrude(g, z0, h):
    contours = []
    for p in polys(g):
        p = orient(p, 1.0)                    # outer CCW, holes CW (positive fill rule)
        contours.append(list(p.exterior.coords)[:-1])
        contours += [list(r.coords)[:-1] for r in p.interiors]
    return Manifold.extrude(CrossSection(contours), h).translate([0, 0, z0])


def draw(ax, man, color, alpha=1.0):
    m = man.to_mesh()
    v, f = m.vert_properties[:, :3], m.tri_verts
    ax.add_collection3d(Poly3DCollection(v[f], facecolors=color, alpha=alpha, shade=True, linewidths=0))


def patch(ax, g, **kw):
    for p in polys(g):
        verts, codes = [], []
        for ring in [p.exterior] + list(p.interiors):
            c = list(ring.coords)
            verts += c; codes += [Path.MOVETO] + [Path.LINETO] * (len(c) - 2) + [Path.CLOSEPOLY]
        ax.add_patch(PathPatch(Path(verts, codes), **kw))


fig = plt.figure(figsize=(18, 8.5))

# --- 3D -----------------------------------------------------------------------------------
ax = fig.add_subplot(1, 2, 1, projection="3d")
T = s.T
for i in range(s.N):
    cut, _ = s.layer(i)
    draw(ax, extrude(cut, i * T, T), "#efebe4" if i % 2 else "#e4ded3")
top_z = s.N * T
for i in range(s.TOWER_N):
    draw(ax, extrude(s.tower_ring(i), top_z + i * T, T), "#e9e3d8" if i % 2 else "#ddd5c8")
# things that show through or sit on top
x0, y0, x1, y1 = s.SCREEN
draw(ax, extrude(s.rrect(x0 + 2, y0 + 2, x1 - 2, y1 - 2, 1), top_z - 6, 1.5), "#2b3a55")            # PiTFT
draw(ax, extrude(s.circle(s.JOY, 10), top_z, 14), "#333333")                                        # joystick cap
draw(ax, extrude(s.circle(s.GREEN, 6), top_z, 3), "#3fa34d")
draw(ax, extrude(s.circle(s.RED, 6), top_z, 3), "#d64545")
from shapely import affinity
draw(ax, extrude(affinity.translate(s.servo_cap(), *s.SERVO), top_z, 2 * T), "#e4ded3")
for k, (name, g) in enumerate([d for d in s.key_discs() if "spare" not in d[0]]):
    draw(ax, extrude(affinity.translate(g, *s.KEY), top_z + k * T, T), "#cfc6b6")
# acrylic butterfly standing on the servo horn (stand-in shape)
wing = Polygon([(0, 0), (14, 16), (30, 22), (34, 12), (20, 2), (30, -8), (22, -18), (8, -10)])
bf = extrude(wing.union(affinity.scale(wing, -1, 1, origin=(0, 0))), -1.5, 3).rotate([90, 0, 0])
draw(ax, bf.translate([s.SERVO[0], s.SERVO[1], top_z + 2 * T + 26]), "#f2c14e", 0.9)
ax.set_xlim(0, 290); ax.set_ylim(-70, 215); ax.set_zlim(-20, 120)
ax.set_box_aspect((290, 285, 140), zoom=1.25)
ax.view_init(elev=28, azim=-62); ax.axis("off")
ax.set_title("Flutter shell v1: 11 stacked layers + twisted pen vessel (laser-cut 3 mm acrylic)")

# --- top view ------------------------------------------------------------------------------
ax2 = fig.add_subplot(1, 2, 2)
top, eng = s.layer(s.N - 1)
patch(ax2, s.pebble(), facecolor="#e4ded3", edgecolor="none")
patch(ax2, top, facecolor="#f4f1ea", edgecolor="#c0392b", linewidth=0.6)
for e in eng:
    for p in getattr(e, "geoms", [e]):
        if isinstance(p, Polygon):
            patch(ax2, p, facecolor="#4a6fa5", edgecolor="none", alpha=0.8)
        else:
            xs, ys = p.xy
            ax2.plot(xs, ys, color="#4a6fa5", linewidth=0.6)
patch(ax2, s.petal(0).difference(s.circle(s.PEN, s.BORE_R)), facecolor="#ddd5c8", edgecolor="#c0392b", linewidth=0.5, alpha=0.6)
labels = {"pen vessel": (s.PEN[0], s.PEN[1]), "butterfly\n(servo)": (s.SERVO[0], s.SERVO[1] - 1),
          "touch": (s.TOUCH[0], s.TOUCH[1] - 14), "key": (s.KEY[0], s.KEY[1] - 20),
          "sticky notes": (s.NOTE[0] + 39.5, s.NOTE[1] + 39.5), "screen": ((x0 + x1) / 2, (y0 + y1) / 2),
          "joystick": (s.JOY[0], s.JOY[1] - 20), "yes": (s.GREEN[0], s.GREEN[1] - 13), "no": (s.RED[0], s.RED[1] - 13),
          "NFC: focus / status / bedtime": (160, 42), "Pi vents": (262, 92),
          "USB, Ethernet →": (282, 90), "power ↑": (215, 140)}
for t, (x, y) in labels.items():
    ax2.text(x, y, t, ha="center", va="center", fontsize=8, color="#222")
ax2.set_xlim(-5, 300); ax2.set_ylim(-5, 150); ax2.set_aspect("equal"); ax2.axis("off")
ax2.set_title("top plate (red = cut, blue = engrave); 290 x 145 mm")
fig.tight_layout()
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "preview_shell_v1.png")
fig.savefig(out, dpi=110)
print(out)
