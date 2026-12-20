"""Imagen de la plancha del reno XPS: contorno, recorrido de la fresa, puentes y cero."""
import pickle
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import renos

G = pickle.load(open("reno_xps/_geom_8.pkl", "rb")); name, parts = list(G["extra"].items())[0]; d = G["d"]
p = parts[0]; g = p["outer"]
fig, ax = plt.subplots(figsize=(7.5, 13.5), dpi=130)
ax.add_patch(plt.Rectangle((0, 0), 1220, 2440, fc="#f6c9d6", ec="k", lw=1.5))
x, y = g.exterior.xy; ax.fill(x, y, fc="#a8693a", ec="#5a3a1a", lw=1)
x, y = g.buffer(d / 2, join_style=1).exterior.xy; ax.plot(x, y, "r-", lw=0.6)
for i, q in enumerate(renos.tab_points_renos(p), 1):
    ax.plot(q.x, q.y, "s", ms=8, mfc="yellow", mec="k"); ax.text(q.x + 25, q.y, f"P{i}", fontsize=9, weight="bold")
ax.plot(0, 0, "ro", ms=9); ax.annotate("CERO X0 Y0", (0, 0), (90, -120), color="r", weight="bold", arrowprops=dict(arrowstyle="->", color="r"))
ax.text(610, -70, "1220 mm (X)", ha="center"); ax.text(-70, 1220, "2440 mm (Y)", rotation=90, va="center")
b = g.bounds
ax.set_title(f"Reno en vuelo - XPS 50 mm, fresa {d:g} mm\n{name}\nfigura {b[2]-b[0]:.0f} x {b[3]-b[1]:.0f} mm en la plancha;"
             " linea roja = fresa; P1..P6 = puentes", fontsize=10)
ax.set_xlim(-150, 1300); ax.set_ylim(-200, 2520); ax.set_aspect("equal"); ax.axis("off")
plt.savefig("reno_xps/plancha_reno_xps.png", bbox_inches="tight"); plt.close(); print("ok")
