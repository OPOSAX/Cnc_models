"""Trineo navideno - revision 02 (PDF 'Trineo_navideno_CNC_Revision_02.pdf').

Geometria parametrica de las 13 piezas, comprobaciones, nesting en 3 planchas y un NC por plancha
para Weihong NK300 con fresa PLANA (la misma de 8 mm), mas una probeta de holguras.

Convenciones (las del PDF):
  * Lateral: vista lateral, X desde la cola (0) hacia la proa (2000), Z desde la base hacia arriba.
    El perfil sale de la imagen del PDF (lateral_ref.png = 2000 x 1000 mm, igual que en la pag. 6,
    donde las ranuras dibujadas caen en las coordenadas de la tabla).
  * Paneles: x a lo largo (1200 con pestanas, cuerpo 1170 = 1200 - 2t), y a lo alto/ancho.
  * Ranura = (60 + holgura) x (t + holgura) con alivios (dogbone) del radio de la fresa.
  * Pestana = 60 x t, sale t a cada lado del cuerpo; alivio en las dos esquinas de su raiz.
  * NC: X0 Y0 = esquina inferior izquierda de la plancha, Z0 = cara superior del tablero.
Uso: python3 cad.py [--t 15] [--holgura 0.2] [--fresa 8]
"""
import argparse, json, math, os, sys
import numpy as np
import cv2
from PIL import Image
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, box
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "logo_sanfelipe"))
sys.path.insert(0, os.path.join(HERE, "..", "trineo"))
import logo as Lg          # noqa: E402  fnum, ring_from, ramp_ring
import logo_nk300 as N     # noqa: E402  formato NK300 y parametros de corte
import trineo as TR        # noqa: E402  pocket_hole, levels

SHEET = (2440.0, 1220.0)
# La NK300 de este taller tiene ~1350 mm de recorrido en X y el eje largo es Y: la plancha va a lo LARGO
# DE Y. El nesting se hace con la plancha horizontal y al final se gira 90 grados (giro, no espejo):
# X_nc = y, Y_nc = 2440 - x. En el NC la plancha ocupa X 0..1220, Y 0..2440 y X0 Y0 es su esquina inferior izquierda.
ROT = True
SHEET_NC = (SHEET[1], SHEET[0]) if ROT else SHEET


def to_nc(g):
    if not ROT: return g
    return affinity.translate(affinity.rotate(g, -90, origin=(0, 0)), 0, SHEET[0])
# Separacion entre piezas: dos cortes de fresa (2 x (r + EXTRA)) + un alma de madera de ~6 mm, para que los
# puentes de los lados enfrentados se agarren a madera y no a un corte. Margen 10 mm en Y (las piezas de
# 1200 en una plancha de 1220 no permiten mas, como dice el PDF) y 15 mm en X.
MARGIN, GAP = 10.0, 22.0
MARGIN_X = 15.0
TAB_W, TAB_H = 10.0, 3.0           # puentes de sujecion (ancho, alto)
EXTRA = 0.05
THROUGH = 0.3         # cuanto baja la punta por debajo del tablero (con fresa de bola: + su radio)
TIP = "plana"         # "plana" o "bola" (solo cambia THROUGH y el nombre de los archivos)
LIG_MIN = 30.0                      # ligamento minimo ranura - borde/calado (PDF pag. 6)

# Canal para neon flex LED (6 x 12 mm, curvatura horizontal) en la cara EXTERIOR de los laterales
NEON = True
NEON_W = 8.0          # ancho del canal = fresa de 8 mm en una pasada (el neon de 6 mm entra con 1 mm por lado)
NEON_D = 7.0          # profundidad (quedan 8 mm de madera debajo)
NEON_EDGE = 15.0      # el eje del canal va a 15 mm del borde de la pieza
NEON_RMIN = 30.0      # radio minimo de curvatura del eje (neon flex de curvatura horizontal)
NEON_CLEAR = 6.0      # madera minima entre el canal y ranuras/calados
NEON_MINSEG = 400.0   # tramos mas cortos se descartan (un solo tramo por lateral = un solo cable)
CABLE_D = 10.0        # agujero pasante para el cable al inicio de cada tramo

