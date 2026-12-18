"""img4/persona_sentada.png: vista de lado del trineo 4 con una persona de 1.70 m sentada en el piso."""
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

# persona 1.70 m sentada en el piso, espalda en el respaldo, piernas hacia el frontal
H = (back_x + 150, floor + 130)                   # cadera (gluteo apoyado en el piso)
Sh = (back_x + 170, floor + 600)                  # hombro (espalda contra el respaldo)
Hd = (back_x + 190, floor + 800)                  # centro de la cabeza
K = (H[0] + 430, floor + 240)                     # rodilla (algo doblada)
A = (K[0] + 400, floor + 60)                      # tobillo
Ft = (A[0] + 35, floor + 220)                     # punta del pie
E = (Sh[0] + 120, floor + 360)                    # codo
Hn = (E[0] + 260, floor + 270)                    # mano sobre la pierna
cap = lambda a, b, w: LineString([a, b]).buffer(w / 2, cap_style=1)
body = unary_union([cap(H, Sh, 280), Point(H).buffer(128), cap(H, K, 170), cap(K, A, 115), cap(A, Ft, 90),
                    cap(Sh, (Hd[0], Hd[1] - 60), 110), Point(Hd).buffer(105), cap(Sh, E, 95), cap(E, Hn, 80)])

fig, ax = plt.subplots(figsize=(18, 9.5), dpi=90)
ax.set_xlim(-80, 2470); ax.set_ylim(-160, 1480); ax.set_aspect("equal"); ax.axis("off")
ax.plot([-80, 2470], [0, 0], color="#777", lw=1)
ax.add_patch(MP(list(L["outer"].exterior.coords), fc="#e3bf86", ec="#5a3b1a", lw=1.5, alpha=.5, zorder=2))
ax.add_patch(MP(list(body.exterior.coords), fc="#2e4a7a", ec="none", alpha=.85, zorder=3))
for h in L["holes"][:1]: ax.add_patch(MP(list(h.exterior.coords), fc="white", ec="#5a3b1a", lw=1, zorder=3))
col = dict(piso="#8a5a2b", respaldo="#b5651d", frontal="#b5651d")
for k, s in S.items(): ax.add_patch(MP(list(s.exterior.coords), fc=col[k], ec="k", lw=.8, zorder=4))
t = dict(fontsize=12, zorder=5, bbox=dict(fc="white", ec="none", alpha=.85))
ax.text(S["piso"].centroid.x + 150, floor - 70, f"piso a {floor / 10:.1f} cm del suelo", ha="center", va="top", **t)
ax.text(S["respaldo"].bounds[0] - 20, S["respaldo"].bounds[3] + 20, f"respaldo\n48 cm (hasta {S['respaldo'].bounds[3] / 10:.0f} cm)", ha="right", **t)
ax.text(S["frontal"].bounds[2] + 25, S["frontal"].bounds[3], f"frontal\n30 cm (hasta {S['frontal'].bounds[3] / 10:.0f} cm)", ha="left", va="top", **t)
ax.text(1195, 1460, "Persona de 1.70 m sentada en el piso del trineo: espalda en el respaldo, piernas estiradas hacia el frontal.\n"
        "El lateral se ve transparente para mostrar a la persona por dentro.  Largo libre del piso: 132 cm,  ancho interior: 112 cm.",
        ha="center", va="top", fontsize=13)
ax.annotate("", (S["respaldo"].bounds[2], floor + 35), (S["frontal"].bounds[0], floor + 35), arrowprops=dict(arrowstyle="<->", color="w", lw=1.5), zorder=6)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "img4", "persona_sentada.png"), facecolor="white"); plt.close(fig)
print("ok")
