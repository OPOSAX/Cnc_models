"""Dibuja img/trineo_costado.png: pieza trazada (gris), agujeros cortados / saltados y trayectorias."""
import os, re, sys, pickle
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from shapely.ops import unary_union
here = os.path.dirname(os.path.abspath(__file__))
name = sys.argv[1]; d = float(sys.argv[2])
outer, holes = pickle.load(open(os.path.join(here, "nc", name.replace(".nc", ".geom.pkl")), "rb"))
fig, ax = plt.subplots(1, 2, figsize=(17, 11), dpi=110)
def fill(a, g, **k):
    for p in getattr(g, "geoms", [g]):
        a.fill(*p.exterior.xy, **k)
for a in ax:
    fill(a, outer, color="#d9c4a0", ec="k", lw=.6)
    for h in holes:
        ok = not h.buffer(-d / 2).is_empty
        fill(a, h, color="white" if ok else "#f2b0b0", ec="k", lw=.4)
p = {"X": None, "Y": None, "Z": None}; g = None; cut = []; zc = []; rap = []
for l in open(os.path.join(here, "nc", name)).read().splitlines():
    m = re.match(r"G([01])(?!\d)", l)
    if m: g = m.group(1)
    new = dict(p)
    for k in "XYZ":
        mm = re.search(k + r"(-?[\d.]+)", l)
        if mm: new[k] = float(mm.group(1))
    if None not in p.values() and None not in new.values() and (new["X"], new["Y"]) != (p["X"], p["Y"]):
        (rap if g == "0" else cut).append([(p["X"], p["Y"]), (new["X"], new["Y"])])
        if g == "1": zc.append(min(p["Z"], new["Z"]))
    p = new
lc = LineCollection(cut, array=zc, cmap="viridis", lw=.5); ax[1].add_collection(lc)
ax[1].add_collection(LineCollection(rap, colors="0.6", lw=.3))
ax[0].set_title("Pieza trazada: madera (beige); agujeros que se cortan (blanco)\ny agujeros donde la fresa de %g mm no cabe (rojo, quedan sin cortar)" % d)
ax[1].set_title("Trayectorias (color = Z; las subidas en el contorno son los puentes)")
plt.colorbar(lc, ax=ax[1], fraction=.04, label="Z (mm)")
for a in ax:
    a.plot(0, 0, "r+", ms=14, mew=2); a.set_aspect("equal"); a.autoscale(); a.set_xlabel("X (mm)"); a.set_ylabel("Y (mm)")
os.makedirs(os.path.join(here, "img"), exist_ok=True)
plt.tight_layout(); fig.savefig(os.path.join(here, "img", name.replace(".nc", ".png")), facecolor="white")
print("ok")
