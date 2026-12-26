"""MESA DE CENTRO DE COSTILLAS EN ONDA (diseno propio) con cubierta de vidrio.

Base: N costillas iguales de terciado, cada una una cinta ondulada (3 apoyos arriba para el vidrio y 2 patas en el
piso), separadas por espaciadores redondos del mismo terciado y unidas con varillas roscadas M8 que atraviesan
todas las costillas. Cada costilla y espaciador se corta en la CNC (fresa plana de 6 mm), con puentes de 10 x 3.

Uso: python3 mesa.py [--t 18] [--largo 1060] [--alto 390] [--ancho 600] [--cinta 70] [--fresa 6]
"""
import argparse, json, math, os, pickle, sys
import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.prepared import prep

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "trineo_navidad"))
import cad
import cad4 as C
from cad import N

SHEET_X, SHEET_Y = 1220.0, 2440.0        # X a lo ancho, Y a lo largo (cero abajo a la izquierda)
EDGE = 15.0                              # del recorrido de la fresa al borde de la plancha
GAP = 8.0                                # madera entre recorridos de piezas vecinas
ROD_D = 8.5                              # agujero para varilla M8
SPACER_D = 40.0
FLAT = 3.0                               # lo que se recorta abajo y arriba para que las patas y apoyos queden planos


def costilla(L, Hr, b):
    """cinta ondulada: crestas (apoyos del vidrio) en x=0, L/2, L; valles (patas) en L/4 y 3L/4."""
    A = (Hr + 2 * FLAT - b) / 2; yc = Hr / 2
    e = 0.12 * L / 2                      # las puntas siguen un poco despues de la cresta y bajan
    xs = np.linspace(-e, L + e, 500)
    line = LineString([(x, yc + A * math.cos(4 * math.pi * x / L)) for x in xs])
    g = line.buffer(b / 2, quad_segs=24).intersection(box(-e - b, 0, L + e + b, Hr))
    rods = [Point(x, yc + A * math.cos(4 * math.pi * x / L)) for x in (0, L / 4, L / 2, 3 * L / 4, L)]
    holes = [p.buffer(ROD_D / 2, quad_segs=16) for p in rods]
    return g, holes, line, A


