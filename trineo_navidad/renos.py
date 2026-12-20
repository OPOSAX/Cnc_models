"""RENO VOLANDO de madera (diseno propio), del tamano de la plancha.

Pose de vuelo: patas delanteras dobladas hacia adelante, traseras estiradas hacia atras, cuerpo inclinado hacia
arriba, cuernos hacia atras. Como no toca el suelo, se para sobre un SOPORTE:
  * POSTE (trapecio) que encastra a media madera en una ranura de la panza del reno (perpendicular al reno),
  * PIE largo (paralelo al reno) que encastra a media madera con la parte de abajo del poste.
Todo sale de UNA plancha 1220 x 2440 (cero abajo a la izquierda, X 1220, Y 2440). Para 2 renos: 2 planchas.

Uso: python3 renos.py [--fresa 12.7] [--t 15]      -> renos/ (NC, DXF, _geom_<fresa>.pkl)
"""
import argparse, json, os, pickle
import numpy as np
from shapely.geometry import Polygon, LineString, Point, box, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity
import cad
import cad4 as C
from cad import N

HERE = cad.HERE
OUT = "renos"
PREFIX = "RENO"
SHEET_W, SHEET_L = 1220.0, 2440.0
MRG = 25.0
GAP = round(2 * (12.7 + cad.EXTRA) + 6.0, 1)      # separacion entre piezas (vale para fresa de 12.7 y menores)
TILT = 8.0            # grados: el reno sube hacia adelante
LAP = 70.0            # media madera poste / panza
LAP_FOOT = 50.0       # media madera poste / pie
FLY = 130.0           # altura de la pezuna mas baja sobre el suelo
POST_TOP, POST_BOT = 170.0, 520.0
FOOT_L, FOOT_H = 1000.0, 100.0


def smooth(pts, n=3, closed=True):
    P = [np.array(p, float) for p in pts]
    for _ in range(n):
        Q = []
        rng = range(len(P)) if closed else range(len(P) - 1)
        for i in rng:
            a, b = P[i], P[(i + 1) % len(P)]
            Q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        P = Q if closed else [P[0]] + Q + [P[-1]]
    return [tuple(p) for p in P]


def limb(pts, w0, w1=None, n=2):
    """pata o rama: polilinea suavizada con grosor que pasa de w0 a w1."""
    w1 = w0 if w1 is None else w1
    P = smooth(pts, n, closed=False)
    tot = LineString(P).length; acc = 0.0; parts = []
    for a, b in zip(P[:-1], P[1:]):
        s = LineString([a, b]); m = acc + s.length / 2; acc += s.length
        parts.append(s.buffer((w0 + (w1 - w0) * m / tot) / 2, cap_style=1, join_style=1))
    return unary_union(parts)


def reindeer_design():
    """silueta en unidades de diseno, mirando a la derecha."""
    body = Polygon(smooth([(300, 620), (360, 700), (600, 735), (900, 722), (1150, 745), (1290, 695), (1335, 600),
                           (1285, 515), (1100, 495), (850, 500), (600, 515), (400, 540)], 3))
    neck = Polygon(smooth([(1170, 715), (1290, 830), (1390, 900), (1460, 912), (1478, 860), (1405, 775),
                           (1345, 650), (1300, 555)], 2))
    head = Polygon(smooth([(1400, 880), (1440, 935), (1520, 945), (1612, 908), (1702, 872), (1715, 838),
                           (1682, 818), (1590, 820), (1500, 834), (1430, 845)], 3))
    ear = Polygon(smooth([(1442, 922), (1370, 980), (1335, 975), (1368, 946), (1424, 898)], 2))
    tail = Polygon(smooth([(325, 690), (250, 735), (226, 718), (268, 668), (312, 640)], 2))
    legs = [
        limb([(1235, 570), (1295, 425), (1420, 385), (1510, 425)], 84, 50),     # delantera, doblada hacia adelante
        limb([(1120, 540), (1125, 385), (1215, 280), (1320, 262)], 76, 48),     # delantera del otro lado
        limb([(470, 590), (340, 470), (185, 430), (45, 425)], 100, 50),         # trasera, estirada hacia atras
        limb([(610, 560), (520, 400), (380, 290), (235, 232)], 90, 48),         # trasera del otro lado
    ]
    A = [limb([(1470, 925), (1462, 1020), (1405, 1100), (1312, 1152), (1200, 1172), (1095, 1152)], 56, 34),
         limb([(1438, 1062), (1495, 1122), (1512, 1205)], 42, 30),
         limb([(1342, 1138), (1365, 1218), (1355, 1285)], 40, 30),
         limb([(1222, 1170), (1218, 1252), (1188, 1305)], 38, 28),
         limb([(1467, 985), (1540, 992), (1588, 1032)], 38, 28),               # punta de la frente
         limb([(1512, 925), (1575, 1008), (1615, 1100), (1625, 1190)], 50, 30),  # cuerno del otro lado
         limb([(1593, 1052), (1662, 1072), (1705, 1122)], 38, 28)]
    g = unary_union([body, neck, head, ear, tail] + legs + A)
    g = g.buffer(12, join_style=1).buffer(-12, join_style=1)       # redondea rincones
    if isinstance(g, MultiPolygon): g = max(g.geoms, key=lambda q: q.area)
    g = Polygon(g.exterior, [h for h in g.interiors if Polygon(h).area > 6000])   # tapa agujeritos que no sirven
    eye = Point(1572, 872).buffer(18)
    return g, eye


