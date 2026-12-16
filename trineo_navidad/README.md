# Trineo navideño, revisión 02 (primera etapa: el trineo, sin renos)

Se hizo a partir del PDF *Trineo_navideno_CNC_Revision_02.pdf*, en **terciado de 15 mm** (planchas de 2440 × 1220), con una **fresa plana de 8 mm** (la misma de las pruebas) y la **Weihong NK300**.

![lateral](img/lateral_encastres.png)
![modelo](img/modelo_3d.png)

## Estado
**Revisión CAD/CAM preliminar.** Antes de liberar los programas, el operador tiene que:
1. medir el **espesor real** del terciado y regenerar;
2. cortar la **probeta**;
3. aprobar las **simulaciones** en el NcStudio.

La estructura portante (bastidor y anclajes al carro) **no** está incluida y requiere su propio cálculo, como dice el PDF.

## Versión para la FRESA RECTA DE 1/2" (12.7 mm) (v8) — usar esta
Archivos `nc/trineo_plancha{1,2,3}_t15_plana12.7.nc` y `nc/trineo_probeta_t15_plana12.7.nc`.
- **Por qué:** se quebró la fresa de bola de 8 mm en un nudo. Esta es la única fresa que queda: recta, 2 filos, vástago de 1/2", con su pinza de 1/2".
- **Rigidez:** con unos 8 cm fuera es unas 13 veces más rígida que la de 8 mm con 10.3 cm fuera.
- **Separación entre piezas:** **31.5 mm** (antes 22), porque la fresa es más gruesa.
- **Canal del neón:** sale de **12.7 mm de ancho** × 7 mm de fondo, en una sola pasada. El neón de 6 × 12 queda con juego, así que se pega con silicona.
- **Esquinas interiores y dogbones:** radio **6.35 mm**.
- **Pasadas y avance:** pasadas de **2 mm**, avance **F2000**, acabado F1800, bajadas F600, S18000. La profundidad es **-15.3 mm** (0.3 mm en la mesa de sacrificio).
- **Tiempos estimados:** unos 106, 106 y 65 min.
- **Verificación:** 27 comprobaciones de CAD OK, y `verificar.py` da TODO OK (la fresa no entra en las piezas y todos los puentes sujetan).
- **Bordes de la plancha:** el centro de la fresa nunca sale de la plancha. En las piezas de 1200 mm el filo puede asomar unos milímetros por el canto, pero ahí corta aire.
- **Ajustes de la máquina:** Ignore Prog. F y S en **No**, y las perillas de avance y spindle en **100**. Al pasar por un nudo, baja la perilla de avance.
- **Colocar la fresa:** la parte que corta sale por el lado del collet que tiene la ranura (el que entra en la tuerca). Los canales no deben quedar dentro del collet, y debe sobresalir de la tuerca por lo menos 2.5 cm.

## Versión SUAVE para la fresa de bola muy salida (v7)
Archivos `nc/trineo_plancha{1,2,3}_t15_bola_suave8.nc`.
- **Para qué es:** la fresa de bola queda con unos **10 cm fuera de la tuerca** y no se puede meter más. Tan larga se dobla mucho.
- **Pasadas y avance:** pasadas de **1.5 mm** (antes 2), avance **F1500** (antes 2200), acabado F1300 y bajadas a F450.
- **Profundidad:** igual que la v6, hasta **-19.3 mm**.
- **Tiempo:** ~226 / 223 / 139 min por plancha.
- Para generarla: `python3 cad.py --punta bola --suave`.

## Versión para fresa de punta de BOLA de 8 mm (v6)
Archivos `nc/trineo_plancha{1,2,3}_t15_bola8.nc` y `trineo_probeta_t15_bola8.nc`.
- **Por qué cambia:** con la punta redonda, la pared solo sale recta a partir de un radio (4 mm) por encima de la punta. Por eso el corte baja hasta **-19.3 mm**: 15 mm del terciado + 4 mm del radio + 0.3 mm.
- **Mesa de sacrificio:** la fresa entra **4.3 mm** en ella, así que tiene que tener **al menos 8–10 mm** de espesor.
- **Igual que la v5:** las piezas, el canal del neón, los puentes y el orden de corte.
- **Tiempo:** ~123 / 122 / 74 min por plancha.
- **Montaje de la fresa:** su parte con filos mide unos 22 mm. Déjala asomar **unos 30 mm** de la pinza: tiene que bajar 19.3 mm. **No los 10 cm** con que estaba montada.
- Para generarla: `python3 cad.py --punta bola`, y después `python3 verificar.py`.

