"""Verificador independiente de los NC del trineo (fresa plana de diametro d).
Por plancha:
  - formato (el de los .nc que funcionan en la maquina), ASCII/CRLF, sin codigos prohibidos;
  - ningun G0 en XY por debajo de Z1; Z minima = -(t + 0.3); todo dentro de la plancha 2440 x 1220;
  - EXACTO: con Z < 0 la fresa (radio r) nunca entra en la madera de ninguna pieza;
  - cada ranura y calado queda vaciado/recortado a fondo (cobertura de los movimientos a Z final);
  - el contorno exterior de cada pieza queda cortado a fondo salvo en los puentes (8 / 6 / 3 por pieza).
Uso: python3 verificar.py
"""
import os, re, pickle, math
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
from shapely.prepared import prep
import cad

G = pickle.load(open(os.path.join(cad.HERE, "nc", "_geom.pkl"), "rb"))
t, d = G["t"], G["d"]; r = d / 2; TOL = 0.02; ZEND = -(t + 0.3)


def parse(path):
    raw = open(path, "rb").read(); iss = []
    if not raw.isascii(): iss.append("no ASCII")
    txt = raw.decode()
    if "\n" in txt.replace("\r\n", ""): iss.append("no CRLF")
    L = [l for l in txt.split("\r\n") if l]
    if L[:3] != ["G90G21", "G0Z25.", "M3S18000"] or L[-4:] != ["G0Z25.", "M5", "G0X0Y0", "M2"]: iss.append("cabecera/final")
    if re.search(r"(%|T\d|M0?0(?!\d)|M0?6(?!\d)|G43|G49|G28|G53|M71|M73|\(| )", "\n".join(L)): iss.append("codigo no permitido")
    p = {"X": None, "Y": None, "Z": None}; g = None; mv = []
    for l in L:
        m = re.match(r"G([01])(?!\d)", l)
        if m: g = m.group(1)
        q = dict(p)
        for k in "XYZ":
            mm = re.search(k + r"(-?[\d.]+)", l)
            if mm: q[k] = float(mm.group(1))
        if q != p:
            if None not in p.values(): mv.append((g, (p["X"], p["Y"], p["Z"]), (q["X"], q["Y"], q["Z"])))
            p = q
    return mv, iss


def check(path, parts, sheet_box):
    mv, iss = parse(path)
    mat = unary_union([pc["outer"].difference(unary_union(pc["holes"])) if pc["holes"] else pc["outer"] for pc in parts])
    pm = prep(mat); zmin = 0; worst = 0
    deep = []
    for g, A, B in mv:
        zmin = min(zmin, A[2], B[2])
        if g == "0":
            if (A[0], A[1]) != (B[0], B[1]) and min(A[2], B[2]) < 1: iss.append(f"G0 bajo {A}->{B}")
            if B[2] < A[2] and B[2] < 1: iss.append(f"G0 bajando {A}->{B}")
            continue
        if min(A[2], B[2]) >= 0: continue
        seg = LineString([A[:2], B[:2]]) if (A[0], A[1]) != (B[0], B[1]) else Point(A[:2])
        if not sheet_box.buffer(-r + 1e-6).covers(seg): iss.append(f"fuera de la plancha {A}->{B}")
        if pm.intersects(seg.buffer(r - TOL, 8)):
            pen = r - mat.distance(seg); worst = max(worst, pen); iss.append(f"corta madera {pen:.3f} {A}->{B}")
        if abs(A[2] - ZEND) < 1e-6 and abs(B[2] - ZEND) < 1e-6: deep.append(seg)
    if abs(zmin - ZEND) > 1e-6: iss.append(f"Z minima {zmin}")
    swept = unary_union([s.buffer(r - 0.01, 8) for s in deep])
    path_cov = unary_union([s.buffer(0.6, 4) for s in deep])     # por donde paso el centro de la fresa a fondo
    R = r + 0.05
    holes_ok = 0; holes_n = 0; outer_rep = []

    def breaks(rings_geom):
        """Tramos del recorrido ideal (anillos) que NO se cortaron a fondo = puentes (o fallos)."""
        band = unary_union([LineString(g.exterior.coords).buffer(0.3) for g in getattr(rings_geom, "geoms", [rings_geom]) if not g.is_empty])
        un = band.difference(path_cov)
        return [g for g in getattr(un, "geoms", [un]) if g.area > 1.0]

    for pc in parts:
        nslots = len(cad.SLOTS) if pc.get("kind", "").startswith("L") else (len(pc["holes"]) if pc.get("kind") == "probeta" else 0)
        for k, h in enumerate(pc["holes"]):
            holes_n += 1
            is_slot = k >= len(pc["holes"]) - nslots
            if is_slot or h.area < 2500:
                # se vacia entero: todo lo que la fresa puede alcanzar queda cortado a fondo
                reach = h.buffer(-R, join_style=1).buffer(R, join_style=1)
                target = (h if is_slot else reach).buffer(-0.3)
                left = target.difference(swept).area
                if left < 1.0: holes_ok += 1
                else: iss.append(f"{pc['name']}: {'ranura' if is_slot else 'calado'} sin vaciar ({left:.1f} mm2) en {[round(v) for v in h.centroid.coords[0]]}")
            else:
                br = breaks(h.buffer(-R, join_style=1))
                if len(br) <= 2: holes_ok += 1
                else: iss.append(f"{pc['name']}: calado con {len(br)} cortes interrumpidos (esperados 2 puentes)")
        br = breaks(pc["outer"].buffer(R, join_style=1))
        outer_rep.append(f"{pc['name']}:{len(br)}p")
        exp = 8 if pc.get("kind", "").startswith("L") else 3 if pc.get("kind", "").startswith("E") else 6
        if pc.get("kind") == "probeta": exp = 6
        if len(br) != exp: iss.append(f"{pc['name']}: {len(br)} interrupciones en el contorno (esperados {exp} puentes)")
    print(f"{os.path.basename(path)}: {len(mv)} movimientos, Z minima {zmin:g}, ranuras/calados completos {holes_ok}/{holes_n}, "
          f"puentes por contorno {' '.join(outer_rep)}, problemas {len(iss)}")
    for i in iss[:6]: print("    ", i)
    return not iss


if __name__ == "__main__":
    ok = True
    sheet = box(0, 0, *cad.SHEET)
    for i, sh in enumerate(G["sheets"]):
        ok &= check(os.path.join(cad.HERE, "nc", f"trineo_plancha{i + 1}_t{t:g}_plana{d:g}.nc"), sh, sheet)
    ok &= check(os.path.join(cad.HERE, "nc", f"trineo_probeta_t{t:g}_plana{d:g}.nc"), G["probeta"], box(0, 0, 500, 200))
    print("TODO OK" if ok else "HAY PROBLEMAS")
