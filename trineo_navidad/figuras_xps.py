"""FIGURAS DE NAVIDAD en el sobrante de la plancha de XPS (50 mm) donde se corto el reno.

La plancha que quedo tiene el hueco del reno. Se vuelve a poner IGUAL que antes (misma esquina en el cero,
misma cara arriba) y se cortan figuras en los espacios libres, lejos del hueco y de los agujeros de los tornillos:
campanas dobles con mono, estrella, arbol y bola. Fresa plana de 6 mm de 2 filos (la que corto el reno):
12000 rpm, avance 1500, 8 pasadas, 6 puentes de 30 x 10 por figura.

Uso: python3 figuras_xps.py
"""
import json, math, os, pickle
import numpy as np
from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
import cad
import cad4 as C
import reno_xps
from cad import N

HERE = cad.HERE; OUT = "reno_xps"; T = 50.0
D = 6.0; RPM = 12000; FEED = 1500; PASADAS = 8
HOLE_R = 4.0          # el hueco del reno se corto con fresa de 6 (y antes en parte con la de 8): borde a 4 mm del dibujo
CLEAR_HOLE = 35.0     # del corte nuevo al hueco del reno (por si la plancha no queda exactamente en el mismo lugar)
CLEAR_EDGE = 25.0     # del corte nuevo al borde de la plancha
CLEAR_SCREW = 15.0    # de la figura a los agujeros viejos de los tornillos (que no quede un agujero en la figura)
GAP = 25.0            # entre cortes de figuras vecinas
OLD_SCREWS = [(40, 40), (1180, 40), (40, 2400), (1180, 2400), (610, 40), (1180, 600), (40, 1700), (610, 2400),
              (900, 400), (40, 600), (1180, 1900), (300, 1250)]


def smooth(g, r=8.0):
    """redondea esquinas (las de adentro quedan con radio mayor que la fresa)."""
    return g.buffer(r, join_style=1).buffer(-2 * r, join_style=1).buffer(r, join_style=1)


def campana(h):
    """campana de alto h (con badajo), boca abajo en y=0, centrada en x=0."""
    prof = [(0.00, 0.50), (0.05, 0.50), (0.09, 0.45), (0.16, 0.39), (0.26, 0.34), (0.40, 0.305), (0.56, 0.285),
            (0.70, 0.275), (0.80, 0.26), (0.88, 0.225), (0.94, 0.16), (0.98, 0.08), (1.00, 0.00)]
    w = h * 1.0
    right = [(x * w, y * h) for y, x in prof]
    left = [(-x, y) for x, y in reversed(right)]
    body = Polygon(right + left[1:])
    badajo = Point(0, -0.05 * h).buffer(0.09 * h)
    asa = Point(0, 1.0 * h).buffer(0.07 * h)
    return smooth(unary_union([body, badajo, asa]), 0.02 * h)


def mono(s):
    """mono (lazo) de ancho ~2.2 s, centrado en (0,0)."""
    loop = affinity.scale(Point(0, 0).buffer(1), 0.50 * s, 0.36 * s)
    l = affinity.rotate(affinity.translate(loop, -0.48 * s, 0), -25, origin=(0, 0))
    r = affinity.rotate(affinity.translate(loop, 0.48 * s, 0), 25, origin=(0, 0))
    cola = Polygon([(-0.08 * s, 0), (0.08 * s, 0), (0.12 * s, -0.75 * s), (0.02 * s, -0.62 * s), (-0.06 * s, -0.78 * s)])
    colas = [affinity.rotate(cola, 25, origin=(0, 0)), affinity.rotate(cola, -25, origin=(0, 0))]
    nudo = Point(0, 0).buffer(0.17 * s)
    return smooth(unary_union([l, r, nudo] + colas), 0.03 * s)


def campanas_dobles(h):
    """dos campanas inclinadas colgando de un mono."""
    b = campana(h)
    top = (0, 1.0 * h)
    b1 = affinity.rotate(affinity.translate(b, -0.24 * h, 0), -20, origin=(-0.24 * h, h))   # bocas hacia afuera
    b2 = affinity.rotate(affinity.translate(b, 0.24 * h, 0), 20, origin=(0.24 * h, h))
    m = affinity.translate(mono(0.55 * h), 0, 1.24 * h)
    return smooth(unary_union([b1, b2, m]), 0.015 * h)


def estrella(R):
    pts = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        rr = R if i % 2 == 0 else R * 0.45
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    return smooth(Polygon(pts), 0.04 * R)


def arbol(h):
    w = 0.68 * h
    pisos = []
    for k, (y0, y1, ww) in enumerate([(0.15, 0.50, 1.0), (0.38, 0.72, 0.78), (0.60, 0.92, 0.55)]):
        pisos.append(Polygon([(-ww * w / 2, y0 * h), (ww * w / 2, y0 * h), (0, y1 * h)]))
    tronco = box(-0.07 * h, 0, 0.07 * h, 0.17 * h)
    punta = affinity.translate(estrella(0.09 * h), 0, 0.93 * h)
    return smooth(unary_union(pisos + [tronco, punta]), 0.012 * h)


