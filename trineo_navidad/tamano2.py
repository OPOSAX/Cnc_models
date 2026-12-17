import pickle, sys, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon as MP
from shapely.ops import unary_union
from shapely import affinity
G = pickle.load(open("nc2/_geom.pkl", "rb"))
GOLD, BG, SHEET = "#e8c77a", "#a4472f", "#f3e6cf"

def fill(ax, g, hole="white", **kw):
    for p in getattr(g, "geoms", [g]):
        if p.is_empty: continue
        ax.add_patch(MP(list(p.exterior.coords), closed=True, **kw))
        for h in p.interiors: ax.add_patch(MP(list(h.coords), closed=True, fc=hole, ec="none"))

def piece(ax, pc, tf=lambda g: g, holefc=SHEET):
    o = tf(pc["outer"]); fill(ax, o, fc=GOLD, ec="#5a3b1a", lw=1.2, hole=holefc)
    if pc.get("pockets"):
        pk = tf(unary_union(pc["pockets"]).buffer(-6.35, join_style=1).buffer(6.35, join_style=1))
        fill(ax, pk, fc=BG, ec="none", hole=GOLD)
    for h in pc.get("holes", []): fill(ax, tf(h), fc=holefc, ec="#5a3b1a", lw=0.6)
    for ln in pc.get("grooves", []):
        x, y = tf(ln).xy; ax.plot(x, y, color="orange", lw=1.5)

def person(ax, x0, h=1700, c="#335"):
    s = h / 1700
    ax.add_patch(Circle((x0, 1580*s), 110*s, fc=c))
    ax.add_patch(MP([(x0-200*s,1450*s),(x0+200*s,1450*s),(x0+170*s,850*s),(x0+120*s,0),(x0+30*s,0),(x0,800*s),
                     (x0-30*s,0),(x0-120*s,0),(x0-170*s,850*s)], fc=c))
    ax.add_patch(MP([(x0-200*s,1450*s),(x0-270*s,800*s),(x0-210*s,790*s),(x0-150*s,1300*s)], fc=c))
    ax.add_patch(MP([(x0+200*s,1450*s),(x0+270*s,800*s),(x0+210*s,790*s),(x0+150*s,1300*s)], fc=c))
    ax.text(x0, -110, "persona\n1.70 m", ha="center", va="top", fontsize=11, color=c)

def dim(ax, a, b, txt, off=(0, 0), rot=0):
    ax.annotate("", a, b, arrowprops=dict(arrowstyle="<->", lw=1.3, color="k"))
    ax.text((a[0]+b[0])/2+off[0], (a[1]+b[1])/2+off[1], txt, ha="center", va="center", fontsize=12, rotation=rot,
            bbox=dict(fc="white", ec="none", pad=1))

fig, (a1, a2) = plt.subplots(1, 2, figsize=(20, 12), dpi=90, gridspec_kw=dict(width_ratios=[1, 1.35]))
# --- izquierda: plancha 1 parada, con persona al lado
a1.add_patch(Rectangle((0, 0), 1220, 2440, fc=SHEET, ec="k", lw=2))
for pc in G["sheets"][0]: piece(a1, pc)
for pc in G["sheets"][0]:
    c = pc["outer"].centroid; a1.text(c.x, c.y, pc["name"], ha="center", va="center", fontsize=13, weight="bold", color="#222")
dim(a1, (0, -90), (1220, -90), "1220 mm (1.22 m)")
dim(a1, (-110, 0), (-110, 2440), "2440 mm (2.44 m)", rot=90)
b = [pc for pc in G["sheets"][0] if pc["name"] == "L01"][0]["outer"].bounds
dim(a1, (b[0], b[3]+70), (b[2], b[3]+70), f"lateral {b[2]-b[0]:.0f} mm")
dim(a1, (1290, b[1]), (1290, b[3]), f"lateral {b[3]-b[1]:.0f} mm", rot=90)
person(a1, 1700)
a1.set_xlim(-250, 2050); a1.set_ylim(-300, 2600); a1.set_aspect("equal"); a1.axis("off")
a1.set_title("Plancha 1 (1220 x 2440) parada, al lado de una persona\nel lateral L01 usa casi toda la tabla; abajo va el frontal F", fontsize=14)
# --- derecha: trineo armado visto de lado
L = G["pieces"]["L01"]; ob = L["outer"].bounds
tf = lambda g: affinity.translate(g, -ob[0], -ob[1])
piece(a2, L, tf, holefc="white")
W, H = ob[2]-ob[0], ob[3]-ob[1]
dim(a2, (0, -90), (W, -90), f"largo {W:.0f} mm (1.93 m)")
dim(a2, (-110, 0), (-110, H), f"alto {H:.0f} mm (1.19 m)", rot=90)
person(a2, W + 350)
a2.text(W/2, H + 130, "Ancho del trineo (de lado a lado): 1180 mm (1.18 m)", ha="center", fontsize=13)
a2.plot([-300, W+700], [0, 0], color="#777", lw=1)
a2.set_xlim(-300, W+700); a2.set_ylim(-300, 2000); a2.set_aspect("equal"); a2.axis("off")
a2.set_title("Trineo armado visto de lado (cara tallada: dorado = relieve, rojo = fondo rebajado, naranjo = neon)", fontsize=14)
fig.tight_layout(); fig.savefig(sys.argv[1], facecolor="white")
