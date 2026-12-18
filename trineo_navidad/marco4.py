"""Plano para el soldador: marco de fierro del trineo 4 (marco_fierro_trineo4.pdf).
El marco reemplaza a la plancha 4 (costillas) y a los listones: lleva todo el peso y la madera queda de decoracion.
Medidas sacadas de nc4/_geom.pkl (las mismas piezas que corta la maquina)."""
import os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Polygon as MP, Rectangle
from shapely.geometry import box
import cad
import ensamble4 as E

G, S, t = E.G, E.S, E.t
STEEL, POSTC, PLATE, WOODA = "#6b7880", "#4f5b63", "#9aa4ab", "#e3bf86"
TUBE, POST, ZTOP = 40.0, 30.0, 268.0               # tubo 40x40x2, postes 30x30x2, cara de arriba del marco
X0, X1 = 472.0, S["piso"].bounds[2] - 0.7          # el marco no asoma por atras del lateral (borde a x 470)
Y0, Y1 = t, E.W - t                                 # entre los laterales: 1120
LEN, WID = round(X1 - X0), round(Y1 - Y0)
FT = S["piso"].bounds[3]                            # cara de arriba del piso de madera
PB = 3.0                                            # placa base
LEG = ZTOP - TUBE - PB                              # largo de las patas
XC = [round(LEN / 3), round(2 * LEN / 3)]           # centros de los travesanos (desde la punta de atras del marco)
YC = WID / 2
PX = G["posts"]                                     # x de los postes (cara de atras)
H_PR, H_PF = S["respaldo"].bounds[3] - ZTOP, S["frontal"].bounds[3] - ZTOP


def members():
    """(nombre, tipo, (x0, y0, z0, x1, y1, z1)) en coordenadas del trineo."""
    z0, z1 = ZTOP - TUBE, ZTOP
    m = [("Larguero", "40", (X0, Y0, z0, X1, Y0 + TUBE, z1)), ("Larguero", "40", (X0, Y1 - TUBE, z0, X1, Y1, z1)),
         ("Cabezal", "40", (X0, Y0 + TUBE, z0, X0 + TUBE, Y1 - TUBE, z1)), ("Cabezal", "40", (X1 - TUBE, Y0 + TUBE, z0, X1, Y1 - TUBE, z1))]
    xs = [X0 + c - TUBE / 2 for c in XC]
    for x in xs: m.append(("Travesaño", "40", (x, Y0 + TUBE, z0, x + TUBE, Y1 - TUBE, z1)))
    yn = Y0 + YC - TUBE / 2
    cuts = [X0 + TUBE] + sum([[x, x + TUBE] for x in xs], []) + [X1 - TUBE]
    for a, b in zip(cuts[::2], cuts[1::2]): m.append(("Nervio", "40", (a, yn, z0, b, yn + TUBE, z1)))
    legs = [(X0, Y0), (X0, Y1 - TUBE), (X1 - TUBE, Y0), (X1 - TUBE, Y1 - TUBE)] + [(x, yn) for x in xs]
    for x, y in legs:
        m.append(("Pata", "40", (x, y, PB, x + TUBE, y + TUBE, PB + LEG)))
        m.append(("Placa", "pl", (x - 10, y - 10, 0, x + TUBE + 10, y + TUBE + 10, PB)))
    for x, h in ((PX[0], H_PR), (PX[1], H_PF)):
        for y in (Y0, Y1 - POST): m.append(("Poste", "30", (x, y, ZTOP, x + POST, y + POST, ZTOP + h)))
    # pletinas 50x30x3 contra el lateral (agujero de 5 mm para tornillo 4x16 hacia el lateral)
    pl = []
    for x, h, sg in ((PX[0] + POST, H_PR, 1), (PX[1], H_PF, -1)):
        for zz in ((FT + 120, FT + 360) if sg > 0 else (FT + 60, FT + 220)):
            pl.append((x, sg, zz))
    for x, sg in ((X0 + TUBE, 1), (X1 - TUBE, -1)):
        pl.append((x, sg, 110.0))
    for x, sg, zz in pl:
        a, b = (x, x + 50) if sg > 0 else (x - 50, x)
        m.append(("Pletina", "pl", (a, Y0, zz, b, Y0 + 3, zz + 30)))
        m.append(("Pletina", "pl", (a, Y1 - 3, zz, b, Y1, zz + 30)))
    return m


