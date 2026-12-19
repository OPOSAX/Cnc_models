"""Trineo navideno (modelo 4): el diseno que mando el cliente (lateral_ref3.png), a plancha completa.

  * Perfil del lateral sacado de la imagen (fondo blanco) y llevado a 2390 x 1170 mm: la pieza queda a 25 mm del
    borde de la plancha, el corte de la fresa de 12.7 a mas de 12 mm: 1 cm libre en todo el borde para clavos.
  * Unica abertura pasante: la ventana redondeada del patin (como en la imagen).
  * Las 3 lineas brillantes de la imagen (que siguen el borde) son el CANAL DEL LED (12.7 x 7 mm), a NEON_IN del
    borde: voluta de atras, voluta de adelante y patin. Agujero de 10 mm para el cable al inicio de cada una.
  * Lineas talladas suaves (LINE_D mm, 2 pasadas): curva de atras, onda grande, curva en S, estrella de 8 puntas
    (8 rayos) y las 2 lineas de los soportes del patin.
  * Las 5 rayitas de la imagen son las ranuras del PISO: el piso lleva 5 pestanas por lado.
  * Frontal y respaldo van entre los laterales, sobre el piso, con escuadras por dentro (sin ranuras a la vista).
  * 3 planchas: L01 / L02 / piso + frontal + respaldo + 4 escuadras.
  * Plancha 4 (REFUERZO para personas pesadas, hasta ~150 kg): rejilla de costillas debajo del piso que lleva el peso
    directo al suelo. 3 costillas transversales T1-T3 (de lateral a lateral) + 3 longitudinales N1-N3, encastradas a
    media madera en el centro; 6 escuadras chicas ER1-ER6 para unir las costillas a los laterales. No cambia nada de
    las planchas 1-3 (se puede agregar aunque ya esten cortadas).
Uso: python3 cad4.py [--t 15] [--holgura 0.2] [--fresa 12.7]
"""
import argparse, json, math, os, pickle
import numpy as np
import cv2
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union, substring
from shapely import affinity
import cad
from cad import Lg, N, TR, EXTRA
from cad3 import chaikin, _order_lines

HERE = cad.HERE
REF = os.path.join(HERE, "lateral_ref3.png")
PREFIX = "TRINEO4"
NCDIR = "nc4"
MRG = 25.0
SHEET_L, SHEET_W = cad.SHEET
LAT_L, LAT_H = SHEET_L - 2 * MRG, SHEET_W - 2 * MRG
LINE_D, LINE_STEP = 3.0, 1.5
LINE_GAP = 24.0                 # entre ejes de lineas distintas (quedan > 11 mm de madera)
NEON_IN = 45.0                  # eje del canal del LED a esta distancia del borde
NEON_RMIN = 30.0
W_PANEL = 1150.0                # ancho exterior del trineo
H_FRONT, H_BACK = 300.0, 480.0  # frontal y respaldo (alto sobre el piso)
E_S = 180.0
# rejilla de refuerzo bajo el piso (plancha 4)
RIB_CLEAR = 0.5                 # la costilla queda 0.5 mm mas baja que el piso (no levanta las pestanas)
RIB_GAP_Y = 1.0                 # holgura por lado contra los laterales
N_LONG = 3                      # costillas longitudinales (a 1/4, 1/2 y 3/4 del ancho interior)
LAP_EXTRA = 7.0                 # cada media madera 7 mm mas honda: el redondeo de la fresa no estorba
NOTCH_W, NOTCH_H = 60.0, 30.0   # pasacables en el canto de abajo
ER_S = 150.0
# opcion MARCO DE FIERRO (en vez de la plancha 4): el piso lleva 4 muescas en las esquinas para los postes 30x30
POST = 30.0                     # tubo de los postes del respaldo y del frontal
POST_NOTCH = (36.0, 36.0)       # muesca: 36 de hondo (6 mm de aire al fondo) x 36 de ancho (3 mm por lado)


def post_spots(S, t):
    """Postes (en coordenadas del trineo, x): delante del respaldo y detras del frontal, contra los laterales."""
    return [S["x_back"] + t, S["x_front"] - t - POST]


