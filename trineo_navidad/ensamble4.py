"""Guia de ensamble del trineo 4 en PDF (ensamble_trineo4.pdf): vistas 3D, vistas con medidas, despiece,
pasos de armado, detalles de union, instalacion del LED y lista de materiales.
Las piezas salen de nc4/_geom.pkl (las mismas de los archivos de la maquina)."""
import os, pickle
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import PathPatch, Polygon as MP, FancyArrowPatch
from matplotlib.path import Path
from shapely.geometry import Polygon, box
import cad

HERE = cad.HERE
G = pickle.load(open(os.path.join(HERE, "nc4", "_geom.pkl"), "rb"))
P = G["pieces"]; S = G["secs"]; t = G["t"]
W = 1150.0                                   # ancho exterior
FLOOR_Z = S["piso"].bounds[1]; FLOOR_TOP = S["piso"].bounds[3]
XB, XF = S["piso"].bounds[0], S["piso"].bounds[2]
H_R = S["respaldo"].bounds[3] - FLOOR_TOP; H_F = S["frontal"].bounds[3] - FLOOR_TOP
WOOD, WOOD_D, NEW, LINE, LED, LISTON = "#e3bf86", "#c99a5b", "#f08a24", "#7a4a1e", "#ffc21a", "#9bc53d"
A4 = (11.69, 8.27)
RL = G["ribs"]; RIB = "#d9a066"


# ---------------------------------------------------------------- solidos extruidos
class Solid:
    def __init__(self, name, poly, f, n, color=WOOD, lines=None, lines_side=0, lw_lines=12.7):
        """poly: shapely en coordenadas locales (u, v); f(u, v, w) -> punto 3D; n: espesor (w de 0 a n).
        lines: polilineas locales dibujadas en la cara w = 0 (lines_side=0) o w = n (1)."""
        self.name, self.poly, self.f, self.n, self.color = name, poly, f, n, color
        self.lines, self.lines_side, self.lw = lines or [], lines_side, lw_lines
        self.off = np.zeros(3)

    def faces(self):
        from shapely.geometry.polygon import orient
        out = []
        p = orient(self.poly.simplify(1.5), sign=1.0)
        f = lambda u, v, w: np.array(self.f(u, v, w), float)
        nd = f(0, 0, 1) - f(0, 0, 0); nd /= np.linalg.norm(nd)
        for w, side in ((0.0, 0), (self.n, 1)):
            rings = [np.array([f(u, v, w) for u, v in p.exterior.coords])] + [np.array([f(u, v, w) for u, v in h.coords]) for h in p.interiors]
            lines = [np.array([f(u, v, w) for u, v in l.coords]) + self.off for l in self.lines] if side == self.lines_side else []
            leds = [np.array([f(u, v, w) for u, v in l.coords]) + self.off for l in getattr(self, "led", [])] if side == self.lines_side else []
            out.append(dict(rings=[r + self.off for r in rings], n=(-nd if side == 0 else nd), color=self.color, lines=lines, leds=leds, cap=True))
        for ring in [p.exterior] + list(p.interiors):
            cs = list(ring.coords)
            for (u0, v0), (u1, v1) in zip(cs[:-1], cs[1:]):
                du, dv = u1 - u0, v1 - v0; L = (du * du + dv * dv) ** 0.5
                if L < 1e-9: continue
                q = np.array([f(u0, v0, 0), f(u1, v1, 0), f(u1, v1, self.n), f(u0, v0, self.n), f(u0, v0, 0)])   # anillo cerrado
                nrm = f(u0 + dv / L, v0 - du / L, 0) - f(u0, v0, 0); nrm /= np.linalg.norm(nrm)
                out.append(dict(rings=[q + self.off], n=nrm, color=self.color, lines=[], leds=[], cap=False))
        return out


def lateral_solid(name, outer_face_y, color=WOOD, holes=True):
    L = P["L01"]
    poly = Polygon(L["outer"].exterior, [h.exterior for h in L["holes"]] if holes else [])
    lines = [l for _, ls in L["decor"] for l in ls]
    if outer_face_y == 0:
        s = Solid(name, poly, lambda u, v, w: (u, w, v), t, color, lines, 0)
    else:
        s = Solid(name, poly, lambda u, v, w: (u, W - w, v), t, color, lines, 0)
    s.led = L["grooves"]
    return s


