"""Imagenes (img/) y modelo 3D (modelo_3d.stl) del trineo a partir de nc/_geom.pkl y los NC."""
import os, re, math, pickle, struct
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from shapely.geometry import Polygon
from shapely import constrained_delaunay_triangles
import cad

HERE = cad.HERE
G = pickle.load(open(os.path.join(HERE, "nc", "_geom.pkl"), "rb"))
t, d = G["t"], G["d"]
os.makedirs(os.path.join(HERE, "img"), exist_ok=True)


def moves(path):
    p = {"X": None, "Y": None, "Z": None}; g = None; cut, zc, rap = [], [], []
    for l in open(path).read().splitlines():
        m = re.match(r"G([01])(?!\d)", l)
        if m: g = m.group(1)
        q = dict(p)
        for k in "XYZ":
            mm = re.search(k + r"(-?[\d.]+)", l)
            if mm: q[k] = float(mm.group(1))
        if None not in p.values() and None not in q.values() and (q["X"], q["Y"]) != (p["X"], p["Y"]):
            (rap if g == "0" else cut).append([(p["X"], p["Y"]), (q["X"], q["Y"])])
            if g == "1": zc.append(min(p["Z"], q["Z"]))
        p = q
    return cut, zc, rap


def fillg(ax, g, **kw):
    for poly in getattr(g, "geoms", [g]):
        ax.fill(*poly.exterior.xy, **kw)


# 1) nesting + trayectorias por plancha
fig, axs = plt.subplots(1, 3, figsize=(21, 15), dpi=90)
for i, (ax, sh) in enumerate(zip(axs, G["sheets"])):
    ax.add_patch(plt.Rectangle((0, 0), *cad.SHEET_NC, fill=True, fc="#f3e6cf", ec="k", lw=1))
    for pc in sh:
        fillg(ax, pc["outer"], color="#cfe0f2", ec="#1f4e79", lw=.6)
        for h in pc["holes"]: fillg(ax, h, color="#f3e6cf", ec="#1f4e79", lw=.5)
        for ln in pc.get("grooves", []):
            ax.plot(*ln.xy, color="#f39c12", lw=2.2, solid_capstyle="round")
        c = pc["outer"].centroid; ax.text(c.x, c.y, pc["name"], ha="center", va="center", fontsize=13, weight="bold")
    cut, zc, rap = moves(os.path.join(HERE, "nc", f"trineo_plancha{i + 1}_t{t:g}_{G.get('tip', 'plana')}{d:g}.nc"))
    lc = LineCollection(cut, array=zc, cmap="viridis", lw=.25); ax.add_collection(lc)
    ax.add_collection(LineCollection(rap, colors="0.55", lw=.2))
    ax.plot(0, 0, "r+", ms=16, mew=2); ax.annotate("X0 Y0", (0, 0), (10, -45), color="r")
    ax.set_xlim(-60, cad.SHEET_NC[0] + 40); ax.set_ylim(-80, cad.SHEET_NC[1] + 40); ax.set_aspect("equal")
    ax.set_title(f"Plancha {i + 1}: {', '.join(p['name'] for p in sh)}\n(X 0-{cad.SHEET_NC[0]:.0f}, Y 0-{cad.SHEET_NC[1]:.0f}; color = Z)")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "img", "nesting_trayectorias.png"), facecolor="white"); plt.close(fig)

# 2) lateral con encastres y secciones de paneles (vista lateral)
lat = G["pieces"]["L01"]; secs = G["secs"]
fig, ax = plt.subplots(figsize=(16, 8.5), dpi=100)
fillg(ax, lat["outer"], color="#dbe8f5", ec="#1f4e79", lw=.8)
for h in lat["calados"]: fillg(ax, h, color="white", ec="#1f4e79", lw=.6)
for ln in lat.get("grooves", []):
    ax.plot(*ln.xy, color="#f39c12", lw=3, solid_capstyle="round", label="canal neon (8 x 7 mm, cara exterior)")
for cb in lat.get("cables", []): fillg(ax, cb, color="k")
for name, g in lat["slots"]:
    fillg(ax, g, color="#c0392b", ec="#7b241c", lw=.6)
    c = g.centroid; ax.annotate(name, (c.x, c.y), (c.x + 25, c.y + 25), fontsize=11, color="#7b241c", weight="bold")
cols = {"respaldo": "#2e86c1", "asiento": "#e67e22", "cierre": "#27ae60", "frontal": "#8e44ad", "piso": "#7f8c8d"}
for k, s in secs.items(): fillg(ax, s, color=cols[k], alpha=.35, ec=cols[k], lw=.8, label=f"{k} (seccion t = {t:g})")
ax.legend(loc="upper center", ncol=5, fontsize=10)
ax.set_aspect("equal"); ax.set_xlabel("X (mm): 0 = cola -> 2000 = proa"); ax.set_ylabel("Z (mm) desde la base")
ax.set_title(f"Lateral maestro (L01 = L02) con ranuras y paneles - t = {t:g} mm, frontal reubicado a X = {cad.FRONT_X}")
ax.grid(alpha=.25); fig.tight_layout(); fig.savefig(os.path.join(HERE, "img", "lateral_encastres.png"), facecolor="white"); plt.close(fig)