def nest(rib, holes, n, spacers, r):
    """costillas a lo largo (Y), en filas; espaciadores en lo que sobra."""
    usable = box(EDGE + r, EDGE + r, SHEET_X - EDGE - r, SHEET_Y - EDGE - r)
    clr = GAP + 2 * r
    base = affinity.rotate(rib, 90, origin=(0, 0))
    variants = []
    for ang in (0, 180):
        g = affinity.rotate(base, ang, origin=(0, 0))
        hs = [affinity.rotate(affinity.rotate(h, 90, origin=(0, 0)), ang, origin=(0, 0)) for h in holes]
        variants.append((g, hs))
    g, hs = variants[0]
    gx0, gy0, gx1, gy1 = g.bounds
    col = [(affinity.translate(g, -gx0, -gy0), [affinity.translate(h, -gx0, -gy0) for h in hs])]
    Ly = gy1 - gy0
    col.append((affinity.translate(col[0][0], 0, Ly + clr), [affinity.translate(h, 0, Ly + clr) for h in col[0][1]]))
    cu = unary_union([q for q, _ in col])
    lo, hi = 0.0, gx1 - gx0 + clr                  # paso minimo entre columnas (las ondas se encajan)
    for _ in range(40):
        mid = (lo + hi) / 2
        if cu.distance(affinity.translate(cu, mid, 0)) >= clr: hi = mid
        else: lo = mid
    pitch = math.ceil(hi * 2) / 2
    x0u, y0u, x1u, y1u = usable.bounds
    cw, chh = cu.bounds[2] - cu.bounds[0], cu.bounds[3] - cu.bounds[1]
    oy = y0u + (y1u - y0u - chh) / 2
    ncol = int((x1u - x0u - cw) // pitch) + 1
    slots = [(x0u + k * pitch, oy, j) for k in range(ncol) for j in range(2)]
    sheets, todo = [], n
    while todo > 0:
        sh = []
        for (xx, yy, j) in slots:
            if todo <= 0: break
            q, hh = col[j]
            sh.append(dict(name="", kind="COSTILLA", outer=affinity.translate(q, xx, yy), holes=[affinity.translate(h, xx, yy) for h in hh]))
            todo -= 1
        sheets.append(sh)
    # espaciadores en los huecos (de la ultima plancha hacia atras)
    disc = Point(0, 0).buffer(SPACER_D / 2, quad_segs=24); hole = Point(0, 0).buffer(ROD_D / 2, quad_segs=16)
    left = spacers
    for sh in reversed(sheets):
        if left <= 0: break
        occ = unary_union([p["outer"] for p in sh])
        free = usable.difference(occ.buffer(clr + SPACER_D / 2)).buffer(-SPACER_D / 2)
        fp = prep(free)
        pts = []
        step = SPACER_D + clr
        x0u, y0u, x1u, y1u = usable.bounds
        cand = [Point(x, y) for y in np.arange(y0u + SPACER_D / 2, y1u, 3.0) for x in np.arange(x0u + SPACER_D / 2, x1u, 3.0)]
        for c in cand:
            if left <= 0: break
            if not fp.contains(c): continue
            if any(c.distance(p) < step for p in pts): continue
            pts.append(c); left -= 1
        for c in pts:
            sh.append(dict(name="", kind="ESP", outer=affinity.translate(disc, c.x, c.y), holes=[affinity.translate(hole, c.x, c.y)]))
    return sheets, left


def tabs_rib(part):
    o = part["outer"]; L = o.exterior.length
    thick = o.buffer(-20)
    cand = [o.exterior.interpolate(i * L / 1200) for i in range(1200)]
    cand = [p for p in cand if thick.distance(p) < 21.0]
    idx = [int((i + 0.5) * len(cand) / 6) for i in range(6)]
    return [cand[i] for i in idx]


def tabs_disc(part):
    c = part["outer"].centroid; R = SPACER_D / 2
    return [Point(c.x + R * math.cos(a), c.y + R * math.sin(a)) for a in (math.pi / 2, math.pi / 2 + 2.0944, math.pi / 2 + 4.1888)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--t", type=float, default=18.0); ap.add_argument("--largo", type=float, default=960.0)
    ap.add_argument("--alto", type=float, default=390.0); ap.add_argument("--ancho", type=float, default=600.0)
    ap.add_argument("--cinta", type=float, default=70.0); ap.add_argument("--fresa", type=float, default=6.0)
    a = ap.parse_args()
    t, d = a.t, a.fresa; r = d / 2
    n = int((a.ancho + t) // (2 * t))                    # costilla + hueco del mismo espesor
    rods = 5; spacers = (n - 1) * rods
    rib, holes, line, A = costilla(a.largo, a.alto, a.cinta)
    sheets, missing = nest(rib, holes, n, spacers, r)
    k = 0; e = 0
    for sh in sheets:
        for p in sh:
            if p["kind"] == "COSTILLA": k += 1; p["name"] = f"C{k:02d}"
            else: e += 1; p["name"] = f"E{e:02d}"
    orig = C.tab_points
    C.tab_points = lambda p: tabs_rib(p) if p["kind"] == "COSTILLA" else tabs_disc(p) if p["kind"] == "ESP" else orig(p)
    P = N.cut_params(d); P["travel_z"] = 5.0
    out = os.path.join(HERE, "nc"); os.makedirs(out, exist_ok=True)
    tag = f"t{t:g}_plana{d:g}"; info = []
    for i, sh in enumerate(sheets, 1):
        nc = C.build_nc(sh, P, t, f"Mesa ondas plancha {i}")
        lines = nc.end().splitlines()
        j = next(q for q, l in enumerate(lines) if l.startswith("M3")); lines.insert(j + 1, "G1Z20.F60.")
        open(os.path.join(out, f"MESA_plancha{i}_{tag}.nc"), "w", newline="").write("\r\n".join(lines) + "\r\n")
        info.append(dict(plancha=i, costillas=sum(p["kind"] == "COSTILLA" for p in sh), espaciadores=sum(p["kind"] == "ESP" for p in sh),
                         minutos=round(nc.minutes())))
    cad.write_dxf(os.path.join(HERE, "COSTILLA.dxf"), rib, holes)
    pickle.dump(dict(pieces={}, sheets=sheets, probeta=[], secs={}, t=t, d=d, tip="plana", through=cad.THROUGH, prefix="MESA",
                     ncdir=os.path.relpath(out, cad.HERE), extra={}, tag=tag, pocket_depth=0.0, line_depth=C.LINE_D,
                     neon_d=cad.NEON_D, nslots=0, tab_w=cad.TAB_W, tab_h=cad.TAB_H,
                     rib=rib, holes=holes, line=line, n=n, args=vars(a)), open(os.path.join(out, "_geom.pkl"), "wb"))
    x0, y0, x1, y1 = rib.bounds
    print(json.dumps(dict(costillas=n, ancho_base=round(n * t + (n - 1) * t), largo=round(x1 - x0), alto=round(y1 - y0),
                          amplitud=round(A), espaciadores=spacers, espaciadores_sin_lugar=missing, planchas=info)))


if __name__ == "__main__":
    main()
