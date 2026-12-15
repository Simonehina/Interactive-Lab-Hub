"""Flat view of the wing skeletons and the gear pair, as they sit on the print bed."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch
import butterfly_v1 as b


def outline(ax, man, dx=0, dy=0, color="#c87a3a"):
    """Filled slice with real holes (one compound path)."""
    verts, codes = [], []
    for poly in man.slice(0.5).to_polygons():
        pts = [(p[0] + dx, p[1] + dy) for p in poly]
        verts += pts + [pts[0]]
        codes += [Path.MOVETO] + [Path.LINETO] * (len(pts) - 1) + [Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(verts, codes), facecolor=color, lw=0))
    ax.autoscale_view()


fig, ax = plt.subplots(figsize=(10, 6))
w = b.wing()
outline(ax, w.mirror([1, 0, 0]), dx=-2)
outline(ax, w, dx=22)
outline(ax, b.gear_a(), dx=-30, dy=-25, color="#5f97ad")
outline(ax, b.gear_b(), dx=-2, dy=-25, color="#5f97ad")
ax.text(-34, -42, "gear A (on the horn)", ha="center", fontsize=9)
ax.text(4, -42, "gear B (on the pin)", ha="center", fontsize=9)
ax.text(-25, 66, "left wing", fontsize=10)
ax.text(45, 66, "right wing", fontsize=10)
ax.set_xlim(-60, 75); ax.set_ylim(-48, 75); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("Butterfly v1 - wing skeletons (cover with silk) and the gear pair")
out = os.path.join(os.path.dirname(__file__), "preview_wings_v1.png")
fig.savefig(out, dpi=110, bbox_inches="tight")
print(out)
