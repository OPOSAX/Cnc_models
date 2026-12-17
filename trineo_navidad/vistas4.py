"""Imagenes del trineo 4 (img4/): lateral tallado (vista de afuera), planchas con trayectorias y tamano con persona."""
import os, re, pickle
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Circle, Polygon as MP
import cad

HERE = cad.HERE
G = pickle.load(open(os.path.join(HERE, "nc4", "_geom.pkl"), "rb"))
r = G["d"] / 2; OUT = os.path.join(HERE, "img4"); os.makedirs(OUT, exist_ok=True)
WOOD, LINE, LED = "#e3bf86", "#7a4a1e", "#ffb000"


def lateral(ax, L, dx=0.0, label=True):
    sh = lambda g: [(x + dx, y) for x, y in g.coords]
    ax.add_patch(MP(sh(L["outer"].exterior), fc=WOOD, ec="#5a3b1a", lw=1.2))
    for h in L["holes"]: ax.add_patch(MP(sh(h.exterior), fc="white", ec="#5a3b1a", lw=.8))
    lw = 12.7 * 72 / 25.4 * ax.figure.get_size_inches()[0] / (ax.get_xlim()[1] - ax.get_xlim()[0]) * 25.4
    for _, ls in L["decor"]:
        for l in ls: ax.plot(*zip(*sh(l)), color=LINE, lw=lw, solid_capstyle="round", solid_joinstyle="round")
    for l in L["grooves"]: ax.plot(*zip(*sh(l)), color=LED, lw=lw, solid_capstyle="round")


# 1) lateral L01 visto de afuera
fig, ax = plt.subplots(figsize=(20, 10.5), dpi=90)
ax.set_xlim(-40, 2430); ax.set_ylim(-60, 1220); ax.set_aspect("equal")
lateral(ax, G["pieces"]["L01"])
for n, g in G["pieces"]["L01"]["slots"]: ax.add_patch(MP(list(g.exterior.coords), fc="#333", ec="none"))
ax.set_title("Lateral L01 visto de afuera: 2390 x 1170 mm.  Cafe = lineas talladas 3 mm,  amarillo = canal del LED 12.7 x 7 mm,  negro = ranuras del piso", fontsize=13)
ax.grid(lw=.3); fig.tight_layout(); fig.savefig(os.path.join(OUT, "L01_lateral.png"), facecolor="white"); plt.close(fig)


# 2) planchas con trayectorias
def moves(path):
    p = {"X": None, "Y": None, "Z": None}; g = None; cut, zc = [], []
    for l in open(path).read().splitlines():
        m = re.match(r"G([01])(?!\d)", l)
        if m: g = m.group(1)
        q = dict(p)
        for kk in "XYZ":
            mm = re.search(kk + r"(-?[\d.]+)", l)
            if mm: q[kk] = float(mm.group(1))
        if None not in p.values() and None not in q.values() and (q["X"], q["Y"]) != (p["X"], p["Y"]) and g == "1":
            cut.append([(p["X"], p["Y"]), (q["X"], q["Y"])]); zc.append(min(p["Z"], q["Z"]))
        p = q
    return cut, zc


for i, sh in enumerate(G["sheets"]):
    fig, ax = plt.subplots(figsize=(8, 14), dpi=110)
    ax.add_patch(plt.Rectangle((0, 0), *cad.SHEET_NC, fc="#f3e6cf", ec="k"))
    ax.add_patch(plt.Rectangle((10, 10), cad.SHEET_NC[0] - 20, cad.SHEET_NC[1] - 20, fc="none", ec="r", ls="--", lw=.8))
    for pc in sh:
        ax.fill(*pc["outer"].exterior.xy, color="#e7d1a5", ec="#1f4e79", lw=.5)
        c = pc["outer"].centroid; ax.text(c.x, c.y, pc["name"], ha="center", va="center", fontsize=12, weight="bold", color="#1f4e79")
    cut, zc = moves(os.path.join(HERE, G["ncdir"], f"{G['prefix']}_plancha{i + 1}_{G['tag']}.nc"))
    ax.add_collection(LineCollection(cut, array=np.array(zc), cmap="viridis", lw=.25))
    ax.plot(0, 0, "r+", ms=16, mew=2); ax.annotate("X0 Y0", (0, 0), (15, -50), color="r")
    ax.set_xlim(-60, cad.SHEET_NC[0] + 40); ax.set_ylim(-80, cad.SHEET_NC[1] + 40); ax.set_aspect("equal")
    ax.set_title(f"Plancha {i + 1}: {', '.join(p['name'] for p in sh)}\nX0 Y0 = esquina inferior izquierda; rojo = 1 cm libre para clavos")
    fig.tight_layout(); fig.savefig(os.path.join(OUT, f"plancha{i + 1}.png"), facecolor="white"); plt.close(fig)


# 3) tamano con persona
def person(ax, x0, h=1700, c="#335"):
    s = h / 1700
    ax.add_patch(Circle((x0, 1580 * s), 110 * s, fc=c))
    ax.add_patch(MP([(x0 - 200 * s, 1450 * s), (x0 + 200 * s, 1450 * s), (x0 + 170 * s, 850 * s), (x0 + 120 * s, 0), (x0 + 30 * s, 0),
                     (x0, 800 * s), (x0 - 30 * s, 0), (x0 - 120 * s, 0), (x0 - 170 * s, 850 * s)], fc=c))
    ax.text(x0, -60, "persona 1.70 m", ha="center", va="top", fontsize=11, color=c)


fig, ax = plt.subplots(figsize=(18, 8.5), dpi=90)
ax.set_xlim(-100, 3000); ax.set_ylim(-150, 1800); ax.set_aspect("equal"); ax.axis("off")
lateral(ax, G["pieces"]["L01"])
person(ax, 2700)
ax.plot([-100, 3000], [0, 0], color="#777", lw=1)
ax.annotate("", (0, -100), (2390, -100), arrowprops=dict(arrowstyle="<->"))
ax.text(1195, -100, "largo 2390 mm", ha="center", va="center", fontsize=12, bbox=dict(fc="white", ec="none"))
ax.annotate("", (-60, 0), (-60, 1170), arrowprops=dict(arrowstyle="<->"))
ax.text(-60, 585, "alto 1170 mm", ha="center", va="center", rotation=90, fontsize=12, bbox=dict(fc="white", ec="none"))
ax.text(1195, 1300, "ancho del trineo 1150 mm", ha="center", fontsize=13)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "tamano.png"), facecolor="white"); plt.close(fig)
print("ok")
