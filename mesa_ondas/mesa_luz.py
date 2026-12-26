"""MESA ESCULTORICA CON LUZ INVISIBLE, segun la especificacion del usuario
(Mesa_Parametrica_CNC_Iluminacion_Inteligente.pdf, rev. 0, 26 dic 2026).

- Perfil XZ de la costilla: nodos de la curva superior interpolados con f(t)=3t^2-2t^3; Zinf = Zsup - 90 (banda
  vertical); extremos cerrados y esquinas convexas redondeadas (r 8) sin tocar las superficies de apoyo.
- 22 costillas de 18 mm: R01 y R22 tapas (solo alojamientos ciegos de 5 mm para los travesanos, por la cara de
  adentro), R02-R21 con los 5 pasos de travesano T1-T5 (26 x 26) y los 4 pasos de cassette LED L1-L4 (22 x 22).
  Las esquinas de los cuadrados llevan "hueso de perro" para que el cuadrado entre entero con fresa de 6 mm.
- Anidado: 6 costillas por plancha (3 x 2), 4 planchas; puentes 10 x 3 en los flancos (nunca en los apoyos).
- Probeta: un trozo de 160 x 110 con un paso T, un paso L y un alojamiento ciego, para probar el ajuste.
Maquina Weihong NK300 (mismo formato de los NC que ya funcionan), cero abajo a la izquierda, Z0 sobre el terciado.

Uso: python3 mesa_luz.py [--t 18] [--fresa 6]
"""
import argparse, json, math, os, pickle, sys
import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "trineo_navidad"))
import cad
import cad2
import cad4 as C
from cad import N, TR

SHEET_X, SHEET_Y = 1220.0, 2440.0
NODES_X = [0, 25, 55, 255, 295, 525, 575, 805, 845, 1045, 1075, 1100]
NODES_Z = [375, 388, 388, 90, 90, 388, 388, 90, 90, 388, 388, 375]
BAND = 90.0
T_CENTERS = [(30, 343), (275, 45), (550, 343), (825, 45), (1070, 343)]
T_SIZE = 26.0
L_POS = [(75, -53), (505, -51), (595, -51), (1025, -53)]   # revision: PDF X 70/500/600/1030, Zsup-45 (ver ligamentos)
L_SIZE = 22.0
POCKET_D = 5.0
N_RIBS = 22
PITCH, CENTRAL_EXTRA = 27.6, 8.4
ROUND = 8.0


def zsup(x):
    for i in range(len(NODES_X) - 1):
        if NODES_X[i] <= x <= NODES_X[i + 1]:
            t = (x - NODES_X[i]) / (NODES_X[i + 1] - NODES_X[i]); f = 3 * t * t - 2 * t ** 3
            return NODES_Z[i] + (NODES_Z[i + 1] - NODES_Z[i]) * f
    raise ValueError(x)


def profile():
    xs = np.unique(np.concatenate([np.linspace(0, 1100, 1101), NODES_X]))
    top = [(x, zsup(x)) for x in xs]
    bot = [(x, max(0.0, zsup(x) - BAND)) for x in xs[::-1]]
    g = Polygon(top + bot).buffer(0)
    g = g.buffer(-ROUND, join_style=1).buffer(ROUND, join_style=1)        # redondea esquinas convexas (extremos)
    return g.intersection(box(0, 0, 1100, 388))


def square_dogbone(cx, cy, s, r):
    """cuadrado s x s con hueso de perro en las 4 esquinas (la fresa de radio r llega a la esquina)."""
    q = box(cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2)
    rr = r + 0.3; k = rr / math.sqrt(2)
    bones = [Point(cx + sx * (s / 2 - k), cy + sy * (s / 2 - k)).buffer(rr, quad_segs=16) for sx in (-1, 1) for sy in (-1, 1)]
    return unary_union([q] + bones)


def rib_features(r):
    T = [square_dogbone(x, z, T_SIZE, r) for x, z in T_CENTERS]
    L = [square_dogbone(x, zsup(x) + dz, L_SIZE, r) for x, dz in L_POS]
    return T, L


def ligaments(g, feats):
    """madera minima: de cada abertura al borde y entre aberturas; y ancho minimo de la banda (normal a la curva)."""
    out = {}
    for k, f in feats.items(): out[k] = round(g.exterior.distance(f), 1)
    allf = list(feats.items())
    pair = min((a[1].distance(b[1]), a[0] + "-" + b[0]) for i, a in enumerate(allf) for b in allf[i + 1:])
    w = min(2 * r for r in np.arange(5, 60, 0.5) if g.buffer(-r).geom_type == "MultiPolygon" or g.buffer(-r).is_empty)
    return out, (round(pair[0], 1), pair[1]), w


def place(g, k):
    """costilla local (x 0..1100, y 0..388) -> plancha: girada 90 grados, 3 columnas x 2 filas."""
    col, row = k % 3, k // 3
    X0 = 15.0 + col * (388 + 12.0); Y0 = 15.0 + row * (1100 + 20.0)
    q = affinity.rotate(g, 90, origin=(0, 0))                    # (x, y) -> (-y, x)
    return affinity.translate(q, X0 + 388, Y0)


