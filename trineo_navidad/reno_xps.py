"""RENO EN VUELO de poliestireno extruido (XPS Foamular 250, 50 mm), segun el diseno del usuario
(reno_xps/Reno_XPS_201cm_con_LED.pdf, pagina 3: contorno 1:1 sobre la plancha 1220 x 2440).

Se toma el contorno vectorial tal cual (ya viene colocado en la plancha, girado 20 grados) y se corta con fresa
plana de 8 mm, por fuera, en 4 pasadas, con 6 puentes gruesos (30 x 10 mm). Cero: esquina de abajo a la izquierda
de la plancha (X 1220 a lo ancho, Y 2440 a lo largo), Z0 sobre la espuma.
El canal LED de la pagina 2 NO se mecaniza (el PDF pide confirmar antes el perfil).

Uso: python3 reno_xps.py [--fresa 8]
"""
import argparse, json, os, pickle
import fitz
from shapely.geometry import Polygon
import cad
import cad4 as C
import renos
from cad import N

HERE = cad.HERE; OUT = "reno_xps"; PDF = os.path.join(HERE, OUT, "Reno_XPS_201cm_con_LED.pdf")
PT = 25.4 / 72.0                   # mm por punto PDF
T = 50.0


def contorno():
    pg = fitz.open(PDF)[2]
    H = pg.rect.height * PT
    pts = []
    for it in pg.get_drawings()[0]["items"]:
        for q in it[1:]:
            p = (q.x * PT, H - q.y * PT)              # PDF: y hacia abajo -> maquina: Y hacia arriba
            if not pts or abs(p[0] - pts[-1][0]) + abs(p[1] - pts[-1][1]) > 1e-6: pts.append(p)
    g = Polygon(pts).buffer(0)
    return g, (pg.rect.width * PT, H)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--fresa", type=float, default=8.0)
    ap.add_argument("--rpm", type=int, default=18000); ap.add_argument("--avance", type=int, default=3000)
    ap.add_argument("--pasadas", type=int, default=4); a = ap.parse_args()
    d = a.fresa; r = d / 2
    g, (W, H) = contorno()
    assert abs(W - 1220) < 1 and abs(H - 2440) < 1, (W, H)
    cad.TAB_W, cad.TAB_H = 30.0, 10.0
    parts = [dict(name="RENO", kind="RENO", outer=Polygon(g.exterior), holes=[])]
    orig = C.tab_points
    C.tab_points = lambda p: renos.tab_points_renos(p) if p.get("kind") == "RENO" else orig(p)
    P = N.cut_params(d); P["travel_z"] = 15.0
    P.update(feed=a.avance, finish_feed=a.avance, plunge=min(1000, a.avance // 2), rpm=a.rpm,
             step=round((T + cad.THROUGH) / a.pasadas + 0.01, 2))
    tag = f"t{T:g}_plana{d:g}" + (f"_s{a.rpm // 1000}k" if a.rpm != 18000 else ""); name = f"RENO_XPS_vuelo_{tag}.nc"
    nc = C.build_nc(parts, P, T, f"RENO en vuelo XPS 50 fresa {d:g}")
    lines = nc.end().splitlines()
    i = next(k for k, l in enumerate(lines) if l.startswith("M3"))
    lines.insert(i + 1, "G1Z20.F60.")                       # 5 s en el aire: ver que gira
    os.makedirs(os.path.join(HERE, OUT), exist_ok=True)
    open(os.path.join(HERE, OUT, name), "w", newline="").write("\r\n".join(lines) + "\r\n")
    cad.write_dxf(os.path.join(HERE, OUT, "RENO_XPS.dxf"), parts[0]["outer"], [])
    pickle.dump(dict(pieces={}, sheets=[], probeta=[], secs={}, t=T, d=d, tip="plana", through=cad.THROUGH, prefix="RENO_XPS",
                     ncdir=OUT, extra={name: parts}, tag=tag, pocket_depth=0.0, line_depth=C.LINE_D, neon_d=cad.NEON_D,
                     nslots=0, tab_w=cad.TAB_W, tab_h=cad.TAB_H), open(os.path.join(HERE, OUT, f"_geom_{d:g}.pkl"), "wb"))
    if a.rpm != 18000: pickle.dump(pickle.load(open(os.path.join(HERE, OUT, f"_geom_{d:g}.pkl"), "rb")) | {"rpm": a.rpm},
                                   open(os.path.join(HERE, OUT, f"_geom_{d:g}.pkl"), "wb"))
    b = g.bounds
    print(json.dumps(dict(archivo=name, minutos=round(nc.minutes()), bounds=[round(v, 1) for v in b],
                          huella=[round(b[2] - b[0], 1), round(b[3] - b[1], 1)], area_m2=round(g.area / 1e6, 3),
                          puntos=len(g.exterior.coords), valido=g.is_valid)))


if __name__ == "__main__":
    main()
