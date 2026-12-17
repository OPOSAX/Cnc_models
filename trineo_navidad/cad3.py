"""Trineo navideno GRANDE (modelo 3): lateral que ocupa la plancha completa y dibujos de LINEAS suaves.

Cambios pedidos despues del corte del modelo 2:
  * El lateral usa la plancha casi completa: 2390 x 1170 mm, con 25 mm desde el borde de la pieza al borde de la
    plancha. Asi el corte de la fresa (12.7) queda a mas de 12 mm del borde: 1 cm libre en todo el contorno de la
    plancha para clavos o tornillos. El perfil de lateral_ref2.png se estira a ese tamano (mas largo).
  * Sin agujeros ni rebajes grandes en el dibujo: solo LINEAS talladas a DEC_D mm (2 pasadas suaves), del ancho de
    la fresa, separadas al menos LINE_GAP entre si. Las aberturas del patin ya no se calan: se tallan como linea.
  * Dibujos grandes y simples: estrellas, copos, arbol, regalos, bolas; en frontal y respaldo, copo y marco.
  * Canal del neon igual que antes (12.7 x 7, a 15 mm del borde).
  * Estructura interior (piso, cierre, asiento, respaldo, frontal) escalada al nuevo largo. Ancho del trineo 1150 mm
    para que los paneles quepan a lo ancho de la plancha (1220 - 2 x 25).
  * 4 planchas: L01 / L02 / Piso + A + T1-T3 + E1-E3 / F + C + R.
Uso: python3 cad3.py [--t 15] [--holgura 0.2] [--fresa 12.7] [--linea 3]
"""
import argparse, json, math, os, pickle
import numpy as np
from shapely.geometry import Polygon, LineString, Point, box, MultiLineString
from shapely.ops import unary_union, linemerge
from shapely import affinity
import cad, cad2
from cad import Lg, N, TR, EXTRA

HERE = cad.HERE
PREFIX = "TRINEO3"
NCDIR = "nc3"
MRG = 25.0                      # borde de la pieza a borde de la plancha (el corte queda a > 12 mm del borde)
SHEET_L, SHEET_W = cad.SHEET
LAT_L, LAT_H = SHEET_L - 2 * MRG, SHEET_W - 2 * MRG
DEC_D = 3.0                     # profundidad de las lineas del dibujo
DEC_STEP = 1.5                  # 2 pasadas
LINE_GAP = 24.0                 # distancia minima entre ejes de lineas distintas (quedan > 11 mm de madera)
W_PANEL = 1150.0                # ancho exterior del trineo (largo de los paneles con pestanas)
H_T, E_S = 120.0, 180.0


# ---------------------------------------------------------------- perfil estirado y estructura
_O2, _CAL2 = cad2.lateral_outline()
_B = _O2.bounds
SX, SZ = LAT_L / (_B[2] - _B[0]), LAT_H / (_B[3] - _B[1])


def T(g):
    """Coordenadas del modelo 2 (mm) -> modelo 3 (estirado, esquina inferior izquierda de la caja en 0,0)."""
    return affinity.scale(affinity.translate(g, -_B[0], -_B[1]), SX, SZ, origin=(0, 0))


def X(x): return (x - _B[0]) * SX
def Z(z): return (z - _B[1]) * SZ


