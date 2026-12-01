"""Costado del trineo (plantilla de corte laser) -> NC para Weihong NK300, fresa plana, corte pasante.

Toma la imagen de la plantilla, aisla un costado (la pieza grande en forma de S con volutas y filigrana),
lo escala al alto pedido y genera UN programa con la misma fresa:
  1. Agujeros de la filigrana y ranuras: contorno por dentro (la fresa a r del borde). Los agujeros donde
     la fresa no cabe se saltan (se informa cuantos). Los agujeros grandes llevan 2 puentes para que el
     trozo no salga despedido; los pequenos se vacian enteros (no queda trozo suelto).
  2. Contorno exterior por fuera, con puentes.
Todo en pasadas de 'step' con entrada en rampa, hasta THICK + THROUGH (pasa 0.3 mm a la mesa de sacrificio).
Formato: el de los .nc que ya funcionan en la maquina (ver ../logo_sanfelipe/logo_nk300.py).
Cero: X0 Y0 = centro de la pieza (rectangulo que la contiene), Z0 = cara superior del tablero.
Uso: python3 trineo.py IMAGEN [--alto 600] [--fresa 8]
"""
import argparse, math, os, sys
import numpy as np
import cv2
from PIL import Image
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, box
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "logo_sanfelipe"))
import logo as Lg               # noqa: E402  (fnum, ring_from)
import logo_nk300 as N          # noqa: E402  (formato NK300, parametros de corte)

THICK = 12.0          # espesor del tablero
THROUGH = 0.3         # pasa a la mesa de sacrificio
SHEET = (1200.0, 1200.0)
TAB_W, TAB_H = 10.0, 3.0          # puentes: ancho (en el borde de la pieza) y alto
TABS_OUTER = 8
BIG_HOLE = 2500.0     # mm2: agujeros mayores llevan puentes; menores se vacian enteros
SMOOTH = 0.4          # mm: suavizado de los bordes trazados (pixeles)
EXTRA = 0.05          # mm: margen para que simplificar curvas nunca acerque la fresa a la madera