def solids(mm):
    out = []
    for n, k, (a, b, c, d, e, f) in mm:
        col = POSTC if n == "Poste" else PLATE if k == "pl" else STEEL
        out.append(E.Solid(n, box(0, 0, d - a, e - b), (lambda a, b, c: (lambda u, v, w: (a + u, b + v, c + w)))(a, b, c), f - c, col))
    return out


def dim(ax, p, q, txt, off=(0, 0), rot=0, fs=9):
    ax.annotate("", p, q, arrowprops=dict(arrowstyle="<->", lw=.9, shrinkA=0, shrinkB=0))
    ax.text((p[0] + q[0]) / 2 + off[0], (p[1] + q[1]) / 2 + off[1], txt, ha="center", va="center", rotation=rot, fontsize=fs,
            bbox=dict(fc="white", ec="none", pad=1))


def rect(ax, a, b, c, d, fc=STEEL, **kw):
    ax.add_patch(Rectangle((a, b), c - a, d - b, fc=fc, ec="k", lw=.6, **kw))


def main():
    mm = members()
    SOL = solids(mm)
    out = os.path.join(E.HERE, "marco_fierro_trineo4.pdf")
    lx = lambda x: x - X0; ly = lambda y: y - Y0            # coordenadas del marco (desde la esquina de atras, lado L01)
    with PdfPages(out) as pdf:
        # 1) marco en 3D
        fig = E.page(pdf, "Marco de fierro del trineo - plano para el soldador",
                     f"Tubo cuadrado 40x40x2 (marco y patas) y 30x30x2 (postes). Medidas en mm. Marco {LEN} x {WID} x {ZTOP:g} de alto.")
        ax = fig.add_axes([0.02, 0.04, 0.62, 0.84])
        lab = [("Larguero", (X0 + 700, Y0, ZTOP + 40)), ("Cabezal atrás", (X0, Y0 + 560, ZTOP + 40)),
               ("Travesaño", (X0 + XC[0], Y0 + 900, ZTOP + 40)), ("Nervio", (X0 + 650, Y0 + YC, ZTOP + 40)),
               ("Poste respaldo", (PX[0], Y0, ZTOP + H_PR + 50)), ("Poste frontal", (PX[1], Y0, ZTOP + H_PF + 50)),
               ("Pata + placa", (X0, Y0, 30)), ("Pletina", (PX[0] + 60, Y0, FT + 400))]
        E.render(ax, SOL, az=-58, el=24, led=False, pad=120, labels=lab)
        E.text_block(fig, 0.66, 0.86, [
            "Para qué sirve:",
            "· Lleva TODO el peso (piso, respaldo y frontal).",
            "· La madera queda de decoración: los laterales solo",
            "  se apoyan y se atornillan al marco.",
            "· Reemplaza la plancha 4 (costillas) y los listones.",
            "",
            "Cuidado con estas medidas (son las importantes):",
            f"· Ancho por fuera EXACTO {WID} mm (entre los laterales).",
            f"· Arriba del marco a {ZTOP:g} mm del suelo",
            "  (el piso de madera va justo encima).",
            "· Todo a escuadra y plano: medir diagonales.",
            "",
            "Terminación:",
            "· Esmerilar las soldaduras de la cara de arriba",
            "  (ahí se apoya el piso) y de los costados",
            "  (ahí se apoyan los laterales).",
            "· Anticorrosivo + esmalte negro mate (por la",
            "  ventana del patín se ve un poco el marco)."], size=11, dy=0.036)
        pdf.savefig(fig); plt.close(fig)

        # 2) planta
        fig = E.page(pdf, "Vista de arriba (planta) - medidas en mm", "Esquina 0,0 = punta de atrás del marco, lado del lateral L01.")
        ax = fig.add_axes([0.04, 0.05, 0.92, 0.83]); ax.set_aspect("equal"); ax.axis("off")
        for n, k, (a, b, c, d, e, f) in sorted(mm, key=lambda q: q[2][5]):
            if n in ("Pata", "Placa"): continue
            rect(ax, lx(a), ly(b), lx(d), ly(e), fc=POSTC if n == "Poste" else PLATE if k == "pl" else STEEL)
        for n, k, (a, b, c, d, e, f) in mm:
            if n == "Pata": ax.add_patch(Rectangle((lx(a), ly(b)), TUBE, TUBE, fc="none", ec="#c00", lw=1, ls="--"))
        dim(ax, (0, -90), (LEN, -90), f"{LEN}")
        dim(ax, (-90, 0), (-90, WID), f"{WID} (exacto)", rot=90)
        for c in XC:
            dim(ax, (0, WID + 70 + 50 * XC.index(c)), (c, WID + 70 + 50 * XC.index(c)), f"{c} al centro")
        dim(ax, (LEN + 70, 0), (LEN + 70, YC), f"{YC:g} al centro", rot=90)
        luces = [XC[0] - TUBE / 2 - TUBE, XC[1] - XC[0] - TUBE, LEN - TUBE - XC[1] - TUBE / 2]
        x = TUBE
        for i, L in enumerate(luces):
            ax.text(x + L / 2, YC + 120, f"luz {L:g}", ha="center", fontsize=9, color="#333")
            x += L + TUBE
        ax.text(lx(PX[0]) + 15, 75, f"poste\n30x30\na {lx(PX[0]):.0f}", ha="left", fontsize=8.5, va="bottom")
        ax.text(lx(PX[1]) + 15, 75, f"poste\n30x30\na {lx(PX[1]):.0f}", ha="right", fontsize=8.5, va="bottom")
        ax.text(LEN / 2, -200, "Rojo punteado = patas (debajo).  Los postes van soldados ENCIMA del marco, pegados al costado.",
                ha="center", fontsize=10, color="#c00")
        ax.annotate("ATRÁS (respaldo)", (0, WID / 2), (-260, WID / 2), fontsize=11, weight="bold", ha="center", va="center", rotation=90)
        ax.annotate("ADELANTE (frontal)", (LEN, WID / 2), (LEN + 230, WID / 2), fontsize=11, weight="bold", ha="center", va="center", rotation=90)
        ax.set_xlim(-330, LEN + 300); ax.set_ylim(-260, WID + 200)
        pdf.savefig(fig); plt.close(fig)

        # 3) alzados
        fig = E.page(pdf, "Vistas de lado y de frente - medidas en mm")
        ax = fig.add_axes([0.03, 0.08, 0.6, 0.8]); ax.set_aspect("equal"); ax.axis("off"); ax.set_title("Vista de lado", fontsize=13, weight="bold")
        for n, k, (a, b, c, d, e, f) in mm:
            if b > Y0 + 1 and n not in ("Travesaño", "Cabezal"): continue
            rect(ax, lx(a), c, lx(d), f, fc=POSTC if n == "Poste" else PLATE if k == "pl" else STEEL)
        ax.plot([-100, LEN + 100], [0, 0], color="#777", lw=1)
        dim(ax, (-60, 0), (-60, ZTOP), f"{ZTOP:g}", rot=90)
        dim(ax, (lx(X0) + 70, PB), (lx(X0) + 70, PB + LEG), f"pata {LEG:g}", rot=90, fs=8)
        dim(ax, (lx(PX[0]) - 60, ZTOP), (lx(PX[0]) - 60, ZTOP + H_PR), f"{H_PR:.0f}", rot=90)
        dim(ax, (lx(PX[1]) + POST + 60, ZTOP), (lx(PX[1]) + POST + 60, ZTOP + H_PF), f"{H_PF:.0f}", rot=90)
        dim(ax, (0, -60), (LEN, -60), f"{LEN}")
        ax.text(lx(PX[0]) + 45, ZTOP + H_PR - 20, "poste del\nrespaldo", fontsize=9, va="top")
        ax.text(lx(PX[1]) - 15, ZTOP + H_PF - 20, "poste del\nfrontal", fontsize=9, va="top", ha="right")
        ax.text(lx(PX[0]) + 95, FT + 135, "pletinas 50x30x3\n(agujero 5 mm)", fontsize=8.5)
        ax.text(LEN / 2, ZTOP + 90, f"aquí se apoya el piso de madera (15 mm): su cara de arriba queda a {FT:.0f}", ha="center", fontsize=9,
                color="#7a4a1e")
        ax.add_patch(Rectangle((lx(S["piso"].bounds[0]), S["piso"].bounds[1]), S["piso"].bounds[2] - S["piso"].bounds[0], t, fc=WOODA, ec="#7a4a1e", lw=.5, alpha=.6))
        ax.set_xlim(-160, LEN + 140); ax.set_ylim(-120, ZTOP + H_PR + 60)
        ax = fig.add_axes([0.66, 0.08, 0.32, 0.8]); ax.set_aspect("equal"); ax.axis("off"); ax.set_title("Vista de frente", fontsize=13, weight="bold")
        for n, k, (a, b, c, d, e, f) in mm:
            if n in ("Larguero", "Nervio") or (n == "Pata" and a > X0 + 1 and a < X1 - TUBE - 1): continue
            if n == "Pata" and a > X0 + 1: continue
            if n in ("Placa",) and a > X0 + 1: continue
            if n in ("Travesaño", "Cabezal") and a > X0 + 1: continue
            rect(ax, ly(b), c, ly(e), f, fc=POSTC if n == "Poste" else PLATE if k == "pl" else STEEL)
        for n, k, (a, b, c, d, e, f) in mm:
            if n == "Larguero" or n == "Nervio" and a < X0 + 60: rect(ax, ly(b), c, ly(e), f)
        ax.plot([-80, WID + 80], [0, 0], color="#777", lw=1)
        dim(ax, (0, -60), (WID, -60), f"{WID} exacto")
        dim(ax, (WID + 60, 0), (WID + 60, ZTOP), f"{ZTOP:g}", rot=90)
        ax.text(YC, 100, "pata del\ncentro", ha="center", fontsize=8.5)
        ax.set_xlim(-120, WID + 140); ax.set_ylim(-120, ZTOP + H_PR + 60)
        pdf.savefig(fig); plt.close(fig)

        # 4) lista de cortes
        fig = E.page(pdf, "Lista de cortes y materiales")
        nerv = sorted([round(d - a) for n, k, (a, b, c, d, e, f) in mm if n == "Nervio"])
        rows = [("Pieza", "Perfil", "Largo (mm)", "Cant.", "Nota"),
                ("Larguero", "tubo 40x40x2", f"{LEN}", "2", "de punta a punta, a los costados"),
                ("Cabezal", "tubo 40x40x2", f"{WID - 2 * TUBE:g}", "2", "entre largueros, en las puntas"),
                ("Travesaño", "tubo 40x40x2", f"{WID - 2 * TUBE:g}", "2", f"centros a {XC[0]} y {XC[1]} de atrás"),
                ("Nervio central", "tubo 40x40x2", " / ".join(f"{v}" for v in sorted(set(nerv))), f"{len(nerv)}",
                 f"{nerv.count(min(nerv))} de {min(nerv)} y {nerv.count(max(nerv))} de {max(nerv)}, al centro"),
                ("Pata", "tubo 40x40x2", f"{LEG:g}", "6", "4 esquinas + 2 al centro"),
                ("Placa base", "plancha 3 mm", "60 x 60", "6", "abajo de cada pata"),
                ("Poste respaldo", "tubo 30x30x2", f"{H_PR:.0f}", "2", "sobre el marco, esquinas de atrás"),
                ("Poste frontal", "tubo 30x30x2", f"{H_PF:.0f}", "2", "sobre el marco, esquinas de adelante"),
                ("Pletina", "pletina 30x3", "50", "12", "agujero 5 mm; 8 en postes, 4 en patas")]
        y = 0.86
        for i, rw in enumerate(rows):
            for c, x in zip(rw, (0.04, 0.2, 0.33, 0.44, 0.5)):
                fig.text(x, y, c, fontsize=10.5, weight="bold" if i == 0 else "normal")
            y -= 0.042
        tot40 = 2 * LEN + 4 * (WID - 2 * TUBE) + sum(nerv) + 6 * LEG
        tot30 = 2 * round(H_PR) + 2 * round(H_PF)
        E.text_block(fig, 0.04, y - 0.03, [
            "Comprar:",
            f"· Tubo 40x40x2: {tot40 / 1000:.1f} m en total -> 2 tiras de 6 m.",
            f"· Tubo 30x30x2: {tot30 / 1000:.1f} m -> 1 tira (o un trozo de 2 m).",
            "· Plancha de 3 mm para 6 placas de 60x60, y 0,6 m de pletina 30x3.",
            "· Anticorrosivo y esmalte negro mate.",
            f"· Peso aproximado del marco: unos {round(tot40 / 1000 * 2.3 + tot30 / 1000 * 1.7 + 3)} kg.",
            "",
            "Tornillos para unir la madera al marco:",
            "· Piso al marco: autoperforante punta broca 4,2 x 32 cabeza avellanada, cada 25 cm (unos 30).",
            "· Respaldo y frontal a los postes: autoperforante 4,2 x 32 desde la cara de afuera (8).",
            "· Pletinas al lateral: tornillo para madera 4 x 16 (¡no más largo: atraviesa el lateral!) (12).",
            "",
            "Soldadura: cordón corrido en el marco y las patas; postes con cordón en los 4 lados.",
            "Revisar que el marco quede plano sobre el suelo (las 6 patas tocan) antes de soldar los postes."], size=10.5, dy=0.033)
        pdf.savefig(fig); plt.close(fig)

        # 5) como queda con la madera
        fig = E.page(pdf, "Cómo va el marco dentro del trineo")
        ax = fig.add_axes([0.0, 0.32, 0.55, 0.6])
        wood = [E.pieces3d()[k] for k in ("R", "F")]
        for s in wood: s.off = np.array([0, 0, 0.0])
        L02 = E.pieces3d()["L02"]
        E.render(ax, SOL + wood + [L02], az=-58, el=24, led=False, pad=60, title="Sin el lateral L01 ni el piso, para ver el marco")
        ax = fig.add_axes([0.0, 0.02, 0.55, 0.3]); ax.set_aspect("equal"); ax.axis("off")
        L = G["pieces"]["L01"]
        ax.add_patch(MP(list(L["outer"].exterior.coords), fc=WOODA, ec="#5a3b1a", lw=1, alpha=.45, zorder=3))
        ax.add_patch(MP(list(L["win"].exterior.coords), fc="white", ec="#5a3b1a", lw=.8, alpha=.6, zorder=3))
        for n, k, (a, b, c, d, e, f) in mm:
            if b < Y0 + 1: ax.add_patch(Rectangle((a, c), d - a, f - c, fc=STEEL, ec="k", lw=.4, zorder=2))
        for k_ in ("piso", "respaldo", "frontal"):
            g = S[k_]; ax.add_patch(MP(list(g.exterior.coords), fc="#b5651d", ec="k", lw=.5, zorder=2))
        ax.set_xlim(-20, 2410); ax.set_ylim(-20, 1190); ax.set_title("De lado (lateral transparente): el marco queda escondido", fontsize=10)
        E.text_block(fig, 0.58, 0.88, [
            "Armado:",
            "Corta la plancha 3 con el archivo NUEVO TRINEO4_plancha3_marcofierro (el piso trae 4 muescas para los postes). No necesitas la plancha 4.",
            "Pinta el marco y déjalo secar.",
            "Pon el marco en el suelo. Encima, el piso de madera: los postes pasan por las muescas de las esquinas.",
            "Atornilla el piso al marco desde arriba (autoperforantes 4,2 x 32 cada 25 cm).",
            "Mete el lateral L01 en las pestañas del piso (cara tallada hacia AFUERA), con cola en las pestañas.",
            "Atornilla las pletinas al lateral desde adentro: tornillos 4 x 16.",
            "Lo mismo con L02 al otro lado.",
            "Respaldo detrás de los postes de atrás y frontal delante de los postes de adelante, sobre el piso: autoperforantes 4,2 x 32 desde la cara de afuera hacia el poste.",
            "Las escuadras E1-E4 de la plancha 3 ya no hacen falta (sirven de repuesto).",
            "El LED va igual: los cables pasan por debajo del piso, entre los tubos."], size=10.5, wrap=True)
        pdf.savefig(fig); plt.close(fig)

        # 6) plancha 3 con muescas
        fig = E.page(pdf, "Plancha 3 para el marco de fierro (archivo nuevo)",
                     "TRINEO4_plancha3_marcofierro_t15_plana12.7.nc - igual que la plancha 3 pero el piso trae 4 muescas de 36 x 36 mm.")
        ax = fig.add_axes([0.03, 0.04, 0.4, 0.84]); ax.set_aspect("equal"); ax.axis("off")
        sh = list(G["extra"].values())[0]
        ax.add_patch(Rectangle((0, 0), *cad.SHEET_NC, fc="#f3e6cf", ec="k"))
        ax.add_patch(Rectangle((10, 10), cad.SHEET_NC[0] - 20, cad.SHEET_NC[1] - 20, fc="none", ec="r", ls="--", lw=.8))
        for pc in sh:
            ax.add_patch(MP(list(pc["outer"].exterior.coords), fc="#e7d1a5", ec="#1f4e79", lw=.6))
            c = pc["outer"].centroid; ax.text(c.x, c.y, pc["name"], ha="center", va="center", fontsize=10, weight="bold", color="#1f4e79")
        ax.plot(0, 0, "r+", ms=14, mew=2); ax.text(15, -60, "X0 Y0", color="r", fontsize=9)
        ax.set_xlim(-40, cad.SHEET_NC[0] + 40); ax.set_ylim(-90, cad.SHEET_NC[1] + 30)
        ax = fig.add_axes([0.48, 0.1, 0.5, 0.75]); ax.set_aspect("equal"); ax.axis("off")
        g = G["piso_marco"]["outer"]; xb = S["piso"].bounds[0]
        r = G["d"] / 2
        left = g.buffer(r + 0.05, join_style=1).buffer(-(r + 0.05), join_style=1)
        clip = box(0, 0, 160, 120)
        part = left.intersection(clip)
        for q in getattr(part, "geoms", [part]):
            ax.add_patch(MP(list(q.exterior.coords), fc=WOODA, ec="#5a3b1a", lw=1.2))
        p0 = PX[0] - xb
        ax.add_patch(Rectangle((t, p0), POST, POST, fc=POSTC, ec="k", lw=1, alpha=.85))
        ax.add_patch(Rectangle((0, 0), t, 120, fc="#c99a5b", ec="#5a3b1a", lw=1))
        ax.add_patch(Rectangle((t, -t), 145, t, fc="#b5651d", ec="k", lw=.8))
        ax.text(t / 2, 60, "lateral", rotation=90, ha="center", va="center", fontsize=10)
        ax.text(80, -t / 2, "respaldo", ha="center", va="center", fontsize=10)
        ax.text(t + POST / 2, p0 + POST / 2, "poste\n30x30", ha="center", va="center", fontsize=9, color="w")
        ax.text(95, 85, "piso", fontsize=12)
        dim(ax, (t, p0 + POST + 18), (t + POST_N(), p0 + POST + 18), f"{POST_N():g}", fs=9)
        ax.set_xlim(-10, 160); ax.set_ylim(-25, 120)
        ax.set_title("Esquina del piso vista desde arriba: muesca para el poste\n(la fresa redondea el fondo: igual queda aire alrededor del tubo)", fontsize=11)
        pdf.savefig(fig); plt.close(fig)
    print(out)


def POST_N():
    return 36.0


if __name__ == "__main__":
    main()
