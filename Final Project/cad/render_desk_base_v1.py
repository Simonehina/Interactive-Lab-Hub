"""Preview image of desk base v1, with a pen holder and the butterfly sketched in for scale."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import desk_base_v1 as d


def draw(ax, man, color, alpha=1.0):
    m = man.to_mesh()
    v, f = m.vert_properties[:, :3], m.tri_verts
    ax.add_collection3d(Poly3DCollection(v[f], facecolors=color, alpha=alpha, shade=True, linewidths=0))


fig = plt.figure(figsize=(13, 6))
for k, (elev, azim) in enumerate(((55, -65), (25, -120))):
    ax = fig.add_subplot(1, 2, k + 1, projection="3d")
    draw(ax, d.desk_base(), "#d9d2c5")
    ax.set_xlim(0, 200); ax.set_ylim(-30, 170); ax.set_zlim(-60, 140)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elev=elev, azim=azim); ax.axis("off")
ax0 = fig.axes[0]
ax0.text(52, 87, 34, "pen-holder seat", ha="center", fontsize=9)
ax0.text(142, 87, 34, "sticky notes", ha="center", fontsize=9)
ax0.text(74, 22, 34, "groove", ha="center", fontsize=9)
ax0.text(170, 22, 34, "key", ha="center", fontsize=9)
fig.suptitle("Desk base v1 - 200 x 135 x 30 mm")
fig.tight_layout()
out = os.path.join(os.path.dirname(__file__), "preview_desk_base_v1.png")
fig.savefig(out, dpi=100)
print(out)