# 3) piezas (13) con cotas
P = G["pieces"]
fig, axs = plt.subplots(4, 4, figsize=(20, 16), dpi=90)
order = ["L01", "L02", "F", "R", "A", "C", "Piso", "T1", "T2", "T3", "E1", "E2", "E3"]
for ax in axs.flat: ax.set_axis_off()
for ax, k in zip(axs.flat, order + ["probeta"]):
    ax.set_axis_on()
    if k == "probeta":
        for q in G["probeta"]:
            fillg(ax, q["outer"], color="#fdebd0", ec="k", lw=.6)
            for h in q["holes"]: fillg(ax, h, color="white", ec="r", lw=.5)
        ax.set_title("Probeta (holguras 0.1/0.2/0.3/0.4 = 1-4 muescas)"); ax.set_aspect("equal"); continue
    pc = P[k]
    fillg(ax, pc["outer"], color="#dbe8f5", ec="k", lw=.6)
    for h in pc["holes"]: fillg(ax, h, color="white", ec="r", lw=.5)
    x0, y0, x1, y1 = pc["outer"].bounds
    ax.set_title(f"{k}: {x1 - x0:.1f} x {y1 - y0:.1f} mm"); ax.set_aspect("equal")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "img", "piezas.png"), facecolor="white"); plt.close(fig)


# 4) modelo 3D (STL) armado
def extrude(poly, h):
    tris = []
    tri = constrained_delaunay_triangles(poly)
    for tr in getattr(tri, "geoms", [tri]):
        c = list(tr.exterior.coords)[:3]
        tris.append([(x, y, 0) for x, y in c[::-1]]); tris.append([(x, y, h) for x, y in c])
    for ring in [poly.exterior] + list(poly.interiors):
        cs = list(ring.coords)
        for a, b in zip(cs[:-1], cs[1:]):
            tris.append([(a[0], a[1], 0), (b[0], b[1], 0), (b[0], b[1], h)]); tris.append([(a[0], a[1], 0), (b[0], b[1], h), (a[0], a[1], h)])
    return np.array(tris, float)


def solid(pc):
    g = pc["outer"]
    for h in pc["holes"]: g = g.difference(h)
    return extrude(g.simplify(0.3), t)


W = 1200.0 - 2 * t      # ancho interior
parts3d = []
# laterales: plano XZ (x = X, y = Z del perfil), espesor en Y. L01 en Y 0..t, L02 en Y W+t..W+2t
L = solid(P["L01"])
for y0 in (0.0, W + t):
    m = L.copy(); m = np.stack([m[..., 0], m[..., 2] + y0, m[..., 1]], -1); parts3d.append(m)


def panel3d(pc, origin, u, v, nrm):
    """Coloca un panel: x local (a lo largo, 0..1200) en Y del trineo, y local segun 'v', espesor segun 'nrm'."""
    m = solid(pc); o = np.array(origin, float)
    return o + m[..., 0:1] * u + m[..., 1:2] * v + (m[..., 2:3] - t / 2) * nrm


Y = np.array([0, 1, 0.0]); X = np.array([1, 0, 0.0]); Z = np.array([0, 0, 1.0])
ang = math.radians(108); uR = np.array([math.cos(ang), 0, math.sin(ang)]); nR = np.array([math.sin(ang), 0, -math.cos(ang)])
R1 = np.array([493.5, 0, 638.0]); B = R1 - 95 * uR
parts3d.append(panel3d(P["R"], B, Y, uR, nR))
parts3d.append(panel3d(P["A"], [530, 0, 542.5], Y, X, Z))
parts3d.append(panel3d(P["C"], [992.5, 0, 300], Y, Z, X))
parts3d.append(panel3d(P["F"], [cad.FRONT_X, 0, 300], Y, Z, X))
pz = solid(P["Piso"]); parts3d.append(np.array([992.5 + t / 2, t, 300 - t]) + pz[..., 1:2] * X + pz[..., 0:1] * Y + pz[..., 2:3] * Z)
tris = np.concatenate(parts3d)
with open(os.path.join(HERE, "modelo_3d.stl"), "wb") as fh:
    fh.write(b"trineo navideno rev02".ljust(80, b" ")); fh.write(struct.pack("<I", len(tris)))
    for tr in tris:
        n = np.cross(tr[1] - tr[0], tr[2] - tr[0]); n = n / (np.linalg.norm(n) or 1)
        fh.write(struct.pack("<12fH", *n, *tr[0], *tr[1], *tr[2], 0))
# render
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
fig = plt.figure(figsize=(16, 9), dpi=100)
for i, (el, az) in enumerate(((22, -60), (18, -120))):
    ax = fig.add_subplot(1, 2, i + 1, projection="3d")
    Lz = np.array([0.35, -0.55, 0.75]); Lz = Lz / np.linalg.norm(Lz)
    for j, m in enumerate(parts3d):
        base = np.array([0.85, 0.70, 0.52]) if j < 2 else np.array([0.93, 0.82, 0.64])
        nrm = np.cross(m[:, 1] - m[:, 0], m[:, 2] - m[:, 0]); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
        sh = 0.45 + 0.55 * np.abs(nrm @ Lz)
        ax.add_collection3d(Poly3DCollection(m, facecolors=np.clip(base[None] * sh[:, None], 0, 1), edgecolor="none"))
    ax.set_xlim(0, 2000); ax.set_ylim(-400, 1600); ax.set_zlim(0, 1000); ax.set_box_aspect((2000, 2000, 1000))
    ax.view_init(el, az); ax.set_axis_off()
fig.suptitle(f"Trineo armado (modelo 3D simplificado, t = {t:g} mm) - laterales + respaldo, asiento, cierre, frontal y piso")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "img", "modelo_3d.png"), facecolor="white"); plt.close(fig)
print("ok", len(tris), "triangulos")
