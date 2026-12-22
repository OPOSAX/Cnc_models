"""Imagen de las figuras de Navidad en el sobrante de la plancha de XPS (con el hueco del reno)."""
import pickle
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shapely.geometry import Point
import reno_xps
import figuras_xps as F
G = pickle.load(open("reno_xps/_geom_figuras_6.pkl", "rb")); name, parts = list(G["extra"].items())[0]
reno, _ = reno_xps.contorno()
fig, ax = plt.subplots(figsize=(7.5, 13.5), dpi=130)
ax.add_patch(plt.Rectangle((0, 0), 1220, 2440, fc="#f6c9d6", ec="k", lw=1.5))
x, y = reno.buffer(F.HOLE_R).exterior.xy; ax.fill(x, y, fc="white", ec="#888", lw=1, hatch="//")
ax.text(*reno.representative_point().coords[0], "HUECO\nDEL RENO", ha="center", va="center", color="#777", fontsize=11, weight="bold")
col = dict(CAMPANAS="#d4a017", ARBOL="#2e8b3e", ESTRELLA="#e0b000", BOLA="#c0392b", CAMPANA="#d4a017")
tabs = F.tabs6
for p in parts:
    g = p["outer"]; x, y = g.exterior.xy
    ax.fill(x, y, fc=col[p["name"].rsplit("_", 1)[0]], ec="k", lw=0.8)
    x, y = g.buffer(F.D / 2).exterior.xy; ax.plot(x, y, "r-", lw=0.5)
    for t in tabs(p): ax.plot(t.x, t.y, "s", ms=4, mfc="#1f6fd1", mec="k", mew=0.4)
    c = g.representative_point(); ax.text(c.x, c.y, p["name"].replace("_", " "), ha="center", va="center", fontsize=6.5, weight="bold")
from shapely.ops import unary_union
from shapely.geometry import box
import numpy as np
path = unary_union([p["outer"] for p in parts]).buffer(F.D / 2)
ok = lambda q: path.distance(q) >= 60 and reno.buffer(F.HOLE_R).distance(q) >= 40 and box(30, 30, 1190, 2410).contains(q)
scr = [c for c in F.OLD_SCREWS if ok(Point(c))]
grid = [Point(x, y) for x in np.arange(40, 1181, 20) for y in np.arange(40, 2401, 20) if ok(Point(x, y))]
while len(scr) < 14 and grid:                       # agregar los mas lejanos a los que ya hay
    q = max(grid, key=lambda g: min(g.distance(Point(c)) for c in scr)); scr.append((q.x, q.y))
for a, b in F.OLD_SCREWS:
    if (a, b) not in scr: ax.plot(a, b, "x", color="k", ms=7, mew=1.5)
for i, (a, b) in enumerate(scr, 1):
    ax.plot(a, b, "o", ms=12, mfc="#1f6fd1", mec="k"); ax.text(a, b, str(i), color="w", ha="center", va="center", fontsize=7, weight="bold")
print("tornillos", [(round(a), round(b)) for a, b in scr])
ax.plot(0, 0, "ro", ms=9); ax.annotate("CERO", (0, 0), (90, -110), color="r", weight="bold", arrowprops=dict(arrowstyle="->", color="r"))
ax.set_title(f"Figuras de Navidad en la plancha que sobro ({len(parts)} figuras)\ncuadritos azules = puentes   circulos azules = tornillos   x = agujeros viejos: NO usar", fontsize=10)
ax.set_xlim(-150, 1300); ax.set_ylim(-200, 2520); ax.set_aspect("equal"); ax.axis("off")
plt.savefig("reno_xps/plancha_figuras_xps.png", bbox_inches="tight"); plt.close()
