"""Verificador independiente de los NC del trineo (fresa plana de diametro d).
Por plancha:
  - formato (el de los .nc que funcionan en la maquina), ASCII/CRLF, sin codigos prohibidos;
  - ningun G0 en XY por debajo de Z1; Z minima = -(t + 0.3); todo dentro de la plancha 2440 x 1220;
  - EXACTO: con Z < 0 la fresa (radio r) nunca entra en la madera de ninguna pieza;
  - cada ranura y calado queda vaciado/recortado a fondo (cobertura de los movimientos a Z final);
  - el contorno exterior de cada pieza queda cortado a fondo salvo en los puentes (8 / 6 / 3 por pieza).
  - trineo2 (dibujo tallado): la fresa solo baja hasta -fondo dentro de la zona de fondo rebajado, y esa zona
    queda rebajada a fondo en todo lo que la fresa alcanza.
Uso: python3 verificar.py [nc2/_geom.pkl]
"""
import os, re, pickle, math, sys
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
from shapely.prepared import prep
import cad

G = pickle.load(open(os.path.join(cad.HERE, sys.argv[1] if len(sys.argv) > 1 else os.path.join("nc", "_geom.pkl")), "rb"))
LD = G.get("line_depth", 0.0)
PK_D = G.get("pocket_depth", 0.0); NEON_D = G.get("neon_d", cad.NEON_D); NSLOTS = G.get("nslots", len(cad.SLOTS))
t, d = G["t"], G["d"]; r = d / 2; TOL = 0.02; ZEND = -(t + G.get("through", 0.3)); TIP = G.get("tip", "plana")