## Canal para neón LED (v5)
- **Qué se hace:** un canal de **8 mm de ancho × 7 mm de profundidad** en la **cara exterior** de cada lateral, para **neón flex LED de 6 × 12 mm y curvatura horizontal** (*top bend*).
  - Va a 15 mm del borde, con curvas de radio ≥ 30 mm, y deja ≥ 6 mm de madera hasta ranuras y calados.
  - Es **un tramo continuo de unos 6.2 m por lateral**: rodea cola, asiento, proa y patín.
  - Tiene **un agujero pasante de Ø10** para el cable, en la punta de la cola.
- **L02 se corta en espejo,** para que su canal también quede por fuera al montar.
- **Orden de corte:** el canal se hace **primero**, con la plancha entera, y después las ranuras, calados y contornos.
- **Qué comprar:**
  - Unos **13 m de neón flex 12 V** de 6 × 12 mm y curvatura horizontal (dos rollos de 5 m más uno extra, o un rollo de 15 m).
  - Su fuente de 12 V y tapas de los extremos.
  - Usa **12 V, no 220 V**: el de 12 V se corta cada pocos centímetros y es seguro.
- **Si el neón que compres mide otra cosa:** cambia `NEON_W`/`NEON_D` en `cad.py`, o dime la medida y lo regenero.

## Piezas (13 DXF a escala 1:1, en mm, en `dxf/`)
| Pieza | Cant. | Medida de corte | Notas |
|---|---|---|---|
| L01, L02 (laterales) | 2 | 1987 × 981 (dentro de la envolvente de 2000 × 1000) | Idénticas. Perfil del PDF con 6 calados y 8 ranuras |
| F, panel frontal | 1 | 1200 × 380 (cuerpo 1170) | Pestañas a 80 y 300 mm de la base |
| R, respaldo inclinado | 1 | 1200 × 370 | Pestañas a 95 y 275 mm del borde inferior |
| A, asiento | 1 | 1200 × 470 | Pestañas a 120 y 370 mm del borde trasero |
| C, cierre del asiento | 1 | 1200 × 235 | Pestañas a 60 y 175 mm del borde inferior |
| Piso | 1 | 1170 × **615** | Sin pestañas. Va atornillado al bastidor (ver el cambio 1) |
| T1–T3, travesaños | 3 | 1170 × 120 | Sin pestañas |
| E1–E3, escuadras | 3 | 180 × 180, con chaflanes de 30 mm | |

**Encastres**
- **Pestaña:** 60 × t; sale t por cada lado del cuerpo. En la raíz lleva alivios (dogbones) de r = 4.1, para que el cuerpo apoye al ras del lateral.
- **Ranura:** (60 + 0.2) × (t + 0.2), con dogbones de r = 4.1 en las 4 esquinas.
- **Holgura:** 0.2 mm, a confirmar con la probeta.
- **Medidas reales:** las trayectorias dejan 0.05 mm de seguridad por lado y la geometría lo compensa. Así la ranura sale realmente de 60.2 × 15.2 y la pestaña de 60.

## Mapa de ranuras final (X desde la cola, Z desde la base)
| Ranura | Pieza | X / Z (mm) | Eje | Ligamento mínimo a borde o calado |
|---|---|---|---|---|
| R1 | Respaldo | 493.5 / 638.0 | 108° | ≥ 30 |
| R2 | Respaldo | 437.9 / 809.2 | 108° | ≥ 30 |
| A1 | Asiento | 650.0 / 542.5 | 0° | ≥ 30 |
| A2 | Asiento | 900.0 / 542.5 | 0° | ≥ 30 |
| C1 | Cierre | 992.5 / 360.0 | 90° | ≥ 30 |
| C2 | Cierre | 992.5 / 475.0 | 90° | ≥ 30 |
| **F1** | Frontal | **1622.5** / 380.0 | 90° | 35.4 |
| **F2** | Frontal | **1622.5** / 600.0 | 90° | ≥ 35 |

Los valores exactos están en `resumen.json` (`comprobaciones`).

