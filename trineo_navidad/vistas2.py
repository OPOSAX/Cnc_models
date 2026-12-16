"""Imagenes del trineo 2 (img2/): vista del lateral tallado (sombreado), planchas con trayectorias y piezas."""
import os, re, pickle
import numpy as np, cv2
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from shapely.ops import unary_union
import cad

HERE = cad.HERE
G = pickle.load(open(os.path.join(HERE, "nc2", "_geom.pkl"), "rb"))
r = G["d"] / 2; OUT = os.path.join(HERE, "img2"); os.makedirs(OUT, exist_ok=True)


def raster(g, res, box_, val, img):
    x0, y0 = box_[0], box_[1]
    for q in getattr(g, "geoms", [g]):
        if q.is_empty: continue
        ext = np.array([((x - x0) / res, (y - y0) / res) for x, y in q.exterior.coords], np.int32)
        cv2.fillPoly(img, [ext], val)
        for h in q.interiors:
            cv2.fillPoly(img, [np.array([((x - x0) / res, (y - y0) / res) for x, y in h.coords], np.int32)], -999 if val != -999 else 0)


# 1) lateral tallado (mapa de alturas sombreado)
for k in ("L01", "L02", "F", "R"):
    L = G["pieces"][k]; res = 1.0
    b = L["outer"].bounds; box_ = (b[0] - 20, b[1] - 20)
    W, H = int((b[2] - b[0] + 40) / res), int((b[3] - b[1] + 40) / res)
    z = np.full((H, W), np.nan, np.float32)
    m = np.zeros((H, W), np.int32); raster(L["outer"], res, box_, 1, m); z[m == 1] = 0
    pk = unary_union(L["pockets"]).buffer(-r, join_style=1).buffer(r, join_style=1)
    m = np.zeros((H, W), np.int32); raster(pk, res, box_, 1, m); z[(m == 1) & ~np.isnan(z)] = -G["pocket_depth"]
    gr = unary_union([ln.buffer(r) for ln in L.get("grooves", [])])
    m = np.zeros((H, W), np.int32); raster(gr, res, box_, 1, m); z[(m == 1) & ~np.isnan(z)] = -G["neon_d"]
    m = np.zeros((H, W), np.int32)
    for h in L.get("holes", []): raster(h, res, box_, 1, m)
    z[m == 1] = np.nan
    zz = np.nan_to_num(z, nan=-40.0)
    gy, gx = np.gradient(zz)
    shade = np.clip(0.75 + (gx - gy) * 0.35, 0.2, 1.2)
    col = np.zeros((H, W, 3), np.float32)
    top = np.array([0.93, 0.80, 0.55]); low = np.array([0.66, 0.45, 0.25]); neon = np.array([0.95, 0.55, 0.1])
    col[:] = 1.0
    mm = ~np.isnan(z)
    col[mm & (z == 0)] = top; col[mm & (z < 0)] = low; col[mm & (z <= -G["neon_d"] + 0.1)] = neon
    col[mm] *= shade[mm][:, None]
    col = np.clip(col[::-1], 0, 1)
    fig, ax = plt.subplots(figsize=(19, 12) if k.startswith("L") else (16, 5.5), dpi=90)
    ax.imshow(col, extent=[box_[0], box_[0] + W * res, box_[1], box_[1] + H * res])
    ax.set_title(f"{k}: vista de la cara exterior tallada (claro = cara, oscuro = fondo rebajado {G['pocket_depth']:g} mm, naranjo = canal neon)")
    ax.set_xlabel("mm"); ax.set_aspect("equal")
    fig.tight_layout(); fig.savefig(os.path.join(OUT, f"{k}_tallado.png"), facecolor="white"); plt.close(fig)


# 2) planchas con trayectorias
def moves(path):
    p = {"X": None, "Y": None, "Z": None}; g = None; cut, zc, rap = [], [], []
    for l in open(path).read().splitlines():
        m = re.match(r"G([01])(?!\d)", l)
        if m: g = m.group(1)
        q = dict(p)
        for kk in "XYZ":
            mm = re.search(kk + r"(-?[\d.]+)", l)
            if mm: q[kk] = float(mm.group(1))
        if None not in p.values() and None not in q.values() and (q["X"], q["Y"]) != (p["X"], p["Y"]):
            (rap if g == "0" else cut).append([(p["X"], p["Y"]), (q["X"], q["Y"])])
            if g == "1": zc.append(min(p["Z"], q["Z"]))
        p = q
    return cut, zc, rap


for i, sh in enumerate(G["sheets"]):
    fig, ax = plt.subplots(figsize=(8, 14), dpi=110)
    ax.add_patch(plt.Rectangle((0, 0), *cad.SHEET_NC, fc="#f3e6cf", ec="k"))
    for pc in sh:
        for q in getattr(pc["outer"], "geoms", [pc["outer"]]): ax.fill(*q.exterior.xy, color="#e7d1a5", ec="#1f4e79", lw=.5)
        c = pc["outer"].centroid; ax.text(c.x, c.y, pc["name"], ha="center", va="center", fontsize=12, weight="bold", color="#1f4e79")
    cut, zc, rap = moves(os.path.join(HERE, "nc2", f"{G['prefix']}_plancha{i + 1}_{G['tag']}.nc"))
    ax.add_collection(LineCollection(cut, array=np.array(zc), cmap="viridis", lw=.25))
    ax.plot(0, 0, "r+", ms=16, mew=2); ax.annotate("X0 Y0", (0, 0), (15, -50), color="r")
    ax.set_xlim(-60, cad.SHEET_NC[0] + 40); ax.set_ylim(-80, cad.SHEET_NC[1] + 40); ax.set_aspect("equal")
    ax.set_title(f"Plancha {i + 1}: {', '.join(p['name'] for p in sh)}\nX0 Y0 = esquina inferior izquierda (color = profundidad)")
    fig.tight_layout(); fig.savefig(os.path.join(OUT, f"plancha{i + 1}.png"), facecolor="white"); plt.close(fig)

# 3) vista lateral con paneles
L = G["pieces"]["L01"]
fig, ax = plt.subplots(figsize=(16, 10), dpi=90)
ax.fill(*L["outer"].exterior.xy, color="#e7d1a5", ec="k", lw=.6)
for h in L["calados"]: ax.fill(*h.exterior.xy, color="white", ec="k", lw=.5)
colors = dict(respaldo="#3a86ff", asiento="#fb8500", cierre="#2a9d8f", frontal="#8338ec", piso="#6c757d")
for kk, s in G["secs"].items(): ax.fill(*s.exterior.xy, color=colors[kk], alpha=.75, label=f"{kk}")
for n, g in L["slots"]:
    ax.fill(*g.exterior.xy, color="#9b2226"); c = g.centroid; ax.text(c.x + 18, c.y, n, color="#9b2226", fontsize=11, weight="bold")
ax.legend(loc="upper center", ncol=5); ax.set_aspect("equal"); ax.grid(lw=.3)
ax.set_title("Lateral (vista desde afuera, L01) con los paneles interiores y sus ranuras (mm)")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "lateral_paneles.png"), facecolor="white"); plt.close(fig)
print("ok")
