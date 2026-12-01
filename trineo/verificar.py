"""Verificador independiente del NC del costado del trineo (fresa plana, corte pasante).
- Formato como los .nc que funcionan (compacto, G90G21, M3S, final M5/G0X0Y0/M2), ASCII, CRLF.
- Ningun G0 en XY por debajo de Z1; ninguna bajada en G0 hacia la madera.
- Exacto: con Z<0 la fresa (radio r) nunca entra en la madera que debe quedar (pieza menos agujeros).
- Z minima = -(espesor + 0.3); todo dentro de la plancha 1200 x 1200 centrada en el cero.
- Puentes: el contorno exterior sube en los puentes en las ultimas pasadas.
Uso: python3 verificar.py nc/ARCHIVO.nc --fresa 8
"""
import argparse, os, re, pickle
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
from shapely.prepared import prep
import trineo as T

ap = argparse.ArgumentParser(); ap.add_argument("nc"); ap.add_argument("--fresa", type=float, required=True)
ap.add_argument("--punta", choices=["plana", "bola"], default="plana"); a = ap.parse_args()
if a.punta == "bola": T.THROUGH = a.fresa / 2 + 0.3
# una fresa de bola es un subconjunto de la plana del mismo diametro: si la plana no corta madera, la bola tampoco
outer, holes = pickle.load(open(a.nc.replace(".nc", ".geom.pkl"), "rb"))
mat = T.material(outer, holes)
r = a.fresa / 2; TOL = 0.02
raw = open(a.nc, "rb").read(); issues = []
if not raw.isascii(): issues.append("no ASCII")
txt = raw.decode()
if "\n" in txt.replace("\r\n", ""): issues.append("no CRLF")
L = [l for l in txt.split("\r\n") if l]
if L[:3] != ["G90G21", "G0Z25.", "M3S18000"] or L[-4:] != ["G0Z25.", "M5", "G0X0Y0", "M2"]: issues.append(f"cabecera/final {L[:3]} {L[-4:]}")
if re.search(r"(%|T\d|M0?0(?!\d)|M0?6(?!\d)|G43|G49|G28|G53|M71|M73|\(| )", "\n".join(L)): issues.append("codigo o caracter no permitido")
p = {"X": None, "Y": None, "Z": None}; g = None; moves = []
for l in L:
    m = re.match(r"G([01])(?!\d)", l)
    if m: g = m.group(1)
    new = dict(p)
    for k in "XYZ":
        mm = re.search(k + r"(-?[\d.]+)", l)
        if mm: new[k] = float(mm.group(1))
    if new != p:
        if p["Z"] is None and new["X"] is not None and p["X"] is None and new["Z"] is None: issues.append("XY sin Z")
        if None not in p.values(): moves.append((g, (p["X"], p["Y"], p["Z"]), (new["X"], new["Y"], new["Z"])))
        p = new
pm = prep(mat); sheet = box(-600, -600, 600, 600)
zmin = 0; worst = 0; ncut = 0
for g, A, B in moves:
    zmin = min(zmin, B[2])
    if g == "0":
        if (A[0], A[1]) != (B[0], B[1]) and min(A[2], B[2]) < 1: issues.append(f"G0 bajo {A}->{B}")
        if B[2] < A[2] and B[2] < 1: issues.append(f"G0 bajando {A}->{B}")
        continue
    if min(A[2], B[2]) >= 0: continue
    ncut += 1
    seg = LineString([A[:2], B[:2]]) if (A[0], A[1]) != (B[0], B[1]) else Point(A[:2])
    if not sheet.buffer(-r).covers(seg): issues.append(f"fuera de la plancha {A}->{B}")
    if pm.intersects(seg.buffer(r - TOL, 8)):
        pen = r - mat.distance(seg); worst = max(worst, pen); issues.append(f"corta madera {pen:.3f} mm {A}->{B}")
if abs(zmin + T.THICK + T.THROUGH) > 1e-6: issues.append(f"Z minima {zmin}")
if a.punta == "bola":
    # la bola tiene que llegar con todo su ancho a la cara de abajo: punta <= -(THICK + r)
    if zmin > -(T.THICK + a.fresa / 2) + 1e-6: issues.append("la bola no atraviesa con todo su ancho")
# puentes: en el contorno exterior, a Z final, hay tramos que suben a -THICK+TAB_H
ztab = -T.THICK + T.TAB_H
lifts = sum(1 for g, A, B in moves if g == "1" and abs(A[2] - (-T.THICK - T.THROUGH)) < 1e-6 and abs(B[2] - ztab) < 1e-6)
print(f"{os.path.basename(a.nc)}: {len(moves)} movimientos, {ncut} cortando, Z minima {zmin:g}, subidas a puente en la ultima pasada {lifts}, problemas {len(issues)}")
for i in issues[:8]: print("   ", i)
print("TODO OK" if not issues and lifts >= 8 else "HAY PROBLEMAS")