def structure(t):
    s = {}
    s["FLOOR"] = round(Z(cad2.FLOOR), 1)
    s["XC"] = round(X(cad2.XC), 1)
    s["XF"] = round(X(cad2.XF), 1)
    s["SEAT_C"] = round(Z(cad2.SEAT_C), 1)
    s["XA0"] = round(X(cad2.XA0), 1)
    s["A_LEN"] = round(s["XC"] + t / 2 - s["XA0"], 1)                 # el asiento apoya sobre el cierre
    s["R_ANG"] = cad2.R_ANG
    u = np.array([math.cos(math.radians(s["R_ANG"])), math.sin(math.radians(s["R_ANG"]))])
    n = np.array([u[1], -u[0]])
    seat_top = s["SEAT_C"] + t / 2
    # canto de abajo del respaldo: su esquina baja (bc - n t/2) apoya justo sobre la cara de arriba del asiento
    s["R_BC"] = (s["XA0"] + t / 2, seat_top + abs(n[1]) * t / 2)
    s["R_LEN"] = cad2.R_LEN
    s["H_C"] = round(s["SEAT_C"] - t / 2 - s["FLOOR"], 1)
    s["H_F"] = round(cad2.H_F * SZ, 1)
    s["TABS"] = dict(F=[80.0, s["H_F"] - 80.0], R=[100.0, 300.0], A=[130.0, s["A_LEN"] - 130.0], C=[70.0, s["H_C"] - 70.0])
    return s


def slots_def(S):
    u = np.array([math.cos(math.radians(S["R_ANG"])), math.sin(math.radians(S["R_ANG"]))])
    bc = np.array(S["R_BC"]); TB = S["TABS"]
    r1, r2 = bc + TB["R"][0] * u, bc + TB["R"][1] * u
    return [("R1", "respaldo", r1[0], r1[1], S["R_ANG"]), ("R2", "respaldo", r2[0], r2[1], S["R_ANG"]),
            ("A1", "asiento", S["XA0"] + TB["A"][0], S["SEAT_C"], 0), ("A2", "asiento", S["XA0"] + TB["A"][1], S["SEAT_C"], 0),
            ("C1", "cierre", S["XC"], S["FLOOR"] + TB["C"][0], 90), ("C2", "cierre", S["XC"], S["FLOOR"] + TB["C"][1], 90),
            ("F1", "frontal", S["XF"], S["FLOOR"] + TB["F"][0], 90), ("F2", "frontal", S["XF"], S["FLOOR"] + TB["F"][1], 90)]


def sections(S, t):
    u = np.array([math.cos(math.radians(S["R_ANG"])), math.sin(math.radians(S["R_ANG"]))]); n = np.array([u[1], -u[0]])
    bc = np.array(S["R_BC"]); L = S["R_LEN"]
    return {
        "respaldo": Polygon([tuple(bc + n * t / 2), tuple(bc + n * t / 2 + L * u), tuple(bc - n * t / 2 + L * u), tuple(bc - n * t / 2)]),
        "asiento": box(S["XA0"], S["SEAT_C"] - t / 2, S["XA0"] + S["A_LEN"], S["SEAT_C"] + t / 2),
        "cierre": box(S["XC"] - t / 2, S["FLOOR"], S["XC"] + t / 2, S["FLOOR"] + S["H_C"]),
        "frontal": box(S["XF"] - t / 2, S["FLOOR"], S["XF"] + t / 2, S["FLOOR"] + S["H_F"]),
        "piso": box(S["XC"] - t / 2, S["FLOOR"] - t, S["XF"] + t / 2, S["FLOOR"]),
    }


def smooth_open_close(g, k):
    g = g.buffer(k, join_style=1).buffer(-2 * k, join_style=1).buffer(k, join_style=1)
    return g.buffer(-k, join_style=1).buffer(k, join_style=1)


def lateral_outline3():
    outer = T(_O2)
    # aberturas del patin: ya no se calan, se dibujan como linea (contorno suavizado)
    runner = []
    for h in _CAL2:
        g = smooth_open_close(T(h), 13.0)
        for p in getattr(g, "geoms", [g]):
            if p.area < 6000: continue
            q = p.buffer(-8.0, join_style=1)          # un poco mas adentro: lejos del canal del neon
            q = max(getattr(q, "geoms", [q]), key=lambda a: a.area)
            runner.append(q.exterior.simplify(0.5))
    return outer, runner


# ---------------------------------------------------------------- dibujos (ejes de las lineas, en mm)
def _ring(pts):
    return LineString(list(pts) + [pts[0]])