def piso_marco(S, t, r):
    """Piso igual al de la plancha 3 pero con 4 muescas donde pasan los postes del marco de fierro."""
    pc = cad.panel("Piso", W_PANEL, S["x_front"] - S["x_back"], [x - S["x_back"] for x in S["slot_x"]], t, r)
    dep, wid = POST_NOTCH
    cuts = []
    for x in post_spots(S, t):
        v0 = x - S["x_back"] - (wid - POST) / 2
        cuts += [box(t - 5, v0, t + dep, v0 + wid), box(W_PANEL - t - dep, v0, W_PANEL - t + 5, v0 + wid)]
    g = pc["outer"].difference(unary_union(cuts))
    return dict(pc, outer=g)


# ---------------------------------------------------------------- imagen -> mm
def _masks():
    im = cv2.imread(REF); hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(int)
    white = (hsv[..., 1] < 25) & (hsv[..., 2] > 235)
    fg = (~white).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg, 8)
    body = (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    inv = (1 - body).astype(np.uint8)
    n2, lab2, st2, _ = cv2.connectedComponentsWithStats(inv, 4)
    border = set(np.unique(np.concatenate([lab2[0], lab2[-1], lab2[:, 0], lab2[:, -1]])))
    inner = [i for i in range(1, n2) if i not in border]
    win = max(inner, key=lambda i: st2[i, cv2.CC_STAT_AREA])           # ventana del patin
    filled = body.copy()
    for i in inner:
        if i != win: filled[lab2 == i] = 1                              # reflejos (lineas brillantes): madera
    return filled, (lab2 == win).astype(np.uint8)


_FILLED, _WIN = _masks()
_ys, _xs = np.nonzero(_FILLED)
PX0, PX1, PY0, PY1 = _xs.min(), _xs.max() + 1, _ys.min(), _ys.max() + 1
SX, SZ = LAT_L / (PX1 - PX0), LAT_H / (PY1 - PY0)


def mm(px, py):
    return ((px - PX0) * SX, (PY1 - py) * SZ)


def _poly(mask):
    cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)
    return Polygon([mm(p[0][0] + 0.5, p[0][1] + 0.5) for p in c]).buffer(0)


def _fit(g):
    """Ajusta exactamente a la caja 0..LAT_L x 0..LAT_H."""
    b = g.bounds
    return affinity.scale(affinity.translate(g, -b[0], -b[1]), LAT_L / (b[2] - b[0]), LAT_H / (b[3] - b[1]), origin=(0, 0))


def outline():
    o = _poly(_FILLED)
    o = o.buffer(8, join_style=1).buffer(-16, join_style=1).buffer(8, join_style=1).simplify(0.2)
    o = Polygon(max(getattr(o, "geoms", [o]), key=lambda q: q.area).exterior)
    b = o.bounds
    T = lambda g: affinity.scale(affinity.translate(g, -b[0], -b[1]), LAT_L / (b[2] - b[0]), LAT_H / (b[3] - b[1]), origin=(0, 0))
    w = _poly(_WIN)
    w = w.buffer(-3, join_style=1).buffer(-18, join_style=1).buffer(18, join_style=1).simplify(0.2)   # esquinas r >= 18
    o = T(o)
    o = o.union(box(300, 0, 2000, 30).intersection(box(300, 0, 2000, 30))).buffer(0)   # canto de abajo del patin recto
    o = Polygon(o.exterior)
    return o, T(w), T


