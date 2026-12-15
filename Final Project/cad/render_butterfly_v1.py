"""Preview images of butterfly v1 (open / half / closed)."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import butterfly_v1 as b

COLORS = ["#c9c3b8", "#8fb8c8", "#8fb8c8", "#e8b88a", "#e8b88a"]


def draw(ax, man, color, alpha=1.0):
    m = man.to_mesh()
    v, f = m.vert_properties[:, :3], m.tri_verts
    ax.add_collection3d(Poly3DCollection(v[f], facecolors=color, alpha=alpha, shade=True, linewidths=0))


fig = plt.figure(figsize=(15, 5.2))
for k, deg in enumerate((0, 45, 90)):
    ax = fig.add_subplot(1, 3, k + 1, projection="3d")
    parts, servo = b.assembly(deg)
    draw(ax, servo, "#555555", 0.35)
    for part, c in zip(parts, COLORS):
        draw(ax, part, c)
    ax.set_xlim(-55, 75); ax.set_ylim(-20, 110); ax.set_zlim(0, 130)
    ax.set_box_aspect((1, 1, 1))
    ax.view_init(elev=18, azim=-60)
    ax.set_title(["open (wings on the surface)", "halfway", "closed (wings together)"][k])
    ax.set_xlabel("x"); ax.set_ylabel("y (out of surface)"); ax.set_zlabel("z")
fig.tight_layout()
out = os.path.join(os.path.dirname(__file__), "preview_butterfly_v1.png")
fig.savefig(out, dpi=110)
print(out)
