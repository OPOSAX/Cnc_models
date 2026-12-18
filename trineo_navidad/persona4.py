"""img4/persona_sentada.png: vista de lado del trineo 4 con una persona de 1.82 m (unos 120 kg) sentada en el piso."""
import os, pickle
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MP
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
import cad

HERE = cad.HERE
G = pickle.load(open(os.path.join(HERE, "nc4", "_geom.pkl"), "rb"))
L = G["pieces"]["L01"]; S = G["secs"]
floor = S["piso"].bounds[3]                       # cara de arriba del piso
back_x = S["respaldo"].bounds[2]                  # cara de adelante del respaldo

k = 1820 / 1700                                   # persona de 1.82 m (medidas base de 1.70 m escaladas)
# persona 1.82 m sentada en el piso, espalda en el respaldo, piernas hacia el frontal
H = (back_x + 150 * k, floor + 130 * k)                   # cadera (gluteo apoyado en el piso)
Sh = (back_x + 170 * k, floor + 600 * k)                  # hombro (espalda contra el respaldo)
Hd = (back_x + 190 * k, floor + 800 * k)                  # centro de la cabeza
K = (H[0] + 430 * k, floor + 240 * k)                     # rodilla (algo doblada)
A = (K[0] + 400 * k, floor + 60 * k)                      # tobillo
Ft = (A[0] + 35 * k, floor + 220 * k)                     # punta del pie
E = (Sh[0] + 120 * k, floor + 360 * k)                    # codo
Hn = (E[0] + 260 * k, floor + 270 * k)                    # mano sobre la pierna
cap = lambda a, b, w: LineString([a, b]).buffer(w / 2, cap_style=1)
body = unary_union([cap(H, Sh, 300 * k), Point(H).buffer(140 * k), cap(H, K, 185 * k), cap(K, A, 120 * k), cap(A, Ft, 95 * k),
                    cap(Sh, (Hd[0], Hd[1] - 60 * k), 115 * k), Point(Hd).buffer(105 * k), cap(Sh, E, 100 * k), cap(E, Hn, 85 * k)])

fig, ax = plt.subplots(figsize=(18, 9.5), dpi=90)
ax.set_xlim(-80, 2470); ax.set_ylim(-160, 1480); ax.set_aspect("equal"); ax.axis("off")
ax.plot([-80, 2470], [0, 0], color="#777", lw=1)
ax.add_patch(MP(list(L["outer"].exterior.coords), fc="#e3bf86", ec="#5a3b1a", lw=1.5, alpha=.5, zorder=2))
ax.add_patch(MP(list(body.exterior.coords), fc="#2e4a7a", ec="none", alpha=.85, zorder=3))
for h in L["holes"][:1]: ax.add_patch(MP(list(h.exterior.coords), fc="white", ec="#5a3b1a", lw=1, zorder=3))
col = dict(piso="#8a5a2b", respaldo="#b5651d", frontal="#b5651d")
for k, s in S.items(): ax.add_patch(MP(list(s.exterior.coords), fc=col[k], ec="k", lw=.8, zorder=4))
RL = G["ribs"]
for x in RL["xt"]: ax.add_patch(MP([(x, 0), (x + 15, 0), (x + 15, RL["H"]), (x, RL["H"])], fc="#c0602a", ec="k", lw=.6, alpha=.8, zorder=4))
ax.add_patch(MP([(RL["x_l0"], 0), (RL["x_l0"] + RL["Ll"], 0), (RL["x_l0"] + RL["Ll"], RL["H"]), (RL["x_l0"], RL["H"])], fc="#c0602a", ec="none", alpha=.25, zorder=3.5))
ax.text(RL["xt"][1] + 7, 60, "costillas de refuerzo (plancha 4)\nllevan el peso directo al suelo", ha="center", fontsize=11, zorder=6,
        bbox=dict(fc="white", ec="none", alpha=.85))
t = dict(fontsize=12, zorder=5, bbox=dict(fc="white", ec="none", alpha=.85))
ax.text(S["piso"].centroid.x + 150, floor - 70, f"piso a {floor / 10:.1f} cm del suelo", ha="center", va="top", **t)
ax.text(S["respaldo"].bounds[0] - 20, S["respaldo"].bounds[3] + 20, f"respaldo\n48 cm (hasta {S['respaldo'].bounds[3] / 10:.0f} cm)", ha="right", **t)
ax.text(S["frontal"].bounds[2] + 25, S["frontal"].bounds[3], f"frontal\n30 cm (hasta {S['frontal'].bounds[3] / 10:.0f} cm)", ha="left", va="top", **t)
ax.text(1195, 1460, "Persona de 1.82 m (unos 120 kg) sentada en el piso del trineo: espalda en el respaldo, piernas estiradas hacia el frontal.\n"
        "El lateral se ve transparente para mostrar a la persona por dentro.  Largo libre del piso: 132 cm,  ancho interior: 112 cm.",
        ha="center", va="top", fontsize=13)
ax.annotate("", (S["respaldo"].bounds[2], floor + 35), (S["frontal"].bounds[0], floor + 35), arrowprops=dict(arrowstyle="<->", color="w", lw=1.5), zorder=6)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "img4", "persona_sentada.png"), facecolor="white"); plt.close(fig)
print("ok")