# ------------------------------------------------------------------ imagen -> geometria
def trace(path, which=0, K=4, th=200):
    """Devuelve (outer_mask, holes_mask) de la 'which'-esima pieza mas grande (0 = la mayor) a escala K."""
    im = np.array(Image.open(path).convert("L"))
    big = cv2.resize(im, (im.shape[1] * K, im.shape[0] * K), interpolation=cv2.INTER_CUBIC)
    line = (big < th).astype(np.uint8)
    white = 1 - line
    n, lab, st, _ = cv2.connectedComponentsWithStats(white, connectivity=4)
    # fuera el fondo: lo que toca el borde de la imagen y lo que ocupa casi toda la hoja (el blanco del papel)
    Hh, Ww = line.shape
    bg_set = {i for i in range(n) if st[i, 2] > 0.85 * Ww or st[i, 3] > 0.85 * Hh}
    bg = lab[0, 0]
    order = [i for i in np.argsort(-st[:, 4]) if i not in bg_set and i != bg]
    idx = order[which]
    piece = lab == idx
    cs, _ = cv2.findContours(piece.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    filled = np.zeros_like(line); cv2.drawContours(filled, cs, -1, 1, -1)
    inner = [i for i in range(1, n) if i != idx and i not in bg_set and i != bg and filled[lab == i].all()]
    holes = np.isin(lab, inner)
    # ancho de las lineas del dibujo (a escala K): la linea de corte esta en su centro
    dt = cv2.distanceTransform(line, cv2.DIST_L2, 3)
    lw = 2 * float(np.percentile(dt[dt > 0], 75))
    return piece, holes, lw, big.shape


def mask_polys(mask, H):
    m = mask.astype(np.uint8) * 255
    cs, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    out = []
    if hier is None: return out
    hier = hier[0]
    P = lambda c: [(p[0][0] + 0.5, H - p[0][1] - 0.5) for p in c]
    for i, c in enumerate(cs):
        if hier[i][3] != -1 or len(c) < 3: continue
        holes = []; j = hier[i][2]
        while j != -1:
            if len(cs[j]) >= 3: holes.append(P(cs[j]))
            j = hier[j][0]
        out.append(Polygon(P(c), holes).buffer(0))
    return out


def geometry(path, alto, which=0):
    piece, holes, lw, shape = trace(path, which)
    H = shape[0]
    pc = mask_polys(piece, H)
    outer = unary_union([Polygon(p.exterior) for p in pc]).buffer(lw / 2)       # hasta el centro de la linea
    hp = [h.buffer(lw / 2) for h in mask_polys(holes, H)]
    x0, y0, x1, y1 = outer.bounds
    s = alto / (y1 - y0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    T = lambda g: affinity.scale(affinity.translate(g, -cx, -cy), s, s, origin=(0, 0))
    sm = lambda g: g.buffer(SMOOTH).buffer(-2 * SMOOTH).buffer(SMOOTH).simplify(0.05)
    outer = sm(T(outer))
    if outer.geom_type == "MultiPolygon": outer = max(outer.geoms, key=lambda g: g.area)
    outer = Polygon(outer.exterior)
    hp = [sm(T(h)) for h in hp]
    hp = [g for h in hp for g in getattr(h, "geoms", [h]) if not g.is_empty and g.area > 1.0]
    return outer, hp, s, lw * s


# ------------------------------------------------------------------ trayectorias
def levels(P):
    zend = -(THICK + THROUGH); out = []; z = 0.0
    while z > zend + 1e-6:
        z = max(zend, z - P["step"]); out.append(z)
    return out


def contour_with_tabs(nc, path_pts, ntabs, P, side_len_ok=True):
    """Contorno cerrado en niveles; en los niveles por debajo del alto del puente se levanta en los puentes.
    Entrada: rampa siguiendo el contorno desde el nivel anterior."""
    line = LineString(path_pts)
    L = line.length
    r = P["d"] / 2
    ztab = -THICK + TAB_H
    tabs = []
    if ntabs and L > ntabs * (TAB_W + 2 * r) * 3:
        for k in range(ntabs):
            sc = (k + 0.5) * L / ntabs
            tabs.append((sc - TAB_W / 2 - r, sc + TAB_W / 2 + r))
    # rampa inicial: empieza en s=0, que no esta en ningun puente (los puentes estan en (k+.5)L/n)
    step = 1.0
    pts = [line.interpolate(d) for d in np.arange(0, L, step)] + [line.interpolate(L)]
    sv = [min(d, L) for d in np.arange(0, L, step)] + [L]
    prev = 0.0
    nc.travel(path_pts[0][0], path_pts[0][1], P["travel_z"])
    for zl in levels(P):
        if nc.z > prev + 0.5: nc.plunge(prev + 0.5)
        zr0 = min(nc.z, prev + 0.5)
        for p, sp in zip(pts, sv):
            zt = zl
            if zl < ztab and any(a <= sp <= b for a, b in tabs): zt = ztab
            zr = max(zt, zr0 - sp * P["ramp"])            # rampa al principio de cada vuelta
            nc.feed(p.x, p.y, zr)
        # repaso del tramo de la rampa a la Z del nivel y vuelta POR EL MISMO CAMINO al inicio del contorno
        # (si se volviera en linea recta, la fresa cruzaria la madera)
        done = []
        for p, sp in zip(pts, sv):
            if sp > (zr0 - zl) / P["ramp"] + step: break
            zt = ztab if (zl < ztab and any(a <= sp <= b for a, b in tabs)) else zl
            nc.feed(p.x, p.y, zt); done.append((p, zt))
        for p, zt in reversed(done[:-1]):
            nc.feed(p.x, p.y, zt)
        prev = zl
    nc.travel(nc.x, nc.y, P["travel_z"])
    return len(tabs)


def pocket_hole(nc, hole, P):
    """Vacia un agujero pequeno entero (sin trozo suelto): anillos de dentro hacia fuera por nivel."""
    r = P["d"] / 2
    core = hole.buffer(-(r + EXTRA), join_style=1)
    rings = []; cur = core
    while not cur.is_empty:
        rings.append(cur); cur = cur.buffer(-P["over"], join_style=1)
    seq = [pts for g in reversed(rings) for pts in N._rings(g, True)]
    if not seq: return False
    prev = 0.0
    for zl in levels(P):
        first = True
        for pts in seq:
            pts = Lg.ring_from(pts, nc.x if nc.x is not None else pts[0][0], nc.y if nc.y is not None else pts[0][1])
            if not first and abs(nc.z - zl) < 1e-6 and LineString([(nc.x, nc.y), pts[0]]).within(core.buffer(1e-3)):
                nc.feed(pts[0][0], pts[0][1])
                for q in pts[1:]: nc.feed(q[0], q[1])
            else:
                Lg.ramp_ring(nc, pts, prev, zl)
            first = False
        prev = zl
    nc.travel(nc.x, nc.y, P["travel_z"])
    return True


def build(img, alto, d, which=0):
    P = N.cut_params(d)
    Lg.TRAVEL_Z = P["travel_z"]; Lg.RAMP = P["ramp"]
    r = d / 2
    outer, holes, s, lw = geometry(img, alto, which)
    nc = N.NK300(P, "trineo")
    nc.cur_feed = P["feed"]
    rep = {"agujeros": len(holes), "vaciados": 0, "contorneados": 0, "con_puentes": 0, "sin_fresa": 0, "puentes_ext": 0}
    # agujeros, de arriba abajo y de izquierda a derecha
    for h in sorted(holes, key=lambda g: (-round(g.centroid.y / 40), g.centroid.x)):
        core = h.buffer(-(r + EXTRA), join_style=1)
        if core.is_empty:
            rep["sin_fresa"] += 1; continue
        if h.area < BIG_HOLE:
            pocket_hole(nc, h, P); rep["vaciados"] += 1
        else:
            for g in getattr(core, "geoms", [core]):
                for pts in N._rings(g, True):        # contorno por dentro del agujero
                    nt = contour_with_tabs(nc, pts, 2, P)
                    rep["con_puentes"] += 1 if nt else 0
            rep["contorneados"] += 1
    # contorno exterior por fuera
    path = outer.buffer(r + EXTRA, join_style=1).simplify(N.SIMPLIFY)
    ext = list(path.exterior.coords)
    if Polygon(ext).exterior.is_ccw: ext = ext[::-1]          # horario por fuera
    rep["puentes_ext"] = contour_with_tabs(nc, ext, TABS_OUTER, P)
    return nc, outer, holes, P, rep


def material(outer, holes):
    return outer.difference(unary_union(holes)) if holes else outer


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("img"); ap.add_argument("--alto", type=float, default=600); ap.add_argument("--fresa", type=float, default=8)
    ap.add_argument("--punta", choices=["plana", "bola"], default="plana")
    a = ap.parse_args()
    if a.punta == "bola":
        # con punta de bola, para que la pared salga recta hasta la cara de abajo la punta baja un radio mas
        THROUGH = a.fresa / 2 + 0.3
    nc, outer, holes, P, rep = build(a.img, a.alto, a.fresa)
    os.makedirs(os.path.join(HERE, "nc"), exist_ok=True)
    name = f"trineo_costado_{a.alto:g}mm_{a.punta}{a.fresa:g}.nc"
    txt = nc.end()
    open(os.path.join(HERE, "nc", name), "w", newline="").write(txt)
    x0, y0, x1, y1 = outer.bounds
    print(f"{name}: {len(nc.lines)} lineas, ~{nc.minutes():.0f} min; pieza {x1 - x0:.0f} x {y1 - y0:.0f} mm; {rep}")
    import pickle
    pickle.dump((outer, holes), open(os.path.join(HERE, "nc", name.replace(".nc", ".geom.pkl")), "wb"))