def star(cx, cy, R, ri=0.45, rot=90.0):
    pts = []
    for i in range(10):
        a = math.radians(rot + 36 * i); rr = R if i % 2 == 0 else R * ri
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return [_ring(pts)]


def snowflake_lines(cx, cy, R):
    out = []
    for k in range(6):
        a = math.radians(90 + 60 * k); u = np.array([math.cos(a), math.sin(a)]); c = np.array([cx, cy])
        out.append(LineString([tuple(c + 0.12 * R * u), tuple(c + R * u)]))
        for f, ln in ((0.50, 0.30), (0.78, 0.20)):
            p0 = c + f * R * u
            for sgn in (1, -1):
                b = math.radians(90 + 60 * k + sgn * 45); v = np.array([math.cos(b), math.sin(b)])
                out.append(LineString([tuple(p0), tuple(p0 + ln * R * v)]))
    out.append(Point(cx, cy).buffer(0.12 * R, 6).exterior)            # hexagono central
    return out


def tree(x0, y0, W, H):
    """Arbol de 3 pisos (contorno) con tronco y estrella en la punta. (x0, y0): base del tronco, centro."""
    tr_h = 0.14 * H; body = H - tr_h - 0.12 * H
    tiers = [(0.0, 1.00), (0.36, 0.78), (0.66, 0.54)]
    yb = y0 + tr_h; top = yb + body
    pts = [(x0 - 0.14 * W, yb)]
    # lado izquierdo de abajo hacia arriba, con escalones entre pisos
    for i, (f, w) in enumerate(tiers):
        y = yb + f * body
        if i > 0: pts.append((x0 - 0.5 * W * tiers[i][1] * 0.80, y))
        pts.insert(len(pts), (x0 - 0.5 * W * w, y))
        y_next = yb + (tiers[i + 1][0] if i + 1 < len(tiers) else 1.0) * body
        if i + 1 < len(tiers): pts.append((x0 - 0.5 * W * tiers[i + 1][1] * 0.62, y_next))
    pts.append((x0, top))
    right = [(2 * x0 - x, y) for x, y in pts[::-1]]
    outline = pts[1:] + right[1:-1]
    trunk = [(x0 - 0.14 * W, yb), (x0 - 0.14 * W, y0), (x0 + 0.14 * W, y0), (x0 + 0.14 * W, yb)]
    return [_ring(outline), LineString(trunk)] + star(x0, top + 0.07 * H, 0.09 * H)


def gift(x0, y0, W, H):
    """Caja con cinta en cruz y mono de dos lazos encima."""
    out = [_ring([(x0, y0), (x0 + W, y0), (x0 + W, y0 + H), (x0, y0 + H)])]
    cx = x0 + W / 2
    out.append(LineString([(cx, y0), (cx, y0 + H)]))
    out.append(LineString([(x0, y0 + 0.55 * H), (x0 + W, y0 + 0.55 * H)]))
    top = y0 + H
    for s in (1, -1):    # lazos: gota que sale del centro
        pts = [(cx + s * 0.45 * W * math.sin(math.pi * i / 30) * (1 - i / 60), top + 0.32 * H * math.sin(math.pi * i / 30) ** 0.7 + 0.12 * H * (i / 30))
               for i in range(31)]
        out.append(LineString([(cx, top)] + pts[1:] + [(cx, top)]))
    return out


def ornament(cx, cy, R):
    """Bola: circulo, tapita y gancho."""
    return [Point(cx, cy).buffer(R, 48).exterior,
            LineString([(cx - 0.3 * R, cy + R + 2), (cx - 0.3 * R, cy + R + 0.32 * R), (cx + 0.3 * R, cy + R + 0.32 * R), (cx + 0.3 * R, cy + R + 2)]),
            LineString([(cx, cy + 1.32 * R + 2)] + [(cx + 0.22 * R * math.sin(math.pi * i / 16), cy + 1.32 * R + 0.30 * R * (1 - math.cos(math.pi * i / 16)) / 2 * 2) for i in range(1, 17)])]


