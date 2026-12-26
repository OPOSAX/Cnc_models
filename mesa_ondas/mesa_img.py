"""Imagenes de la mesa de ondas: planchas (corte) y vista de la mesa armada."""
import math, os, pickle, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "trineo_navidad"))
import mesa
G = pickle.load(open(os.path.join(HERE, "nc", "_geom.pkl"), "rb"))
t, d, n = G["t"], G["d"], G["n"]; r = d / 2
C = __import__("cad4"); mesa_tabs = lambda p: mesa.tabs_rib(p) if p["kind"] == "COSTILLA" else mesa.tabs_disc(p)
fig, axs = plt.subplots(1, len(G["sheets"]), figsize=(6.5 * len(G["sheets"]), 12.5), dpi=120)
for i, (ax, sh) in enumerate(zip(np.atleast_1d(axs), G["sheets"]), 1):
    ax.add_patch(plt.Rectangle((0, 0), mesa.SHEET_X, mesa.SHEET_Y, fc="#f1e2c6", ec="k", lw=1.5))
    for p in sh:
        g = p["outer"]; x, y = g.exterior.xy
        ax.fill(x, y, fc="#c8955a" if p["kind"] == "COSTILLA" else "#8fb4d9", ec="k", lw=0.6)
        x, y = g.buffer(r).exterior.xy; ax.plot(x, y, "r-", lw=0.35)
        for h in p["holes"]: x, y = h.exterior.xy; ax.fill(x, y, fc="w", ec="k", lw=0.3)
        for q in mesa_tabs(p): ax.plot(q.x, q.y, "s", ms=2.5, mfc="#1f6fd1", mec="none")
        if p["kind"] == "COSTILLA":
            c = g.representative_point(); ax.text(c.x, c.y, p["name"], fontsize=7, weight="bold", ha="center", va="center", rotation=90)
    ne = sum(p["kind"] == "ESP" for p in sh); nc_ = sum(p["kind"] == "COSTILLA" for p in sh)
    ax.plot(0, 0, "ro", ms=8); ax.annotate("CERO", (0, 0), (60, -90), color="r", weight="bold", fontsize=9, arrowprops=dict(arrowstyle="->", color="r"))
    ax.set_title(f"Plancha {i}: {nc_} costillas" + (f" + {ne} espaciadores (azul)" if ne else ""), fontsize=11)
    ax.set_xlim(-100, 1320); ax.set_ylim(-160, 2500); ax.set_aspect("equal"); ax.axis("off")
plt.suptitle(f"Mesa de ondas - terciado {t:g} mm - fresa plana {d:g} mm (rojo = recorrido, azul = puentes)", fontsize=12)
plt.savefig(os.path.join(HERE, "planchas_mesa.png"), bbox_inches="tight"); plt.close()

# vista armada (proyeccion oblicua)
rib = G["rib"]; x0, y0, x1, y1 = rib.bounds
W = n * t + (n - 1) * t
fig, ax = plt.subplots(figsize=(12, 7), dpi=120)
ang = math.radians(28); k = 0.55
P = lambda x, y, z: (x + z * k * math.cos(ang), y + z * k * math.sin(ang))
for j in reversed(range(n)):
    z = j * 2 * t
    for zz, col in ((z + t, "#a7743f"), (z, "#c8955a")):
        pts = [P(x, y, zz) for x, y in rib.exterior.coords]
        ax.add_patch(MPoly(pts, closed=True, fc=col, ec="#5a3a1a", lw=0.4))
gl = 10; gx0, gx1 = (x0 + x1) / 2 - 600, (x0 + x1) / 2 + 600; gz0, gz1 = W / 2 - 350, W / 2 + 350
for yy, a_ in ((y1 + gl, 0.25), ):
    pts = [P(gx0, yy, gz0), P(gx1, yy, gz0), P(gx1, yy, gz1), P(gx0, yy, gz1)]
    ax.add_patch(MPoly(pts, closed=True, fc="#9fd6d0", ec="#3a8a80", lw=1.2, alpha=a_))
ax.plot(*zip(P(gx0, y1, gz0), P(gx1, y1, gz0)), color="#3a8a80", lw=1)
ax.set_aspect("equal"); ax.autoscale_view(); ax.axis("off")
ax.set_title(f"Mesa armada: base {x1 - x0:.0f} x {W:.0f} mm, alto {y1 - y0 + gl:.0f} mm con vidrio 1200 x 700 x {gl} mm\n"
             f"{n} costillas de {t:g} mm, separadas {t:g} mm, unidas con 5 varillas M8", fontsize=11)
plt.savefig(os.path.join(HERE, "mesa_armada.png"), bbox_inches="tight"); plt.close()