## Cambios respecto al PDF (justificados por la comprobación de geometría)
1. **Frontal reubicado de X = 1657.5 a X = 1622.5** (35 mm hacia la cola).
   - **Problema:** en 1657.5 el canto inferior del frontal y el extremo del piso salían por la muesca del perfil, entre el cuerpo y la voluta de proa. Además, F1 quedaba a 13.8 mm del borde, por debajo de los 30 mm que pide el PDF.
   - **Consecuencia:** el **piso pasa de 650 a 615 mm**.
   - Es lo que prevé el PDF: «reubicar el encastre si no se cumple».
2. **Travesaños y piso:** su largo se calcula como 1200 − 2t, el ancho interior. Con t = 15 da 1170.

## Comprobaciones (`cad.py`): 26 de 26 pasan
- Las 8 ranuras quedan dentro de la madera, con un **ligamento ≥ 30 mm** a borde y calados.
- **Vista lateral:** las secciones de respaldo, asiento, cierre, frontal y piso quedan dentro del perfil y **sin interferencias** entre sí. El ancho del piso coincide con el hueco entre el cierre y el frontal.
- La fresa de 8 mm **limpia las esquinas** de cada ranura y la raíz de cada pestaña, gracias a los dogbones.
- **Nesting:** margen de 10 mm en Y (con piezas de 1200 en una plancha de 1220 no hay más) y de 15 mm en X. La separación entre piezas es de **22 mm**: dos cortes de 8 mm más ~6 mm de madera, para que los puentes se agarren a algo. En la plancha 3 la separación es de 60 mm, para poder atornillar entre piezas.

## Nesting (pág. 10) y programas (`nc/`)
![nesting](img/nesting_trayectorias.png)

| Programa | Piezas | Tiempo aprox.* |
|---|---|---|
| `trineo_probeta_t15_plana8.nc` | Probeta (hacer **primero**, en un retal ≥ 470 × 140 mm) | ~11 min |
| `trineo_plancha1_t15_plana8.nc` | L01, F, E1–E3 | ~85 min |
| `trineo_plancha2_t15_plana8.nc` | L02, C, T1 | ~85 min |
| `trineo_plancha3_t15_plana8.nc` | Piso, R, A, T2, T3 | ~58 min |

\* Cuenta el corte y los movimientos rápidos, sin las aceleraciones. En la máquina tardará algo más.

**Programa de cada plancha**
- **Orden:** primero las **ranuras** (vaciadas enteras) y los **calados** (recortados con 2 puentes). Después los **contornos exteriores**, de las piezas pequeñas a las grandes.
- **Puentes** de 10 × 3 mm: 8 en cada lateral, 6 en cada panel, travesaño y el piso, y 3 en cada escuadra. Nunca caen sobre las pestañas.
- **Pasadas:** de 2 mm, con entrada en rampa 1:10, hasta **Z -15.3**, que pasa 0.3 mm a la mesa de sacrificio.
- **Formato:** el mismo de los .nc que ya funcionan en esta máquina: `G90G21`, `G0Z25.`, `M3S18000` … `M5`, `G0X0Y0`, `M2`.
- **Orientación (v3):** la NK300 de este taller tiene unos **1350 mm de recorrido en X**; el eje largo es Y. Por eso la plancha va **a lo largo de Y**: en el NC ocupa **X 0…1220 e Y 0…2440**. La v2, con la plancha a lo largo de X, se paraba al llegar a X de máquina 1350.
- **Cero:** **X0 Y0 en la esquina inferior izquierda de la plancha**, mirada en la máquina, y Z0 en la cara superior.
- **Límites:** desde el cero, la máquina necesita **1215 mm libres en X y 2430 en Y**.
- **NcStudio:** pon **«Ignore Prog. F» y «Ignore Prog. S» en No**. Si no, el control ignora los F y S del programa y usa su «Feedrate» (25000 mm/min en la foto del taller).

**Parámetros:** S18000, F2200 en XY, F650 en rampas y bajadas, Z de seguridad 25 y **Z de traslado 15** (en la v4 subió de 5 a 15).