# letras de un solo trazo (rejilla 0..1 x 0..1, alto = h, ancho = w)
FONT = {
    "F": [[(1, 1), (0, 1), (0, 0)], [(0, 0.52), (0.75, 0.52)]],
    "E": [[(1, 1), (0, 1), (0, 0), (1, 0)], [(0, 0.5), (0.75, 0.5)]],
    "L": [[(0, 1), (0, 0), (1, 0)]],
    "I": [[(0.5, 1), (0.5, 0)]],
    "Z": [[(0, 1), (1, 1), (0, 0), (1, 0)]],
    "N": [[(0, 0), (0, 1), (1, 0), (1, 1)]],
    "A": [[(0, 0), (0.5, 1), (1, 0)], [(0.24, 0.42), (0.76, 0.42)]],
    "V": [[(0, 1), (0.5, 0), (1, 1)]],
    "D": [[(0, 0), (0, 1), (0.45, 1)] + [(0.45 + 0.55 * math.sin(math.pi * i / 16), 0.5 + 0.5 * math.cos(math.pi * i / 16)) for i in range(1, 16)] + [(0.45, 0), (0, 0)]],
}
ADV = {"I": 0.45}


def text(s, x0, y0, h, w, gap):
    """Texto de un trazo con la esquina inferior izquierda en (x0, y0). Devuelve (lineas, ancho total)."""
    out = []; x = x0
    for ch in s:
        if ch == " ": x += w * 0.6; continue
        sw = w * ADV.get(ch, 1.0)
        for st in FONT[ch]:
            xs = [(x + (px * w if ch != "I" else (px - 0.5) * 0 + sw / 2)) for px, py in st]
            out.append(LineString([(xs[i], y0 + st[i][1] * h) for i in range(len(st))]))
        x += sw + gap
    return out, x - gap - x0


def text_width(s, h, w, gap):
    return text(s, 0, 0, h, w, gap)[1]