def tab_local():
    """6 puentes en los flancos de la cinta (lejos de apoyos del vidrio, patas y extremos)."""
    pts = []
    for x in (150, 400, 700, 950):                                # flancos: cara de arriba
        pts.append(Point(x, zsup(x)))
    for x in (160, 940):                                          # cara de abajo, flancos de los extremos
        pts.append(Point(x, zsup(x) - BAND))
    return pts


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--t", type=float, default=18.0); ap.add_argument("--fresa", type=float, default=6.0)
    a = ap.parse_args(); t, d = a.t, a.fresa; r = d / 2
    g = profile(); T, L = rib_features(r)
    feats = {f"T{i + 1}": f for i, f in enumerate(T)} | {f"L{i + 1}": f for i, f in enumerate(L)}
    lig, pair, wmin = ligaments(g, feats)
    assert all(g.contains(f) for f in T + L)
    tabs0 = tab_local()
    ribs = []
    for i in range(N_RIBS):
        name = f"R{i + 1:02d}"; tapa = i in (0, N_RIBS - 1)
        ribs.append(dict(name=name, kind="COSTILLA", tapa=tapa, g=g, holes=[] if tapa else T + L, pockets=T if tapa else []))
    # tapas en la plancha 4 junto a las 4 ultimas costillas (alojamientos ciegos solo ahi)
    order = ribs[1:-1] + [ribs[0], ribs[-1]]
    sheets = [[] for _ in range(4)]
    for k, rb in enumerate(order):
        s, slot = divmod(k, 6)
        tr = lambda geom: place(geom, slot)
        part = dict(name=rb["name"], kind="COSTILLA", outer=tr(rb["g"]), holes=[tr(h) for h in rb["holes"]],
                    pockets=[tr(p) for p in rb["pockets"]], tabs=[tr(p) for p in tabs0])
        sheets[s].append(part)
    # probeta
    pg = box(0, 0, 160, 110)
    ph = [square_dogbone(40, 55, T_SIZE, r), square_dogbone(85, 55, L_SIZE, r)]
    pp = [square_dogbone(125, 55, T_SIZE, r)]
    probe = [dict(name="PROBETA", kind="probeta", outer=affinity.translate(pg, 15, 15), holes=[affinity.translate(h, 15, 15) for h in ph],
                  pockets=[affinity.translate(p, 15, 15) for p in pp],
                  tabs=[Point(15 + x, 15 + y) for x, y in ((40, 0), (120, 0), (160, 55), (120, 110), (40, 110), (0, 55))])]

    C.tab_points = lambda p: p["tabs"]
    P = N.cut_params(d); P["travel_z"] = 5.0
    out = os.path.join(HERE, "nc_luz"); os.makedirs(out, exist_ok=True)
    tag = f"t{t:g}_plana{d:g}"; info = []

    def write(parts, fname, title):
        nc0 = C.build_nc(parts, P, t, title, stages=(2,))      # pasantes primero
        # alojamientos ciegos antes de perfilar
        for p in parts:
            if p["pockets"]: cad2.relief_pocket(nc0, unary_union(p["pockets"]), POCKET_D, P)
        nc0.travel(nc0.x, nc0.y, P["travel_z"])
        nc1 = nc0
        C_build_contours(nc1, parts, P, t)
        lines = nc1.end().splitlines()
        j = next(q for q, l in enumerate(lines) if l.startswith("M3")); lines.insert(j + 1, "G1Z20.F60.")
        open(os.path.join(out, fname), "w", newline="").write("\r\n".join(lines) + "\r\n")
        return nc1

    def C_build_contours(nc, parts, P, thick):
        rr = P["d"] / 2
        for part in sorted(parts, key=lambda q: q["outer"].area):
            path = part["outer"].buffer(rr + cad.EXTRA, join_style=1).simplify(N.SIMPLIFY)
            ext = list(path.exterior.coords)
            if Polygon(ext).exterior.is_ccw: ext = ext[::-1]
            ln = LineString(ext)
            cad.contour_tabs(nc, ext, sorted(ln.project(q) for q in part["tabs"]), P, thick)

    for i, sh in enumerate(sheets, 1):
        nc = write(sh, f"MESALUZ_plancha{i}_{tag}.nc", f"Mesa luz plancha {i}")
        info.append(dict(plancha=i, piezas=[p["name"] for p in sh], minutos=round(nc.minutes())))
    ncp = write(probe, f"MESALUZ_probeta_{tag}.nc", "Mesa luz probeta")
    for nm, gg, hh in (("COSTILLA_R02-R21", g, T + L), ("TAPA_R01-R22_PERFIL", g, [])):
        cad.write_dxf(os.path.join(HERE, f"{nm}.dxf"), gg, hh)
    pickle.dump(dict(pieces={}, sheets=sheets, probeta=probe, secs={}, t=t, d=d, tip="plana", through=cad.THROUGH, prefix="MESALUZ",
                     ncdir=os.path.relpath(out, cad.HERE), extra={}, tag=tag, pocket_depth=POCKET_D, line_depth=C.LINE_D,
                     neon_d=cad.NEON_D, nslots=0, tab_w=cad.TAB_W, tab_h=cad.TAB_H, rib=g, T=T, L=L),
                open(os.path.join(out, "_geom.pkl"), "wb"))
    print(json.dumps(dict(costilla_bounds=[round(v, 1) for v in g.bounds], area_m2=round(g.area / 1e6, 4),
                          ancho_cuerpo=round((N_RIBS - 1) * PITCH + CENTRAL_EXTRA + t, 1),
                          madera_min_al_borde=lig, madera_min_entre=pair, banda_min_normal=wmin,
                          planchas=info, probeta_min=round(ncp.minutes()))))


if __name__ == "__main__":
    main()
