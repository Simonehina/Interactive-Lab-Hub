"""Front view of butterfly v2 with the wings open, plus the flat print shapes."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch
import butterfly_v2 as b


def flat(ax, man, dx=0, dy=0, color="#2b2a28", mirror=False):
    verts, codes = [], []
    for poly in man.slice(0.5).to_polygons():
        pts = [((-p[0] if mirror else p[0]) + dx, p[1] + dy) for p in poly]
        verts += pts + [pts[0]]
        codes += [Path.MOVETO] + [Path.LINETO] * (len(pts) - 1) + [Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(verts, codes), facecolor=color, lw=0))


fig, ax = plt.subplots(figsize=(7, 8))
w = b.wing()
flat(ax, w, dx=b.v1.CENTER, dy=b.TOP)                 # right wing, open
flat(ax, w, dx=0, dy=b.TOP, mirror=True)              # left wing, open
flat(ax, b.body(), dx=b.BODY_X, color="#6b5b4b")
ax.add_patch(plt.Rectangle((b.v1.BODY_X0, 0), b.v1.BODY_X1 - b.v1.BODY_X0, b.v1.BODY_TOP, color="#bbbbbb", alpha=0.5))
ax.set_xlim(-60, 80); ax.set_ylim(-5, 125); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("Butterfly v2 - front view, wings open (grey = servo behind the body)")
out = os.path.join(os.path.dirname(__file__), "preview_butterfly_v2.png")
fig.savefig(out, dpi=110, bbox_inches="tight")
print(out)
