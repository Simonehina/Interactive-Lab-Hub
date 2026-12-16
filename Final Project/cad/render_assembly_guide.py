"""Illustrated assembly guide for the printed parts, in Chinese and English:
key lock v2 in desk base v1, Pi dock v2, butterfly v2 and how it goes on the dock lid.

    python render_assembly_guide.py      -> ../assembly_guide/{1_key_lock,2_pi_dock,3_butterfly}_{zh,en}.png

Rendered from the real CAD (desk_base_v1, key_lock_v2, pi_dock_v2, butterfly_v2). Electronics, cables and the
butterfly are simple stand-in blocks, drawn only to show where things go.
"""
import os
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from manifold3d import Manifold
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import trimesh

import desk_base_v1 as base
import key_lock_v2 as kl
import pi_dock_v2 as dock
import butterfly_v1 as bv1
import butterfly_v2 as bf

LANG = "zh"


def T(zh, en):
    return zh if LANG == "zh" else en

plt.rcParams["font.sans-serif"] = ["PingFang SC", "Hiragino Sans GB", "Heiti SC", "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False
OUT = os.path.join(os.path.dirname(__file__), "..", "assembly_guide")

PLA = "#e8e2d6"
C_HOUSING, C_DISK, C_ROTOR, C_ROTOR2 = "#f0b46a", "#7fb3e0", "#8fd1b5", "#c9b3e6"
C_PCB_BLUE, C_PCB_GREEN, C_PCB_RED, C_PCB_PURPLE = "#2c3e70", "#2f7d4a", "#b53a33", "#6a4c93"
C_METAL, C_BLACK, C_KEY = "#b8bcc2", "#2b2b2b", "#d4af37"
MAX_EDGE = 5.0
LIGHT = np.array([-0.35, -0.75, 0.6]) / np.linalg.norm([-0.35, -0.75, 0.6])


# ---------- geometry helpers ----------
def cube(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl(d, z0, z1, x=0.0, y=0.0, seg=48):
    return Manifold.cylinder(z1 - z0, d / 2, d / 2, seg).translate([x, y, z0])


def half(m, keep_y_above=0.0):
    """Cut away the front (y < keep_y_above) so the inside shows."""
    return m.trim_by_plane([0, 1, 0], keep_y_above)


def encoder():
    """Stand-in for the Adafruit I2C QT rotary encoder: board, encoder body, bushing, shaft, nut."""
    z = kl.DISK_Z0
    board = cube(-12.7, 12.7, -12.7, 12.7, z - 8.1, z - 6.5)
    body = cube(-6.5, 6.5, -6.5, 6.5, z - 6.5, z)
    bushing = cyl(7.0, z, z + kl.BUSHING_LEN)
    shaft = cyl(6.0, z + kl.BUSHING_LEN, z + kl.SHAFT_LEN)
    return [(board, C_PCB_BLUE), (body, C_METAL), (bushing, C_METAL), (shaft, C_METAL)]


def nut():
    z = kl.DISK_Z0 + kl.DISK_H
    return Manifold.cylinder(2.0, 6.0, 6.0, 6).translate([0, 0, z]) - cyl(7.0, z - 1, z + 3)


def key():
    z0 = kl.SLOT_BOTTOM + 1.0
    blade = cube(-9.5, 9.5, -1.5, 1.5, z0, z0 + 30.0)
    bow = cube(-14.0, 14.0, -1.5, 1.5, z0 + 30.0, z0 + 52.0) - cyl(7, -10, 10).rotate([90, 0, 0]).translate([0, 0, z0 + 44])
    return blade + bow


def move(parts, dx=0.0, dy=0.0, dz=0.0):
    return [(m.translate([dx, dy, dz]), c) for m, c in parts]


# ---------- renderer ----------
def render(ax, parts, elev=20, azim=-62, zoom=1.0, lim=None):
    polys, cols = [], []
    allv = []
    for m, color in parts:
        mesh = m.to_mesh()
        v = np.asarray(mesh.vert_properties)[:, :3]
        f = np.asarray(mesh.tri_verts)
        if len(f) == 0:
            continue
        v, f = trimesh.remesh.subdivide_to_size(v, f, max_edge=MAX_EDGE)   # small faces sort correctly in depth
        tri = v[f]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        shade = 0.55 + 0.45 * np.clip(n @ LIGHT, 0, 1)
        rgb = np.array(matplotlib.colors.to_rgb(color))
        cols.append(np.clip(rgb[None, :] * shade[:, None], 0, 1))
        polys.append(tri)
        allv.append(v)
    polys = np.concatenate(polys)
    cols = np.concatenate(cols)
    ax.add_collection3d(Poly3DCollection(polys, facecolors=cols, edgecolors=cols, linewidths=0.15))
    allv = np.concatenate(allv)
    lo, hi = (allv.min(0), allv.max(0)) if lim is None else (np.array(lim[0]), np.array(lim[1]))
    c, r = (lo + hi) / 2, (hi - lo) / 2 * 1.08 / zoom
    ax.set_xlim(c[0] - r[0], c[0] + r[0]); ax.set_ylim(c[1] - r[1], c[1] + r[1]); ax.set_zlim(c[2] - r[2], c[2] + r[2])
    ax.set_box_aspect(2 * r)
    ax.view_init(elev, azim)
    ax.set_axis_off()


def label(ax, x, y, z, text, color="#222", size=9, **kw):
    ax.text(x, y, z, text, color=color, fontsize=size, ha=kw.pop("ha", "left"), va=kw.pop("va", "center"),
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#999", lw=0.5, alpha=0.92), zorder=100, **kw)


def arrow(ax, p0, p1, color="#d62728"):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0
    ax.quiver(*p0, *d, color=color, lw=2.2, arrow_length_ratio=0.25, zorder=90)


def cable(ax, pts, color="#1f1f1f", lw=2.5):
    pts = np.array(pts, float)
    ax.plot(pts[:, 0], pts[:, 1], pts[:, 2], color=color, lw=lw, zorder=80, solid_capstyle="round")


CAP_W = 70          # English caption width in characters (set per sheet)


def caption(ax, title, body):
    if LANG == "en":
        body = "\n".join(textwrap.fill(line, CAP_W) for line in body.split("\n"))
    ax.set_title(title, fontsize=12, fontweight="bold", loc="left", pad=2)
    ax.text2D(0.0, -0.02, body, transform=ax.transAxes, fontsize=9, va="top", ha="left", wrap=True,
              color="#333", linespacing=1.5)


# ---------- sheet 1: key lock ----------
def sheet_key_lock():
    global CAP_W
    CAP_W = 72
    KX, KY = base.KEY_C
    b = base.desk_base() ^ cube(KX - 34, KX + 30, KY, KY + 40, -1, 40)          # cut-away of the base
    b = b.translate([-KX, -KY, 0])                                             # key hole at the origin
    H, D, R = kl.housing(), kl.disk(), kl.rotor()
    Rd = kl.rotor(6.4, 4.9, mark=True)
    enc = encoder() + [(nut(), C_METAL)]
    lim = ((-34, -20, -14), (30, 40, 95))

    fig = plt.figure(figsize=(16, 11.5))
    fig.suptitle(T("钥匙锁装进桌面底座（key_lock_v2 + desk_base）", "Key lock into the desk base (key_lock_v2 + desk_base)"), fontsize=16, fontweight="bold", x=0.02, ha="left")

    # 0: the parts
    ax = fig.add_subplot(2, 3, 1, projection="3d")
    xs = [-92, -46, -2, 38, 80]
    parts = [(H.translate([xs[0], 0, 0]), C_HOUSING), (D.translate([xs[1], 0, 0]), C_DISK),
             (R.translate([xs[2], 0, 0]), C_ROTOR), (Rd.translate([xs[3], 0, 0]), C_ROTOR2)]
    parts += move(enc, dx=xs[4])
    render(ax, parts, elev=14, azim=-88, lim=((-112, -30, -10), (96, 20, 62)))
    for x, t in zip(xs, T(["外壳", "底板\n圆片", "转子\n没有小点", "转子\n顶上有小点", "编码器\n+ 螺母"],
                           ["housing", "floor\ndisk", "rotor\nno dot", "rotor\ndot on top", "encoder\n+ nut"])):
        label(ax, x, -25, 2, t, ha="center", va="top", size=8.5)
    caption(ax, T("0  认识零件", "0  The parts"),
            T("打印出来是 4 种零件（颜色只是为了区分，实物都是同一种颜色）。\n"
              "两个转子只用一个：先试没有小点的。",
              "Four kinds of printed parts (colours only tell them apart; the real ones are one colour).\n"
              "Use only one rotor: try the one without the dot first."))

    # 1: encoder onto the floor disk
    ax = fig.add_subplot(2, 3, 2, projection="3d")
    parts = [(D, C_DISK)] + move(encoder(), dz=-12) + [(nut().translate([0, 0, 12]), C_METAL)]
    render(ax, parts, elev=16, azim=-62)
    arrow(ax, (-17, -14, -6), (-17, -14, 8)); arrow(ax, (-17, -14, 34), (-17, -14, 20))
    label(ax, 18, 0, kl.DISK_Z0 + 1, T("底板圆片", "floor disk"))
    label(ax, 16, 0, kl.DISK_Z0 - 18, T("编码器板在圆片下面", "encoder board under the disk"))
    label(ax, 10, 0, kl.DISK_Z0 + 16, T("螺母在圆片上面拧紧", "nut tightened on top"))
    caption(ax, T("1  编码器装到底板圆片上", "1  Encoder onto the floor disk"),
            T("编码器的螺纹那截从下往上穿过圆片中间的孔，\n上面套垫圈、拧螺母。螺母拧不上就用热熔胶把板子粘在圆片底下。",
              "Push the encoder's threaded bushing up through the hole in the disk,\n"
              "then washer and nut on top. If the nut can't reach, hot-glue the board under the disk."))

    # 2: housing down into the base
    ax = fig.add_subplot(2, 3, 3, projection="3d")
    parts = [(b, PLA), (half(H).translate([0, 0, 30]), C_HOUSING)]
    render(ax, parts, elev=18, azim=-62, lim=lim)
    arrow(ax, (-26, 0, 78), (-26, 0, 62))
    label(ax, -33, 10, 22, T("桌面底座（切开看里面）", "desk base (cut open to show inside)"))
    label(ax, 6, 22, 40, T("钥匙孔", "key hole"), size=8)
    label(ax, 22, 0, 70, T("外壳", "housing"))
    caption(ax, T("2  外壳从上往下插进底座的钥匙孔", "2  Housing down into the key hole"),
            T("套筒穿进孔里，上面的圆盘卡在底座表面上。\n（图里把零件切掉了前半边，好看清里面。）",
              "The sleeve goes through the hole; the flange rests on top of the base.\n"
              "(The front half of the parts is cut away in the picture so you can see inside.)"))

    # 3: disk + encoder in from below
    ax = fig.add_subplot(2, 3, 4, projection="3d")
    low = [(half(D), C_DISK)] + [(half(m), c) for m, c in enc]
    parts = [(b, PLA), (half(H), C_HOUSING)] + move(low, dz=-22)
    render(ax, parts, elev=12, azim=-62, lim=((-34, -20, -32), (30, 40, 75)))
    arrow(ax, (-22, 0, -28), (-22, 0, -8))
    label(ax, -30, 0, -18, T("圆片 + 编码器", "disk + encoder"), ha="right")
    label(ax, -33, 10, 50, T("底座底面是空的，\n从下面往上推", "the base is open underneath:\npush up from below"))
    cable(ax, [(12.7, 0, -27), (16, 6, -27), (16, 40, -27)])
    label(ax, 18, 40, -34, T("Qwiic 线 → 底面小槽 → 后边", "Qwiic cable → groove underneath → back edge"), size=8)
    caption(ax, T("3  把底座翻过来，从底下把圆片推进套筒", "3  Turn the base over; push the disk into the sleeve from below"),
            T("推到卡住为止；松的话点一点胶。（图里为了看清楚没把底座翻过来。）\n"
              "Qwiic 线插在编码器板上，压进底座底面的小槽，从后边引出去。",
              "Push until it stops; add a drop of glue if loose. (The picture keeps the base upright for clarity.)\n"
              "Plug the Qwiic cable into the encoder board, press it into the groove underneath, out at the back."))

    # 4: rotor down onto the shaft
    ax = fig.add_subplot(2, 3, 5, projection="3d")
    inside = [(half(D), C_DISK)] + [(half(m), c) for m, c in enc]
    parts = [(b, PLA), (half(H), C_HOUSING)] + inside + [(half(R).translate([0, 0, 30]), C_ROTOR)]
    render(ax, parts, elev=18, azim=-62, lim=((-34, -20, -14), (30, 40, 110)))
    arrow(ax, (-24, 0, 100), (-24, 0, 80))
    label(ax, 18, 0, 80, T("转子（没有小点）", "rotor (no dot)"))
    label(ax, 12, 0, kl.DISK_Z0 + 12, T("编码器转轴\n一边是平的", "encoder shaft:\none side is flat"), size=8)
    caption(ax, T("4  回到正面，转子从上往下套到编码器转轴上", "4  Base upright again; rotor down onto the encoder shaft"),
            T("转子里面的孔有一个平面，要对上转轴的平面。\n套不进去就换有小点的转子，它的孔松一点。",
              "The hole in the rotor has a flat side: line it up with the flat on the shaft.\n"
              "If it won't go on, use the rotor with the dot (its hole is a little looser)."))

    # 5: done, key in
    ax = fig.add_subplot(2, 3, 6, projection="3d")
    parts = [(b, PLA), (half(H), C_HOUSING)] + inside + [(half(R), C_ROTOR), (key(), C_KEY)]
    render(ax, parts, elev=18, azim=-62, lim=((-34, -20, -14), (30, 40, 110)))
    label(ax, 16, 0, 95, T("钥匙插到底（3 cm）", "key all the way in (3 cm)"))
    label(ax, -33, 10, 50, T("左右转：咔哒、咔哒", "turn either way: click, click"))
    caption(ax, T("5  完成：插钥匙转一转", "5  Done: insert the key and turn"),
            T("应该有一格一格的咔哒感，能转回来。\n"
              "如果你打的是第一版钥匙锁（转子顶上没有高柱子）：外壳顶上有一圈内沿，\n"
              "转子要在第 3 步之前从底下塞进套筒，再推圆片。",
              "It should click step by step, and turn back the same way.\n"
              "Key lock v1 (no tall tower on the rotor): the housing has a lip at the top,\n"
              "so put the rotor into the sleeve from below before step 3, then push the disk in."))

    fig.subplots_adjust(left=0.01, right=0.99, top=0.93, bottom=0.08, wspace=0.02, hspace=0.32)
    out = os.path.join(OUT, f"1_key_lock_{LANG}.png")
    fig.savefig(out, dpi=110)
    print(out)


# ---------- sheet 2: Pi dock ----------
def pi_parts():
    z = dock.PI_Z0
    p = [(cube(dock.PI_XL, dock.PI_XR, dock.PI_YF, dock.PI_YB, z, z + 1.6), C_PCB_GREEN)]
    for y0, y1, h in ((dock.PI_YF + 2, dock.PI_YF + 18, 13.5), (dock.PI_YF + 20, dock.PI_YF + 35, 16),
                      (dock.PI_YF + 38, dock.PI_YF + 53, 16)):                  # Ethernet + USB, pointing left
        p.append((cube(dock.PI_XL - 3, dock.PI_XL + 18, y0, y1, z + 1.6, z + 1.6 + h), C_METAL))
    x1, y1 = dock.pi_xy(dock.WIN_PX0, dock.WIN_PY0)
    x0, y0 = dock.pi_xy(dock.WIN_PX1, dock.WIN_PY1)
    p.append((cube(x0 - 3, x1 + 3, y0 - 3, y1 + 3, z + 12, z + 13.6), C_BLACK))   # PiTFT board
    p.append((cube(x0, x1, y0, y1, z + 13.6, z + 15), "#4a6fa5"))                 # screen
    ux, _ = dock.pi_xy(dock.USBC_PX, 0)
    p.append((cube(ux - 4.5, ux + 4.5, dock.PI_YB - 7, dock.PI_YB + 0.5, z + 1.6, z + 4.8), C_METAL))
    return p, ux


def phat():
    x0, y0, x1, y1 = dock.PHAT
    return [(cube(x0, x1, y0, y1, dock.FLOOR + 3, dock.FLOOR + 4.6), C_PCB_RED),
            (cube(x0 + 6, x1 - 6, y0 + 4, y0 + 8, dock.FLOOR + 4.6, dock.FLOOR + 7), C_BLACK)]


def under_lid():
    """Button boards and APDS board, glued to the underside of the lid (assembled position)."""
    z = dock.BOX_H
    p = []
    for x, cap in ((dock.GREEN_X, "#3cb371"), (dock.RED_X, "#e04b4b")):
        p.append((cube(x - 12.7, x + 12.7, dock.BTN_Y - 12.7, dock.BTN_Y + 12.7, z - 1.6, z), C_BLACK))
        p.append((cyl(12.0, z - 0.1, z + dock.LID_T + 3.0, x, dock.BTN_Y), cap))
    cx, cy, _, _ = dock.APDS_WIN
    p.append((cube(cx - 12.5, cx + 12.5, cy - 9, cy + 9, z - 1.6, z), C_PCB_PURPLE))
    return p


def butterfly_block():
    """Stand-in for the assembled butterfly: cradle + servo block and two wings, glued to the stand."""
    z = dock.BOX_H + dock.LID_T + dock.FOOT_T
    yb = dock.FOOT_Y1 - dock.PLATE_T
    x = dock.BF_X
    cradle = cube(x - 20, x + 20, yb - 4, yb, z + 2, z + 30) + cube(x - 12, x + 12, yb - 16, yb - 4, z + 6, z + 28)
    wing = Manifold.cylinder(1.8, 1, 1, 48).scale([20, 14, 1]).rotate([90, 0, 0])
    wl = wing.rotate([0, -25, 0]).translate([x - 18, yb - 17, z + 30])
    wr = wing.rotate([0, 25, 0]).translate([x + 18, yb - 17, z + 30])
    return [(cradle, "#9e9e9e"), (wl, "#f4a7c0"), (wr, "#f4a7c0")]


def sheet_dock():
    global CAP_W
    CAP_W = 100
    box, lid, stand = dock.dock_box(), dock.dock_lid().translate([0, 0, dock.BOX_H]), dock.butterfly_stand()
    pi, ux = pi_parts()
    W, D = dock.W, dock.D

    fig = plt.figure(figsize=(16, 12))
    fig.suptitle(T("Pi 盒 + 蝴蝶（pi_dock_v2）", "Pi dock + butterfly (pi_dock_v2)"), fontsize=16, fontweight="bold", x=0.02, ha="left")

    # 1: inside the box
    ax = fig.add_subplot(2, 2, 1, projection="3d")
    parts = [(box, PLA)] + pi + phat()
    render(ax, parts, elev=48, azim=-60)
    label(ax, dock.PI_XR - 30, dock.PI_YF - 8, 30, T("Pi 5（屏幕朝前）", "Pi 5 (screen at the front)"))
    label(ax, 20, 10, 18, T("Servo pHAT\n平放在左前方", "Servo pHAT\nflat, front left"))
    cable(ax, [(ux, dock.PI_YB - 3, 9), (ux, D + 25, 9)], color="#222")
    label(ax, ux - 10, D + 25, 14, T("电源线从后墙\n开口出去", "power cable out\nthrough the back wall"), ha="right")
    cable(ax, [(dock.PI_XL - 3, dock.PI_YF + 45, 12), (25, dock.PI_YF + 45, 8), (19, D + 25, 6)], color="#555")
    label(ax, 2, D + 25, 22, T("摄像头 USB 和钥匙锁的\nQwiic 线从后墙左边开口进来", "camera USB and key-lock Qwiic\ncable in through the back-left opening"), ha="right")
    label(ax, dock.PI_XR - 8, dock.PI_YB - 10, 22, T("四个小柱子\n插进 Pi 的孔", "4 pegs go into\nthe Pi's holes"), size=8)
    caption(ax, T("1  盒子里面：Pi、pHAT、线", "1  Inside the box: Pi, pHAT, cables"),
            T("Pi 放在右后方四个小柱子上，USB-C 电源口朝后墙。\n"
              "pHAT 平放在左前方的底上。先不盖盖子，等测试完再盖。",
              "The Pi sits on the four pegs at the back right, USB-C power port facing the back wall.\n"
              "The pHAT lies on the floor at the front left. Leave the lid off until everything is tested."))

    # 2: underside of the lid (flipped toward you, front edge now at the back)
    ax = fig.add_subplot(2, 2, 2, projection="3d")
    flip = [(m.rotate([180, 0, 0]).translate([0, D, 2 * dock.BOX_H + dock.LID_T]), c) for m, c in [(lid, PLA)] + under_lid()]
    render(ax, flip, elev=50, azim=-60)
    zt = dock.BOX_H + dock.LID_T + 6
    label(ax, dock.GREEN_X - 5, D - dock.BTN_Y, zt, T("绿键板", "green button board"), ha="center")
    label(ax, dock.RED_X + 5, D - dock.BTN_Y, zt, T("红键板", "red button board"), ha="center")
    label(ax, dock.APDS_WIN[0], D - dock.APDS_WIN[1] - 12, zt, T("APDS-9960\n传感器朝窗口", "APDS-9960\nsensor facing the window"), ha="center")
    label(ax, W / 2, D + 6, zt - 4, T("← 盖子原来的前边（翻过来后在远处）", "← the lid's front edge (far side once flipped)"), ha="center", size=8)
    caption(ax, T("2  盖子翻过来，背面粘三块小板", "2  Flip the lid; glue three boards underneath"),
            T("两块按钮板用热熔胶粘在两个圆孔下面，按钮帽从孔里伸出去。\n"
              "APDS-9960 粘在小方窗下面，传感器对着窗口。",
              "Hot-glue the two button boards under the round holes, button caps through the holes.\n"
              "Glue the APDS-9960 under the small square window, sensor facing the window."))

    # 3: stand + butterfly on the lid
    ax = fig.add_subplot(2, 2, 3, projection="3d")
    lifted = [(stand.translate([0, 0, 14]), "#f0b46a")] + move(butterfly_block(), dz=14)
    parts = [(lid ^ cube(-12, 100, 70, D + 1, 0, 100), PLA)] + lifted
    render(ax, parts, elev=22, azim=-58, lim=((-12, 70, dock.BOX_H - 4), (100, D, dock.BOX_H + 75)))
    arrow(ax, (dock.BF_X - 34, dock.FOOT_Y0 + 10, dock.BOX_H + 30), (dock.BF_X - 34, dock.FOOT_Y0 + 10, dock.BOX_H + 10))
    label(ax, dock.BF_X + 34, dock.FOOT_Y0, dock.BOX_H + 18, T("L 形支架：底脚粘进\n盖子上的浅轮廓槽", "L-shaped stand: foot glued\ninto the outline groove on the lid"))
    label(ax, dock.BF_X + 30, dock.FOOT_Y0 - 30, dock.BOX_H + 62, T("装好的蝴蝶（示意）：\n底座背板粘在支架正面", "assembled butterfly (stand-in):\ncradle back plate glued to the stand front"))
    label(ax, dock.APDS_WIN[0] + 8, dock.APDS_WIN[1] - 8, dock.BOX_H + 3, T("APDS 小窗", "APDS window"), size=8)
    label(ax, 9, 116, dock.BOX_H + 3, T("舵机线从这条\n小槽穿进盒子", "servo cable goes\ndown this slot"), ha="right", size=8)
    caption(ax, T("3  蝴蝶装到盖子上", "3  Butterfly onto the lid"),
            T("先粘支架，再把蝴蝶底座的背板粘在支架正面（朝前那面）。\n"
              "舵机线从支架左边的小槽穿下去，插到 pHAT 第 0 通道。",
              "Glue the stand first, then glue the butterfly cradle's back plate to the front of the stand.\n"
              "The servo cable goes down the slot left of the stand, into channel 0 of the pHAT."))

    # 4: everything together
    ax = fig.add_subplot(2, 2, 4, projection="3d")
    off = base.W + 2
    KX, KY = base.KEY_C
    parts = [(base.desk_base(), PLA), (kl.housing().translate([KX, KY, 0]), C_HOUSING),
             (kl.rotor().translate([KX, KY, 0]), C_ROTOR),
             (box.translate([off, 0, 0]), PLA), (lid.translate([off, 0, 0]), PLA),
             (stand.translate([off, 0, 0]), "#f0b46a")] + move(butterfly_block(), dx=off) + move(under_lid(), dx=off)
    render(ax, parts, elev=26, azim=-62)
    label(ax, 60, 0, 40, T("桌面底座", "desk base"))
    label(ax, KX, KY - 10, 75, T("钥匙锁", "key lock"), ha="center")
    label(ax, off + 110, 10, 55, T("Pi 盒（盖子按下去卡住）", "Pi dock (lid presses in)"))
    caption(ax, T("4  完成：Pi 盒靠在底座右边", "4  Done: the Pi dock sits to the right of the base"),
            T("盖子下面有一圈边，对准后往下按就卡住，不用螺丝。\n"
              "钥匙锁的 Qwiic 线从底座后边绕到 Pi 盒后墙左边的开口。",
              "The lid has a rim underneath: line it up and press down, no screws.\n"
              "The key lock's Qwiic cable runs from the back of the base to the dock's back-left opening."))

    fig.subplots_adjust(left=0.01, right=0.99, top=0.94, bottom=0.07, wspace=0.02, hspace=0.22)
    out = os.path.join(OUT, f"2_pi_dock_{LANG}.png")
    fig.savefig(out, dpi=110)
    print(out)


# ---------- sheet 3: butterfly ----------
C_GEAR_A, C_GEAR_B, C_PIN, C_WASHER = "#f0b46a", "#7fb3e0", "#c9b3e6", "#8fd1b5"
C_WING, C_BODY, C_SERVO, C_HORN = "#f4a7c0", "#8a6d55", "#3b6fb6", "#f7f7f7"
SY = bv1.SHAFT_Y


def servo():
    body = (cube(bv1.BODY_X0, bv1.BODY_X1, bv1.BODY_Y0, bv1.BODY_Y1, 0, bv1.BODY_TOP)
            + cube(bv1.EAR_X0, bv1.EAR_X1, bv1.BODY_Y0, bv1.BODY_Y1, bv1.EAR_Z, bv1.EAR_Z + 2.5)
            - cyl(2.0, bv1.EAR_Z - 1, bv1.EAR_Z + 4, bv1.EAR_X0 + 2.0, SY)
            - cyl(2.0, bv1.EAR_Z - 1, bv1.EAR_Z + 4, bv1.EAR_X1 - 2.0, SY))
    shaft = cyl(5.0, bv1.BODY_TOP, bv1.GEAR_A_Z0 - 2.0, 0, SY)
    return [(body, C_SERVO), (shaft, C_HORN)]


def horn():
    """Stand-in for the double-arm horn, trimmed to 17 mm, in its place under gear A."""
    z = bv1.GEAR_A_Z0
    return cyl(7.0, z - 2.0, z + 2.0, 0, SY) + cube(-8.5, 8.5, SY - 2.8, SY + 2.8, z, z + 1.8)


def placed():
    """Every butterfly part in its assembled position (wings open)."""
    w = bf.wing().rotate([90, 0, 0]).translate([0, bf.WING_T / 2, 0])
    return {
        "cradle": bv1.cradle(),
        "gear_a": bv1.gear_a().translate([0, SY, bv1.GEAR_A_Z0]),
        "gear_b": bv1.gear_b().translate([bv1.CENTER, SY, bv1.GEAR_B_Z0]),
        "pin": bv1.pin().translate([bv1.CENTER, SY, 23.0]),
        "wing_l": w.mirror([1, 0, 0]).translate([0, SY, bf.TOP]),
        "wing_r": w.translate([bv1.CENTER, SY, bf.TOP]),
        "body": bf.body().rotate([90, 0, 0]).translate([bf.BODY_X, bf.BODY_Y + bf.STANDOFF + 2.2, 0]),
        "horn": horn(),
    }


def arc(ax, cx, cy, z, r, a0, a1, color="#d62728"):
    t = np.radians(np.linspace(a0, a1, 40))
    x, y = cx + r * np.cos(t), cy + r * np.sin(t)
    ax.plot(x, y, np.full_like(x, z), color=color, lw=2.5, zorder=95)
    d = np.array([x[-1] - x[-2], y[-1] - y[-2]]); d /= np.linalg.norm(d); n = np.array([-d[1], d[0]])
    tip = np.array([x[-1], y[-1]])
    head = np.array([tip, tip - 4 * d + 2.2 * n, tip - 4 * d - 2.2 * n, tip])
    ax.plot(head[:, 0], head[:, 1], np.full(4, z), color=color, lw=2.5, zorder=96)


def sheet_butterfly():
    global CAP_W
    CAP_W = 66
    P = placed()
    sv = servo()
    fig = plt.figure(figsize=(20, 11.5))
    fig.suptitle(T("蝴蝶组装（butterfly_v2）", "Butterfly assembly (butterfly_v2)"), fontsize=16, fontweight="bold",
                 x=0.02, ha="left")
    VIEW = dict(elev=16, azim=62)        # in front of the butterfly, a little to the side

    # 0: the parts, two rows (front view: the viewer stands in front of the butterfly)
    ax = fig.add_subplot(2, 4, 1, projection="3d")
    rows = [[("wing_r", C_WING, T("翅膀", "wing")), ("body", C_BODY, T("身体", "body")),
             ("wing_l", C_WING, T("翅膀", "wing"))],
            [("cradle", PLA, T("底座", "cradle")), ("gear_a", C_GEAR_A, T("齿轮 A\n中间孔小", "gear A\nsmall hole")),
             ("gear_b", C_GEAR_B, T("齿轮 B\n更高", "gear B\ntaller")), ("pin", C_PIN, T("销钉", "pin"))]]
    parts = []
    for r, (row, z0) in enumerate(zip(rows, (60, 0))):
        cur = 0.0
        for key_, color, text in row:
            m = P[key_]
            b = m.bounding_box()
            m = m.translate([-cur - b[3], -(b[1] + b[4]) / 2, z0 - b[2]])     # +x is to the viewer's left
            parts.append((m, color))
            label(ax, -cur - (b[3] - b[0]) / 2, 0, z0 - 3, text, ha="center", va="top", size=8)
            cur += b[3] - b[0] + (10 if r else 4)
    for i, t in enumerate((1.0, 1.0, 2.0, 2.0)):              # four washers, 2 x 2
        parts.append((bv1.washer(t).rotate([90, 0, 0]).translate([-cur - 5 - (i % 2) * 11, 0, 5 + (i // 2) * 11]), C_WASHER))
    label(ax, -cur - 10, 0, -3, T("4 个垫片", "4 washers"), ha="center", va="top", size=8)
    render(ax, parts, elev=6, azim=90)
    caption(ax, T("0  认识零件", "0  The parts"),
            T("打印出来 11 个零件：底座、齿轮 A/B、销钉、4 个垫片、2 片翅膀、身体。\n不是打印的：舵机、舵机附带的舵盘和螺丝。\n"
              "两片翅膀一模一样，翻个面就是另一边的。",
              "11 printed parts: cradle, gears A and B, pin, 4 washers, 2 wings, body.\nNot printed: the servo, its horn and screws.\n"
              "The two wings are the same shape: flip one over and it fits the other side."))

    # 1: check the turning direction
    ax = fig.add_subplot(2, 4, 2, projection="3d")
    render(ax, sv + [(cyl(7.0, bv1.GEAR_A_Z0 - 2.0, bv1.GEAR_A_Z0 + 2.0, 0, SY)
                      + cube(-8.5, 8.5, SY - 2.8, SY + 2.8, bv1.GEAR_A_Z0, bv1.GEAR_A_Z0 + 1.8), C_HORN)],
           elev=80, azim=-90, lim=((-25, -15, 0), (30, 30, 35)))
    arc(ax, 0, SY, bv1.GEAR_A_Z0 + 3, 14, 170, 20)
    label(ax, 0, SY + 18, 34, T("从上往下看：张开 → 合上\n要顺时针转", "seen from above, open → closed\nmust turn CLOCKWISE"), ha="center")
    caption(ax, T("1  先确认舵机转向（只装舵盘）", "1  Check the turning direction first (horn only)"),
            T("舵机插 pHAT 第 0 通道，先停掉 Flutter，在 Pi 上运行\n~/venv/bin/python ~/flutter/wing_test.py sweep\n"
              "转反了：把 hardware.py 里的 WING_OPEN 和 WING_CLOSED 对调。",
              "Servo on pHAT channel 0, Flutter stopped. On the Pi run\n~/venv/bin/python ~/flutter/wing_test.py sweep\n"
              "Wrong way: swap WING_OPEN and WING_CLOSED in hardware.py."))

    # 2: horn into gear A
    ax = fig.add_subplot(2, 4, 3, projection="3d")
    ga = bv1.gear_a().rotate([180, 0, 0])                       # upside down: the pocket faces up
    hn = (cyl(7.0, 0, 4.0) + cube(-8.5, 8.5, -2.8, 2.8, 0, 1.8)).rotate([180, 0, 0]).translate([0, 0, 14])
    render(ax, [(ga, C_GEAR_A), (hn, C_HORN)], elev=38, azim=-70)
    arrow(ax, (16, 0, 20), (16, 0, 6))
    label(ax, -16, 0, -14, T("插翅膀的口：朝远离齿轮 B 的方向", "wing socket points AWAY from gear B"), ha="center")
    label(ax, 10, 6, 18, T("舵盘剪到 17 mm", "horn trimmed to 17 mm"))
    caption(ax, T("2  舵盘粘进齿轮 A 底下的凹槽", "2  Glue the horn into the pocket under gear A"),
            T("先运行 wing_test.py open，让舵机停在“张开”。\n齿轮 A 翻过来就能看到放舵盘的凹槽。\n粘好后套回舵机上时，插翅膀的口要朝外（不朝齿轮 B）。",
              "Run wing_test.py open first, so the servo holds the open angle.\nTurn gear A over to see the pocket for the horn.\n"
              "When it goes back on the servo, its wing socket points outward, away from gear B."))

    # 3: servo into the cradle
    ax = fig.add_subplot(2, 4, 4, projection="3d")
    screw = cyl(2.0, bv1.EAR_Z + 4, bv1.EAR_Z + 14, bv1.EAR_X0 + 2.0, SY + 30)
    render(ax, [(P["cradle"], PLA), (screw, C_METAL)] + move(sv, dy=30), **VIEW, lim=((-16, -2, 0), (36, 56, 36)))
    arrow(ax, (4, 58, 30), (4, 40, 30))
    label(ax, bv1.EAR_X0 - 2, SY + 30, bv1.EAR_Z + 18, T("螺丝拧在靠转轴\n那一边的耳朵", "screw in the ear\nnext to the shaft"), ha="left", size=8)
    label(ax, 30, 4, 32, T("横梁", "bridge"), ha="right", size=8)
    caption(ax, T("3  舵机从前面推进底座", "3  Slide the servo into the cradle from the front"),
            T("舵机两边的耳朵搭在两根柱子上，从前面、横梁下面推进去。\n用舵机附带的螺丝拧住靠转轴那一边的耳朵。",
              "The ears rest on the two pillars; the servo slides in from the front, under the bridge.\n"
              "Screw down the ear next to the shaft with a servo screw."))

    # 4: gear A on the shaft, pin, washers, gear B
    ax = fig.add_subplot(2, 4, 5, projection="3d")
    parts = [(P["cradle"], PLA)] + sv + [(P["gear_a"].translate([0, 0, 14]), C_GEAR_A), (P["horn"].translate([0, 0, 14]), C_HORN),
             (P["pin"].translate([0, 0, -14]), C_PIN),
             (bv1.washer(1.0).translate([bv1.CENTER, SY, 27.0 + 8]), C_WASHER),
             (P["gear_b"].translate([0, 0, 18]), C_GEAR_B)]
    render(ax, parts, **VIEW, lim=((-30, -2, 0), (50, 30, 64)))
    arrow(ax, (-12, SY + 10, 62), (-12, SY + 10, 48)); arrow(ax, (bv1.CENTER + 9, SY + 10, 2), (bv1.CENTER + 9, SY + 10, 16))
    label(ax, -14, SY + 10, 58, T("齿轮 A + 舵盘套上转轴，\n从小孔拧舵盘螺丝", "gear A + horn onto the shaft;\nhorn screw through the small hole"), ha="left", size=8)
    label(ax, bv1.CENTER + 12, SY + 10, 4, T("销钉从下面\n粘进横梁的孔", "pin glued up into\nthe bridge hole"), ha="right", size=8)
    label(ax, bv1.CENTER + 12, SY + 10, 46, T("垫片 → 齿轮 B\n（口朝外）", "washers → gear B\n(socket points outward)"), ha="right", size=8)
    caption(ax, T("4  装齿轮", "4  Gears"),
            T("销钉上套垫片，直到齿轮 B 的齿和齿轮 A 一样高，再放齿轮 B。\n两个齿轮的齿要咬合；一边转，另一边反着转。",
              "Add washers on the pin until gear B's teeth sit level with gear A's, then gear B.\nThe teeth mesh, so the two gears turn opposite ways."))

    # 5: wings
    ax = fig.add_subplot(2, 4, 6, projection="3d")
    base_ = [(P["cradle"], PLA)] + sv + [(P["gear_a"], C_GEAR_A), (P["horn"], C_HORN), (P["pin"], C_PIN), (P["gear_b"], C_GEAR_B)]
    render(ax, base_ + [(P["wing_l"].translate([0, 0, 22]), C_WING), (P["wing_r"].translate([0, 0, 22]), C_WING)],
           **VIEW, lim=((-62, -2, 0), (82, 30, 150)))
    arrow(ax, (-6, SY, 70), (-6, SY, 52)); arrow(ax, (bv1.CENTER + 6, SY, 70), (bv1.CENTER + 6, SY, 52))
    label(ax, -50, SY, 140, T("翅膀 → 齿轮 A", "wing → gear A"), size=8)
    label(ax, 66, SY, 140, T("翅膀 → 齿轮 B", "wing → gear B"), size=8)
    caption(ax, T("5  翅膀插进齿轮上的口", "5  Wings into the gear sockets"),
            T("翅膀下面的小片插进口里，点胶固定。翅膀往外长、不朝身体。\n（两片翅膀一样，翻个面就能用在另一边。）",
              "Push each wing's tab into its socket and glue it; the wings curve outward.\n(Both wings are the same: flip one over for the other side.)"))

    # 6: body
    ax = fig.add_subplot(2, 4, 7, projection="3d")
    render(ax, base_ + [(P["wing_l"], C_WING), (P["wing_r"], C_WING), (P["body"].translate([0, 26, 0]), C_BODY)],
           **VIEW, lim=((-62, -2, 0), (82, 62, 130)))
    arrow(ax, (bf.BODY_X - 14, 58, 30), (bf.BODY_X - 14, 38, 30))
    label(ax, bf.BODY_X + 18, 48, 40, T("身体背后的胶垫\n粘在舵机正面", "glue pad on the back\nof the body → servo front"), size=8)
    caption(ax, T("6  身体粘在舵机正面", "6  Body onto the servo front"),
            T("身体放在两片翅膀中间，用热熔胶粘住背后的胶垫。", "Centre it between the two wings and hot-glue its pad."))

    # 7: done
    ax = fig.add_subplot(2, 4, 8, projection="3d")
    render(ax, base_ + [(P["wing_l"], C_WING), (P["wing_r"], C_WING), (P["body"], C_BODY)],
           **VIEW, lim=((-62, -2, 0), (82, 30, 130)))
    label(ax, 10, 0, -6, T("背板：粘到 Pi 盒上的 L 形支架", "back plate: glue to the L-stand on the Pi dock"), ha="center", va="top", size=8)
    caption(ax, T("7  完成", "7  Done"),
            T("再跑一次 sweep：两片翅膀一起开合、互不碰到。\n然后按“Pi 盒”图第 3 步粘到盖子上的支架。翅膀可以蒙一层薄纱（可选）。",
              "Run sweep again: both wings open and close together without touching.\n"
              "Then glue it to the stand on the dock lid (Pi dock sheet, step 3). Covering the wings with silk is optional."))

    fig.subplots_adjust(left=0.01, right=0.99, top=0.93, bottom=0.1, wspace=0.02, hspace=0.34)
    out = os.path.join(OUT, f"3_butterfly_{LANG}.png")
    fig.savefig(out, dpi=110)
    print(out)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for lang in ("zh", "en"):
        LANG = lang
        sheet_key_lock()
        sheet_dock()
        sheet_butterfly()