# ---------------------------------------------------------------- dibujo (en px de la imagen, se pasa a mm)
def spline(pts_px, n=200, T=None):
    """Curva suave (Catmull-Rom) por puntos dados en px de la imagen."""
    P = [np.array(mm(*p)) for p in pts_px]
    P = [P[0] + (P[0] - P[1])] + P + [P[-1] + (P[-1] - P[-2])]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n // (len(P) - 3)):
            s = k / (n // (len(P) - 3))
            q = 0.5 * ((2 * p1) + (-p0 + p2) * s + (2 * p0 - 5 * p1 + 4 * p2 - p3) * s * s + (-p0 + 3 * p1 - 3 * p2 + p3) * s ** 3)
            out.append(tuple(q))
    out.append(tuple(P[-2]))
    ln = LineString(out)
    return T(ln) if T else ln


CURVES = {
    # curva de atras (baja por el respaldo)
    "curva_atras": [(170, 152), (176, 160), (182, 205), (168, 262), (160, 320), (175, 385), (232, 445)],
    # onda grande del medio
    "onda": [(192, 360), (250, 333), (313, 320), (375, 328), (435, 350), (500, 385), (567, 418), (640, 436), (720, 428), (765, 412)],
    # curva en S desde la voluta chica
    "curva_s": [(517, 262), (506, 288), (508, 322), (536, 355), (590, 388), (655, 404), (735, 398), (800, 375), (852, 350)],
    # lineas de los soportes del patin
    "soporte_izq": [(306, 507), (266, 565)],
    "soporte_der": [(904, 507), (942, 565)],
}
STAR = dict(c=(932, 312), up=112, down=125, side=80, diag=68)

# canal del LED: las 3 lineas brillantes de la imagen (px), del agujero del cable hacia el final
NEON_PX = {
    "voluta_atras": [(63, 143), (57, 100), (73, 63), (113, 43), (167, 37), (213, 53), (247, 87), (273, 133), (307, 187),
                     (347, 227), (400, 257), (452, 268), (480, 266)],
    "voluta_adelante": [(803, 193), (797, 153), (820, 127), (867, 113), (933, 120), (980, 143), (1013, 187), (1037, 247),
                        (1040, 313), (1027, 380), (993, 433), (953, 467)],
    "patin": [(66, 500), (57, 530), (68, 563), (100, 581), (200, 587), (400, 587), (667, 587), (933, 587), (1067, 580),
              (1133, 553), (1187, 507), (1214, 468), (1227, 440)],
}


def star_lines(T):
    cx, cy = STAR["c"]; out = []
    for ang, L in ((90, STAR["up"]), (-90, STAR["down"]), (0, STAR["side"]), (180, STAR["side"]),
                   (45, STAR["diag"]), (135, STAR["diag"]), (-45, STAR["diag"]), (-135, STAR["diag"])):
        a = math.radians(ang)
        out.append(T(LineString([mm(cx, cy), mm(cx + L * math.cos(a), cy - L * math.sin(a))])))
    # los rayos salen del centro; el primero se recorta para no repasar el centro 8 veces
    return out


def neon_lines(T):
    return {k: spline(v, n=400, T=T).simplify(0.2) for k, v in NEON_PX.items()}


def min_radius(ln, step=10.0):
    L = ln.length; best = 1e9
    for i in range(1, int(L / step) - 1):
        a, b, c = [np.array(ln.interpolate((i + k) * step).coords[0]) for k in (-1, 0, 1)]
        ab, bc, ca = np.linalg.norm(b - a), np.linalg.norm(c - b), np.linalg.norm(a - c)
        u, v = b - a, c - a; area = abs(u[0] * v[1] - u[1] * v[0]) / 2
        if area > 1e-6: best = min(best, ab * bc * ca / (4 * area))
    return best


# ---------------------------------------------------------------- estructura
FLOOR_SLOTS_PX = [(293, 337), (417, 470), (588, 631), (765, 819), (877, 921)]
FLOOR_PY = 480.0


def structure(T, t):
    xs = [T(Point(mm((a + b) / 2, FLOOR_PY))).x for a, b in FLOOR_SLOTS_PX]
    zc = T(Point(mm(600, FLOOR_PY))).y                    # eje del piso
    x_back = T(Point(mm(255, FLOOR_PY))).x                # el piso va de x_back a x_front
    x_front = T(Point(mm(955, FLOOR_PY))).x
    return dict(slot_x=[round(x, 1) for x in xs], floor_c=round(zc, 1), x_back=round(x_back, 1), x_front=round(x_front, 1))


def sections(S, t):
    top = S["floor_c"] + t / 2
    return {"piso": box(S["x_back"], S["floor_c"] - t / 2, S["x_front"], top),
            "respaldo": box(S["x_back"], top, S["x_back"] + t, top + H_BACK),
            "frontal": box(S["x_front"] - t, top, S["x_front"], top + H_FRONT)}


def all_pieces(t, c, r):
    outer, win, T = outline()
    S = structure(T, t)
    slots, rects = [], {}
    for i, x in enumerate(S["slot_x"]):
        g, rc = cad.rect_slot(x, S["floor_c"], 60 + c + 2 * EXTRA, t + c + 2 * EXTRA, 0, r)
        slots.append((f"P{i + 1}", g)); rects[f"P{i + 1}"] = rc
    neon = neon_lines(T)
    cables = [Point(ln.coords[0]).buffer(cad.CABLE_D / 2, 32) for ln in neon.values()]
    decor = [(k, [chaikin(spline(v, T=T), 1)]) for k, v in CURVES.items() if len(v) > 2]
    decor += [(k, [T(LineString([mm(*p) for p in v]))]) for k, v in CURVES.items() if len(v) == 2]
    decor.append(("estrella", star_lines(T)))
    P = {}
    lat = dict(name="L01", outer=outer, win=win, holes=[win] + cables + [g for _, g in slots], slots=slots, slot_rects=rects,
               grooves=list(neon.values()), neon_names=list(neon), cables=cables, decor=decor)
    P["L01"] = lat
    cx = LAT_L / 2
    mir = lambda g: affinity.scale(g, -1, 1, origin=(cx, 0))
    P["L02"] = dict(name="L02", outer=mir(outer), win=mir(win), holes=[mir(h) for h in lat["holes"]],
                    slots=[(n, mir(g)) for n, g in slots], slot_rects={k: mir(v) for k, v in rects.items()},
                    grooves=[mir(g) for g in lat["grooves"]], cables=[mir(g) for g in cables],
                    decor=[(n, [mir(l) for l in ls]) for n, ls in decor])
    # piso con 5 pestanas por lado (en las ranuras); largo a lo largo del trineo = x_front - x_back
    Lf = S["x_front"] - S["x_back"]
    P["Piso"] = cad.panel("Piso", W_PANEL, Lf, [x - S["x_back"] for x in S["slot_x"]], t, r)
    P["F"] = cad.rect_piece("F", W_PANEL - 2 * t, H_FRONT)
    P["R"] = cad.rect_piece("R", W_PANEL - 2 * t, H_BACK)
    for i in range(1, 5): P[f"E{i}"] = cad.escuadra(f"E{i}", E_S)
    P.update(ribs(S, t, c)[0])
    for pc in P.values(): pc["lines"] = [l for _, ls in pc.get("decor", []) for l in ls]
    return P, S, T


def rib_layout(S, t):
    """Posiciones (en coordenadas del trineo) de la rejilla bajo el piso."""
    H = round(S["floor_c"] - t / 2 - RIB_CLEAR, 1)
    xt = [S["x_back"] + t, None, S["x_front"] - 2 * t]          # cara de atras de cada costilla transversal
    xt[1] = round((xt[0] + t + xt[2]) / 2 - t / 2, 2)            # centrada entre las dos de los extremos
    Lt = W_PANEL - 2 * t - 2 * RIB_GAP_Y                         # transversal: de lateral a lateral
    y_in = W_PANEL - 2 * t
    yl = [t + y_in * (i + 1) / (N_LONG + 1) - t / 2 for i in range(N_LONG)]   # cara de un lado de cada longitudinal
    Ll = xt[2] - (xt[0] + t)                                     # longitudinal: entre las transversales de los extremos
    return dict(H=H, xt=xt, Lt=Lt, yl=yl, Ll=Ll, x_l0=xt[0] + t, y_t0=t + RIB_GAP_Y)


def _notch(u, H0=0.0):
    """Pasacables en el canto de abajo, centrado en u: 60 x 30 con el techo redondeado."""
    return unary_union([box(u - NOTCH_W / 2, H0 - 1, u + NOTCH_W / 2, NOTCH_H - NOTCH_W / 2 + 15),
                        box(u - NOTCH_W / 2 + 15, H0 - 1, u + NOTCH_W / 2 - 15, NOTCH_H)] +
                       [Point(u + sx * (NOTCH_W / 2 - 15), NOTCH_H - 15).buffer(15, 32) for sx in (-1, 1)])


def ribs(S, t, c):
    """Costillas en coordenadas locales: u a lo largo, v = altura (0 = suelo)."""
    RL = rib_layout(S, t); H = RL["H"]; sw = t + c + 2 * EXTRA; depth = H / 2 + LAP_EXTRA
    out = {}
    lap_u_t = [y + t / 2 - RL["y_t0"] for y in RL["yl"]]         # cruces vistos desde la transversal
    lap_u_l = RL["xt"][1] + t / 2 - RL["x_l0"]                   # cruce visto desde la longitudinal
    for i in range(3):
        g = box(0, 0, RL["Lt"], H)
        cuts = [_notch(u) for u in (lap_u_t[0] / 2, (lap_u_t[-1] + RL["Lt"]) / 2)]
        if i == 1:      # la del centro: medias maderas abiertas hacia ARRIBA
            cuts += [box(u - sw / 2, H - depth, u + sw / 2, H + 1) for u in lap_u_t]
        out[f"T{i + 1}"] = dict(name=f"T{i + 1}", outer=g.difference(unary_union(cuts)), holes=[], laps=[] if i != 1 else lap_u_t)
    for i in range(N_LONG):
        g = box(0, 0, RL["Ll"], H)
        cuts = [_notch(RL["Ll"] * f) for f in (0.25, 0.75)] + [box(lap_u_l - sw / 2, -1, lap_u_l + sw / 2, depth)]
        out[f"N{i + 1}"] = dict(name=f"N{i + 1}", outer=g.difference(unary_union(cuts)), holes=[], laps=[lap_u_l])
    for i in range(6): out[f"ER{i + 1}"] = cad.escuadra(f"ER{i + 1}", ER_S)
    return out, RL


def checks(P, S, t, c, r):
    out = []
    lat = P["L01"]; outer = lat["outer"]; win = lat["win"]
    for name, g in lat["slots"]:
        d = min(outer.exterior.distance(g), win.distance(g))
        out.append(dict(check=f"ranura {name}", lig=round(d, 1), ok=outer.contains(g) and d >= cad.LIG_MIN))
    secs = sections(S, t)
    for k, s in secs.items():
        d = outer.exterior.distance(s) if outer.contains(s) else -1
        dw = win.distance(s)
        out.append(dict(check=f"seccion {k} dentro del lateral", ok=outer.contains(s) and d >= 10 and dw >= 10, a_borde=round(d, 1), a_ventana=round(dw, 1)))
    R = r + EXTRA
    for name, g in lat["slots"]:
        cut = g.buffer(-R, join_style=1).buffer(R, join_style=1)
        out.append(dict(check=f"ranura {name} limpia", ok=lat["slot_rects"][name].difference(cut).area < 2.0))
    out.append(dict(check="ventana: esquinas que la fresa alcanza", ok=win.buffer(-R, join_style=1).buffer(R, join_style=1).symmetric_difference(win).area < 5,
                    medida=[round(v) for v in win.bounds]))
    # canal del LED
    gr = unary_union([ln.buffer(r) for ln in lat["grooves"]])
    holes = unary_union([win] + [g for _, g in lat["slots"]])
    out.append(dict(check="canal LED dentro y lejos de ranuras/ventana", ok=outer.buffer(-10).contains(gr) and holes.distance(gr) >= cad.NEON_CLEAR,
                    tramos={k: round(l.length) for k, l in zip(lat["neon_names"], lat["grooves"])}, a_huecos=round(holes.distance(gr), 1),
                    radio_min={k: round(min_radius(l)) for k, l in zip(lat["neon_names"], lat["grooves"])}))
    # lineas: entre si, con el canal, con ranuras/ventana y con el borde
    G = lat["decor"] + [(f"led_{k}", [l]) for k, l in zip(lat["neon_names"], lat["grooves"])]
    worst = {}
    for i, (n, ls) in enumerate(G):
        u = unary_union(ls)
        oth = unary_union([unary_union(l2) for j, (n2, l2) in enumerate(G) if j != i])
        worst[n] = dict(otros=round(u.distance(oth), 1), huecos=round(u.distance(holes), 1),
                        borde=round(outer.exterior.distance(u) if outer.contains(u) else -1, 1))
    ok = all(v["otros"] >= LINE_GAP and v["huecos"] >= 12 + r and v["borde"] >= 25 for v in worst.values())
    out.append(dict(check="dibujo: separaciones", ok=ok, detalle=worst))
    g = P["Piso"]["outer"]; closed = g.buffer(R, join_style=1).buffer(-R, join_style=1)
    out.append(dict(check="piso: rincones de pestana limpios", ok=closed.difference(g).area < 2.0))
    # rejilla de refuerzo
    RL = rib_layout(S, t)
    out.append(dict(check="costillas: justo bajo el piso", ok=0 < secs["piso"].bounds[1] - RL["H"] <= 1.0, alto=RL["H"], piso_abajo=round(secs["piso"].bounds[1], 1)))
    for i, x in enumerate(RL["xt"]):
        side = box(x, 0, x + t, RL["H"])
        foot = box(x - 20, 0, x + t + 20, 1.0)
        out.append(dict(check=f"costilla T{i + 1} dentro del perfil del lateral y patin en el suelo ahi", ok=outer.contains(side.buffer(-0.01)) and outer.contains(foot),
                        x=[round(x, 1), round(x + t, 1)]))
    out.append(dict(check="costillas de los extremos: no tapan los tornillos del respaldo/frontal (franja libre de 15 mm)",
                    ok=RL["xt"][0] >= S["x_back"] + t - 0.01 and RL["xt"][2] + t <= S["x_front"] - t + 0.01))
    lap = []
    for k in ("T2", "N1"):
        pc = P[k]; g = pc["outer"]
        for u in pc["laps"]:
            depth = RL["H"] / 2 + LAP_EXTRA
            v0, v1 = (depth, RL["H"]) if k == "T2" else (0, RL["H"] - depth)   # parte de la ranura que ocupa la otra costilla
            sl = box(u - (t + c) / 2, v0 + 0.5, u + (t + c) / 2, v1 - 0.5)
            left = g.buffer(R, join_style=1).buffer(-R, join_style=1)             # madera que deja la fresa (redondeos)
            lap.append(sl.intersection(left).area < 1.0)
    out.append(dict(check="medias maderas: entra una pieza de 15.2 sin tocar los redondeos", ok=all(lap),
                    suma_profundidades=round(2 * (RL["H"] / 2 + LAP_EXTRA) - RL["H"], 1)))
    for k in [k for k in P if k[0] in "TN" and k[1:].isdigit()]:
        g = P[k]["outer"]
        out.append(dict(check=f"{k}: rincones limpios", ok=g.buffer(R, join_style=1).buffer(-R, join_style=1).difference(g).area < 20 * (1 + len(P[k]["laps"])),
                        medida=[round(v, 1) for v in g.bounds]))
    return out, secs


def nest(P):
    s = cad.GAP; m = MRG
    def put(key, x, y, rot=False):
        pc = P[key]
        parts = dict(outer=[pc["outer"]], grooves=list(pc.get("grooves", [])), lines=list(pc.get("lines", [])), holes=list(pc["holes"]))
        if rot: parts = {k: [affinity.rotate(g, 90, origin=(0, 0)) for g in v] for k, v in parts.items()}
        minx, miny = parts["outer"][0].bounds[:2]
        parts = {k: [affinity.translate(g, x - minx, y - miny) for g in v] for k, v in parts.items()}
        return dict(name=pc["name"], outer=parts["outer"][0], grooves=parts["grooves"], lines=parts["lines"], holes=parts["holes"], kind=key)
    p1 = [put("L01", m, m)]; p2 = [put("L02", m, m)]
    p3 = [put("Piso", m, m, rot=True)]
    for k in ("R", "F"):
        p3.append(put(k, p3[-1]["outer"].bounds[2] + s, m, rot=True))
    x = p3[-1]["outer"].bounds[2] + s; y = m
    for i in range(1, 5):
        p3.append(put(f"E{i}", x, y)); y = p3[-1]["outer"].bounds[3] + s
    p4 = []; x = m
    for k in ("T1", "T2", "T3"):
        p4.append(put(k, x, m, rot=True)); x = p4[-1]["outer"].bounds[2] + s
    x4 = x; y = m
    for k in [k for k in P if k[0] == "N" and k[1:].isdigit()]:
        p4.append(put(k, x4, y)); y = p4[-1]["outer"].bounds[3] + s
    x = x4
    for i in range(1, 7):
        p4.append(put(f"ER{i}", x, y)); x = p4[-1]["outer"].bounds[2] + s
    sheets = [p1, p2, p3, p4]
    inner_box = box(m - 0.01, m - 0.01, SHEET_L - m + 0.01, SHEET_W - m + 0.01)
    rep = []
    for i, sh in enumerate(sheets):
        gaps = min((a["outer"].distance(b["outer"]) for ia, a in enumerate(sh) for b in sh[ia + 1:]), default=999)
        rep.append(dict(plancha=i + 1, piezas=[q["name"] for q in sh], dentro_con_margen=all(inner_box.contains(q["outer"]) for q in sh),
                        separacion_min=round(gaps, 1), ocupa=[round(v, 1) for v in unary_union([q["outer"] for q in sh]).bounds]))
    sheets = [[dict(q, outer=cad.to_nc(q["outer"]), holes=[cad.to_nc(h) for h in q["holes"]],
                    grooves=[cad.to_nc(g) for g in q["grooves"]], lines=[cad.to_nc(g) for g in q["lines"]]) for q in sh] for sh in sheets]
    return sheets, rep


def tab_points(part):
    if part["kind"] == "Piso":     # pestanas en los lados de 1150 (x en la plancha): puentes en los otros dos lados
        x0, y0, x1, y1 = part["outer"].bounds
        if (x1 - x0) > (y1 - y0):   # pestanas a lo largo de x -> en los extremos x
            pass
        pts = []
        # las pestanas estan en los extremos del largo W_PANEL; ese largo quedo a lo ancho de la plancha (x)
        for f in (0.25, 0.5, 0.75):
            pts += [Point(x0 + f * (x1 - x0), y0), Point(x0 + f * (x1 - x0), y1)]
        return pts
    if part["kind"][0] in "TN" and part["kind"][1:].isdigit():   # costillas: 3 por lado largo, lejos de muescas y medias maderas
        o = part["outer"]; x0, y0, x1, y1 = o.bounds; w, h = x1 - x0, y1 - y0
        feat = box(x0, y0, x1, y1).difference(o)
        L = o.exterior.length
        cand = [o.exterior.interpolate(i) for i in np.arange(0, L, 2.0)]
        pts = []
        for side in ((LineString([(x0, y0), (x0, y1)]), LineString([(x1, y0), (x1, y1)])) if h > w else
                     (LineString([(x0, y0), (x1, y0)]), LineString([(x0, y1), (x1, y1)]))):
            cs = [p for p in cand if side.distance(p) < 0.05 and feat.distance(p) > 45 and side.project(p) > 80 and side.length - side.project(p) > 80]
            for f in (1 / 6, 1 / 2, 5 / 6):
                pts.append(min(cs, key=lambda p: abs(side.project(p) - f * side.length)))
        return pts
    return cad.tab_points(part)


def build_nc(sheet_parts, P, thick, title, stages=(0, 1, 2, 3), keep_order=False):
    """stages: 0 canal LED, 1 lineas del dibujo, 2 ranuras/agujeros/ventana, 3 contornos (para continuar un corte)."""
    r = P["d"] / 2
    TR.THICK, TR.THROUGH = thick, cad.THROUGH
    Lg.TRAVEL_Z = P["travel_z"]; Lg.RAMP = P["ramp"]
    nc = N.NK300(P, title); nc.cur_feed = P["feed"]
    for part in sheet_parts:                       # 0) canal del LED (7 mm)
        if 0 not in stages: break
        for ln in part.get("grooves", []): cad.groove(nc, ln, P)
    PL = dict(P, step=LINE_STEP)
    for part in sheet_parts:                       # 1) lineas del dibujo (3 mm, pasadas suaves)
        if 1 not in stages: break
        for ln in _order_lines(part.get("lines", [])): cad.groove(nc, ln, PL, depth=LINE_D)
    for part in sheet_parts:                       # 2) ranuras, agujeros del cable y ventana del patin
        if 2 not in stages: break
        for h in sorted(part["holes"], key=lambda g: (-round(g.centroid.y / 50), g.centroid.x)):
            core = h.buffer(-(r + EXTRA), join_style=1)
            if core.is_empty: continue
            if h.area < 2500: TR.pocket_hole(nc, h, P)
            else:
                for g in getattr(core, "geoms", [core]):
                    for pts in N._rings(g, True):
                        L = LineString(pts).length
                        cad.contour_tabs(nc, pts, [L * 0.25, L * 0.75], P, thick)
    for part in (sheet_parts if keep_order else sorted(sheet_parts, key=lambda q: q["outer"].area)):   # 3) contornos con puentes
        if 3 not in stages: break
        path = part["outer"].buffer(r + EXTRA, join_style=1).simplify(N.SIMPLIFY)
        ext = list(path.exterior.coords)
        if Polygon(ext).exterior.is_ccw: ext = ext[::-1]
        ln = LineString(ext)
        cad.contour_tabs(nc, ext, sorted(ln.project(p) for p in tab_points(part)), P, thick)
    return nc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--t", type=float, default=15.0); ap.add_argument("--holgura", type=float, default=0.2)
    ap.add_argument("--fresa", type=float, default=12.7)
    a = ap.parse_args()
    cad.GAP = round(2 * (a.fresa + EXTRA) + 6.0, 1)
    cad.NEON_W = a.fresa
    cad.MARGIN = cad.MARGIN_X = MRG
    t, c, d = a.t, a.holgura, a.fresa; r = d / 2
    P = N.cut_params(d); P["travel_z"] = 15.0
    if d >= 12: P.update(feed=2000, finish_feed=1800, plunge=600)
    pieces, S, _ = all_pieces(t, c, r)
    chk, secs = checks(pieces, S, t, c, r)
    sheets, nrep = nest(pieces)
    os.makedirs(os.path.join(HERE, NCDIR), exist_ok=True); os.makedirs(os.path.join(HERE, "dxf4"), exist_ok=True)
    for k, pc in pieces.items():
        cad.write_dxf(os.path.join(HERE, "dxf4", f"{k}.dxf"), pc["outer"], pc["holes"])
    summ = {"t": t, "holgura": c, "fresa": d, "estructura": S, "parametros": P, "comprobaciones": chk, "nesting": nrep, "nc": []}
    tag = f"t{t:g}_plana{d:g}"
    for i, sh in enumerate(sheets):
        nc = build_nc(sh, P, t, f"{PREFIX} plancha {i + 1}")
        name = f"{PREFIX}_plancha{i + 1}_{tag}.nc"
        open(os.path.join(HERE, NCDIR, name), "w", newline="").write(nc.end())
        summ["nc"].append(dict(archivo=name, lineas=len(nc.lines), minutos=round(nc.minutes())))
        print(f"{name}: {len(nc.lines)} lineas, ~{nc.minutes():.0f} min, piezas {[q['name'] for q in sh]}")
    # variante de la plancha 3 para el MARCO DE FIERRO (piso con muescas para los postes)
    P3m = dict(pieces, Piso=piso_marco(S, t, r))
    sh3m = nest(P3m)[0][2]
    name = f"{PREFIX}_plancha3_marcofierro_{tag}.nc"
    nc = build_nc(sh3m, P, t, f"{PREFIX} plancha 3 (marco de fierro)")
    open(os.path.join(HERE, NCDIR, name), "w", newline="").write(nc.end())
    summ["nc"].append(dict(archivo=name, lineas=len(nc.lines), minutos=round(nc.minutes())))
    print(f"{name}: {len(nc.lines)} lineas, ~{nc.minutes():.0f} min")
    # archivos para CONTINUAR un corte que se detuvo (los laterales): sin lo que ya se hizo
    for i in (0, 1):
        for st, suf in (((1, 2, 3), "CONTINUAR_desde_lineas"), ((2, 3), "CONTINUAR_desde_ranuras"), ((3,), "CONTINUAR_solo_contorno")):
            name = f"{PREFIX}_plancha{i + 1}_{suf}_{tag}.nc"
            nc = build_nc(sheets[i], P, t, f"{PREFIX} plancha {i + 1} {suf}", stages=st)
            open(os.path.join(HERE, NCDIR, name), "w", newline="").write(nc.end())
            print(f"{name}: ~{nc.minutes():.0f} min")
    pr = cad.probeta(t, r, P)
    open(os.path.join(HERE, NCDIR, f"{PREFIX}_probeta_{tag}.nc"), "w", newline="").write(build_nc(pr, P, t, "probeta").end())
    pickle.dump(dict(pieces=pieces, sheets=sheets, probeta=pr, secs=secs, t=t, d=d, tip="plana", through=cad.THROUGH,
                     prefix=PREFIX, ncdir=NCDIR, ribs=rib_layout(S, t), extra={name: sh3m}, piso_marco=P3m["Piso"], posts=post_spots(S, t), tag=tag, pocket_depth=0.0, line_depth=LINE_D, neon_d=cad.NEON_D, nslots=5),
                open(os.path.join(HERE, NCDIR, "_geom.pkl"), "wb"))
    json.dump(summ, open(os.path.join(HERE, "resumen4.json"), "w"), indent=1, default=str, ensure_ascii=False)
    bad = [x for x in chk if not x["ok"]]
    print("comprobaciones:", len(chk), "fallan:", len(bad))
    for x in bad: print("  FALLA", x)
    for x in nrep: print("  nesting", x)
    print("  estructura", S)


if __name__ == "__main__":
    main()
