# Trineo navideño GRANDE con dibujo tallado (modelo 2)

Hecho a partir de la imagen `lateral_ref2.png` (la que eligió el cliente), para **fresa recta de 1/2" (12.7 mm)**, terciado de **15 mm** y la **Weihong NK300**.

![lateral tallado](img2/L01_tallado.png)
![tamano](img2/tamano_trineo_grande.png)
![paneles](img2/lateral_paneles.png)
![frontal tallado](img2/F_tallado.png)
![respaldo tallado](img2/R_tallado.png)

## Qué cambia respecto del trineo anterior
- **Más grande:** cada lateral mide **1929 × 1192 mm**, casi todo el alto de la plancha (1220). Si se llevara a 2.4 m de largo, el dibujo quedaría deformado; por eso se mantienen las proporciones de la imagen.
- **Dibujo tallado:**
  - El **fondo** (lo rojo y verde de la imagen) se rebaja **4 mm**, en 2 pasadas de 2 mm.
  - El **marco dorado y las figuras** quedan a la altura de la cara: Santa con su trineo, los renos, regalos, árboles, copos, estrellas, bastones, moño, bola y acebo.
  - La fresa de 12.7 mm solo entra donde cabe. Los detalles más finos que eso quedan en relieve, sin tallar.
  - Alrededor de cada ranura queda una isla sin rebajar, para que la pestaña quede al ras de la cara.
- **Frontal (F) y respaldo (R) tallados:** copo de nieve al centro y 4 volutas en las esquinas, dentro de un marco de 30 mm; fondo rebajado 4 mm. La cara tallada va hacia afuera.
- **Patín con aberturas** (5 por lateral), igual que en la imagen.
- **Canal del neón** de 12.7 × 7 mm, a 15 mm del borde, por el marco dorado.
- **Estructura interior nueva para este perfil:**
  - Piso arriba del patín (cara superior a 230 mm).
  - Cierre vertical en X = 800.
  - Asiento a 520–535 mm.
  - Respaldo inclinado a 100°.
  - Frontal en X = 1580.
  - Paneles de 1180 mm de largo (ancho exterior del trineo), unidos con pestañas de 60 × 15 en ranuras con holgura de 0.2 mm.
- **L02 se corta en espejo.** Así el dibujo y el neón quedan por fuera en los dos lados, y Santa va hacia la proa en ambos.

## Archivos (`nc2/`)
| Archivo | Piezas | Tiempo aprox. |
|---|---|---|
| `GRANDE_probeta_t15_plana12.7.nc` | probeta de holguras | corto |
| `GRANDE_plancha1_t15_plana12.7.nc` | L01, F, E1–E3 | ~265 min |
| `GRANDE_plancha2_t15_plana12.7.nc` | L02, C, T1 | ~215 min |
| `GRANDE_plancha3_t15_plana12.7.nc` | Piso, T2, T3, A, R | ~127 min |

En cada plancha:
- La plancha va a lo largo de Y.
- X0 Y0 está en la esquina inferior izquierda.
- Z0 está arriba de la madera.
- Debajo va un MDF de sacrificio.

Orden de corte: canal del neón, fondo tallado, ranuras y aberturas, y al final los contornos con puentes.

## Verificación
- `python3 cad2.py`: 37 comprobaciones de geometría, todas OK:
  - ranuras con 30 mm o más de madera hasta el borde o las aberturas;
  - paneles dentro del perfil y sin chocar entre sí;
  - fondo rebajado lejos de ranuras, canal y aberturas.
- `python3 verificar.py nc2/_geom.pkl`: TODO OK. Revisa que:
  - la fresa nunca entre en la madera, salvo donde corresponde (fondo a -4, canal a -7);
  - el fondo quede rebajado en el 99.9 % de lo que la fresa alcanza;
  - todas las ranuras y aberturas queden limpias;
  - todos los puentes sujeten.
- `python3 vistas2.py`: genera las imágenes en `img2/`.

## Para pintarlo como la imagen
1. Lija las caras.
2. Pinta el fondo rebajado de rojo o verde.
3. Pasa pintura dorada con rodillo **solo por la cara** (el relieve): el rodillo no llega al fondo y las figuras quedan doradas.
4. Pinta los detalles a pincel.