def build_reindeer(H):
    """reno en mm reales: H de alto (con cuernos), y=0 = pezuna mas baja."""
    g, eye = reindeer_design()
    org = g.centroid
    g = affinity.rotate(g, TILT, origin=org); eye = affinity.rotate(eye, TILT, origin=org)
    x0, y0, x1, y1 = g.bounds
    s = H / (y1 - y0)
    g = affinity.scale(g, s, s, origin=(x0, y0)); eye = affinity.scale(eye, s, s, origin=(x0, y0))
    dx, dy = -g.bounds[0], -g.bounds[1]
    return affinity.translate(g, dx, dy), affinity.translate(eye, dx, dy), s


def belly_slot(rein, t, c, r):
    """ranura vertical desde la panza, bajo el centro de gravedad (para el poste)."""
    cx = rein.centroid.x
    v = LineString([(cx, -10), (cx, rein.bounds[3] + 10)]).intersection(rein)
    segs = list(getattr(v, "geoms", [v]))
    seg = max(segs, key=lambda q: q.length)                # el tramo del cuerpo
    yb = min(p[1] for p in seg.coords)
    w = t + c
    slot = box(cx - w / 2, yb - 5, cx + w / 2, yb + LAP + r + 1.0)    # + radio: el redondeo de la fresa no estorba
    g = rein.difference(slot)
    return Polygon(g.exterior, list(g.interiors)), cx, yb


def post_piece(t, c, r, height):
    """poste: trapecio; ranura desde arriba (panza) y desde abajo (pie), ambas al centro."""
    w = t + c
    P = Polygon([(-POST_BOT / 2, 0), (POST_BOT / 2, 0), (POST_TOP / 2, height), (-POST_TOP / 2, height)])
    P = P.difference(box(-w / 2, height - (LAP + r + 1.0), w / 2, height + 1))
    P = P.difference(box(-w / 2, -1, w / 2, LAP_FOOT + r + 1.0))
    return Polygon(P.exterior)


def foot_piece(t, c, r):
    """pie: tabla larga con ranura desde arriba al centro (el poste entra desde arriba)."""
    w = t + c
    F = box(-FOOT_L / 2, 0, FOOT_L / 2, FOOT_H).difference(box(-w / 2, LAP_FOOT - r - 1.0, w / 2, FOOT_H + 1))
    return Polygon(F.exterior)


def tab_points_renos(part):
    """6 puentes repartidos por el contorno, solo donde la pieza es ancha y lejos de las ranuras."""
    o = part["outer"]; L = o.exterior.length
    thick = o.buffer(-30)
    cand = [o.exterior.interpolate(i * L / 800) for i in range(800)]
    cand = [p for p in cand if thick.distance(p) < 31.0]
    av = part.get("avoid")
    if av is not None: cand = [p for p in cand if av.distance(p) > 45]
    idx = [int((i + 0.5) * len(cand) / 6) for i in range(6)]
    return [cand[i] for i in idx]


def place_free(shape, free, occupied, step=10.0):
    """donde poner 'shape' (probando giros) dentro de 'free' sin acercarse a 'occupied' menos de GAP."""
    best = None
    for ang in (0, 90, 180, 270):
        g = affinity.rotate(shape, ang, origin=(0, 0))
        x0, y0, x1, y1 = g.bounds
        fx0, fy0, fx1, fy1 = free.bounds
        for yy in np.arange(fy0 - y0, fy1 - y1 + 0.01, step):
            hit = None
            for xx in np.arange(fx0 - x0, fx1 - x1 + 0.01, step):
                q = affinity.translate(g, xx, yy)
                if q.distance(occupied) >= GAP:
                    hit = q; break
            if hit is not None:
                key = -hit.bounds[3]           # lo mas lejos del reno posible: arriba (Y alto)
                if best is None or key < best[0]: best = (key, hit, ang)
    return best


