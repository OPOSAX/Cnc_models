"""Donde poner los tornillos que afirman la plancha de XPS (lejos del recorrido de la fresa)."""
import pickle
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shapely.geometry import Point
G = pickle.load(open("reno_xps/_geom_8.pkl", "rb")); name, parts = list(G["extra"].items())[0]; g = parts[0]["outer"]
path = g.buffer(G["d"] / 2, join_style=1)
cand = [(40, 40), (1180, 40), (40, 2400), (1180, 2400), (610, 40), (1180, 600), (1180, 1200), (40, 1700),
        (610, 2400), (900, 400), (700, 900), (40, 600), (1180, 1900), (300, 1250)]
ok = [c for c in cand if path.distance(Point(c)) >= 60 and g.distance(Point(c)) >= 60 and not g.contains(Point(c))]
fig, ax = plt.subplots(figsize=(7.5, 13.5), dpi=130)
ax.add_patch(plt.Rectangle((0, 0), 1220, 2440, fc="#f6c9d6", ec="k", lw=1.5))
x, y = g.exterior.xy; ax.fill(x, y, fc="#a8693a", ec="#5a3a1a", lw=1)
x, y = path.exterior.xy; ax.plot(x, y, "r-", lw=0.6)
for i, (a, b) in enumerate(ok, 1):
    ax.plot(a, b, "o", ms=13, mfc="#1f6fd1", mec="k"); ax.text(a, b, str(i), color="w", ha="center", va="center", fontsize=8, weight="bold")
ax.plot(0, 0, "ro", ms=9); ax.annotate("CERO", (0, 0), (90, -110), color="r", weight="bold", arrowprops=dict(arrowstyle="->", color="r"))
ax.set_title(f"Tornillos (azul, {len(ok)}): todos a mas de 6 cm de la fresa\ncon golilla grande, sin apretar de mas (no hundir la espuma)", fontsize=10)
ax.set_xlim(-150, 1300); ax.set_ylim(-200, 2520); ax.set_aspect("equal"); ax.axis("off")
plt.savefig("reno_xps/tornillos_reno_xps.png", bbox_inches="tight"); plt.close()
print(len(ok), ok)
