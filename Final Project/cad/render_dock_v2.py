"""Layout drawing for pi_dock_v2: top view + back view -> preview_dock_v2.png"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Polygon
import pi_dock_v2 as d

fig, (ax, bx) = plt.subplots(2, 1, figsize=(10, 12.5), gridspec_kw={"height_ratios": [135, 70]})


def rect(a, x0, y0, x1, y1, fc="none", ec="k", lw=1.0, ls="-", r=0.0, label=None, fs=8, color="k", alpha=1.0, z=1):
    p = FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle=f"round,pad=0,rounding_size={r}",
                       fc=fc, ec=ec, lw=lw, ls=ls, alpha=alpha, zorder=z)
    a.add_patch(p)
    if label:
        a.text((x0 + x1) / 2, (y0 + y1) / 2, label, ha="center", va="center", fontsize=fs, color=color, zorder=z + 5)


# ---------- top view
W, D = d.W, d.D
rect(ax, 0, 0, W, D, r=d.CORNER, lw=2)
rect(ax, d.WALL, d.WALL, W - d.WALL, D - d.WALL, r=d.CORNER - d.WALL, lw=0.8, ec="0.5")
# Pi envelope + board
ex0 = d.PI_XR + 4 - d.ENV_L
rect(ax, ex0, D - d.WALL - d.ENV_W, d.PI_XR + 4, D - d.WALL, fc="#e8f1e4", ec="#4a7a3a", ls="--", lw=0.8)
rect(ax, d.PI_XL, d.PI_YF, d.PI_XR, d.PI_YB, fc="#cfe3c6", ec="#2f5f22", r=3, lw=1.2)
ax.text(d.PI_XL + 2, d.PI_YB - 4, "Pi 5 (85 x 56)\ndashed: your 100 x 67 measurement", fontsize=7, va="top", color="#2f5f22")
for px, py in d.HOLES:
    ax.add_patch(Circle(d.pi_xy(px, py), 1.4, fc="w", ec="#2f5f22", zorder=3))
# ports
ux, _ = d.pi_xy(d.USBC_PX, 0)
rect(ax, ux - 4.5, d.PI_YB - 7, ux + 4.5, d.PI_YB + 1, fc="#2f5f22", ec="none", z=3)
rect(ax, d.PI_XL - 3, d.PI_YF + 4, d.PI_XL + 14, d.PI_YB - 4, fc="#9cbf8e", ec="#2f5f22", z=2, label="USB\n+ LAN", fs=6)
# screen window
x1, y1 = d.pi_xy(d.WIN_PX0, d.WIN_PY0)
x0, y0 = d.pi_xy(d.WIN_PX1, d.WIN_PY1)
rect(ax, x0, y0, x1, y1, fc="#3b5b8c", ec="k", r=2, label="screen\nwindow", color="w", z=4)
# vents
for i in range(5):
    x = d.PI_XL + 4 + i * 6.5
    rect(ax, x, d.PI_YF + 6, x + 3, d.PI_YF + 6 + d.PI_W - 14, fc="0.3", ec="none", r=1.5, z=4)
# camera plug zone
rect(ax, d.WALL + 2, d.PI_YF + 18, d.PI_XL - 4, d.PI_YF + 30, fc="#f3e1c4", ec="#a0702a", ls=":", z=2,
     label="camera USB plug", fs=6.5, color="#7a5018")
ax.annotate("", xy=(19, D + 6), xytext=(19, d.PI_YF + 22), arrowprops=dict(arrowstyle="->", color="#a0702a", lw=1))
# buttons
for name, x, c in (("green", d.GREEN_X, "#3c9a4a"), ("red", d.RED_X, "#c8463a")):
    rect(ax, x - 20, d.BTN_Y - 20, x + 20, d.BTN_Y + 20, ec=c, ls="--", lw=0.8, label=None)
    ax.add_patch(Circle((x, d.BTN_Y), d.BTN_HOLE / 2, fc=c, ec="k", zorder=4))
    ax.text(x, d.BTN_Y - 15, f"{name} button\n40 x 40 cell", ha="center", fontsize=6.5, color=c)
# pHAT
rect(ax, *d.PHAT[:1], d.PHAT[1], d.PHAT[2], d.PHAT[3], fc="#f6c9c4", ec="#b03a2e", label="Servo pHAT\n(on the floor)", fs=7, z=2)
# APDS board + window
b = d.APDS_BOARD
rect(ax, b[0], b[1], b[2], b[3], fc="#e5e5e5", ec="0.4", ls=":", z=2)
cx, cy, w, h = d.APDS_WIN
rect(ax, cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, fc="#555", ec="k", r=2, z=4)
ax.text(cx, b[1] - 2.5, "APDS-9960 window", ha="center", va="top", fontsize=6.5)
# stand foot + servo slot
rect(ax, d.BF_X - d.STAND_W / 2, d.FOOT_Y0, d.BF_X + d.STAND_W / 2, d.FOOT_Y1, fc="#f2d36b", ec="#8a6d00", z=5,
     label="butterfly stand", fs=7)
x0, y0, x1, y1 = d.SERVO_SLOT
rect(ax, x0, y0, x1, y1, fc="#555", ec="k", r=2, z=4)
ax.text(x1 + 1, y0 - 2, "servo\ncable", fontsize=6, va="top")
# wall openings
ax.annotate("power (USB-C)", xy=(ux, D + 1), xytext=(ux, D + 9), ha="center", fontsize=7.5,
            arrowprops=dict(arrowstyle="<-", lw=1.2))
ax.text(19, D + 8, "camera + key cable", ha="center", fontsize=7.5, color="#7a5018")
ax.text(-3, D - 25, "key cable\n(to base)", ha="right", va="center", fontsize=7)
ax.text(W / 2, -7, "FRONT (you sit here)", ha="center", fontsize=9, weight="bold")
ax.set_xlim(-28, W + 10); ax.set_ylim(-12, D + 14)
ax.set_aspect("equal"); ax.axis("off")
ax.set_title(f"Pi dock v2: top view, outside {W:.0f} x {D:.0f} x {d.H:.0f} mm (engineering draft)", fontsize=10)

# ---------- back view (looking at the back wall from behind: x is mirrored)
def mx(x):
    return W - x
rect(bx, 0, 0, W, d.BOX_H, lw=1.5)
rect(bx, 0, d.BOX_H, W, d.H, fc="0.9", lw=1.2)
ax2 = bx
# stand + butterfly outline
s0, s1 = mx(d.BF_X + d.STAND_W / 2), mx(d.BF_X - d.STAND_W / 2)
rect(bx, s0, d.H - 0.6, s1, d.H - 0.6 + d.FOOT_T + d.PLATE_H, fc="#f2d36b", ec="#8a6d00", label="stand", fs=7)
c = mx(d.BF_X)
bx.add_patch(Polygon([(c, d.H + 33), (c + 58, d.H + 33 + 50), (c + 40, d.H + 33 + 74), (c, d.H + 45),
                      (c - 40, d.H + 33 + 74), (c - 58, d.H + 33 + 50)], closed=True, fc="#f7b9d3", ec="#b0407a",
                     alpha=0.6, ls="--"))
bx.text(c, d.H + 70, "butterfly wings\n(about 116 wide,\nreach ~110 above lid)", ha="center", fontsize=6.5, color="#8a2c5c")
# openings
def gable(x0, x1, z0, z1, **kw):
    w = x1 - x0
    bx.add_patch(Polygon([(x0, z0), (x1, z0), (x1, z1), (x0 + w / 2, z1 + w / 2), (x0, z1)], closed=True, **kw))
gable(mx(ux + 9), mx(ux - 9), d.PI_Z0 - 1.5, d.PI_Z0 + 8, fc="w", ec="k")
bx.text(mx(ux), d.PI_Z0 + 22, "power", ha="center", fontsize=7)
gable(mx(30), mx(8), d.FLOOR, d.FLOOR + 11, fc="w", ec="k")
bx.text(mx(19), d.FLOOR + 26, "camera +\nkey cable", ha="center", fontsize=7)
bx.text(W / 2, -6, "BACK VIEW (seen from behind)", ha="center", fontsize=9, weight="bold")
bx.set_xlim(-28, W + 10); bx.set_ylim(-10, d.H + 112)
bx.set_aspect("equal"); bx.axis("off")
fig.tight_layout()
fig.savefig("preview_dock_v2.png", dpi=110)
print("wrote preview_dock_v2.png")