def layout(d, t=15.0, c=0.4):
    r = d / 2
    H = SHEET_W - 2 * MRG
    rein, eye, s = build_reindeer(H)
    rein_s, cx, yb = belly_slot(rein, t, c, r)
    lap_d = LAP + r + 1.0                       # hondo de cada ranura (panza y poste)
    post_h = FLY + yb + 2 * lap_d               # el reno se apoya: fondo de su ranura sobre el fondo de la del poste
    post = post_piece(t, c, r, post_h)
    foot = foot_piece(t, c, r)
    # en la plancha: alto del reno a lo ancho (X), largo a lo largo (Y); (x,y) -> (X=y, Y=x) y espejo -> giro puro
    def to_sheet(g):
        return affinity.rotate(g, 90, origin=(0, 0))          # (x,y)->(-y,x)
    R0 = to_sheet(rein_s); E0 = to_sheet(eye)
    dx, dy = MRG - R0.bounds[0], MRG - R0.bounds[1]
    RS, ES = affinity.translate(R0, dx, dy), affinity.translate(E0, dx, dy)
    SZ = affinity.translate(to_sheet(box(cx - 40, yb - 20, cx + 40, yb + LAP + 40)), dx, dy)
    free = box(MRG, MRG, SHEET_W - MRG, SHEET_L - MRG)
    pf = place_free(foot, free, RS)
    if pf is None: raise SystemExit("no cabe el pie")
    FS = pf[1]
    pp = place_free(post, free, unary_union([RS, FS]))
    if pp is None: raise SystemExit("no cabe el poste")
    PS = pp[1]
    avoid = lambda g: g.envelope.difference(g).buffer(2)
    parts = [dict(name="RENO", kind="RENO", outer=Polygon(RS.exterior), holes=[ES] + [Polygon(h) for h in RS.interiors], avoid=SZ),
             dict(name="POSTE", kind="POSTE", outer=PS, holes=[], avoid=avoid(PS)),
             dict(name="PIE", kind="PIE", outer=FS, holes=[], avoid=avoid(FS))]
    world = dict(lap_d=lap_d, rein=rein_s, eye=eye, post=post, foot=foot, cx=cx, yb=yb, post_h=post_h, scale=s)
    return parts, world


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresa", type=float, default=12.7)
    ap.add_argument("--t", type=float, default=15.0)
    ap.add_argument("--holgura", type=float, default=0.4)
    ap.add_argument("--espuma", action="store_true", help="poliestireno extruido (XPS): puentes gruesos, avance alto")
    a = ap.parse_args()
    d, t, c = a.fresa, a.t, a.holgura; r = d / 2
    global FOOT_H, LAP_FOOT, PREFIX
    if a.espuma:
        cad.TAB_W, cad.TAB_H = 30.0, 10.0          # en espuma un puente de 3 mm se rompe solo
        FOOT_H, LAP_FOOT = 150.0, 75.0              # pie mas alto: la espuma es blanda
        PREFIX = "RENOXPS"
    os.makedirs(os.path.join(HERE, OUT), exist_ok=True)
    parts, W = layout(d, t, c)
    orig = C.tab_points
    C.tab_points = lambda p: tab_points_renos(p) if p.get("kind") in ("RENO", "POSTE", "PIE") else orig(p)
    P = N.cut_params(d); P["travel_z"] = 15.0
    if a.espuma: P.update(feed=3000, finish_feed=3000, plunge=1000, step=round((t + cad.THROUGH) / 4 + 0.01, 2))
    elif d >= 12: P.update(feed=2000, finish_feed=1800, plunge=600)
    else: P.update(feed=1200, finish_feed=1000, plunge=400, step=1.5)      # fresa delgada y larga: suave
    tag = f"t{t:g}_plana{d:g}"
    name = f"{PREFIX}_volando_{tag}.nc"
    nc = C.build_nc(parts, P, t, f"{PREFIX} volando (reno + poste + pie) fresa {d:g}")
    lines = nc.end().splitlines()
    i = next(k for k, l in enumerate(lines) if l.startswith("M3"))
    lines.insert(i + 1, "G1Z20.F60.")                                        # 5 s en el aire: ver que gira
    open(os.path.join(HERE, OUT, name), "w", newline="").write("\r\n".join(lines) + "\r\n")
    pr = [] if a.espuma else cad.probeta(t, r, P)          # la probeta es para madera
    if not a.espuma: open(os.path.join(HERE, OUT, f"{PREFIX}_probeta_{tag}.nc"), "w", newline="").write(C.build_nc(pr, P, t, "probeta").end())
    for p in parts:
        cad.write_dxf(os.path.join(HERE, OUT, f"{p['name']}{'_XPS' if a.espuma else ''}.dxf"), p["outer"], p["holes"])
    pickle.dump(dict(pieces={}, sheets=[], probeta=pr, secs={}, t=t, d=d, tip="plana", through=cad.THROUGH, prefix=PREFIX,
                     ncdir=OUT, extra={name: [{k: v for k, v in p.items() if k != "avoid"} for p in parts]}, tag=tag,
                     pocket_depth=0.0, line_depth=C.LINE_D, neon_d=cad.NEON_D, nslots=0, world=W,
                     tab_w=cad.TAB_W, tab_h=cad.TAB_H),
                open(os.path.join(HERE, OUT, f"_geom_{'xps_' if a.espuma else ''}{d:g}.pkl"), "wb"))
    rb = W["rein"].bounds
    print(json.dumps(dict(archivo=name, minutos=round(nc.minutes()), reno_largo=round(rb[2]), reno_alto=round(rb[3]),
                          poste_alto=round(W["post_h"]), escala=round(W["scale"], 3)), ensure_ascii=False))


if __name__ == "__main__":
    main()
