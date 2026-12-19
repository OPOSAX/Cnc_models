"""Plancha 3 del trineo 4 (piso con muescas para el marco de fierro + respaldo, frontal, escuadras)
para una FRESA PLANA DE 8 mm LARGA (filo ~110 mm, mucho voladizo): avances y pasadas suaves.
Escribe solo en nc4_fresa8/ (no toca los archivos de 12.7).
Uso: python3 p3_fresa8.py   y luego   python3 verificar.py nc4_fresa8/_geom.pkl
"""
import os, pickle
import cad
import cad4 as C
from cad import N

D = 8.0
OUT = "nc4_fresa8"


def main():
    cad.GAP = round(2 * (D + C.EXTRA) + 6.0, 1)
    cad.NEON_W = D
    cad.MARGIN = cad.MARGIN_X = C.MRG
    t, c, r = 15.0, 0.2, D / 2
    P = N.cut_params(D); P["travel_z"] = 15.0
    # fresa larga y delgada: poco avance y pasadas bajas para que no flecte ni se quiebre
    P.update(feed=1200, finish_feed=1000, plunge=400, step=1.5)
    pieces, S, _ = C.all_pieces(t, c, r)
    chk, secs = C.checks(pieces, S, t, c, r)
    bad = [x for x in chk if not x["ok"]]
    print("comprobaciones:", len(chk), "fallan:", len(bad))
    for x in bad: print("  FALLA", x)
    P3m = dict(pieces, Piso=C.piso_marco(S, t, r))
    sh3m = C.nest(P3m)[0][2]
    os.makedirs(os.path.join(C.HERE, OUT), exist_ok=True)
    tag = f"t{t:g}_plana{D:g}"
    name = f"{C.PREFIX}_plancha3_marcofierro_{tag}.nc"
    nc = C.build_nc(sh3m, P, t, f"{C.PREFIX} plancha 3 (marco de fierro) fresa {D:g}")
    txt = nc.end()
    # 5 s en el aire tras encender el husillo (deja ver que gira antes de bajar)
    lines = txt.splitlines()
    i = next(k for k, l in enumerate(lines) if l.startswith("M3"))
    lines.insert(i + 1, "G1Z20.F60.")
    open(os.path.join(C.HERE, OUT, name), "w", newline="").write("\r\n".join(lines) + "\r\n")
    print(f"{name}: {len(nc.lines)} lineas, ~{nc.minutes():.0f} min (+5 s), piezas {[q['name'] for q in sh3m]}")
    pr = cad.probeta(t, r, P)
    open(os.path.join(C.HERE, OUT, f"{C.PREFIX}_probeta_{tag}.nc"), "w", newline="").write(C.build_nc(pr, P, t, "probeta").end())
    pickle.dump(dict(pieces=pieces, sheets=[], probeta=pr, secs=secs, t=t, d=D, tip="plana", through=cad.THROUGH,
                     prefix=C.PREFIX, ncdir=OUT, extra={name: sh3m}, tag=tag, pocket_depth=0.0,
                     line_depth=C.LINE_D, neon_d=cad.NEON_D, nslots=5),
                open(os.path.join(C.HERE, OUT, "_geom.pkl"), "wb"))


if __name__ == "__main__":
    main()


def misma_tabla():
    """Misma ubicacion de piezas que el archivo de 12.7 (para la tabla ya empezada), sin escuadras E1-E4."""
    G = pickle.load(open(os.path.join(C.HERE, "nc4", "_geom.pkl"), "rb"))
    sh = sorted([p for p in list(G["extra"].values())[0] if not p["name"].startswith("E")], key=lambda q: -q["outer"].area)   # piso primero
    t, r = 15.0, D / 2
    cad.GAP = round(2 * (D + C.EXTRA) + 6.0, 1); cad.MARGIN = cad.MARGIN_X = C.MRG
    P = N.cut_params(D); P["travel_z"] = 15.0
    P.update(feed=1200, finish_feed=1000, plunge=400, step=1.5)
    name = f"{C.PREFIX}_plancha3_marcofierro_MISMATABLA_sin_escuadras_t15_plana{D:g}.nc"
    nc = C.build_nc(sh, P, t, f"{C.PREFIX} plancha 3 misma tabla sin escuadras fresa {D:g} (piso primero)", keep_order=True)
    lines = nc.end().splitlines()
    i = next(k for k, l in enumerate(lines) if l.startswith("M3"))
    lines.insert(i + 1, "G1Z20.F60.")
    open(os.path.join(C.HERE, OUT, name), "w", newline="").write("\r\n".join(lines) + "\r\n")
    print(f"{name}: ~{nc.minutes():.0f} min, piezas {[q['name'] for q in sh]}")
    pk = os.path.join(C.HERE, OUT, "_geom.pkl"); g = pickle.load(open(pk, "rb")); g["extra"][name] = sh
    pickle.dump(g, open(pk, "wb"))


if __name__ == "__main__":
    misma_tabla()
