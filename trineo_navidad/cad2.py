"""Trineo navideno GRANDE con dibujos tallados (modelo 2, a partir de lateral_ref2.png).

  * El perfil del lateral (con las aberturas del patin) sale del canal alfa de la imagen: 1929 x 1192 mm, casi
    el alto completo de la plancha (1220), sin deformar el dibujo.
  * Dibujo tallado en la cara exterior: el FONDO (rojo y verde en la imagen) se rebaja DECOR_D mm; el borde
    dorado y las figuras (Santa, renos, regalos, arboles, copos, baston, acebo, adornos) quedan a la altura de la
    cara. La fresa solo entra donde cabe: entre detalles mas juntos que su diametro queda madera (relieve).
    Alrededor de cada ranura queda una isla sin rebajar (la pestana del panel queda al ras de la cara).
  * Canal del neon (igual que antes) a 15 mm del borde, por el marco dorado.
  * Estructura interior nueva para este perfil: piso, cierre, asiento, respaldo inclinado y frontal con
    pestanas en ranuras (60 x t), travesanos T bajo el piso y escuadras E.
  * 3 planchas: L01 + F + E1-E3 / L02 + C + T1 / Piso + A + R + T2 + T3.
Reutiliza de cad.py el CAM (contornos con puentes, ranuras, canal), formato NK300 y comprobaciones basicas.
Uso: python3 cad2.py [--t 15] [--holgura 0.2] [--fresa 12.7] [--fondo 4]
"""
import argparse, json, math, os, pickle
import numpy as np
import cv2
from PIL import Image
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely import affinity
import cad
from cad import Lg, N, TR, EXTRA

HERE = cad.HERE
REF = os.path.join(HERE, "lateral_ref2.png")
PX_X0, PX_Y1 = 13, 960          # caja de la pieza en la imagen (px): x 13..1409, y 98..960
SC = 1.381                      # mm por pixel: 1397 x 863 px -> 1929 x 1192 mm
DECOR_D = 4.0                   # profundidad del fondo rebajado
ISLA = 12.0                     # madera sin rebajar alrededor de cada ranura
PREFIX = "trineo2"

# ---------------------------------------------------------------- estructura interior (mm, vista lateral)
FLOOR = 230.0                   # cara de arriba del piso
XC = 800.0                      # eje del cierre (vertical, bajo el borde delantero del asiento)
XF = 1580.0                     # eje del frontal
SEAT_C = 527.5                  # eje del asiento (cara de abajo 520, arriba 535)
XA0, A_LEN = 327.5, 480.0       # asiento: de 327.5 a 807.5 (= XC + t/2: apoya sobre el cierre)
R_ANG, R_BC, R_LEN = 100.0, (335.0, 536.3), 400.0   # respaldo: angulo, centro de su canto de abajo (su esquina
#                                                     baja apoya justo en la cara de arriba del asiento, z 535), largo
H_C = 290.0                     # cierre: de FLOOR a la cara de abajo del asiento
H_F = 330.0                     # frontal: de FLOOR a 560
TABS = dict(F=[80.0, 250.0], R=[100.0, 300.0], A=[130.0, 370.0], C=[70.0, 220.0])
W_PANEL = 1180.0                # largo de los paneles con pestanas (= ancho exterior del trineo)
H_T, E_S = 120.0, 180.0


def slots_def():
    u = np.array([math.cos(math.radians(R_ANG)), math.sin(math.radians(R_ANG))])
    bc = np.array(R_BC)
    r1, r2 = bc + TABS["R"][0] * u, bc + TABS["R"][1] * u
    return [("R1", "respaldo", r1[0], r1[1], R_ANG), ("R2", "respaldo", r2[0], r2[1], R_ANG),
            ("A1", "asiento", XA0 + TABS["A"][0], SEAT_C, 0), ("A2", "asiento", XA0 + TABS["A"][1], SEAT_C, 0),
            ("C1", "cierre", XC, FLOOR + TABS["C"][0], 90), ("C2", "cierre", XC, FLOOR + TABS["C"][1], 90),
            ("F1", "frontal", XF, FLOOR + TABS["F"][0], 90), ("F2", "frontal", XF, FLOOR + TABS["F"][1], 90)]


