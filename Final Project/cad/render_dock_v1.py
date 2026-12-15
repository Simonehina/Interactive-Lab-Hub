"""Preview: desk base v1 + key lock v1 + Pi dock v1 side by side, plus a cut through the key lock."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from manifold3d import Manifold
import desk_base_v1 as d
import key_lock_v1 as k
import pi_dock_v1 as p


def draw(ax, man, color, alpha=1.0):
    m = man.to_mesh()
    v, f = m.vert_properties[:, :3], m.tri_verts
    ax.add_collection3d(Poly3DCollection(v[f], facecolors=color, alpha=alpha, shade=True, linewidths=0))


KX, KY = d.KEY_C
key = [(k.housing(), "#bdb5a6"), (k.rotor(), "#8c7b62"), (k.disk(), "#8c7b62")]
dock_box, dock_lid = p.dock_box().translate([d.W, 0, 0]), p.dock_lid().translate([d.W, 0, p.BOX_H])

fig = plt.figure(figsize=(17, 7))
ax = fig.add_subplot(1, 2, 1, projection="3d")
draw(ax, d.desk_base(), "#d9d2c5")
for part, c in key:
    draw(ax, part.translate([KX, KY, 0]), c)
draw(ax, dock_box, "#d9d2c5")
draw(ax, dock_lid, "#e6e0d4")
ax.set_xlim(0, 310); ax.set_ylim(0, 135); ax.set_zlim(0, 45)
ax.set_box_aspect((310, 135, 45), zoom=0.9); ax.view_init(elev=50, azim=-60); ax.axis("off")
ax.text(52, 87, 36, "pen holder", ha="center", fontsize=8)
ax.text(142, 87, 36, "notes", ha="center", fontsize=8)
ax.text(170, 22, 44, "key", ha="center", fontsize=8)
ax.text(243, 88, 36, "screen", ha="center", fontsize=8)
ax.text(255, 36, 36, "joystick  green  red", ha="center", fontsize=8)
ax.set_title("desk base + key lock + Pi dock (310 x 135 x 30)")

ax2 = fig.add_subplot(1, 2, 2, projection="3d")
cut = Manifold.cube([60, 30, 60]).translate([-30, 0, -5])
base_cut = (d.desk_base() ^ Manifold.cube([60, 40, 40]).translate([KX - 30, KY, -1])).translate([-KX, -KY, 0])
draw(ax2, base_cut, "#d9d2c5", 0.35)
for part, c in key:
    draw(ax2, part ^ cut, c)
ax2.set_xlim(-25, 25); ax2.set_ylim(-25, 25); ax2.set_zlim(0, 50)
ax2.set_box_aspect((1, 1, 1)); ax2.view_init(elev=8, azim=-90); ax2.axis("off")
ax2.set_title("key lock, cut in half: housing, rotor with key slot, floor disk")
fig.tight_layout()
out = os.path.join(os.path.dirname(__file__), "preview_dock_v1.png")
fig.savefig(out, dpi=100)
print(out)
