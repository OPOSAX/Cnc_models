"""Imagenes de la mesa con luz: costilla acotada, planchas de corte y mesa armada."""
import math, os, pickle, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "trineo_navidad"))
import mesa_luz as M
G = pickle.load(open(os.path.join(HERE, "nc_luz", "_geom.pkl"), "rb"))
g, T, L = G["rib"], G["T"], G["L"]; r = G["d"] / 2

# 1) costilla
fig, ax = plt.subplots(figsize=(13, 5.6), dpi=120)
x, y = g.exterior.xy; ax.fill(x, y, fc="#c8955a", ec="#5a3a1a", lw=1.2)
for i, f in enumerate(T):
    x, y = f.exterior.xy; ax.fill(x, y, fc="w", ec="#1d6b3a", lw=1); c = f.centroid
    ax.text(c.x, c.y - 26, f"T{i + 1}", ha="center", va="top", color="#1d6b3a", fontsize=9, weight="bold")
for i, f in enumerate(L):
    x, y = f.exterior.xy; ax.fill(x, y, fc="w", ec="#c07a10", lw=1); c = f.centroid
    ax.text(c.x, c.y + 18, f"L{i + 1}", ha="center", va="bottom", color="#c07a10", fontsize=9, weight="bold")
for bx in (215, 885): ax.add_patch(plt.Rectangle((bx - 25, M.zsup(bx) - 90 - 12), 50, 10, fc="#222"))
ax.text(215, M.zsup(215) - 90 - 16, "B1", ha="center", va="top", fontsize=8); ax.text(885, M.zsup(885) - 90 - 16, "B2", ha="center", va="top", fontsize=8)
ax.annotate("", (0, -40), (1100, -40), arrowprops=dict(arrowstyle="<->")); ax.text(550, -48, "1100", ha="center", va="top")
ax.annotate("", (-30, 0), (-30, 388), arrowprops=dict(arrowstyle="<->")); ax.text(-38, 194, "388", ha="right", va="center", rotation=90)
ax.set_title("Costilla R02-R21 (18 mm): T = paso travesano 26x26, L = paso cassette LED 22x22 (esquinas con hueso de perro)\n"
             "R01 y R22: mismo perfil, sin L, y T como alojamiento ciego de 5 mm por la cara de adentro. B1/B2: barras bajo la costilla (no se fresan)", fontsize=10)
ax.set_aspect("equal"); ax.set_xlim(-70, 1130); ax.set_ylim(-90, 420); ax.axis("off")
plt.savefig(os.path.join(HERE, "costilla_luz.png"), bbox_inches="tight"); plt.close()

# 2) planchas
fig, axs = plt.subplots(1, 4, figsize=(20, 11), dpi=110)
for i, (ax, sh) in enumerate(zip(axs, G["sheets"]), 1):
    ax.add_patch(plt.Rectangle((0, 0), M.SHEET_X, M.SHEET_Y, fc="#f1e2c6", ec="k", lw=1.5))
    for p in sh:
        x, y = p["outer"].exterior.xy; ax.fill(x, y, fc="#c8955a", ec="k", lw=0.6)
        x, y = p["outer"].buffer(r).exterior.xy; ax.plot(x, y, "r-", lw=0.35)
        for h in p["holes"]: x, y = h.exterior.xy; ax.fill(x, y, fc="w", ec="k", lw=0.3)
        for h in p["pockets"]: x, y = h.exterior.xy; ax.fill(x, y, fc="#6d4520", ec="k", lw=0.3)
        for q in p["tabs"]: ax.plot(q.x, q.y, "s", ms=3, mfc="#1f6fd1", mec="none")
        c = p["outer"].representative_point(); ax.text(c.x, c.y, p["name"], fontsize=9, weight="bold", ha="center", va="center", rotation=90,
                                                         color="w" if p["pockets"] else "k", bbox=dict(fc="#6d4520", ec="none") if p["pockets"] else None)
    ax.plot(0, 0, "ro", ms=8); ax.annotate("CERO", (0, 0), (60, -90), color="r", weight="bold", fontsize=9, arrowprops=dict(arrowstyle="->", color="r"))
    ax.set_title(f"Plancha {i}: {', '.join(p['name'] for p in sh)}", fontsize=10)
    ax.set_xlim(-100, 1320); ax.set_ylim(-160, 2500); ax.set_aspect("equal"); ax.axis("off")
plt.suptitle("Mesa con luz - terciado 18 mm - fresa plana 6 mm  (rojo = recorrido, azul = puentes, cafe oscuro = alojamiento ciego 5 mm en R01/R22)", fontsize=12)
plt.savefig(os.path.join(HERE, "planchas_mesa_luz.png"), bbox_inches="tight"); plt.close()

# 3) armada (oblicua) con luz
fig, ax = plt.subplots(figsize=(13, 7.5), dpi=120)
ax.set_facecolor("#1d1a17"); fig.patch.set_facecolor("#1d1a17")
ang = math.radians(28); k = 0.55
P = lambda x, y, z: (x + z * k * math.cos(ang), y + z * k * math.sin(ang))
ys = [i * M.PITCH + (M.CENTRAL_EXTRA if i >= 11 else 0) for i in range(M.N_RIBS)]
for yy in (606, ):
    pass
# luz en el piso bajo B1/B2 y en los valles
for vx in (275, 825):
    for zz in np.linspace(0, 606, 30):
        cx, cy = P(vx, -2, zz); ax.add_patch(plt.Circle((cx, cy), 55, color="#f0a640", alpha=0.035, lw=0))
for j in reversed(range(M.N_RIBS)):
    z0 = ys[j]
    for zz, col in ((z0 + 18, "#8a5a2e"), (z0, "#b07a45")):
        pts = [P(x, y, zz) for x, y in g.exterior.coords]
        ax.add_patch(MPoly(pts, closed=True, fc=col, ec="#3a2512", lw=0.35))
    if 0 < j < M.N_RIBS - 1:
        for f in L:
            c = f.centroid; cx, cy = P(c.x + 9, c.y - 14, z0 + 22); ax.add_patch(plt.Circle((cx, cy), 9, color="#ffc56b", alpha=0.55, lw=0))
gl = 12; gx0, gx1 = -50, 1150; gz0, gz1 = -22, 628
pts = [P(gx0, 388 + gl, gz0), P(gx1, 388 + gl, gz0), P(gx1, 388 + gl, gz1), P(gx0, 388 + gl, gz1)]
ax.add_patch(MPoly(pts, closed=True, fc="#bfe3de", ec="#7fc0b6", lw=1.2, alpha=0.18))
ax.set_aspect("equal"); ax.autoscale_view(); ax.axis("off")
ax.set_title("Mesa armada (referencia): cuerpo 1100 x 606 x 388 mm, vidrio 1200 x 650 x 10, alto ~400 mm\n"
             "22 costillas de 18 mm, 20 huecos de 9,6 + hueco central de 18 para los cables, 5 travesanos 25x25", color="w", fontsize=11)
plt.savefig(os.path.join(HERE, "mesa_luz_armada.png"), bbox_inches="tight", facecolor=fig.get_facecolor()); plt.close()