def pieces3d():
    out = {}
    out["L01"] = lateral_solid("L01", 0)
    out["L02"] = lateral_solid("L02", W)
    out["Piso"] = Solid("Piso", P["Piso"]["outer"], lambda u, v, w: (XB + v, u, FLOOR_Z + w), t)
    out["R"] = Solid("Respaldo", box(0, 0, W - 2 * t, H_R), lambda u, v, w: (XB + w, t + u, FLOOR_TOP + v), t)
    out["F"] = Solid("Frontal", box(0, 0, W - 2 * t, H_F), lambda u, v, w: (XF - t + w, t + u, FLOOR_TOP + v), t)
    esc = P["E1"]["outer"]
    xr = XB + t; xf = XF - t
    out["E1"] = Solid("E1", esc, lambda a, b, w: (xr + a, t + w, FLOOR_TOP + b), t)
    out["E2"] = Solid("E2", esc, lambda a, b, w: (xr + a, W - t - w, FLOOR_TOP + b), t)
    out["E3"] = Solid("E3", esc, lambda a, b, w: (xf - a, t + w, FLOOR_TOP + b), t)
    out["E4"] = Solid("E4", esc, lambda a, b, w: (xf - a, W - t - w, FLOOR_TOP + b), t)
    # listones 2x2" de alto completo en los 4 rincones; las escuadras E van justo delante (o detras) del liston
    out["LS1"] = Solid("liston", box(0, 0, 45, H_R), lambda u, v, w: (xr + u, t + w, FLOOR_TOP + v), 45, LISTON)
    out["LS2"] = Solid("liston", box(0, 0, 45, H_R), lambda u, v, w: (xr + u, W - t - 45 + w, FLOOR_TOP + v), 45, LISTON)
    out["LS3"] = Solid("liston", box(0, 0, 45, H_F), lambda u, v, w: (xf - 45 + u, t + w, FLOOR_TOP + v), 45, LISTON)
    out["LS4"] = Solid("liston", box(0, 0, 45, H_F), lambda u, v, w: (xf - 45 + u, W - t - 45 + w, FLOOR_TOP + v), 45, LISTON)
    for k, x0, sg in (("E1", xr + 45, 1), ("E3", xf - 45, -1)):
        out[k].f = (lambda x0, sg: (lambda a, b, w: (x0 + sg * a, t + w, FLOOR_TOP + b)))(x0, sg)
    for k, x0, sg in (("E2", xr + 45, 1), ("E4", xf - 45, -1)):
        out[k].f = (lambda x0, sg: (lambda a, b, w: (x0 + sg * a, W - t - w, FLOOR_TOP + b)))(x0, sg)
    # rejilla de refuerzo bajo el piso (plancha 4)
    y0 = RL["y_t0"]
    for i, x in enumerate(RL["xt"]):
        out[f"T{i + 1}"] = Solid(f"T{i + 1}", P[f"T{i + 1}"]["outer"], (lambda x: (lambda u, v, w: (x + w, y0 + u, v)))(x), t, RIB)
    for i, y in enumerate(RL["yl"]):
        out[f"N{i + 1}"] = Solid(f"N{i + 1}", P[f"N{i + 1}"]["outer"], (lambda y: (lambda u, v, w: (RL["x_l0"] + u, y + w, v)))(y), t, RIB)
    er = P["ER1"]["outer"]; zt = FLOOR_Z
    spots = [(RL["xt"][0] + t, 1), (RL["xt"][1] + t, 1), (RL["xt"][2], -1)]
    k = 1
    for x0, sg in spots:
        for side in (0, 1):
            if side == 0: f = (lambda x0, sg: (lambda a, b, w: (x0 + sg * a, t + w, zt - b)))(x0, sg)
            else: f = (lambda x0, sg: (lambda a, b, w: (x0 + sg * a, W - t - w, zt - b)))(x0, sg)
            out[f"ER{k}"] = Solid(f"ER{k}", er, f, t, RIB); k += 1
    return out


# ---------------------------------------------------------------- render (proyeccion ortogonal + pintor)
def camera(az, el):
    a, e = np.radians(az), np.radians(el)
    d = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])      # hacia la camara
    right = np.array([-np.sin(a), np.cos(a), 0.0])
    up = np.cross(d, right)
    return d, right, up