def bola(dd):
    ball = Point(0, 0).buffer(dd / 2)
    tapa = box(-0.13 * dd, 0.44 * dd, 0.13 * dd, 0.58 * dd)
    argolla = Point(0, 0.62 * dd).buffer(0.07 * dd)
    return smooth(unary_union([ball, tapa, argolla]), 0.02 * dd)


def figuras():
    """(nombre, forma) de mayor a menor; se ponen las que quepan."""
    return [("CAMPANAS_1", campanas_dobles(270)), ("CAMPANAS_2", campanas_dobles(270)),
            ("ARBOL_1", arbol(480)), ("ARBOL_2", arbol(480)),
            ("ESTRELLA_1", estrella(190)), ("ESTRELLA_2", estrella(190)),
            ("BOLA_1", bola(240)), ("BOLA_2", bola(240)),
            ("CAMPANA_1", campana(260))]


def colocar(shapes, reno):
    r = D / 2
    sheet = box(0, 0, 1220, 2440)
    keep_in = sheet.buffer(-(CLEAR_EDGE + r))                  # donde puede estar la figura
    bad = [reno.buffer(HOLE_R + CLEAR_HOLE + r)] + [Point(p).buffer(CLEAR_SCREW + 2) for p in OLD_SCREWS]
    placed = []
    for name, g in shapes:
        g = affinity.translate(g, -g.centroid.x, -g.centroid.y)
        best = None
        for ang in range(-30, 31, 10):
            q0 = affinity.rotate(g, ang, origin=(0, 0))
            x0, y0, x1, y1 = q0.bounds
            for yy in np.arange(keep_in.bounds[1] - y0, keep_in.bounds[3] - y1 + 0.01, 20):
                for xx in np.arange(keep_in.bounds[0] - x0, keep_in.bounds[2] - x1 + 0.01, 20):
                    q = affinity.translate(q0, xx, yy)
                    if not keep_in.contains(q): continue
                    if any(b.intersects(q) for b in bad): continue
                    if any(p.distance(q) < GAP + 2 * r for _, p in placed): continue
                    key = (yy + y0, xx + x0)              # de abajo hacia arriba, de izquierda a derecha
                    if best is None or key < best[0]: best = (key, q)
                    break
        if best: placed.append((name, best[1]))
    return placed


def tabs6(part):
    o = part["outer"]; L = o.exterior.length
    thick = o.buffer(-25)
    cand = [o.exterior.interpolate(i * L / 1200) for i in range(1200)]
    cand = [p for p in cand if thick.distance(p) < 26.0]
    idx = [int((i + 0.5) * len(cand) / 6) for i in range(6)]
    return [cand[i] for i in idx]


def main():
    reno, _ = reno_xps.contorno()
    placed = colocar(figuras(), reno)
    cad.TAB_W, cad.TAB_H = 30.0, 10.0
    parts = [dict(name=n, kind="FIG", outer=Polygon(g.exterior), holes=[]) for n, g in placed]
    orig = C.tab_points
    C.tab_points = lambda p: tabs6(p) if p.get("kind") == "FIG" else orig(p)
    P = N.cut_params(D); P["travel_z"] = 15.0
    P.update(feed=FEED, finish_feed=FEED, plunge=FEED // 2, rpm=RPM, step=round((T + cad.THROUGH) / PASADAS + 0.01, 2))
    tag = f"t{T:g}_plana{D:g}_s{RPM // 1000}k"; name = f"FIGURAS_XPS_{tag}.nc"
    nc = C.build_nc(parts, P, T, "Figuras de Navidad XPS 50 fresa 6")
    lines = nc.end().splitlines()
    i = next(k for k, l in enumerate(lines) if l.startswith("M3"))
    lines.insert(i + 1, "G1Z20.F60.")
    open(os.path.join(HERE, OUT, name), "w", newline="").write("\r\n".join(lines) + "\r\n")
    for p in parts: cad.write_dxf(os.path.join(HERE, OUT, f"{p['name']}.dxf"), p["outer"], [])
    pickle.dump(dict(pieces={}, sheets=[], probeta=[], secs={}, t=T, d=D, tip="plana", through=cad.THROUGH, prefix="FIGURAS_XPS",
                     ncdir=OUT, extra={name: parts}, tag=tag, pocket_depth=0.0, line_depth=C.LINE_D, neon_d=cad.NEON_D,
                     nslots=0, tab_w=cad.TAB_W, tab_h=cad.TAB_H, rpm=RPM), open(os.path.join(HERE, OUT, "_geom_figuras_6.pkl"), "wb"))
    path = unary_union([p["outer"] for p in parts]).buffer(D / 2)
    print(json.dumps(dict(archivo=name, minutos=round(nc.minutes()), lineas=len(lines),
                          figuras={n: [round(g.bounds[2] - g.bounds[0]), round(g.bounds[3] - g.bounds[1])] for n, g in placed},
                          no_caben=[n for n, _ in figuras() if n not in dict(placed)],
                          dist_hueco=round(path.distance(reno.buffer(HOLE_R)), 1),
                          dist_tornillos=round(min(path.distance(Point(p)) for p in OLD_SCREWS), 1))))


if __name__ == "__main__":
    main()