def parse(path):
    raw = open(path, "rb").read(); iss = []
    if not raw.isascii(): iss.append("no ASCII")
    txt = raw.decode()
    if "\n" in txt.replace("\r\n", ""): iss.append("no CRLF")
    L = [l for l in txt.split("\r\n") if l]
    if L[:3] != ["G90G21", "G0Z25.", f"M3S{G.get('rpm', 18000)}"] or L[-4:] != ["G0Z25.", "M5", "G0X0Y0", "M2"]: iss.append("cabecera/final")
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
    # canal del neon: ahi la fresa puede entrar hasta -NEON_D (ni mas hondo ni fuera del eje)
    grooves = [g for pc in parts for g in pc.get("grooves", [])]
    gro = unary_union([g.buffer(r + 0.05) for g in grooves]) if grooves else None
    mat_g = mat.difference(gro) if gro is not None else mat
    # fondo rebajado del dibujo: ahi la fresa puede bajar hasta -PK_D
    pks = unary_union([g for pc in parts for g in pc.get("pockets", [])]) if PK_D else None
    if pks is not None and pks.is_empty: pks = None
    mat_p = mat_g.difference(pks.buffer(0.02)) if pks is not None else mat_g
    # lineas del dibujo: ahi la fresa puede bajar hasta -LD (por el eje de cada linea)
    lines = [g for pc in parts for g in pc.get("lines", [])] if LD else []
    lin = unary_union([g.buffer(r + 0.05) for g in lines]) if lines else None
    mat_l = mat_g.difference(lin) if lin is not None else mat_g
    pml = prep(mat_l)
    pm = prep(mat); pmg = prep(mat_g); pmp = prep(mat_p); zmin = 0; worst = 0; ngro = 0; pk_bottom = []
    deep = []
    for g, A, B in mv:
        zmin = min(zmin, A[2], B[2])
        if g == "0":
            if (A[0], A[1]) != (B[0], B[1]) and min(A[2], B[2]) < 1: iss.append(f"G0 bajo {A}->{B}")
            if B[2] < A[2] and B[2] < 1: iss.append(f"G0 bajando {A}->{B}")
            continue
        if min(A[2], B[2]) >= 0: continue
        seg = LineString([A[:2], B[:2]]) if (A[0], A[1]) != (B[0], B[1]) else Point(A[:2])
        # el centro de la fresa no sale de la plancha (con fresas gruesas el filo puede asomar unos mm por el canto
        # en las piezas de 1200 de una plancha de 1220: corta aire sobre la mesa de sacrificio)
        if not sheet_box.covers(seg): iss.append(f"fuera de la plancha {A}->{B}")
        z = min(A[2], B[2])
        in_groove = gro is not None and z >= -NEON_D - 1e-6
        in_pk = pks is not None and z >= -PK_D - 1e-6
        in_line = lin is not None and z >= -LD - 1e-6
        if in_groove: ngro += 1
        ref, pref = (mat_p, pmp) if in_pk else (mat_l, pml) if in_line else (mat_g, pmg) if in_groove else (mat, pm)
        if pref.intersects(seg.buffer(r - TOL, 8)):
            pen = r - ref.distance(seg); worst = max(worst, pen); iss.append(f"corta madera {pen:.3f} {A}->{B}")
        if in_pk and abs(A[2] + PK_D) < 1e-6 and abs(B[2] + PK_D) < 1e-6: pk_bottom.append(seg)
        if abs(A[2] - ZEND) < 1e-6 and abs(B[2] - ZEND) < 1e-6: deep.append(seg)
    if abs(zmin - ZEND) > 1e-6: iss.append(f"Z minima {zmin}")
    pk_rep = ""
    if pks is not None:
        reach = pks.buffer(-r, join_style=1).buffer(r, join_style=1)
        done = unary_union([q.buffer(r - 0.01, 8) for q in pk_bottom])
        frac = done.intersection(reach).area / reach.area if reach.area else 1.0
        pk_rep = f", fondo rebajado a -{PK_D:g}: {frac * 100:.1f} % de lo alcanzable ({reach.area / 1e6:.3f} m2)"
        if frac < 0.99: iss.append(f"fondo rebajado incompleto: {frac * 100:.1f} %")
    if grooves:
        gd = [LineString([A[:2], B[:2]]) for g_, A, B in mv if g_ == "1" and abs(A[2] + NEON_D) < 1e-6 and abs(B[2] + NEON_D) < 1e-6 and A[:2] != B[:2]]
        gcov = unary_union([q.buffer(0.5) for q in gd])
        for g in grooves:
            left = g.difference(gcov).length
            if left > 1.0: iss.append(f"canal neon sin llegar a -{NEON_D} en {left:.0f} mm")
    ln_rep = ""
    if lines:
        ld = [LineString([A[:2], B[:2]]) for g_, A, B in mv if g_ == "1" and abs(A[2] + LD) < 1e-6 and abs(B[2] + LD) < 1e-6 and A[:2] != B[:2]]
        lcov = unary_union([q.buffer(0.5) for q in ld])
        miss = sum(g.difference(lcov).length for g in lines)
        ln_rep = f", lineas del dibujo a -{LD:g}: {len(lines)} ({sum(g.length for g in lines) / 1000:.1f} m), sin llegar al fondo {miss:.0f} mm"
        if miss > 1.0: iss.append(f"lineas del dibujo sin llegar a -{LD} en {miss:.0f} mm")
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
        nslots = NSLOTS if pc.get("kind", "").startswith("L") else (len(pc["holes"]) if pc.get("kind") == "probeta" else 0)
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
    # --- sujecion: simulacion por pixeles (0.5 mm) de lo que queda tras el corte a fondo
    import numpy as np, cv2
    res = 0.5; x0b, y0b, x1b, y1b = sheet_box.bounds
    Wp, Hp = int((x1b - x0b) / res) + 1, int((y1b - y0b) / res) + 1
    toP = lambda x, y: (int(round((x - x0b) / res)), int(round((y - y0b) / res)))
    cut = np.zeros((Hp, Wp), np.uint8)
    th = max(1, int(round(2 * r / res)))
    for sgm in deep:
        cs = list(sgm.coords) if sgm.geom_type == "LineString" else [sgm.coords[0]] * 2
        cv2.line(cut, toP(*cs[0]), toP(*cs[-1]), 1, th)
    mat = (cut == 0).astype(np.uint8)
    def mask(poly, buf=0.0):
        m = np.zeros((Hp, Wp), np.uint8)
        g = poly.buffer(buf) if buf else poly
        for q in getattr(g, "geoms", [g]):
            cv2.fillPoly(m, [np.array([toP(*c) for c in q.exterior.coords], np.int32)], 1)
            for h in q.interiors: cv2.fillPoly(m, [np.array([toP(*c) for c in h.coords], np.int32)], 0)
        return m
    hold = []
    for pc in parts:
        inner = mask(pc["outer"], 0.9); outer_band = mask(pc["outer"], r + 1.5) - mask(pc["outer"], 0.6)
        far = mask(pc["outer"], 2 * r + 1.0) - mask(pc["outer"], r + 0.8)        # madera al otro lado del corte
        band = ((outer_band > 0) & (mat > 0)).astype(np.uint8)
        n, lab = cv2.connectedComponents(band, connectivity=8)
        spans = 0
        for i in range(1, n):
            comp = lab == i
            near_in = cv2.dilate(comp.astype(np.uint8), np.ones((3, 3), np.uint8)) & inner
            near_out = cv2.dilate(comp.astype(np.uint8), np.ones((3, 3), np.uint8)) & far & mat
            if near_in.any() and near_out.any(): spans += 1
        exp = 8 if pc.get("kind", "").startswith("L") else 3 if pc.get("kind", "").startswith("E") else 6
        hold.append(f"{pc['name']}:{spans}/{exp}")
        if spans < exp: iss.append(f"{pc['name']}: solo {spans} de {exp} puentes llegan a madera al otro lado del corte")
    # puentes fuera de las pestanas de encastre (paneles con pestanas)
    for pc in parts:
        if pc.get("kind") in ("F", "R", "A", "C"):
            br = breaks(pc["outer"].buffer(R, join_style=1))
            x0p, y0p, x1p, y1p = pc["outer"].bounds
            for b in br:
                c = b.centroid
                # las pestanas estan en los lados CORTOS de la pieza (extremos del largo de 1200)
                d_end = min(c.x - x0p, x1p - c.x) if (x1p - x0p) > (y1p - y0p) else min(c.y - y0p, y1p - c.y)
                if d_end < 40: iss.append(f"{pc['name']}: puente en el extremo de la pieza (zona de pestanas) en {[round(c.x), round(c.y)]}")
    print(f"{os.path.basename(path)}: {len(mv)} movimientos, Z minima {zmin:g}, ranuras/calados completos {holes_ok}/{holes_n}, "
          f"puentes por contorno {' '.join(outer_rep)}, puentes que sujetan {' '.join(hold)}{pk_rep}{ln_rep}, problemas {len(iss)}")
    for i in iss[:6]: print("    ", i)
    return not iss


if __name__ == "__main__":
    ok = True
    sheet = box(0, 0, *cad.SHEET_NC)
    pre, ncd, tag = G.get("prefix", "trineo"), G.get("ncdir", "nc"), G.get("tag", f"t{t:g}_{TIP}{d:g}")
    for i, sh in enumerate(G["sheets"]):
        ok &= check(os.path.join(cad.HERE, ncd, f"{pre}_plancha{i + 1}_{tag}.nc"), sh, sheet)
    for name, sh in G.get("extra", {}).items():
        ok &= check(os.path.join(cad.HERE, ncd, name), sh, sheet)
    if G["probeta"]: ok &= check(os.path.join(cad.HERE, ncd, f"{pre}_probeta_{tag}.nc"), G["probeta"], box(0, 0, 520, 200))
    print("TODO OK" if ok else "HAY PROBLEMAS")
