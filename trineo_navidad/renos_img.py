"""Imagenes del reno volando: plancha (que se corta) y armado (vista de lado y de frente)."""
import pickle, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shapely import affinity
from shapely.geometry import box
import renos

key = sys.argv[1] if len(sys.argv) > 1 else "12.7"          # "8", "12.7" o "xps_8" (poliestireno)
G = pickle.load(open(f"renos/_geom_{key}.pkl", "rb")); W = G["world"]; d = G["d"]
XPS = key.startswith("xps"); MAT = "poliestireno 50 mm" if XPS else f"madera {G['t']:g} mm"
SUF = "_xps" if XPS else ""
parts = list(G["extra"].values())[0]; name = list(G["extra"].keys())[0]
WOOD, EDGE = "#d6a46a", "#5a3a1a"

def fill(ax, g, fc=WOOD, ec=EDGE, lw=1.2, holes_fc="white"):
    x, y = g.exterior.xy; ax.fill(x, y, fc=fc, ec=ec, lw=lw)
    for h in g.interiors: x, y = h.xy; ax.fill(x, y, fc=holes_fc, ec=ec, lw=lw)

# ---------- 1) plancha
fig, ax = plt.subplots(figsize=(7.5, 13), dpi=130)
ax.add_patch(plt.Rectangle((0, 0), 1220, 2440, fc="#f3e3c7", ec="k", lw=1.5))
lab = {"RENO": "RENO", "POSTE": "POSTE", "PIE": "PIE"}
for p in parts:
    fill(ax, p["outer"], fc="#e8b87a")
    for h in p["holes"]: fill(ax, h, fc="#f3e3c7")
    path = p["outer"].buffer(d / 2, join_style=1); x, y = path.exterior.xy; ax.plot(x, y, "r-", lw=0.6)
    c = p["outer"].representative_point() if p["name"] == "RENO" else p["outer"].centroid
    b = p["outer"].bounds
    ax.text(c.x, c.y, f"{lab[p['name']]}", ha="center", va="center", fontsize=13, weight="bold")
ax.plot(0, 0, "ro", ms=9); ax.annotate("CERO X0 Y0", (0, 0), (90, -120), color="r", weight="bold", arrowprops=dict(arrowstyle="->", color="r"))
ax.text(610, -70, "1220 mm (X)", ha="center"); ax.text(-70, 1220, "2440 mm (Y)", rotation=90, va="center")
ax.set_title(f"Reno volando: 1 plancha de {MAT}, fresa {d:g} mm\n{name}\nlinea roja = recorrido de la fresa", fontsize=11)
ax.set_xlim(-150, 1300); ax.set_ylim(-200, 2520); ax.set_aspect("equal"); ax.axis("off")
plt.savefig(f"renos/plancha_reno_{key}.png", bbox_inches="tight"); plt.close()

# ---------- 2) armado
t = G["t"]; rein, eye, post, foot = W["rein"], W["eye"], W["post"], W["foot"]
cx, yb, lap_d, post_h = W["cx"], W["yb"], W["lap_d"], W["post_h"]
FLY = renos.FLY; floor = -FLY
fig, axs = plt.subplots(1, 2, figsize=(16, 8.5), dpi=120, gridspec_kw=dict(width_ratios=[2.1, 1]))
ax = axs[0]
fill(ax, affinity.translate(foot, cx, floor), fc="#c08850")                       # pie (paralelo al reno)
ax.add_patch(plt.Rectangle((cx - t / 2, floor), t, post_h, fc="#9c6b3c", ec=EDGE))  # poste de canto
fill(ax, rein); x, y = eye.exterior.xy; ax.fill(x, y, fc="k")
ax.axhline(floor, color="#555", lw=2)
rb = rein.bounds
ax.annotate("", (rb[0], rb[3] + 60), (rb[2], rb[3] + 60), arrowprops=dict(arrowstyle="<->"))
ax.text((rb[0] + rb[2]) / 2, rb[3] + 85, f"{rb[2] - rb[0]:.0f} mm", ha="center", fontsize=11)
ax.annotate("", (rb[2] + 70, floor), (rb[2] + 70, rb[3]), arrowprops=dict(arrowstyle="<->"))
ax.text(rb[2] + 95, (floor + rb[3]) / 2, f"{rb[3] - floor:.0f} mm\ndel suelo a la\npunta del cuerno", va="center", fontsize=10)
ax.text(cx + 40, floor + 40, f"PIE {renos.FOOT_L:.0f} mm", fontsize=10, weight="bold")
ax.annotate("POSTE (de canto)\nencastra en la\nranura de la panza", (cx, yb - 60), (cx - 520, yb - 330), fontsize=10,
            arrowprops=dict(arrowstyle="->"))
ax.set_title(f"Armado - vista de lado ({MAT})", fontsize=13, weight="bold")
ax.set_xlim(rb[0] - 120, rb[2] + 330); ax.set_ylim(floor - 80, rb[3] + 160); ax.set_aspect("equal"); ax.axis("off")
ax = axs[1]
fill(ax, affinity.translate(post, 0, floor), fc="#9c6b3c")
ax.add_patch(plt.Rectangle((-t / 2, yb - lap_d), t, rein.bounds[3] - yb + lap_d, fc=WOOD, ec=EDGE))      # reno de canto
ax.add_patch(plt.Rectangle((-t / 2, floor), t, W["foot"].bounds[3], fc="#c08850", ec=EDGE))                      # pie de canto
ax.axhline(floor, color="#555", lw=2)
ax.text(0, floor + post_h / 2 - 60, f"POSTE\n{post_h:.0f} mm alto\nbase {renos.POST_BOT:.0f} mm", ha="center", fontsize=10, color="w", weight="bold")
ax.text(25, rein.bounds[3] - 120, "RENO\n(de canto)", fontsize=10)
ax.set_title("Vista de frente", fontsize=13, weight="bold")
ax.set_xlim(-420, 420); ax.set_ylim(floor - 80, rein.bounds[3] + 160); ax.set_aspect("equal"); ax.axis("off")
plt.figtext(0.5, 0.02, "Armado: 1) mete el PIE en la ranura de abajo del POSTE (en cruz).  2) baja el RENO con la ranura de la panza "
            "sobre la ranura de arriba del POSTE, hasta el fondo.  3) listo: se para solo (afuera, atornilla el pie a una tabla o estaca).",
            ha="center", fontsize=10.5, wrap=True)
plt.savefig(f"renos/armado_reno{SUF}.png", bbox_inches="tight"); plt.close()
print("ok")