def render(ax, solids, az=-60, el=22, led=True, hide_back=True, pad=60, labels=None, title=None):
    d, R, U = camera(az, el)
    faces = []
    for s in solids:
        for fc in s.faces():
            if hide_back and np.dot(fc["n"], d) <= 1e-6: continue
            faces.append(fc)
    allp = np.vstack([np.vstack(fc["rings"]) for fc in faces])
    xs, ys = allp @ R, allp @ U
    ax.set_xlim(xs.min() - pad, xs.max() + pad); ax.set_ylim(ys.min() - pad, ys.max() + pad)
    ax.set_aspect("equal"); ax.axis("off")
    ax.figure.canvas.draw()
    ppu = ax.bbox.width / (ax.get_xlim()[1] - ax.get_xlim()[0]) * 72 / ax.figure.dpi      # puntos por mm
    light = np.array([-0.3, -0.5, 0.8]); light /= np.linalg.norm(light)
    faces.sort(key=lambda fc: np.mean(np.vstack(fc["rings"]) @ d))
    for i, fc in enumerate(faces):
        verts, codes = [], []
        for k, r in enumerate(fc["rings"]):
            p2 = np.c_[r @ R, r @ U]
            if k > 0: p2 = p2[::-1]
            verts += list(p2); codes += [Path.MOVETO] + [Path.LINETO] * (len(p2) - 2) + [Path.CLOSEPOLY]
        sh = 0.62 + 0.38 * max(0.0, np.dot(fc["n"], light))
        col = np.array(matplotlib.colors.to_rgb(fc["color"])) * sh
        fcol = np.clip(col, 0, 1)
        ax.add_patch(PathPatch(Path(verts, codes), fc=fcol, ec=(0.25, 0.17, 0.08) if fc["cap"] else fcol, lw=0.5 if fc["cap"] else 0.4, zorder=i * 3))
        for l in fc["lines"]:
            ax.plot(l @ R, l @ U, color=LINE, lw=12.7 * ppu * 0.9, solid_capstyle="round", zorder=i * 3 + 1, alpha=.9)
        if led:
            for l in fc.get("leds", []):
                    ax.plot(l @ R, l @ U, color=LED, lw=12.7 * ppu, solid_capstyle="round", zorder=i * 3 + 2)
    if labels:
        for txt, p3 in labels:
            p3 = np.array(p3)
            ax.annotate(txt, (p3 @ R, p3 @ U), fontsize=11, weight="bold", ha="center", va="center", zorder=10 ** 6,
                        bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#555", alpha=.9))
    if title: ax.set_title(title, fontsize=14, weight="bold")
    return R, U


def page(pdf, title, subtitle=None):
    fig = plt.figure(figsize=A4, dpi=110)
    fig.text(0.03, 0.955, title, fontsize=19, weight="bold", color="#5a2d0c")
    if subtitle: fig.text(0.03, 0.918, subtitle, fontsize=11, color="#333")
    fig.text(0.97, 0.02, "Trineo navideño - modelo 4 (TRINEO4)", fontsize=8, color="#888", ha="right")
    return fig


def text_block(fig, x, y, lines, size=11, dy=0.034, **kw):
    if kw.pop("wrap", False):
        import textwrap
        lines = [textwrap.fill(ln, 52, subsequent_indent="   ") for ln in lines]
        dy = 0.032; gap = 0.014
    else: gap = 0.0
    for ln in lines:
        fig.text(x, y, ln, fontsize=size, va="top", **kw); y -= dy * (size / 11) * (1 + ln.count("\n")) + gap
    return y


# ---------------------------------------------------------------- paginas
def main():
    SOL = pieces3d()
    RIBS = ["T1", "T2", "T3", "N1", "N2", "N3"]; ERS = [f"ER{i}" for i in range(1, 7)]; LS = ["LS1", "LS2", "LS3", "LS4"]
    BASE = {k: (LISTON if k in LS else RIB if (k in RIBS or k in ERS) else WOOD) for k in SOL}
    full = [SOL[k] for k in ["L01"] + RIBS + ERS + ["Piso", "R", "F", "E1", "E2", "E3", "E4"] + LS + ["L02"]]
    out = os.path.join(HERE, "ensamble_trineo4.pdf")
    with PdfPages(out) as pdf:
        # 1) portada
        fig = page(pdf, "Trineo navideño - guía de armado", "Terciado 15 mm, fresa recta 12.7 mm. Medidas en cm. "
                   "Amarillo = canal del LED; café = líneas talladas; verde = listones (se compran); naranjo claro = costillas de refuerzo (plancha 4).")
        ax = fig.add_axes([0.02, 0.08, 0.96, 0.82])
        render(ax, full, az=-58, el=20)
        fig.text(0.03, 0.06, "Largo 239 cm  ·  Alto 117 cm  ·  Ancho 115 cm  ·  Piso a 28,4 cm del suelo  ·  Espacio interior 132 x 112 cm",
                 fontsize=13, weight="bold")
        pdf.savefig(fig); plt.close(fig)

        # 2) mas vistas 3D
        fig = page(pdf, "Vistas 3D del trineo armado")
        views = [(-58, 20, "Desde adelante a la izquierda"), (-122, 22, "Desde atrás a la izquierda"),
                 (58, 24, "Desde adelante a la derecha"), (-90, 55, "Desde arriba")]
        for i, (az, el, tt) in enumerate(views):
            ax = fig.add_axes([0.02 + 0.49 * (i % 2), 0.47 - 0.44 * (i // 2), 0.47, 0.42])
            render(ax, full, az=az, el=el, title=tt)
        pdf.savefig(fig); plt.close(fig)

        # 3) vistas con medidas
        fig = page(pdf, "Vistas con medidas (cm)")
        ax = fig.add_axes([0.02, 0.36, 0.62, 0.54])
        R, U = render(ax, [SOL["L01"]], az=-90, el=0, pad=140, title="Vista lateral (de afuera)")
        def dim(ax, a, b, txt, off, rot=0):
            ax.annotate("", a, b, arrowprops=dict(arrowstyle="<->", lw=1.2), zorder=10 ** 6)
            ax.text((a[0] + b[0]) / 2 + off[0], (a[1] + b[1]) / 2 + off[1], txt, ha="center", va="center", rotation=rot, fontsize=10,
                    bbox=dict(fc="white", ec="none"), zorder=10 ** 6)
        x0 = 0 @ np.array([1]) if False else None
        px = lambda p: (np.array(p) @ R, np.array(p) @ U)
        dim(ax, px((0, 0, -90)), px((2390, 0, -90)), "239", (0, 0))
        dim(ax, px((-90, 0, 0)), px((-90, 0, 1170)), "117", (0, 0), 90)
        dim(ax, px((XB, 0, FLOOR_TOP)), px((XB, 0, 0)), "28,4\npiso", (60, 0))
        ax = fig.add_axes([0.66, 0.36, 0.32, 0.54])
        R, U = render(ax, full, az=0, el=0, pad=140, title="Vista de frente")
        px = lambda p: (np.array(p) @ R, np.array(p) @ U)
        dim(ax, px((3000, 0, -90)), px((3000, W, -90)), "115", (0, 0))
        dim(ax, px((3000, t, FLOOR_TOP + 40)), px((3000, W - t, FLOOR_TOP + 40)), "112 interior", (0, 0))
        ax = fig.add_axes([0.02, 0.04, 0.62, 0.3])
        R, U = render(ax, full, az=-90, el=89.9, pad=100, title="Vista de arriba")
        px = lambda p: (np.array(p) @ R, np.array(p) @ U)
        fig.text(0.67, 0.30, "Posiciones (desde la punta de atrás):", fontsize=11, weight="bold")
        text_block(fig, 0.67, 0.26, [f"• Piso: de {XB / 10:.1f} a {XF / 10:.1f} cm, cara de arriba a {FLOOR_TOP / 10:.1f} cm",
                                     f"• Respaldo: en {XB / 10:.1f} cm, alto {H_R / 10:.0f} cm sobre el piso",
                                     f"• Frontal: en {XF / 10:.1f} cm, alto {H_F / 10:.0f} cm sobre el piso",
                                     "• Ventana del patín: 102,5 x 11 cm",
                                     "• Espacio para sentarse: 132 x 112 cm"], size=10)
        pdf.savefig(fig); plt.close(fig)

        # 4) despiece (vista explosionada)
        fig = page(pdf, "Despiece: cómo van las piezas", "Las flechas muestran hacia dónde se mueve cada pieza para armar.")
        ax = fig.add_axes([0.02, 0.03, 0.96, 0.86])
        offs = {"L01": (0, -650, 0), "L02": (0, 650, 0), "Piso": (0, 0, -260), "R": (-380, 0, 250), "F": (420, 0, 250),
                "E1": (-150, -250, 520), "E2": (-150, 250, 520), "E3": (150, -250, 520), "E4": (150, 250, 520),
                "LS1": (-260, -320, 820), "LS2": (-260, 320, 820), "LS3": (300, -320, 820), "LS4": (300, 320, 820),
                **{k: (0, 0, -700) for k in RIBS + ERS}}
        sols = []
        for k, o in offs.items():
            s = SOL[k]; s.off = np.array(o, float); sols.append(s)
        labels = [("L01 (lateral izq.)", (1195, -650, 1300)), ("L02 (lateral der.)", (1195, W + 650, 1300)),
                  ("Piso", (1100, 575, FLOOR_Z - 260)), ("Respaldo R", (XB - 380, 575, FLOOR_TOP + 250 + H_R + 60)),
                  ("Frontal F", (XF + 420, 575, FLOOR_TOP + 250 + H_F + 60)), ("Escuadras E1-E4", (1100, 575, FLOOR_TOP + 900)),
                  ("Listones 2x2\" (comprar)", (XB - 200, 575, FLOOR_TOP + 1480)),
                  ("Rejilla de costillas (plancha 4)", (1100, 575, -760))]
        render(ax, sols, az=-58, el=24, labels=labels, pad=150)
        for s in SOL.values(): s.off = np.zeros(3)
        pdf.savefig(fig); plt.close(fig)

        # 5) piezas y materiales
        fig = page(pdf, "Piezas y materiales")
        rows = [("Pieza", "Cant.", "Medida (cm)", "Sale de"),
                ("Lateral L01 (izquierdo)", "1", "239 x 117", "plancha 1"),
                ("Lateral L02 (derecho, en espejo)", "1", "239 x 117", "plancha 2"),
                ("Piso con 5 pestañas por lado", "1", "115 x 132,1", "plancha 3"),
                ("Respaldo R", "1", "112 x 48", "plancha 3"),
                ("Frontal F", "1", "112 x 30", "plancha 3"),
                ("Escuadras E1-E4", "4", "triángulo 18 x 18", "plancha 3"),
                ("Costillas T1-T3 (de lado a lado)", "3", "111,8 x 26,8", "plancha 4"),
                ("Costillas N1-N3 (a lo largo)", "3", "126,2 x 26,8", "plancha 4"),
                ("Escuadras chicas ER1-ER6", "6", "triángulo 15 x 15", "plancha 4")]
        y = 0.86
        for i, rw in enumerate(rows):
            for j, (c, x) in enumerate(zip(rw, (0.04, 0.36, 0.43, 0.56))):
                fig.text(x, y, c, fontsize=11, weight="bold" if i == 0 else "normal")
            y -= 0.04
        fig.text(0.04, y - 0.02, "Para comprar:", fontsize=13, weight="bold", color="#5a2d0c")
        text_block(fig, 0.04, y - 0.07, [
            "• Cola fría (cola de carpintero) - 1/2 kg",
            "• Tornillos 4 x 25 mm (escuadras al lateral; NUNCA más largos: atraviesan) - 30",
            "• Tornillos 4 x 35 mm (listones al lateral, con avellanado de 2 cm) - 16",
            "• Tornillos 4 x 40 mm (piso a costillas, respaldo/frontal, escuadras) - 80",
            "• Tornillos 4 x 50 mm (costillas entre sí, respaldo/frontal a listones) - 30",
            "• 1 listón de pino 2 x 2\" de 1,6 m: 2 de 48 cm + 2 de 30 cm",
            "• Neón flex LED 6 x 12 mm: unos 5 m (3 tramos: 1,1 + 1,2 + 2,5 m) + fuente/enchufe",
            "• Lija 80 y 120, pintura o barniz",
            "• Herramientas: taladro, brocas 3 y 10 mm, avellanador, atornillador, prensas, formón, martillo de goma"], size=10.5, dy=0.031)
        ax = fig.add_axes([0.62, 0.12, 0.36, 0.72])
        render(ax, [SOL[k] for k in RIBS + ERS], az=-50, el=30, title="Rejilla de refuerzo (plancha 4)")
        pdf.savefig(fig); plt.close(fig)

        # 6) pasos de armado
        RG = RIBS + ERS
        steps = [
            ("Paso 1 - Preparar", ["L01"], [],
             ["Corta los puentes de todas las piezas con formón o cuchillo cartonero.",
              "Lija los cantos y las caras (lija 80 y luego 120).",
              "Prueba que cada pestaña del piso entre en su ranura: firme, con golpes suaves.",
              "Prueba las medias maderas de T2 con N1, N2 y N3: deben entrar a mano o con golpes suaves.",
              "Si algo aprieta mucho, lija un poco los lados (nunca el fondo)."]),
            ("Paso 2 - Rejilla de costillas (refuerzo)", RG, [],
             ["En un suelo plano: T2 de pie con sus 3 ranuras hacia ARRIBA.",
              "Baja N1, N2 y N3 (ranura hacia abajo) sobre T2, con cola en las ranuras.",
              "T1 y T3 cierran los extremos de N1-N3: cola y 2 tornillos 4 x 50 por unión, desde afuera de T1/T3.",
              "Los pasacables (muescas de abajo) quedan todos tocando el suelo.",
              "Escuadras ER: una en cada punta de T1, T2 y T3, al ras de la punta y pegada al canto de arriba; cola + 2 tornillos 4 x 40 desde la costilla hacia el canto de la escuadra.",
              "Mide las diagonales de la rejilla: iguales = queda en escuadra."]),
            ("Paso 3 - Piso sobre la rejilla", ["Piso"], RG,
             ["Cola en todo el canto de arriba de las costillas.",
              "Pon el piso encima: las pestañas sobresalen igual a los dos lados, y queda 1,5 cm de piso libre por detrás de T1 y por delante de T3 (ahí van el respaldo y el frontal).",
              "Marca con lápiz por dónde pasan las costillas.",
              "Atornilla desde arriba hacia cada costilla cada 20 cm: tornillos 4 x 40 avellanados (unos 36)."]),
            ("Paso 4 - Primer lateral", ["L01"], RG + ["Piso"],
             ["Deja el piso con la rejilla apoyado en el suelo: ya queda a la altura justa (28,4 cm).",
              "Cola en las 5 pestañas de un lado y dentro de las ranuras de L01.",
              "Presenta L01 de pie, con la cara tallada hacia AFUERA, y empújalo sobre las pestañas con golpes de martillo de goma hasta que queden al ras de afuera.",
              "Cola también en la cara de las escuadras ER que tocan el lateral."]),
            ("Paso 5 - Segundo lateral", ["L02"], ["L01"] + RG + ["Piso"],
             ["Igual con L02 al otro lado (cara tallada hacia AFUERA).",
              "Aprieta con prensas o una cuerda alrededor mientras seca la cola.",
              "Mide las diagonales de arriba del trineo: deben ser iguales.",
              "Cuando seque, voltea el trineo patas arriba sobre cartón y atornilla cada escuadra ER al lateral desde adentro: 3 tornillos 4 x 25 (no más largos: atraviesan)."]),
            ("Paso 6 - Respaldo y frontal", ["R", "F"], ["L01", "L02", "Piso"] + RG,
             ["Respaldo: de pie sobre el piso, en el borde de atrás, entre los laterales.",
              "Frontal: de pie sobre el piso, en el borde de adelante.",
              "Cola en el canto de abajo y en los cantos de los lados.",
              "Con el trineo de costado, desde ABAJO del piso (en la franja de 1,5 cm detrás de T1 y delante de T3) atornilla hacia el canto: 6 tornillos 4 x 40 en cada uno, con agujero guía de 3 mm."]),
            ("Paso 7 - Listones y escuadras de arriba", LS + ["E1", "E2", "E3", "E4"], ["L01", "L02", "Piso", "R", "F"] + RG,
             ["Un listón 2 x 2\" en cada rincón, de alto completo: 48 cm en el respaldo, 30 cm en el frontal.",
              "Listón al lateral: 4 tornillos 4 x 35 en un avellanado de 10 mm y 2 cm de hondo (así no atraviesa).",
              "Respaldo/frontal al listón: 4 tornillos 4 x 50 desde la cara de atrás (o de adelante).",
              "Escuadras E1-E4: sobre el piso, pegadas al lateral y contra el listón; 3 tornillos 4 x 25 al lateral y 2 tornillos 4 x 40 desde el listón hacia la escuadra.",
              "Todo con cola. Deja secar 24 h antes de sentarse."]),
        ]
        for tt, new, old, txt in steps:
            fig = page(pdf, tt)
            ax = fig.add_axes([0.02, 0.05, 0.62, 0.84])
            sols = []
            for k in old: SOL[k].color = BASE[k]; sols.append(SOL[k])
            for k in new: SOL[k].color = NEW; sols.append(SOL[k])
            one = tt.startswith("Paso 1")
            render(ax, sols, az=-90 if one else -58, el=30 if one else 24, led=False)
            text_block(fig, 0.66, 0.86, [f"{i + 1}. {x}" for i, x in enumerate(txt)], size=10.5, dy=0.06, wrap=True)
            fig.text(0.66, 0.12, "Naranjo = pieza que se pone en este paso", fontsize=10, color=NEW, weight="bold")
            pdf.savefig(fig); plt.close(fig)
        for k, s in SOL.items(): s.color = BASE[k]

        # resistencia
        fig = page(pdf, "Por qué aguanta a una persona de 120 kg", "Cálculo simple con terciado de 15 mm (pino).")
        text_block(fig, 0.04, 0.85, [
            "SIN la rejilla (como estaba): el piso cruza 112 cm de lado a lado apoyado solo en las pestañas.",
            "   · 120 kg sentados en el medio: el piso se dobla unos 3-4 cm.",
            "   · Si la persona se deja caer al sentarse, la madera llega a su límite: se puede quebrar.",
            "",
            "CON la rejilla (plancha 4): 6 costillas de 26,8 cm de alto apoyadas en el suelo.",
            "   · El peso baja por las costillas directo al suelo, no cuelga de las pestañas.",
            "   · Cada cuadro del piso mide como máximo 28 x 63 cm: se dobla menos de 1 mm.",
            "   · Aunque el suelo esté disparejo y una costilla no toque, la costilla aguanta sola.",
            "   · Aguanta con margen hasta unos 150 kg sentados en el piso.",
            "",
            "Respaldo: los listones de alto completo lo sujetan de los 2 lados en toda su altura;",
            "   apoyarse fuerte hacia atrás no lo despega del piso.",
            "",
            "Lo que NO se debe hacer:",
            "   · Pararse o sentarse en las volutas o en el borde de los laterales (son 15 mm de canto).",
            "   · Sentarse en el borde de arriba del respaldo o del frontal.",
            "   · Arrastrar el trineo con alguien adentro (las costillas raspan el suelo)."], size=11.5, dy=0.045)
        ax = fig.add_axes([0.6, 0.1, 0.38, 0.75])
        render(ax, [SOL[k] for k in RIBS + ERS + ["Piso"]], az=-125, el=-25, led=False, title="La rejilla vista desde abajo")
        pdf.savefig(fig); plt.close(fig)

        # 7) detalles de union
        fig = page(pdf, "Detalles de las uniones")
        # pestana en ranura (corte)
        ax = fig.add_axes([0.04, 0.12, 0.42, 0.72]); ax.set_aspect("equal"); ax.axis("off")
        ax.add_patch(MP([(0, -60), (15, -60), (15, 120), (0, 120)], fc=WOOD_D, ec="k")); ax.text(7.5, 130, "lateral\n1,5 cm", ha="center", fontsize=10)
        ax.add_patch(MP([(0, 0), (160, 0), (160, 15), (0, 15)], fc=WOOD, ec="k")); ax.text(100, -14, "piso", ha="center", fontsize=10)
        ax.add_patch(MP([(-0.2, 0.2), (15, 0.2), (15, 14.8), (-0.2, 14.8)], fc=NEW, ec="k", lw=.6))
        ax.annotate("pestaña del piso (6 cm de largo)\natraviesa el lateral y queda\nal ras de la cara de afuera", (5, 8), (-120, 60), fontsize=10,
                    arrowprops=dict(arrowstyle="->"))
        ax.annotate("cara tallada\n(afuera)", (0, 90), (-110, 100), fontsize=10, arrowprops=dict(arrowstyle="->"))
        ax.set_xlim(-140, 180); ax.set_ylim(-80, 160); ax.set_title("Corte: pestaña del piso en la ranura", fontsize=13, weight="bold")
        # escuadra en el rincon (3D)
        ax = fig.add_axes([0.5, 0.08, 0.48, 0.8])
        cut = 700
        loc = []
        for k in ("Piso", "R", "E1", "LS1", "T1", "ER1"):
            loc.append(SOL[k])
        R_, U_ = render(ax, loc, az=-35, el=28, led=False, hide_back=True, title="Rincón del respaldo (sin el lateral L01, para ver)")
        cb = np.array([(x, y, z) for x in (XB - 60, XB + 420) for y in (0, 420) for z in (0, FLOOR_TOP + H_R + 40)])
        xs, ys = cb @ R_, cb @ U_
        ax.set_xlim(xs.min(), xs.max()); ax.set_ylim(ys.min(), ys.max())
        for txt, p3 in (("listón 2x2\"", (XB + 37, t + 22, FLOOR_TOP + 400)), ("respaldo", (XB + 7, 330, FLOOR_TOP + 380)),
                        ("escuadra E1", (XB + 120, t, FLOOR_TOP + 60)), ("costilla T1", (XB + 22, 330, 120)),
                        ("escuadra ER1", (RL["xt"][0] + 80, t, FLOOR_Z - 50))):
            p3 = np.array(p3); ax.annotate(txt, (p3 @ R_, p3 @ U_), fontsize=10, weight="bold", ha="center", zorder=10 ** 7,
                                           bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#555", alpha=.9))
        pdf.savefig(fig); plt.close(fig)

        # 8) LED
        fig = page(pdf, "Instalación del neón LED", "El canal (12,7 x 7 mm) está tallado en la cara de afuera de los dos laterales: 3 tramos por lado.")
        ax = fig.add_axes([0.02, 0.32, 0.62, 0.55])
        L = SOL["L01"]
        render(ax, [L], az=-90, el=0, title="Lateral L01: tramos del LED (amarillo)")
        text_block(fig, 0.66, 0.86, [
            "1. Limpia el canal con una lija enrollada.",
            "2. Cada tramo empieza en un agujero de 1 cm que",
            "    atraviesa el lateral: por ahí pasa el cable",
            "    hacia adentro del trineo.",
            "3. Pasa el cable por el agujero y mete el neón",
            "    en el canal apretando con el pulgar.",
            "4. Si queda suelto, un hilo de silicona en el fondo.",
            "5. Corta el neón solo en las marcas de corte",
            "    del fabricante.",
            "6. Junta los cables por dentro (debajo del piso",
            "    o detrás del respaldo) hasta la fuente.",
            "",
            "Largos por lateral:",
            "  · voluta de atrás: 1,1 m",
            "  · voluta de adelante: 1,2 m",
            "  · patín: 2,5 m",
            "Total para los 2 lados: unos 10 m."], size=11, dy=0.032)
        ax = fig.add_axes([0.04, 0.04, 0.55, 0.25]); ax.set_aspect("equal"); ax.axis("off")
        ax.add_patch(MP([(0, 0), (120, 0), (120, 15), (60.35, 15), (60.35, 8), (47.65, 8), (47.65, 15), (0, 15)], fc=WOOD, ec="k"))
        ax.add_patch(MP([(48.5, 8.3), (59.5, 8.3), (59.5, 20), (48.5, 20)], fc=LED, ec="k", lw=.6))
        ax.text(54, 23, "neón 6 x 12", ha="center", fontsize=9); ax.text(130, 7, "lateral 15 mm\ncanal 12,7 ancho x 7 hondo", fontsize=9, va="center")
        ax.set_xlim(-5, 200); ax.set_ylim(-3, 30)
        pdf.savefig(fig); plt.close(fig)

        # 9) persona sentada + planchas
        for img, tt in (("persona_sentada.png", "Así va sentada una persona de 1,82 m"), ("plancha1.png", None)):
            if tt is None: continue
            fig = page(pdf, tt)
            ax = fig.add_axes([0.02, 0.02, 0.96, 0.88]); ax.axis("off")
            ax.imshow(plt.imread(os.path.join(HERE, "img4", img)))
            pdf.savefig(fig); plt.close(fig)
        fig = page(pdf, "Cómo van las piezas en las planchas (corte en la máquina)",
                   "X0 Y0 en la esquina inferior izquierda exacta de la tabla; Z0 sobre la madera. 1 cm libre en todo el borde para clavos.")
        for i in range(4):
            ax = fig.add_axes([0.01 + 0.245 * i, 0.03, 0.24, 0.86]); ax.axis("off")
            ax.imshow(plt.imread(os.path.join(HERE, "img4", f"plancha{i + 1}.png")))
        pdf.savefig(fig); plt.close(fig)
    print(out)


if __name__ == "__main__":
    main()