# Frontal: el PDF lo pone en X=1657.5, pero ahi su borde inferior y el extremo del piso salen por la
# muesca del perfil (entre el cuerpo y la voluta de proa) y F1 queda a 13.8 mm del borde (< 30 mm).
# Se reubica en X=1622.5 (35 mm hacia la cola): todo dentro del perfil y ligamento >= 35 mm.
# Consecuencia: el piso pasa de 650 a 615 mm (= FRONT_X - t/2 - (992.5 + t/2)).
FRONT_X = 1622.5
# ranuras (pag. 6, con F1/F2 reubicadas): nombre, pieza, X, Z, angulo del eje largo
SLOTS = [("R1", "respaldo", 493.5, 638.0, 108), ("R2", "respaldo", 437.9, 809.2, 108),
         ("A1", "asiento", 650.0, 542.5, 0), ("A2", "asiento", 900.0, 542.5, 0),
         ("C1", "cierre", 992.5, 360.0, 90), ("C2", "cierre", 992.5, 475.0, 90),
         ("F1", "frontal", FRONT_X, 380.0, 90), ("F2", "frontal", FRONT_X, 600.0, 90)]


# ------------------------------------------------------------------ lateral
def lateral_outline():
    im = np.array(Image.open(os.path.join(HERE, "lateral_ref.png")).convert("RGB")).astype(int)
    Hp, Wp, _ = im.shape
    blue = (im[..., 2] - im[..., 0]) > 18
    n, lab, st, _ = cv2.connectedComponentsWithStats(blue.astype(np.uint8), connectivity=8)
    idx = 1 + int(np.argmax(st[1:, 4]))
    piece = lab == idx
    cs, _ = cv2.findContours(piece.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    filled = np.zeros(piece.shape, np.uint8); cv2.drawContours(filled, cs, -1, 1, -1)
    holes = (filled == 1) & (~piece)
    sx, sz = 2000.0 / Wp, 1000.0 / Hp            # la imagen ocupa 2000 x 1000 mm (como en el PDF)
    def polys(mask, min_px):
        cs2, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        out = []
        for c in cs2:
            if cv2.contourArea(c) < min_px or len(c) < 3: continue
            out.append(Polygon([((p[0][0] + 0.5) * sx, (Hp - p[0][1] - 0.5) * sz) for p in c]).buffer(0))
        return out
    # el contorno azul es la linea de corte: la pieza llega al centro de la linea (+~1 px)
    smooth = lambda g, d: g.buffer(d).buffer(-2 * d).buffer(d).simplify(0.1)
    outer = smooth(unary_union(polys(filled, 5000)).buffer(0.7), 3.0)
    if outer.geom_type == "MultiPolygon": outer = max(outer.geoms, key=lambda g: g.area)
    outer = Polygon(outer.exterior)
    cal = [smooth(h.buffer(0.7), 2.0) for h in polys(holes, 200)]    # calados (fuera motas < 200 px)
    cal = [g for h in cal for g in getattr(h, "geoms", [h]) if g.area > 50]
    return outer, cal


def rect_slot(cx, cy, L, W, ang, r):
    """Ranura L x W centrada en (cx, cy) con el eje largo a 'ang' grados, con 4 alivios (dogbone)."""
    rect = box(-L / 2, -W / 2, L / 2, W / 2)
    bones = []
    for sx_, sy_ in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        corner = np.array([sx_ * L / 2, sy_ * W / 2])
        c = corner - np.array([sx_, sy_]) * r / math.sqrt(2)     # centro hacia dentro por la bisectriz
        bones.append(Point(*c).buffer(r + 0.1, 32))
    g = unary_union([rect] + bones)
    g = affinity.rotate(g, ang, origin=(0, 0)); rect = affinity.rotate(rect, ang, origin=(0, 0))
    return affinity.translate(g, cx, cy), affinity.translate(rect, cx, cy)


def lateral(t, c, r):
    outer, cal = lateral_outline()
    slots, rects = [], {}
    for name, _, x, z, ang in SLOTS:
        # + 2*EXTRA: las trayectorias dejan EXTRA por lado; asi la ranura real mide (60 + c) x (t + c)
        g, rc = rect_slot(x, z, 60 + c + 2 * EXTRA, t + c + 2 * EXTRA, ang, r)
        slots.append((name, g)); rects[name] = rc
    grooves, cables = neon_paths(outer, cal + [g for _, g in slots]) if NEON else ([], [])
    holes = cal + cables + [g for _, g in slots]          # las ranuras siempre al final (las 8 ultimas)
    return dict(name="L", outer=outer, holes=holes, calados=cal, slots=slots, slot_rects=rects, grooves=grooves, cables=cables)


def neon_paths(outer, holes):
    """Eje del canal del neon: a NEON_EDGE del borde, con curvas de radio >= NEON_RMIN, cortado donde quedaria
    a menos de NEON_CLEAR de una ranura o calado. Devuelve (tramos LineString, agujeros del cable)."""
    R = NEON_RMIN
    g0 = outer.buffer(-NEON_EDGE, join_style=1)
    g1 = g0.buffer(-R, join_style=1).buffer(R, join_style=1)                 # convexas con radio >= R
    g2 = g1.buffer(R, join_style=1).buffer(-R, join_style=1)                 # concavas con radio >= R
    g2 = g2.intersection(outer.buffer(-(NEON_EDGE - 3.0), join_style=1))     # nunca a menos de 12 mm del borde
    keep_out = unary_union(holes).buffer(NEON_W / 2 + NEON_CLEAR)
    segs = []
    for comp in getattr(g2, "geoms", [g2]):
        if comp.is_empty or comp.geom_type != "Polygon": continue
        ln = LineString(comp.exterior.coords).simplify(0.2)
        cut = ln.difference(keep_out)
        for q in getattr(cut, "geoms", [cut]):
            if q.geom_type == "LineString" and q.length >= NEON_MINSEG: segs.append(q)
    # tramos que quedaron partidos en el punto de inicio del anillo: unirlos
    from shapely.ops import linemerge
    merged = linemerge(segs) if segs else segs
    segs = [q for q in getattr(merged, "geoms", [merged]) if q.length >= NEON_MINSEG] if segs else []
    cables = [Point(q.coords[0]).buffer(CABLE_D / 2, 32) for q in segs]
    return segs, cables


# ------------------------------------------------------------------ paneles
def panel(name, L, H, tab_centers, t, r):
    """Panel de L (con pestanas) x H; pestanas de 60 x t en los dos extremos, centradas en tab_centers (y)."""
    body = box(t, 0, L - t, H)
    hw = 30 - EXTRA          # el contorno exterior deja EXTRA por lado: la pestana real mide 60
    tabs = [box(0, yc - hw, t, yc + hw) for yc in tab_centers] + [box(L - t, yc - hw, L, yc + hw) for yc in tab_centers]
    g = unary_union([body] + tabs)
    # alivios en las esquinas de la raiz de cada pestana (rincones concavos vistos desde fuera)
    cuts = []
    for yc in tab_centers:
        for xr, sgn in ((t, 1), (L - t, -1)):               # sgn: hacia dentro del cuerpo en x
            for yr, sy in ((yc - hw, -1), (yc + hw, 1)):    # sy: hacia fuera de la pestana en y
                # bisectriz hacia la madera: dentro del cuerpo (+sgn x) y fuera de la pestana (sy y)... el rincon
                # concavo esta en (xr, yr); el material ocupa el cuadrante (sgn, sy) y (-sgn, -sy)
                d = np.array([-sgn, sy]) / math.sqrt(2) * -1
                c_ = np.array([xr, yr]) + np.array([sgn, -sy]) * 0 + d * 0
                cuts.append((xr, yr, sgn, sy))
    holes_cut = []
    for xr, yr, sgn, sy in cuts:
        # el aire en el rincon esta en el cuadrante (-sgn, sy): fuera del cuerpo y fuera de la pestana.
        # Alivio (dogbone): circulo de radio r+0.1 con centro en la bisectriz del AIRE a distancia r del
        # rincon; asi el centro de la fresa puede llegar ahi y su borde alcanza el rincon.
        cx_ = xr - sgn * r / math.sqrt(2); cy_ = yr + sy * r / math.sqrt(2)   # en el aire, a r del rincon
        holes_cut.append(Point(cx_, cy_).buffer(r + 0.1, 32))
    g = g.difference(unary_union(holes_cut))
    return dict(name=name, outer=Polygon(g.exterior) if g.geom_type == "Polygon" else max(g.geoms, key=lambda q: q.area),
                holes=[], tabs_y=tab_centers, L=L, H=H)


def escuadra(name, s=180.0, flat=30.0):
    return dict(name=name, outer=Polygon([(0, 0), (s, 0), (s, flat), (flat, s), (0, s)]), holes=[])


def rect_piece(name, L, H):
    return dict(name=name, outer=box(0, 0, L, H), holes=[])


def piso_w(t):
    return round(FRONT_X - t / 2 - (992.5 + t / 2), 1)


def all_pieces(t, c, r):
    P = {}
    lat = lateral(t, c, r)
    P["L01"] = dict(lat, name="L01")
    # L02 se corta en ESPEJO: asi la cara de arriba al cortar (la del canal del neon) queda por fuera al montar
    mir = lambda g: affinity.scale(g, -1, 1, origin=(1000, 0))
    P["L02"] = dict(lat, name="L02", outer=mir(lat["outer"]), holes=[mir(h) for h in lat["holes"]],
                    calados=[mir(h) for h in lat["calados"]], slots=[(n, mir(g)) for n, g in lat["slots"]],
                    slot_rects={k: mir(v) for k, v in lat["slot_rects"].items()},
                    grooves=[mir(g) for g in lat.get("grooves", [])], cables=[mir(g) for g in lat.get("cables", [])])
    W = 1200.0              # cuerpo 1200 - 2t = ancho interior (PDF pag. 11)
    P["F"] = panel("F", W, 380, [80, 300], t, r)
    P["R"] = panel("R", W, 370, [95, 275], t, r)
    P["A"] = panel("A", W, 470, [120, 370], t, r)
    P["C"] = panel("C", W, 235, [60, 175], t, r)
    P["Piso"] = rect_piece("Piso", 1200.0 - 2 * t, piso_w(t))   # ancho interior 1200 - 2t
    for i in (1, 2, 3): P[f"T{i}"] = rect_piece(f"T{i}", 1200.0 - 2 * t, 120)
    for i in (1, 2, 3): P[f"E{i}"] = escuadra(f"E{i}")
    return P


# ------------------------------------------------------------------ comprobaciones
def checks(P, t, c, r):
    out = []
    lat = P["L01"]; outer = lat["outer"]; cal = unary_union(lat["calados"])
    # 1) cada ranura dentro de la madera, ligamento a borde y calados
    for name, g in lat["slots"]:
        d_edge = outer.exterior.distance(g); d_cal = cal.distance(g)
        others = unary_union([h for n2, h in lat["slots"] if n2 != name]).distance(g)
        out.append(dict(check=f"ranura {name}", dentro=outer.contains(g), lig_borde=round(d_edge, 1),
                        lig_calado=round(d_cal, 1), a_otra_ranura=round(others, 1),
                        ok=outer.contains(g) and min(d_edge, d_cal) >= LIG_MIN))
    # 2) vista lateral: posicion de cada panel (seccion t x largo) y que quede dentro del perfil
    u = np.array([math.cos(math.radians(108)), math.sin(math.radians(108))])
    R1 = np.array([493.5, 638.0]); Bc = R1 - 95 * u
    nvec = np.array([u[1], -u[0]])
    secs = {
        "respaldo": Polygon([tuple(Bc + nvec * t / 2), tuple(Bc + nvec * t / 2 + 370 * u), tuple(Bc - nvec * t / 2 + 370 * u), tuple(Bc - nvec * t / 2)]),
        "asiento": box(650 - 120, 542.5 - t / 2, 650 - 120 + 470, 542.5 + t / 2),
        "cierre": box(992.5 - t / 2, 360 - 60, 992.5 + t / 2, 360 - 60 + 235),
        "frontal": box(FRONT_X - t / 2, 380 - 80, FRONT_X + t / 2, 380 - 80 + 380),
        "piso": box(992.5 + t / 2, 300 - t, FRONT_X - t / 2, 300),
    }
    for k, s in secs.items():
        out.append(dict(check=f"seccion {k} dentro del perfil", ok=outer.buffer(0.5).contains(s),
                        fuera_mm2=round(s.difference(outer).area, 1), bounds=[round(v, 1) for v in s.bounds]))
    names = list(secs)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a = secs[names[i]].intersection(secs[names[j]]).area
            if a > 0.5: out.append(dict(check=f"interferencia {names[i]}-{names[j]}", ok=False, area_mm2=round(a, 1)))
    out.append(dict(check="ancho piso = hueco entre cierre y frontal", ok=abs((FRONT_X - t / 2) - (992.5 + t / 2) - piso_w(t)) < 0.01,
                    valor=round((FRONT_X - t / 2) - (992.5 + t / 2), 1)))
    # 3) la fresa saca todo el rectangulo de cada ranura (alivios suficientes)
    R = r + EXTRA
    for name, g in lat["slots"]:
        cut = g.buffer(-R, join_style=1).buffer(R, join_style=1)
        left = lat["slot_rects"][name].difference(cut).area
        out.append(dict(check=f"ranura {name} limpia en las esquinas", ok=left < 2.0, resto_mm2=round(left, 2)))
    # 5) canal del neon
    if NEON and lat.get("grooves"):
        gr = unary_union([ln.buffer(NEON_W / 2) for ln in lat["grooves"]])
        holes_all = unary_union(lat["calados"] + [g for _, g in lat["slots"]])
        d_edge = min(outer.exterior.distance(ln) for ln in lat["grooves"])
        d_hole = holes_all.distance(gr)
        out.append(dict(check="canal neon: dentro de la pieza y lejos de ranuras/calados", ok=outer.buffer(-3).contains(gr) and d_hole >= NEON_CLEAR - 0.05,
                        tramos=len(lat["grooves"]), largo_total_mm=round(sum(l.length for l in lat["grooves"])),
                        eje_a_borde_min=round(d_edge, 1), madera_a_ranura_o_calado_min=round(d_hole, 1)))
    # 4) la raiz de las pestanas queda limpia (el cuerpo apoya al ras del lateral)
    for k in ("F", "R", "A", "C"):
        g = P[k]["outer"]; closed = g.buffer(R, join_style=1).buffer(-R, join_style=1)
        left = closed.difference(g).area
        out.append(dict(check=f"panel {k}: rincones de pestana limpios", ok=left < 2.0, resto_mm2=round(left, 2)))
    return out, secs


# ------------------------------------------------------------------ nesting (pag. 10)
def place(g, dx, dy, rot=False):
    if rot: g = affinity.rotate(g, 90, origin=(0, 0))
    return g, dx, dy


def nest(P):
    """Devuelve [plancha] = lista de (nombre, outer, holes) ya colocados (mm de plancha)."""
    def put(key, x, y, rot=False):
        pc = P[key]
        ng = len(pc.get("grooves", []))
        geoms = [pc["outer"]] + list(pc.get("grooves", [])) + list(pc["holes"])
        if rot: geoms = [affinity.rotate(g, 90, origin=(0, 0)) for g in geoms]
        minx, miny = geoms[0].bounds[0], geoms[0].bounds[1]
        geoms = [affinity.translate(g, x - minx, y - miny) for g in geoms]
        return dict(name=pc["name"], outer=geoms[0], grooves=geoms[1:1 + ng], holes=geoms[1 + ng:], kind=key)
    m, s, mx = MARGIN, GAP, MARGIN_X
    sheets = []
    lat_w = P["L01"]["outer"].bounds[2] - P["L01"]["outer"].bounds[0]
    lat_h = P["L01"]["outer"].bounds[3] - P["L01"]["outer"].bounds[1]
    # plancha 1: L01 + F + E1-E3
    p1 = [put("L01", mx, m), put("F", mx + lat_w + s, m, rot=True)]
    for i in range(3): p1.append(put(f"E{i + 1}", mx + i * (180 + s), m + lat_h + s))
    # plancha 2: L02 + C + T1
    p2 = [put("L02", mx, m), put("C", mx + lat_w + s, m, rot=True)]
    xc = p2[-1]["outer"].bounds[2] + s
    p2.append(put("T1", xc, m, rot=True))
    # plancha 3: Piso + R + A + T2 + T3
    p3 = []; x = 60.0          # sobra plancha: piezas mas separadas (60 mm) para poder atornillar entre ellas
    for k in ("Piso", "R", "A", "T2", "T3"):
        p3.append(put(k, x, m, rot=True)); x = p3[-1]["outer"].bounds[2] + 60.0
    sheets = [p1, p2, p3]
    rep = []
    sheet = box(0, 0, *SHEET)
    for i, sh in enumerate(sheets):
        ok = all(box(mx - 1e-6, m - 1e-6, SHEET[0] - mx + 1e-6, SHEET[1] - m + 1e-6).contains(q["outer"]) for q in sh)
        gaps = min((a["outer"].distance(b["outer"]) for ia, a in enumerate(sh) for b in sh[ia + 1:]), default=999)
        bx = unary_union([q["outer"] for q in sh]).bounds
        rep.append(dict(plancha=i + 1, piezas=[q["name"] for q in sh], dentro_con_margen=ok, separacion_min=round(gaps, 1),
                        ocupa=[round(v, 1) for v in bx]))
    sheets = [[dict(q, outer=to_nc(q["outer"]), holes=[to_nc(h) for h in q["holes"]],
                    grooves=[to_nc(g) for g in q.get("grooves", [])]) for q in sh] for sh in sheets]
    return sheets, rep


# ------------------------------------------------------------------ CAM
def contour_tabs(nc, pts, tab_s, P, thick):
    """Contorno cerrado por niveles hasta -(thick+0.3), levantando en los puentes (lista de s centrales)
    en los niveles por debajo de -thick+TAB_H. Rampa al inicio de cada nivel y vuelta por el mismo camino."""
    line = LineString(pts); L = line.length; r = P["d"] / 2
    ztab = -thick + TAB_H
    tabs = [(sc - TAB_W / 2 - r, sc + TAB_W / 2 + r) for sc in tab_s]
    # empezar el contorno lejos de cualquier puente
    if tabs:
        gaps = sorted(set([a for a, b in tabs] + [b for a, b in tabs]))
        start = (tab_s[0] + (tab_s[1] if len(tab_s) > 1 else tab_s[0] + L)) / 2 % L
        # se inserta un vertice exacto en 'start' y el contorno empieza ahi (antes se empezaba en el vertice
        # mas cercano pero se restaba 'start': con lados largos los puentes se corrian cientos de mm)
        P0 = line.interpolate(start)
        acc = 0.0; k = 0
        for i in range(len(pts) - 1):
            seg = math.dist(pts[i], pts[i + 1])
            if acc + seg >= start: k = i; break
            acc += seg
        body = pts[:-1]
        pts = [(P0.x, P0.y)] + body[k + 1:] + body[:k + 1] + [(P0.x, P0.y)]
        line = LineString(pts); s0 = start
        tabs = [((a - s0) % L, (a - s0) % L + (b - a)) for a, b in tabs]
    step = 1.0
    ds = list(np.arange(0, L, step)) + [L]
    pp = [line.interpolate(d) for d in ds]
    in_tab = lambda sp: any(a <= sp <= b or a <= sp + L <= b for a, b in tabs)
    prev = 0.0
    nc.travel(pts[0][0], pts[0][1], P["travel_z"])
    zend = -(thick + THROUGH)
    lv = []; z = 0.0
    while z > zend + 1e-6: z = max(zend, z - P["step"]); lv.append(z)
    for zl in lv:
        if nc.z > prev + 0.5: nc.plunge(prev + 0.5)
        zr0 = min(nc.z, prev + 0.5)
        for p_, sp in zip(pp, ds):
            zt = ztab if (zl < ztab and in_tab(sp)) else zl
            nc.feed(p_.x, p_.y, max(zt, zr0 - sp * P["ramp"]))
        done = []
        for p_, sp in zip(pp, ds):
            if sp > (zr0 - zl) / P["ramp"] + step: break
            zt = ztab if (zl < ztab and in_tab(sp)) else zl
            nc.feed(p_.x, p_.y, zt); done.append((p_, zt))
        for p_, zt in reversed(done[:-1]): nc.feed(p_.x, p_.y, zt)
        prev = zl
    nc.travel(nc.x, nc.y, P["travel_z"])


def tab_points(part):
    """Puntos de la pieza donde poner puentes (nunca en las pestanas de encastre)."""
    o = part["outer"]; k = part["kind"]
    x0, y0, x1, y1 = o.bounds; w, h = x1 - x0, y1 - y0
    if k.startswith("L"):        # lateral: 8 repartidos por el contorno, pero no en el canto de abajo (junto al borde de la plancha)
        L = o.exterior.length
        cand = [o.exterior.interpolate(i * L / 400) for i in range(400)]
        edge = box(0, 0, *SHEET_NC).exterior
        cand = [p for p in cand if edge.distance(p) > 30]     # no en el canto junto al borde de la plancha
        idx = [int((i + 0.5) * len(cand) / 8) for i in range(8)]
        return [cand[i] for i in idx]
    if k.startswith("E"):        # escuadra: medio de los dos catetos y de la diagonal
        cs = list(o.exterior.coords)
        segs = sorted([LineString([cs[i], cs[i + 1]]) for i in range(len(cs) - 1)], key=lambda s: -s.length)[:3]
        return [s.interpolate(0.5, normalized=True) for s in segs]
    # piezas largas: en los dos lados largos, a 1/6, 1/2 y 5/6 (lejos de las pestanas de los extremos)
    pts = []
    if h > w:   # girada: lados largos verticales
        for f in (1 / 6, 1 / 2, 5 / 6):
            pts += [Point(x0, y0 + f * h), Point(x1, y0 + f * h)]
    else:
        for f in (1 / 6, 1 / 2, 5 / 6):
            pts += [Point(x0 + f * w, y0), Point(x0 + f * w, y1)]
    return pts


def groove(nc, ln, P, depth=None):
    """Canal abierto a lo largo de ln hasta -NEON_D, en pasadas de 'step', ida y vuelta; cada pasada entra en
    rampa sobre lo ya cortado (solo baja 'step' de material nuevo)."""
    D = NEON_D if depth is None else depth
    pts = list(ln.coords)
    lv = []; z = 0.0
    while z > -D + 1e-6: z = max(-D, z - P["step"]); lv.append(z)
    nc.travel(pts[0][0], pts[0][1], P["travel_z"])
    prev = 0.0; fwd = True
    for zl in lv:
        seq = pts if fwd else pts[::-1]
        if nc.z > prev + 0.5: nc.plunge(prev + 0.5)
        z0 = min(nc.z, prev + 0.5); acc = 0.0
        ramp_pts = [seq[0]]; ramped = False
        for a, b in zip(seq[:-1], seq[1:]):
            acc += math.dist(a, b)
            nc.feed(b[0], b[1], max(zl, z0 - acc * P["ramp"]))
            if not ramped:
                ramp_pts.append(b)
                if nc.z <= zl + 1e-6:
                    # repaso del tramo de rampa a fondo (ida y vuelta): asi ese extremo queda a zl y la pasada
                    # siguiente (en sentido contrario) solo saca 'step' de madera al llegar aqui
                    for q in ramp_pts[-2::-1]: nc.feed(q[0], q[1], zl)
                    for q in ramp_pts[1:]: nc.feed(q[0], q[1], zl)
                    ramped = True
        # si el tramo es muy corto para la rampa, terminar de bajar en el extremo
        if nc.z > zl + 1e-6: nc.feed(nc.x, nc.y, zl)
        # repaso a fondo del tramo de rampa: volver por el mismo camino
        prev = zl; fwd = not fwd
    # la ultima pasada termina a fondo; repasar el tramo de rampa de la ultima pasada en sentido contrario
    seq = pts if fwd else pts[::-1]
    for b in seq[1:]:
        nc.feed(b[0], b[1], -D)
    nc.travel(nc.x, nc.y, P["travel_z"])


def build_nc(sheet_parts, P, thick, title):
    r = P["d"] / 2
    TR.THICK, TR.THROUGH = thick, THROUGH
    Lg.TRAVEL_Z = P["travel_z"]; Lg.RAMP = P["ramp"]
    nc = N.NK300(P, title); nc.cur_feed = P["feed"]
    # 0) canal del neon (con la plancha entera, antes de cualquier corte pasante)
    for part in sheet_parts:
        for ln in part.get("grooves", []):
            groove(nc, ln, P)
    # 1) ranuras y calados de todas las piezas (antes que los contornos)
    for part in sheet_parts:
        for h in sorted(part["holes"], key=lambda g: (-round(g.centroid.y / 50), g.centroid.x)):
            core = h.buffer(-(r + EXTRA), join_style=1)
            if core.is_empty: continue
            if h.area < 2500: TR.pocket_hole(nc, h, P)             # ranuras: se vacian enteras
            else:
                for g in getattr(core, "geoms", [core]):
                    for pts in N._rings(g, True):
                        ln = LineString(pts); L = ln.length
                        contour_tabs(nc, pts, [L * 0.25, L * 0.75], P, thick)
    # 2) contornos exteriores: primero las piezas pequenas
    for part in sorted(sheet_parts, key=lambda q: q["outer"].area):
        path = part["outer"].buffer(r + EXTRA, join_style=1).simplify(N.SIMPLIFY)
        ext = list(path.exterior.coords)
        if Polygon(ext).exterior.is_ccw: ext = ext[::-1]
        ln = LineString(ext)
        tab_s = sorted(ln.project(p) for p in tab_points(part))
        contour_tabs(nc, ext, tab_s, P, thick)
    return nc


def probeta(t, r, P):
    """Probeta: placa con 4 ranuras de holgura 0.1/0.2/0.3/0.4 (1 a 4 muescas encima) y un taco con pestana."""
    parts = []
    plate = box(0, 0, 330, 110)
    notches = []
    holes = []
    for i, c in enumerate((0.1, 0.2, 0.3, 0.4)):
        cx = 45 + i * 80
        g, _ = rect_slot(cx, 50, 60 + c + 2 * EXTRA, t + c + 2 * EXTRA, 0, r)
        holes.append(g)
        for k in range(i + 1):
            notches.append(Point(cx - 9 * i / 2 + 9 * k, 110).buffer(4.6, 24))
    plate = plate.difference(unary_union(notches))
    parts.append(dict(name="placa", outer=Polygon(plate.exterior), holes=holes, kind="probeta"))
    # taco: cuerpo de 100 x 80 con UNA pestana igual a las de los paneles (mismo panel(), quitando la otra)
    tp = panel("taco", 100 + 2 * t, 80, [40], t, r)["outer"]
    tg = tp.difference(box(-1, -1, t, 81))                     # fuera la pestana de la izquierda
    tg = max(getattr(tg, "geoms", [tg]), key=lambda q: q.area)
    tg = affinity.translate(tg, 360 - t, 15)
    parts.append(dict(name="taco", outer=tg, holes=[], kind="probeta"))
    # margen de 10 mm desde la esquina del retal (X0 Y0)
    for q in parts:
        q["outer"] = affinity.translate(q["outer"], MARGIN, MARGIN)
        q["holes"] = [affinity.translate(h, MARGIN, MARGIN) for h in q["holes"]]
    return parts


# ------------------------------------------------------------------ salida
def write_dxf(path, outer, holes):
    import ezdxf
    doc = ezdxf.new("R2010", setup=True); doc.units = ezdxf.units.MM
    msp = doc.modelspace()
    for g in [outer] + list(holes):
        for poly in getattr(g, "geoms", [g]):
            msp.add_lwpolyline(list(poly.exterior.coords)[:-1], close=True, dxfattribs={"layer": "CORTE"})
    doc.saveas(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--t", type=float, default=15.0); ap.add_argument("--holgura", type=float, default=0.2)
    ap.add_argument("--fresa", type=float, default=8.0)
    ap.add_argument("--punta", choices=["plana", "bola"], default="plana")
    ap.add_argument("--suave", action="store_true", help="fresa muy salida de la pinza (~10 cm): pasadas de 1.5 mm y F1500")
    a = ap.parse_args()
    global THROUGH, TIP, GAP, NEON_W
    TIP = a.punta
    # separacion entre piezas: dos cortes de fresa (cada uno quita de EXTRA a d+EXTRA fuera de la pieza) + ~6 mm
    # de madera entre ellos para que los puentes se agarren a algo (con 8 mm sale 22; con 12.7 sale 31.5)
    GAP = round(2 * (a.fresa + EXTRA) + 6.0, 1)
    NEON_W = a.fresa                         # el canal sale del ancho de la fresa (una pasada)
    if TIP == "bola":
        # con punta redonda la pared solo es recta a partir de un radio por encima de la punta: para que el
        # canto de abajo de las piezas salga recto, la punta baja un radio mas (entra r + 0.3 en el sacrificio)
        THROUGH = 0.3 + a.fresa / 2
    t, c, d = a.t, a.holgura, a.fresa; r = d / 2
    P = N.cut_params(d)
    # traslados entre ranuras/piezas a 15 mm sobre la cara (no 5): una plancha de 2440 puede estar algo
    # combada o levantarse al cortar, y un G0 a 5 mm la puede rayar o arrastrar
    P["travel_z"] = 15.0
    if a.fresa >= 12:
        # fresa recta de 1/2": avance un poco mas bajo (madera con nudos); pasadas de 2 mm
        P.update(feed=2000, finish_feed=1800, plunge=600)
    if a.suave:
        # fresa larga (~10 cm fuera de la tuerca, unas 13 veces su diametro): se dobla mucho mas, asi que
        # menos profundidad por pasada y menos avance (carga por diente 1500 / (18000 x 2) = 0.042 mm)
        P.update(step=1.5, feed=1500, finish_feed=1300, plunge=450)
        TIP = TIP + "_suave"
    pieces = all_pieces(t, c, r)
    chk, secs = checks(pieces, t, c, r)
    sheets, nrep = nest(pieces)
    os.makedirs(os.path.join(HERE, "dxf"), exist_ok=True); os.makedirs(os.path.join(HERE, "nc"), exist_ok=True)
    for k, pc in pieces.items():
        write_dxf(os.path.join(HERE, "dxf", f"{k}.dxf"), pc["outer"], pc["holes"])
    summ = {"t": t, "holgura": c, "fresa": d, "parametros": P, "comprobaciones": chk, "nesting": nrep, "nc": []}
    for i, sh in enumerate(sheets):
        title = f"trineo plancha {i + 1}"
        nc = build_nc(sh, P, t, title)
        name = f"trineo_plancha{i + 1}_t{t:g}_{TIP}{d:g}.nc"
        txt = nc.end(); open(os.path.join(HERE, "nc", name), "w", newline="").write(txt)
        summ["nc"].append(dict(archivo=name, lineas=len(nc.lines), minutos=round(nc.minutes())))
        print(f"{name}: {len(nc.lines)} lineas, ~{nc.minutes():.0f} min, piezas {[q['name'] for q in sh]}")
    pr = probeta(t, r, P)
    nc = build_nc(pr, P, t, "probeta")
    name = f"trineo_probeta_t{t:g}_{TIP}{d:g}.nc"
    open(os.path.join(HERE, "nc", name), "w", newline="").write(nc.end())
    summ["nc"].append(dict(archivo=name, lineas=len(nc.lines), minutos=round(nc.minutes())))
    write_dxf(os.path.join(HERE, "dxf", "probeta.dxf"), unary_union([q["outer"] for q in pr]), [h for q in pr for h in q["holes"]])
    import pickle
    pickle.dump(dict(pieces=pieces, sheets=sheets, probeta=pr, secs=secs, t=t, d=d, tip=TIP, through=THROUGH), open(os.path.join(HERE, "nc", "_geom.pkl"), "wb"))
    json.dump(summ, open(os.path.join(HERE, "resumen.json"), "w"), indent=1, default=str, ensure_ascii=False)
    bad = [x for x in chk if not x["ok"]]
    print("comprobaciones:", len(chk), "fallan:", len(bad))
    for x in bad: print("  FALLA", x)
    for x in nrep: print("  nesting", x)


if __name__ == "__main__":
    main()
