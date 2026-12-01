# Trineo: prueba de un costado (Weihong NK300, fresa plana de 8 mm)

Se corta **de lado a lado** uno de los costados del trineo de la plantilla láser (vk.com/progekt_r), en una tabla de **12 mm**.

![costado](img/trineo_costado_600mm_plana8.png)

## Programas
**Fresa de punta de bola** de 8 mm (la de la última foto): `nc/trineo_costado_600mm_bola8.nc`, unos 51 minutos. Como la punta es redonda, el corte baja **hasta -16.3 mm**, un radio más que el espesor. Así la pared sale recta hasta la cara de abajo. Hace falta una **mesa de sacrificio de al menos 6 mm**: la fresa entra 4.3 mm en ella.

**Fresa plana** de 8 mm: `nc/trineo_costado_600mm_plana8.nc`. Datos:

`nc/trineo_costado_600mm_plana8.nc`. Es un solo programa, con una sola fresa, y tarda unos 38 minutos. Ese tiempo no cuenta las aceleraciones: en la máquina será algo mayor.

| | |
|---|---|
| **Pieza** | 465 × 600 mm (60 cm de alto). |
| **Cero** | **X0 Y0 = centro del rectángulo que ocupa la pieza.** El programa va de X -233 a 233 y de Y -300 a 300. Z0 = cara superior de la tabla. |
| **Fresa** | Plana de 8 mm, 2 filos, caña de 8 mm en pinza de 8 mm. **El largo de los filos tiene que superar los 12.3 mm.** |
| **Material** | Tabla de 12 mm. Debajo va una tabla de sacrificio: el corte pasa 0.3 mm. |
| **Husillo y avances** | S18000, F2200 en XY y F650 en rampas. |
| **Pasadas** | 2 mm por pasada: 7 pasadas hasta -12.3. Entrada en rampa 1:10. |

## Orden de corte
1. **Agujeros de la filigrana.**
   - Los pequeños (menos de 25 cm²) se vacían enteros, así no queda ningún trozo suelto.
   - Los grandes se contornean por dentro y llevan **2 puentes** de 10 mm de ancho y 3 mm de alto.
2. **Contorno exterior**, por fuera, con **8 puentes** de 10 × 3 mm.

## Lo que no sale con la fresa de 8 mm
De los 55 agujeros, **21 quedan sin cortar** (en rojo en la imagen): son las ranuras de encastre y la filigrana más fina, más estrechas que la fresa. Los rincones de los demás agujeros quedan redondeados con radio 4 mm. Con una fresa de 3–4 mm saldría casi todo.

Al terminar, corta los puentes con un cúter o una sierra de calar y lija.

## Verificación
`verificar.py` comprueba:
- **Formato:** el mismo que los `.nc` que ya funcionan en la máquina.
- **Desplazamientos rápidos:** ningún `G0` en XY por debajo de Z1.
- **Cortes de más:** de forma exacta, que con Z bajo 0 la fresa nunca entra en la madera que debe quedar.
- **Profundidad:** la Z mínima es -12.3.
- **Límites:** todo queda dentro de la plancha.
- **Puentes:** que existan.

**Resultado:** 0 problemas.

Encontró y se corrigieron dos fallos del generador:
- Un regreso en línea recta que cruzaba la madera, de hasta 3 mm.
- Aproximaciones de 0.02 mm.

Uso: `python3 trineo.py IMAGEN --alto 600 --fresa 8`, `python3 verificar.py nc/ARCHIVO.nc --fresa 8` y `python3 vista.py ARCHIVO.nc 8`. La imagen de la plantilla no está en el repositorio.