def sections(t):
    u = np.array([math.cos(math.radians(R_ANG)), math.sin(math.radians(R_ANG))]); n = np.array([u[1], -u[0]])
    bc = np.array(R_BC)
    return {
        "respaldo": Polygon([tuple(bc + n * t / 2), tuple(bc + n * t / 2 + R_LEN * u), tuple(bc - n * t / 2 + R_LEN * u), tuple(bc - n * t / 2)]),
        "asiento": box(XA0, SEAT_C - t / 2, XA0 + A_LEN, SEAT_C + t / 2),
        "cierre": box(XC - t / 2, FLOOR, XC + t / 2, FLOOR + H_C),
        "frontal": box(XF - t / 2, FLOOR, XF + t / 2, FLOOR + H_F),
        "piso": box(XC - t / 2, FLOOR - t, XF + t / 2, FLOOR),     # cierre y frontal se apoyan sobre el piso
    }


# ---------------------------------------------------------------- imagen -> geometria
def _img():
    im = np.array(Image.open(REF).convert("RGBA"))
    return im[..., :3], im[..., 3] > 128


def _to_mm(c):
    return [((p[0][0] + 0.5 - PX_X0) * SC, (PX_Y1 + 1 - p[0][1] - 0.5) * SC) for p in c]


def _mask_polys(mask, min_px):
    """Mascara -> poligonos con huecos (mm)."""
    cs, hier = cv2.findContours(mask.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    out = []
    if hier is None: return out
    for i, c in enumerate(cs):
        if hier[0][i][3] != -1 or cv2.contourArea(c) < min_px or len(c) < 3: continue
        holes = []
        j = hier[0][i][2]
        while j != -1:
            if cv2.contourArea(cs[j]) >= 4 and len(cs[j]) >= 3: holes.append(_to_mm(cs[j]))
            j = hier[0][j][0]
        out.append(Polygon(_to_mm(c), holes).buffer(0))
    return out


def lateral_outline():
    rgb, a = _img()
    smooth = lambda g, d: g.buffer(d).buffer(-2 * d).buffer(d).simplify(0.1)
    cs, hier = cv2.findContours(a.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    big = max(range(len(cs)), key=lambda i: cv2.contourArea(cs[i]))
    outer = smooth(Polygon(_to_mm(cs[big])).buffer(0), 3.0)
    if outer.geom_type == "MultiPolygon": outer = max(outer.geoms, key=lambda g: g.area)
    outer = Polygon(outer.exterior)
    holes = []
    for i, c in enumerate(cs):
        if i == big or cv2.contourArea(c) < 500: continue
        g = smooth(Polygon(_to_mm(c)).buffer(0), 2.0)
        holes += [q for q in getattr(g, "geoms", [g]) if q.area > 500]
    return outer, holes


def relief_background():
    """Zona del fondo (rojo + verde de la imagen) en mm: es lo que se rebaja."""
    rgb, a = _img()
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(int); H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    red = a & ((H <= 10) | (H >= 170)) & (S > 120)
    green = a & (H >= 35) & (H <= 95) & (S > 60)
    bg = (red | green).astype(np.uint8)
    bg = cv2.morphologyEx(bg, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))      # quitar pixeles sueltos
    g = unary_union(_mask_polys(bg, 30))
    return g.buffer(0.5).buffer(-0.5).simplify(0.3)


# ---------------------------------------------------------------- piezas
def lateral(t, c, r):
    outer, cal = lateral_outline()
    slots, rects = [], {}
    for name, _, x, z, ang in slots_def():
        g, rc = cad.rect_slot(x, z, 60 + c + 2 * EXTRA, t + c + 2 * EXTRA, ang, r)
        slots.append((name, g)); rects[name] = rc
    grooves, cables = cad.neon_paths(outer, cal + [g for _, g in slots]) if cad.NEON else ([], [])
    holes = cal + cables + [g for _, g in slots]
    # fondo rebajado: dentro de la pieza, lejos del canal, del borde, de las aberturas y de las ranuras
    bg = relief_background().intersection(outer.buffer(-(cad.NEON_EDGE + cad.NEON_W / 2 + 4), join_style=1))
    keep = [ln.buffer(cad.NEON_W / 2 + 4) for ln in grooves] + [h.buffer(5) for h in cal] + \
           [g.buffer(ISLA) for _, g in slots] + [g.buffer(5) for g in cables]
    bg = bg.difference(unary_union(keep)).buffer(0)
    pockets = [q for q in getattr(bg, "geoms", [bg]) if q.area > 50]
    return dict(name="L", outer=outer, holes=holes, calados=cal, slots=slots, slot_rects=rects, grooves=grooves,
                cables=cables, pockets=pockets)


# ---------------------------------------------------------------- copo y volutas de respaldo y frontal
MARCO = 30.0                    # marco sin rebajar alrededor del panel


def snowflake(R, w=18.0):
    """Copo de 6 brazos de radio R con trazo w: brazo + 2 pares de ramas + hexagono central."""
    parts = [Point(0, 0).buffer(R * 0.16, 6)]
    for k in range(6):
        a = math.radians(90 + 60 * k); u = np.array([math.cos(a), math.sin(a)])
        parts.append(LineString([(0, 0), tuple(R * u)]).buffer(w / 2, cap_style=1))
        for f, ln in ((0.45, 0.30), (0.72, 0.22)):
            p0 = f * R * u
            for sgn in (1, -1):
                b = math.radians(90 + 60 * k + sgn * 45); v = np.array([math.cos(b), math.sin(b)])
                parts.append(LineString([tuple(p0), tuple(p0 + ln * R * v)]).buffer(w * 0.85 / 2, cap_style=1))
    return unary_union(parts)


def scroll(size, w=14.0):
    """Voluta: tallo curvo que termina en espiral (vuelta y cuarto). Ocupa ~size x size/2 desde (0,0)."""
    pts = []
    for i in range(60):                        # tallo: arco suave hacia la derecha
        s_ = i / 59; pts.append((s_ * size * 0.55, size * 0.08 * math.sin(math.pi * s_)))
    cx, cy = size * 0.55, size * 0.17
    r0 = size * 0.17
    for i in range(1, 120):                    # espiral que se cierra hacia dentro
        th = -math.pi / 2 + i / 119 * 2.25 * math.pi
        rr = r0 * (1 - 0.55 * i / 119)
        pts.append((cx + rr * math.cos(th), cy + rr * math.sin(th)))
    return LineString(pts).buffer(w / 2, cap_style=1, join_style=1)


def panel_decor(L, H, t):
    """Fondo rebajado de respaldo/frontal: rectangulo dentro del marco, menos el copo central y 4 volutas."""
    x0, x1, y0, y1 = t + MARCO, L - t - MARCO, MARCO, H - MARCO
    field = box(x0, y0, x1, y1)
    cx, cy = L / 2, H / 2
    figs = [affinity.translate(snowflake((y1 - y0) / 2 - 18), cx, cy)]
    sz = min(260.0, (y1 - y0) * 0.95)
    sc = scroll(sz)
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        g = affinity.scale(sc, sx, sy, origin=(0, 0))
        ax_ = x0 + 22 if sx > 0 else x1 - 22
        ay_ = y0 + 22 if sy > 0 else y1 - 22
        figs.append(affinity.translate(g, ax_, ay_))
    # cada voluta une su tallo al marco (queda como una sola pieza con el marco)
    bg = field.difference(unary_union(figs)).buffer(0)
    return [q for q in getattr(bg, "geoms", [bg]) if q.area > 50]


def all_pieces(t, c, r):
    P = {}
    lat = lateral(t, c, r)
    P["L01"] = dict(lat, name="L01")
    # L02 en espejo: la cara de arriba al cortar (dibujo y neon) queda por fuera al montar. El dibujo queda
    # espejado (Santa va hacia la proa en los dos lados).
    cx = (lat["outer"].bounds[0] + lat["outer"].bounds[2]) / 2
    mir = lambda g: affinity.scale(g, -1, 1, origin=(cx, 0))
    P["L02"] = dict(lat, name="L02", outer=mir(lat["outer"]), holes=[mir(h) for h in lat["holes"]],
                    calados=[mir(h) for h in lat["calados"]], slots=[(n, mir(g)) for n, g in lat["slots"]],
                    slot_rects={k: mir(v) for k, v in lat["slot_rects"].items()},
                    grooves=[mir(g) for g in lat["grooves"]], cables=[mir(g) for g in lat["cables"]],
                    pockets=[mir(g) for g in lat["pockets"]])
    W = W_PANEL
    P["F"] = cad.panel("F", W, H_F, TABS["F"], t, r)
    P["R"] = cad.panel("R", W, R_LEN, TABS["R"], t, r)
    for k in ("F", "R"): P[k]["pockets"] = panel_decor(W, P[k]["H"], t)
    P["A"] = cad.panel("A", W, A_LEN, TABS["A"], t, r)
    P["C"] = cad.panel("C", W, H_C, TABS["C"], t, r)
    P["Piso"] = cad.rect_piece("Piso", W - 2 * t, XF - XC + t)
    for i in (1, 2, 3): P[f"T{i}"] = cad.rect_piece(f"T{i}", W - 2 * t, H_T)
    for i in (1, 2, 3): P[f"E{i}"] = cad.escuadra(f"E{i}", E_S)
    return P


def checks(P, t, c, r):
    out = []
    lat = P["L01"]; outer = lat["outer"]; cal = unary_union(lat["calados"]) if lat["calados"] else Polygon()
    for name, g in lat["slots"]:
        d_edge = outer.exterior.distance(g); d_cal = cal.distance(g) if not cal.is_empty else 999
        out.append(dict(check=f"ranura {name}", dentro=outer.contains(g), lig_borde=round(d_edge, 1), lig_calado=round(d_cal, 1),
                        ok=outer.contains(g) and min(d_edge, d_cal) >= cad.LIG_MIN))
    secs = sections(t)
    for k, s in secs.items():
        d = outer.exterior.distance(s) if outer.contains(s) else -1
        out.append(dict(check=f"seccion {k} dentro del perfil", ok=outer.contains(s) and (cal.is_empty or cal.distance(s) > 5),
                        a_borde=round(d, 1), bounds=[round(v, 1) for v in s.bounds]))
    names = list(secs)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a = secs[names[i]].intersection(secs[names[j]]).area
            if a > 0.5: out.append(dict(check=f"interferencia {names[i]}-{names[j]}", ok=False, area_mm2=round(a, 1)))
    # cada pestana (60 x t) cae justo en su ranura: centro de la ranura sobre el eje de la seccion
    for name, kind, x, z, ang in slots_def():
        s = secs[kind]
        out.append(dict(check=f"ranura {name} sobre su panel", ok=s.buffer(0.01).contains(Point(x, z))))
    R = r + EXTRA
    for name, g in lat["slots"]:
        cut = g.buffer(-R, join_style=1).buffer(R, join_style=1)
        left = lat["slot_rects"][name].difference(cut).area
        out.append(dict(check=f"ranura {name} limpia en las esquinas", ok=left < 2.0, resto_mm2=round(left, 2)))
    if cad.NEON and lat["grooves"]:
        gr = unary_union([ln.buffer(cad.NEON_W / 2) for ln in lat["grooves"]])
        holes_all = unary_union(lat["calados"] + [g for _, g in lat["slots"]])
        d_hole = holes_all.distance(gr)
        out.append(dict(check="canal neon: dentro de la pieza y lejos de ranuras/aberturas", ok=outer.buffer(-3).contains(gr) and d_hole >= cad.NEON_CLEAR - 0.05,
                        tramos=len(lat["grooves"]), largo_total_mm=round(sum(l.length for l in lat["grooves"])), madera_a_ranura_o_abertura_min=round(d_hole, 1)))
    pk = unary_union(lat["pockets"])
    sl = unary_union([g for _, g in lat["slots"]])
    gr = unary_union([ln.buffer(cad.NEON_W / 2) for ln in lat["grooves"]]) if lat["grooves"] else Polygon()
    out.append(dict(check="fondo rebajado: lejos de ranuras, canal y aberturas", ok=pk.distance(sl) >= ISLA - 0.1 and (gr.is_empty or pk.distance(gr) >= 3.9)
                    and (cal.is_empty or pk.distance(cal) >= 4.9) and outer.contains(pk),
                    area_m2=round(pk.area / 1e6, 3), a_ranura=round(pk.distance(sl), 1)))
    for k in ("F", "R", "A", "C"):
        g = P[k]["outer"]; closed = g.buffer(R, join_style=1).buffer(-R, join_style=1)
        left = closed.difference(g).area
        out.append(dict(check=f"panel {k}: rincones de pestana limpios", ok=left < 2.0, resto_mm2=round(left, 2)))
    for k in ("F", "R"):
        pk = unary_union(P[k]["pockets"]); o = P[k]["outer"]
        out.append(dict(check=f"panel {k}: copo y volutas dentro del marco", ok=o.contains(pk) and o.exterior.distance(pk) >= 25,
                        a_borde=round(o.exterior.distance(pk), 1), rebaje_m2=round(pk.area / 1e6, 3)))
    return out, secs


# ---------------------------------------------------------------- nesting
def nest(P):
    m, s, mx = cad.MARGIN, cad.GAP, cad.MARGIN_X
    def put(key, x, y, rot=False):
        pc = P[key]
        ng = len(pc.get("grooves", [])); npk = len(pc.get("pockets", []))
        geoms = [pc["outer"]] + list(pc.get("grooves", [])) + list(pc.get("pockets", [])) + list(pc["holes"])
        if rot: geoms = [affinity.rotate(g, 90, origin=(0, 0)) for g in geoms]
        minx, miny = geoms[0].bounds[0], geoms[0].bounds[1]
        geoms = [affinity.translate(g, x - minx, y - miny) for g in geoms]
        return dict(name=pc["name"], outer=geoms[0], grooves=geoms[1:1 + ng], pockets=geoms[1 + ng:1 + ng + npk],
                    holes=geoms[1 + ng + npk:], kind=key)
    inner_box = box(mx, m, cad.SHEET[0] - mx, cad.SHEET[1] - m)

    def free_spot(sheet, geom, start_x):
        """Primer lugar (rejilla de 10 mm) donde 'geom' cabe con separacion GAP de lo ya puesto."""
        occ = unary_union([q["outer"] for q in sheet]).buffer(s - 0.01)
        gx0, gy0, gx1, gy1 = geom.bounds
        for y in np.arange(cad.SHEET[1] - m - (gy1 - gy0), m - 1e-6, -10.0):
            for x in np.arange(start_x, cad.SHEET[0] - mx - (gx1 - gx0) + 1e-6, 10.0):
                g = affinity.translate(geom, x - gx0, y - gy0)
                if inner_box.contains(g) and not occ.intersects(g): return x, y
        raise ValueError("no cabe")
    sheets = []
    lat_w = P["L01"]["outer"].bounds[2] - P["L01"]["outer"].bounds[0]
    # plancha 1: L01 + F (en la franja que sobra) + escuadras (en el hueco sobre la parte baja del lateral)
    p1 = [put("L01", mx, m), put("F", mx + lat_w + s, m, rot=True)]
    for i in range(3):
        x, y = free_spot(p1, P[f"E{i + 1}"]["outer"], mx); p1.append(put(f"E{i + 1}", x, y))
    # plancha 2: L02 + C + T1
    p2 = [put("L02", mx, m), put("C", mx + lat_w + s, m, rot=True)]
    p2.append(put("T1", p2[-1]["outer"].bounds[2] + s, m, rot=True))
    # plancha 3: dos columnas de paneles de 1180 a lo largo
    c2 = mx + W_PANEL + s
    p3 = [put("Piso", mx, m)]
    p3.append(put("T2", mx, p3[-1]["outer"].bounds[3] + s)); p3.append(put("T3", mx, p3[-1]["outer"].bounds[3] + s))
    p3.append(put("A", c2, m)); p3.append(put("R", c2, p3[-1]["outer"].bounds[3] + s))
    sheets = [p1, p2, p3]
    rep = []
    for i, sh in enumerate(sheets):
        ok = all(inner_box.buffer(1e-6).contains(q["outer"]) for q in sh)
        gaps = min((a["outer"].distance(b["outer"]) for ia, a in enumerate(sh) for b in sh[ia + 1:]), default=999)
        rep.append(dict(plancha=i + 1, piezas=[q["name"] for q in sh], dentro_con_margen=ok, separacion_min=round(gaps, 1),
                        ocupa=[round(v, 1) for v in unary_union([q["outer"] for q in sh]).bounds]))
    sheets = [[dict(q, outer=cad.to_nc(q["outer"]), holes=[cad.to_nc(h) for h in q["holes"]],
                    grooves=[cad.to_nc(g) for g in q.get("grooves", [])], pockets=[cad.to_nc(g) for g in q.get("pockets", [])])
               for q in sh] for sh in sheets]
    return sheets, rep


# ---------------------------------------------------------------- CAM del fondo rebajado
STATS = dict(zonas=0, chicas=0)


def relief_pocket(nc, area, depth, P):
    """Rebaja 'area' a -depth: por cada zona, por niveles, anillos de dentro hacia fuera. Entre anillos de la
    misma zona se pasa por dentro (a fondo) si el tramo de union queda dentro de lo que la fresa vacia; si no,
    se sube a 2 mm sobre la cara (no hay nada mas alto en la pieza) y se entra en rampa."""
    r = P["d"] / 2
    lv = []; z = 0.0
    while z > -depth + 1e-6: z = max(-depth, z - P["step"]); lv.append(z)
    core = area.buffer(-r, join_style=1)
    comps = [g for g in getattr(core, "geoms", [core]) if not g.is_empty and g.area > 0.01]
    # orden: barrido en serpentina por franjas de 300 mm (menos viajes)
    comps.sort(key=lambda g: (round(g.centroid.y / 300), g.centroid.x * (1 if round(g.centroid.y / 300) % 2 == 0 else -1)))
    HOP = 5.0                    # dentro de una misma zona; entre zonas se sube a travel_z (15)
    for pg in comps:
        rings = []; cur = pg
        while not cur.is_empty:
            rings.append(cur); cur = cur.buffer(-P["over"], join_style=1)
        seq = [pts for g in reversed(rings) for pts in N._rings(g, True) if LineString(pts).length > 1.0]
        # se entra en rampa por el primer anillo (de dentro hacia fuera) de al menos 6r de largo: en anillos
        # minusculos la "rampa" seria una perforacion. Desde ahi se va primero hacia dentro (los anillos chicos
        # se recorren ya a fondo, unidos por dentro) y luego hacia fuera.
        if not seq: continue
        k = next((i for i, q in enumerate(seq) if LineString(q).length >= 6 * r), None)
        if k is None:
            # zona chica (contorno del centro de la fresa < 6r): se entra por su anillo mas largo, en helice
            k = max(range(len(seq)), key=lambda i: LineString(seq[i]).length)
            STATS["chicas"] += 1
        # en zonas chicas la bajada es casi vertical: se hace a la mitad del avance de bajada
        nc.P = dict(P, plunge=P["plunge"] // 2) if LineString(seq[k]).length < 6 * r else P
        STATS["zonas"] += 1
        seq = [seq[k]] + seq[:k][::-1] + seq[k + 1:]
        zone = pg.buffer(1e-3)
        nc.travel(seq[0][0][0], seq[0][0][1], P["travel_z"])
        prev = 0.0
        for zl in lv:
            first = True
            for pts in seq:
                pts = Lg.ring_from(pts, nc.x, nc.y) if nc.x is not None else pts
                if not first and abs(nc.z - zl) < 1e-6 and LineString([(nc.x, nc.y), pts[0]]).within(zone):
                    for q in pts: nc.feed(q[0], q[1])
                else:
                    if nc.x is None or math.dist((nc.x, nc.y), pts[0]) > 1e-6:
                        if nc.z < HOP: nc._mv("G0", z=HOP)
                        nc._mv("G0", x=pts[0][0], y=pts[0][1])
                    zs = min(nc.z, prev + 0.5)
                    if nc.z > zs: nc.plunge(zs)
                    # rampa por el anillo hasta zl y luego vuelta completa
                    i = 0; n = len(pts) - 1; z = zs
                    while z > zl + 1e-6 and n > 0:
                        a_, b_ = pts[i % n], pts[i % n + 1]
                        z = max(zl, z - math.dist(a_, b_) * P["ramp"]); nc.feed(b_[0], b_[1], z); i += 1
                        if i > 200 * n: break
                    if n == 0 or nc.z > zl + 1e-6: nc.plunge(zl)
                    k = i % n if n else 0
                    loop = pts[k:-1] + pts[:k] + [pts[k]] if n else pts
                    for q in loop[1:]: nc.feed(q[0], q[1])
                first = False
            prev = zl
        if nc.z < HOP: nc._mv("G0", z=HOP)
        nc.P = P
    nc.P = P
    nc.travel(nc.x, nc.y, P["travel_z"])


def build_nc(sheet_parts, P, thick, title):
    r = P["d"] / 2
    TR.THICK, TR.THROUGH = thick, cad.THROUGH
    Lg.TRAVEL_Z = P["travel_z"]; Lg.RAMP = P["ramp"]
    nc = N.NK300(P, title); nc.cur_feed = P["feed"]
    for part in sheet_parts:                       # 0) canal del neon
        for ln in part.get("grooves", []): cad.groove(nc, ln, P)
    for part in sheet_parts:                       # 1) fondo rebajado (dibujo)
        if part.get("pockets"):
            relief_pocket(nc, unary_union(part["pockets"]), DECOR_D, P)
    for part in sheet_parts:                       # 2) ranuras y aberturas
        for h in sorted(part["holes"], key=lambda g: (-round(g.centroid.y / 50), g.centroid.x)):
            core = h.buffer(-(r + EXTRA), join_style=1)
            if core.is_empty: continue
            if h.area < 2500: TR.pocket_hole(nc, h, P)
            else:
                for g in getattr(core, "geoms", [core]):
                    for pts in N._rings(g, True):
                        ln = LineString(pts); L = ln.length
                        cad.contour_tabs(nc, pts, [L * 0.25, L * 0.75], P, thick)
    for part in sorted(sheet_parts, key=lambda q: q["outer"].area):   # 3) contornos
        path = part["outer"].buffer(r + EXTRA, join_style=1).simplify(N.SIMPLIFY)
        ext = list(path.exterior.coords)
        if Polygon(ext).exterior.is_ccw: ext = ext[::-1]
        ln = LineString(ext)
        tab_s = sorted(ln.project(p) for p in cad.tab_points(part))
        cad.contour_tabs(nc, ext, tab_s, P, thick)
    return nc


def main():
    global DECOR_D
    ap = argparse.ArgumentParser()
    ap.add_argument("--t", type=float, default=15.0); ap.add_argument("--holgura", type=float, default=0.2)
    ap.add_argument("--fresa", type=float, default=12.7); ap.add_argument("--fondo", type=float, default=4.0)
    a = ap.parse_args()
    DECOR_D = a.fondo
    cad.GAP = round(2 * (a.fresa + EXTRA) + 6.0, 1)
    cad.NEON_W = a.fresa
    t, c, d = a.t, a.holgura, a.fresa; r = d / 2
    P = N.cut_params(d); P["travel_z"] = 15.0
    if d >= 12: P.update(feed=2000, finish_feed=1800, plunge=600)
    P["over"] = round(0.45 * d, 2)      # paso lateral < radio: no quedan palitos en el centro de cada zona
    pieces = all_pieces(t, c, r)
    chk, secs = checks(pieces, t, c, r)
    sheets, nrep = nest(pieces)
    os.makedirs(os.path.join(HERE, "nc2"), exist_ok=True); os.makedirs(os.path.join(HERE, "dxf2"), exist_ok=True)
    for k, pc in pieces.items():
        cad.write_dxf(os.path.join(HERE, "dxf2", f"{k}.dxf"), pc["outer"], pc["holes"])
    summ = {"t": t, "holgura": c, "fresa": d, "fondo": DECOR_D, "parametros": P, "comprobaciones": chk, "nesting": nrep, "nc": []}
    tag = f"t{t:g}_plana{d:g}"
    for i, sh in enumerate(sheets):
        nc = build_nc(sh, P, t, f"{PREFIX} plancha {i + 1}")
        name = f"{PREFIX}_plancha{i + 1}_{tag}.nc"
        open(os.path.join(HERE, "nc2", name), "w", newline="").write(nc.end())
        summ["nc"].append(dict(archivo=name, lineas=len(nc.lines), minutos=round(nc.minutes())))
        print(f"{name}: {len(nc.lines)} lineas, ~{nc.minutes():.0f} min, piezas {[q['name'] for q in sh]}, zonas rebajadas {STATS}")
    pr = cad.probeta(t, r, P)
    nc = build_nc(pr, P, t, "probeta")
    name = f"{PREFIX}_probeta_{tag}.nc"
    open(os.path.join(HERE, "nc2", name), "w", newline="").write(nc.end())
    summ["nc"].append(dict(archivo=name, lineas=len(nc.lines), minutos=round(nc.minutes())))
    pickle.dump(dict(pieces=pieces, sheets=sheets, probeta=pr, secs=secs, t=t, d=d, tip="plana", through=cad.THROUGH,
                     prefix=PREFIX, ncdir="nc2", tag=tag, pocket_depth=DECOR_D, neon_d=cad.NEON_D, nslots=8),
                open(os.path.join(HERE, "nc2", "_geom.pkl"), "wb"))
    json.dump(summ, open(os.path.join(HERE, "resumen2.json"), "w"), indent=1, default=str, ensure_ascii=False)
    bad = [x for x in chk if not x["ok"]]
    print("comprobaciones:", len(chk), "fallan:", len(bad))
    for x in bad: print("  FALLA", x)
    for x in nrep: print("  nesting", x)


if __name__ == "__main__":
    main()