**Lección de la primera plancha 1:** el NcStudio tenía **Ignore Prog. F = Yes** (Feedrate 25000 × 40 % = 10000 mm/min) e **Ignore Prog. S = Yes** (18000 × 70 % = 12600 rpm).
- **Carga por diente:** 10000 / (12600 × 2) ≈ **0.40 mm**, frente a los **0.06** previstos, casi 7 veces más.
- **Consecuencias:** fuerzas enormes, la plancha se movió, una pasada en rápido rayó la madera y la fresa se quebró.
- **Antes de cortar:** Ignore Prog. F/S en **No**, overrides al **100 %**, y la plancha **plana y atornillada**.

**Probeta**
- Una placa de 330 × 110 con 4 ranuras de holgura 0.1 / 0.2 / 0.3 / 0.4 mm, marcadas con 1 a 4 muescas encima.
- Un taco con una pestaña de 60 × t.
- **Elige la holgura con la que la pestaña entra firme sin forzar** y regenera con `--holgura`.

## Antes de cortar (lo que pide el PDF y lo que no se puede inventar)
1. **Mide el espesor real** del terciado y regenera los programas:
   ```
   python3 cad.py --t 15.4 --holgura 0.2
   python3 verificar.py
   python3 vistas.py
   ```
2. **Fresa:**
   - El largo del filo debe ser **mayor que 15.5 mm**, porque baja hasta -15.3.
   - El diámetro de corte debe ser como máximo 8 mm. Si mide más, no uses estos programas.
3. **Sujeción:**
   - Las piezas quedan a 10 mm del borde, así que no hay sitio para bridas.
   - Usa **vacío**, o tornillos en las zonas libres de la plancha (ver la imagen de nesting), lejos de las trayectorias.
   - Pon **mesa de sacrificio**.
4. **Límites de la máquina:** la plancha va en la esquina de la mesa más cercana al home, con X0 Y0 en su esquina inferior izquierda. Comprueba en el NcStudio, en la pestaña *Graph* o en la simulación, que no aparece «fuera de rango».
5. **Orden:** primero la **probeta**, después las planchas.
6. **Arranque:** Feed y Spindle Override al 100 %, y el husillo encendido.
7. **Al terminar cada plancha:** corta los puentes, lija y presenta en seco.

## Verificación de los NC (`verificar.py`): sin problemas
- **No hay cortes de más:** en ningún movimiento la fresa entra en la madera de ninguna pieza. Es una comprobación exacta, con el radio real.
- **Movimientos rápidos:** ningún G0 en XY por debajo de Z1.
- **Límites:** todo queda dentro de la plancha.
- **Profundidad:** la Z mínima es -15.3.
- **Ranuras y calados:** las 14 de cada lateral quedan vaciadas o recortadas a fondo.
- **Puentes:** cada contorno queda cortado a fondo salvo exactamente en sus puentes, y **cada puente atraviesa el corte y se une a madera del otro lado**. Esto se comprueba con una simulación por píxeles, y no hay ningún puente sobre las pestañas de encastre.

## Revisión independiente (y lo que se corrigió)
Tres revisores con verificación adversarial encontraron fallos y se corrigieron:
- **Puentes desplazados:** caían unos 385 mm fuera de su sitio y algunos encima de pestañas.
- **Separación de 12 mm:** era menor que dos cortes, y había puentes que no sujetaban nada.
- **Holgura:** el margen de seguridad de las trayectorias se comía la holgura de los encastres.
- **Probeta:** los alivios del taco estaban mal colocados.
- **Ancho de los paneles:** ahora se calcula siempre como 1200 − 2t.

El verificador nuevo detecta el problema de los puentes: con la separación vieja marca puentes que no sujetan.

## Archivos
| Archivo | Qué hace |
|---|---|
| `cad.py` | Geometría, comprobaciones, nesting, CAM y DXF. Uso: `--t`, `--holgura`, `--fresa` |
| `verificar.py` | Verificador independiente de los NC |
| `vistas.py` | Imágenes y modelo 3D (`modelo_3d.stl`, ensamblado simplificado) |
| `lateral_ref.png` | Perfil del PDF, imagen de 2000 × 1000 mm, la misma de la pág. 6 |
| `resumen.json` | Comprobaciones, nesting y programas |

**Seguridad:** el PDF advierte que no hay que usar el trineo para transportar personas sobre un carro en movimiento sin revisión estructural. El terciado de 15 mm y sus encastres no certifican capacidad de carga.