def chaikin(ln, it=2):
    """Redondea las esquinas de una linea (abierta o cerrada)."""
    pts = list(ln.coords); closed = pts[0] == pts[-1]
    for _ in range(it):
        src = pts[:-1] if closed else pts
        new = [] if closed else [src[0]]
        segs = list(zip(src, src[1:] + ([src[0]] if closed else [])))
        for a, b in segs:
            new += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]), (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
        if closed: new.append(new[0])
        else: new.append(src[-1])
        pts = new
    return LineString(pts)


# disposicion de los dibujos en el lateral L01 (coordenadas del lateral: x a lo largo, z hacia arriba)
TXT = dict(h=90.0, w=58.0, gap=28.0, x_c=1470.0, y_low=235.0, y_high=365.0)


def lateral_decor():
    """Grupos de lineas (nombre, [LineString]) del dibujo del lateral L01. El texto se marca aparte para L02."""
    G = []
    G.append(("copo", snowflake_lines(680, 715, 130)))
    G.append(("arbol", [chaikin(l, 1) for l in tree(715, 240, 180, 250)]))
    G.append(("regalo1", gift(478, 262, 125, 112)))
    G.append(("regalo2", gift(832, 245, 112, 105)))
    G.append(("estrella1", [chaikin(l, 1) for l in star(945, 608, 58)]))
    G.append(("estrella2", [chaikin(l, 1) for l in star(1110, 330, 68)]))
    G.append(("estrella3", [chaikin(l, 1) for l in star(1845, 330, 68)]))
    G.append(("bola", ornament(2150, 350, 68)))
    return G


def text_groups(mirror_cx=None):
    """FELIZ / NAVIDAD centrados en TXT['x_c'] (o en su espejo, pero sin espejar las letras)."""
    xc = TXT["x_c"] if mirror_cx is None else 2 * mirror_cx - TXT["x_c"]
    out = []
    for s, y in (("FELIZ", TXT["y_high"]), ("NAVIDAD", TXT["y_low"])):
        w = text_width(s, TXT["h"], TXT["w"], TXT["gap"])
        out.append((s, text(s, xc - w / 2, y, TXT["h"], TXT["w"], TXT["gap"])[0]))
    return out


def panel_lines(L, H, t):
    """Frontal / respaldo: marco redondeado, copo al centro y dos estrellas."""
    x0, x1, y0, y1 = t + 40, L - t - 40, 40.0, H - 40.0
    frame = box(x0 + 30, y0 + 30, x1 - 30, y1 - 30).buffer(30, join_style=1).exterior.simplify(0.3)
    cx, cy = L / 2, H / 2
    Rs = (y1 - y0) / 2 - 34
    Rst = min(80.0, (y1 - y0) / 2 - 36)
    out = [("marco", [frame]), ("copo", snowflake_lines(cx, cy, Rs))]
    for dx in (-300, 300):
        out.append((f"estrella{dx}", [chaikin(l, 1) for l in star(cx + dx, cy - 0.08 * Rst, Rst)]))
    return out


def _order_lines(lines):
    """Orden por vecino mas cercano (menos viajes); cada linea abierta se recorre desde su extremo mas cercano."""
    rest = list(lines); out = []; cur = (0.0, 0.0)
    while rest:
        best = None
        for i, l in enumerate(rest):
            cs = list(l.coords)
            for rev in (False, True):
                p = cs[-1] if rev else cs[0]
                d = math.dist(cur, p)
                if best is None or d < best[0]: best = (d, i, rev)
        _, i, rev = best; l = rest.pop(i)
        if rev: l = LineString(list(l.coords)[::-1])
        out.append(l); cur = l.coords[-1]
    return out


def all_pieces(t, c, r):
    S = structure(t)
    outer, runner = lateral_outline3()
    slots, rects = [], {}
    for name, _, x, z, ang in slots_def(S):
        g, rc = cad.rect_slot(x, z, 60 + c + 2 * EXTRA, t + c + 2 * EXTRA, ang, r)
        slots.append((name, g)); rects[name] = rc
    grooves, cables = cad.neon_paths(outer, [g for _, g in slots])
    groups = lateral_decor() + [(f"patin{i}", [l]) for i, l in enumerate(runner)]
    P = {}
    P["L01"] = dict(name="L01", outer=outer, holes=cables + [g for _, g in slots], calados=[], slots=slots, slot_rects=rects,
                    grooves=grooves, cables=cables, decor=groups + text_groups())
    cx = (outer.bounds[0] + outer.bounds[2]) / 2
    mir = lambda g: affinity.scale(g, -1, 1, origin=(cx, 0))
    P["L02"] = dict(name="L02", outer=mir(outer), holes=[mir(h) for h in P["L01"]["holes"]], calados=[],
                    slots=[(n, mir(g)) for n, g in slots], slot_rects={k: mir(v) for k, v in rects.items()},
                    grooves=[mir(g) for g in grooves], cables=[mir(g) for g in cables],
                    decor=[(n, [mir(l) for l in ls]) for n, ls in groups] + text_groups(mirror_cx=cx))
    W = W_PANEL
    P["F"] = cad.panel("F", W, S["H_F"], S["TABS"]["F"], t, r)
    P["R"] = cad.panel("R", W, S["R_LEN"], S["TABS"]["R"], t, r)
    for k in ("F", "R"): P[k]["decor"] = panel_lines(W, P[k]["H"], t)
    P["A"] = cad.panel("A", W, S["A_LEN"], S["TABS"]["A"], t, r)
    P["C"] = cad.panel("C", W, S["H_C"], S["TABS"]["C"], t, r)
    P["Piso"] = cad.rect_piece("Piso", W - 2 * t, S["XF"] - S["XC"] + t)
    for i in (1, 2, 3): P[f"T{i}"] = cad.rect_piece(f"T{i}", W - 2 * t, H_T)
    for i in (1, 2, 3): P[f"E{i}"] = cad.escuadra(f"E{i}", E_S)
    for k, pc in P.items():
        pc["lines"] = [l for _, ls in pc.get("decor", []) for l in ls]
    return P, S


def checks(P, S, t, c, r):
    out = []
    lat = P["L01"]; outer = lat["outer"]
    for name, g in lat["slots"]:
        d_edge = outer.exterior.distance(g)
        out.append(dict(check=f"ranura {name}", dentro=outer.contains(g), lig_borde=round(d_edge, 1), ok=outer.contains(g) and d_edge >= cad.LIG_MIN))
    secs = sections(S, t)
    for k, s in secs.items():
        d = outer.exterior.distance(s) if outer.contains(s) else -1
        out.append(dict(check=f"seccion {k} dentro del perfil", ok=outer.contains(s) and d >= 10, a_borde=round(d, 1)))
    names = list(secs)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a = secs[names[i]].intersection(secs[names[j]]).area
            if a > 0.5: out.append(dict(check=f"interferencia {names[i]}-{names[j]}", ok=False, area_mm2=round(a, 1)))
    for name, kind, x, z, ang in slots_def(S):
        out.append(dict(check=f"ranura {name} sobre su panel", ok=secs[kind].buffer(0.01).contains(Point(x, z))))
    R = r + EXTRA
    for name, g in lat["slots"]:
        cut = g.buffer(-R, join_style=1).buffer(R, join_style=1)
        left = lat["slot_rects"][name].difference(cut).area
        out.append(dict(check=f"ranura {name} limpia en las esquinas", ok=left < 2.0, resto_mm2=round(left, 2)))
    gr = unary_union([ln.buffer(r) for ln in lat["grooves"]])
    sl = unary_union([g for _, g in lat["slots"]])
    out.append(dict(check="canal neon: dentro de la pieza y lejos de ranuras", ok=outer.buffer(-3).contains(gr) and sl.distance(gr) >= cad.NEON_CLEAR - 0.05,
                    tramos=len(lat["grooves"]), largo_total_mm=round(sum(l.length for l in lat["grooves"]))))
    # dibujos: lineas separadas entre si, del canal, de las ranuras y del borde
    for k in ("L01", "L02", "F", "R"):
        pc = P[k]; o = pc["outer"]; G = pc["decor"]
        neon = unary_union(pc.get("grooves", [])) if pc.get("grooves") else None
        slots_k = unary_union([g for _, g in pc["slots"]]) if pc.get("slots") else None
        worst = dict(otros=1e9, neon=1e9, ranura=1e9, borde=1e9)
        for i, (n, ls) in enumerate(G):
            u = unary_union(ls)
            others = unary_union([unary_union(l2) for j, (n2, l2) in enumerate(G) if j != i])
            worst["otros"] = min(worst["otros"], u.distance(others))
            if neon is not None: worst["neon"] = min(worst["neon"], u.distance(neon))
            if slots_k is not None: worst["ranura"] = min(worst["ranura"], u.distance(slots_k))
            worst["borde"] = min(worst["borde"], o.exterior.distance(u) if o.contains(u) else -1)
        # en los paneles la zona de pestanas (extremos) queda libre
        ok = worst["otros"] >= LINE_GAP and worst["neon"] >= LINE_GAP and worst["ranura"] >= ISLA + r and worst["borde"] >= 30
        out.append(dict(check=f"{k}: dibujo de lineas con separaciones", ok=ok, lineas=len(pc["lines"]),
                        largo_m=round(sum(l.length for l in pc["lines"]) / 1000, 1), **{a: round(b, 1) for a, b in worst.items()}))
    for k in ("F", "R", "A", "C"):
        g = P[k]["outer"]; closed = g.buffer(R, join_style=1).buffer(-R, join_style=1)
        out.append(dict(check=f"panel {k}: rincones de pestana limpios", ok=closed.difference(g).area < 2.0))
    out.append(dict(check="lateral ocupa la plancha con margen", ok=abs(outer.bounds[2] - outer.bounds[0] - LAT_L) < 0.5 and abs(outer.bounds[3] - outer.bounds[1] - LAT_H) < 0.5,
                    medida=[round(outer.bounds[2] - outer.bounds[0], 1), round(outer.bounds[3] - outer.bounds[1], 1)]))
    return out, secs


ISLA = 12.0


def nest(P):
    s = cad.GAP
    def put(key, x, y, rot=False):
        pc = P[key]
        parts = dict(outer=[pc["outer"]], grooves=list(pc.get("grooves", [])), lines=list(pc.get("lines", [])), holes=list(pc["holes"]))
        if rot: parts = {k: [affinity.rotate(g, 90, origin=(0, 0)) for g in v] for k, v in parts.items()}
        minx, miny = parts["outer"][0].bounds[:2]
        parts = {k: [affinity.translate(g, x - minx, y - miny) for g in v] for k, v in parts.items()}
        return dict(name=pc["name"], outer=parts["outer"][0], grooves=parts["grooves"], lines=parts["lines"], holes=parts["holes"], kind=key)
    m = MRG
    p1 = [put("L01", m, m)]
    p2 = [put("L02", m, m)]
    # plancha 3: piso (girado: 1120 a lo ancho), asiento, travesanos y escuadras
    p3 = [put("Piso", m, m, rot=True)]
    x = p3[-1]["outer"].bounds[2] + s
    p3.append(put("A", x, m, rot=True)); x = p3[-1]["outer"].bounds[2] + s
    for i in (1, 2, 3):
        p3.append(put(f"T{i}", x, m, rot=True)); x = p3[-1]["outer"].bounds[2] + s
    y = m
    for i in (1, 2, 3):
        p3.append(put(f"E{i}", x, y)); y = p3[-1]["outer"].bounds[3] + s
    # plancha 4: frontal, cierre y respaldo (girados: 1150 a lo ancho)
    p4 = [put("F", m, m, rot=True)]
    for k in ("C", "R"):
        p4.append(put(k, p4[-1]["outer"].bounds[2] + s, m, rot=True))
    sheets = [p1, p2, p3, p4]
    inner_box = box(m - 0.01, m - 0.01, SHEET_L - m + 0.01, SHEET_W - m + 0.01)
    rep = []
    for i, sh in enumerate(sheets):
        ok = all(inner_box.contains(q["outer"]) for q in sh)
        gaps = min((a["outer"].distance(b["outer"]) for ia, a in enumerate(sh) for b in sh[ia + 1:]), default=999)
        rep.append(dict(plancha=i + 1, piezas=[q["name"] for q in sh], dentro_con_margen=ok, separacion_min=round(gaps, 1),
                        ocupa=[round(v, 1) for v in unary_union([q["outer"] for q in sh]).bounds]))
    sheets = [[dict(q, outer=cad.to_nc(q["outer"]), holes=[cad.to_nc(h) for h in q["holes"]],
                    grooves=[cad.to_nc(g) for g in q["grooves"]], lines=[cad.to_nc(g) for g in q["lines"]]) for q in sh]
              for sh in sheets]
    return sheets, rep


def build_nc(sheet_parts, P, thick, title):
    r = P["d"] / 2
    TR.THICK, TR.THROUGH = thick, cad.THROUGH
    Lg.TRAVEL_Z = P["travel_z"]; Lg.RAMP = P["ramp"]
    nc = N.NK300(P, title); nc.cur_feed = P["feed"]
    for part in sheet_parts:                       # 0) canal del neon (7 mm)
        for ln in part.get("grooves", []): cad.groove(nc, ln, P)
    PL = dict(P, step=DEC_STEP)
    for part in sheet_parts:                       # 1) lineas del dibujo (DEC_D, pasadas suaves)
        for ln in _order_lines(part.get("lines", [])): cad.groove(nc, ln, PL, depth=DEC_D)
    for part in sheet_parts:                       # 2) ranuras y agujero del cable
        for h in sorted(part["holes"], key=lambda g: (-round(g.centroid.y / 50), g.centroid.x)):
            if h.buffer(-(r + EXTRA), join_style=1).is_empty: continue
            TR.pocket_hole(nc, h, P)
    for part in sorted(sheet_parts, key=lambda q: q["outer"].area):   # 3) contornos con puentes
        path = part["outer"].buffer(r + EXTRA, join_style=1).simplify(N.SIMPLIFY)
        ext = list(path.exterior.coords)
        if Polygon(ext).exterior.is_ccw: ext = ext[::-1]
        ln = LineString(ext)
        tab_s = sorted(ln.project(p) for p in cad.tab_points(part))
        cad.contour_tabs(nc, ext, tab_s, P, thick)
    return nc


def main():
    global DEC_D
    ap = argparse.ArgumentParser()
    ap.add_argument("--t", type=float, default=15.0); ap.add_argument("--holgura", type=float, default=0.2)
    ap.add_argument("--fresa", type=float, default=12.7); ap.add_argument("--linea", type=float, default=DEC_D)
    a = ap.parse_args()
    DEC_D = a.linea
    cad.GAP = round(2 * (a.fresa + EXTRA) + 6.0, 1)
    cad.NEON_W = a.fresa
    cad.MARGIN = cad.MARGIN_X = MRG
    t, c, d = a.t, a.holgura, a.fresa; r = d / 2
    P = N.cut_params(d); P["travel_z"] = 15.0
    if d >= 12: P.update(feed=2000, finish_feed=1800, plunge=600)
    pieces, S = all_pieces(t, c, r)
    chk, secs = checks(pieces, S, t, c, r)
    sheets, nrep = nest(pieces)
    os.makedirs(os.path.join(HERE, NCDIR), exist_ok=True); os.makedirs(os.path.join(HERE, "dxf3"), exist_ok=True)
    for k, pc in pieces.items():
        cad.write_dxf(os.path.join(HERE, "dxf3", f"{k}.dxf"), pc["outer"], pc["holes"])
    summ = {"t": t, "holgura": c, "fresa": d, "lineas_mm": DEC_D, "estructura": S, "parametros": P, "comprobaciones": chk, "nesting": nrep, "nc": []}
    tag = f"t{t:g}_plana{d:g}"
    for i, sh in enumerate(sheets):
        nc = build_nc(sh, P, t, f"{PREFIX} plancha {i + 1}")
        name = f"{PREFIX}_plancha{i + 1}_{tag}.nc"
        open(os.path.join(HERE, NCDIR, name), "w", newline="").write(nc.end())
        summ["nc"].append(dict(archivo=name, lineas=len(nc.lines), minutos=round(nc.minutes())))
        print(f"{name}: {len(nc.lines)} lineas, ~{nc.minutes():.0f} min, piezas {[q['name'] for q in sh]}")
    pr = cad.probeta(t, r, P)
    open(os.path.join(HERE, NCDIR, f"{PREFIX}_probeta_{tag}.nc"), "w", newline="").write(build_nc(pr, P, t, "probeta").end())
    pickle.dump(dict(pieces=pieces, sheets=sheets, probeta=pr, secs=secs, t=t, d=d, tip="plana", through=cad.THROUGH,
                     prefix=PREFIX, ncdir=NCDIR, tag=tag, pocket_depth=0.0, line_depth=DEC_D, neon_d=cad.NEON_D, nslots=8),
                open(os.path.join(HERE, NCDIR, "_geom.pkl"), "wb"))
    json.dump(summ, open(os.path.join(HERE, "resumen3.json"), "w"), indent=1, default=str, ensure_ascii=False)
    bad = [x for x in chk if not x["ok"]]
    print("comprobaciones:", len(chk), "fallan:", len(bad))
    for x in chk:
        if "dibujo" in x["check"]: print("  ", x)
    for x in bad: print("  FALLA", x)
    for x in nrep: print("  nesting", x)


if __name__ == "__main__":
    main()
