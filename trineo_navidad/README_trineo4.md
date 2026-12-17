# Trineo navideño (modelo 4): diseño del cliente a plancha completa

Hecho a partir de `lateral_ref3.png`, la imagen que eligió el cliente. Usa **fresa recta de 1/2" (12.7 mm)**, terciado de **15 mm** y la máquina **Weihong NK300**.

![lateral](img4/L01_lateral.png)
![tamaño](img4/tamano.png)

## Qué tiene
- **El lateral ocupa la plancha completa:** 2390 × 1170 mm. La pieza queda a 25 mm del borde, y el corte de la fresa a más de 12 mm. Queda **1 cm libre en todo el borde** de la plancha para clavos o tornillos.
- **Dibujo solo de líneas**, talladas a 3 mm en 2 pasadas de 1.5 mm:
  - curva de atrás;
  - onda grande;
  - curva en S;
  - estrella de 8 rayos;
  - líneas de los soportes del patín.
- **Canal del LED** (12.7 × 7 mm) donde la imagen tiene las líneas brillantes: voluta de atrás, voluta de adelante y patín. Al inicio de cada tramo hay un agujero de 10 mm para el cable.
- **Única abertura pasante:** la ventana del patín, con esquinas redondeadas.
- **Las 5 rayitas de la imagen son las ranuras del piso.** El piso lleva 5 pestañas por lado.
- **Frontal (300 mm) y respaldo (480 mm)** van entre los laterales, apoyados en el piso, con 4 escuadras por dentro. Se fijan con cola y tornillos y no se ven desde afuera.
- **Ancho del trineo:** 1150 mm.

## Archivos (`nc4/`)
| Archivo | Piezas | Tiempo aprox. |
|---|---|---|
| `TRINEO4_plancha1_t15_plana12.7.nc` | lateral L01 | ~87 min |
| `TRINEO4_plancha2_t15_plana12.7.nc` | lateral L02 (en espejo) | ~87 min |
| `TRINEO4_plancha3_t15_plana12.7.nc` | piso, respaldo, frontal, 4 escuadras | ~60 min |
| `TRINEO4_probeta_t15_plana12.7.nc` | probeta de holguras (opcional) | corto |

En cada plancha:
- X0 Y0 va en la esquina inferior izquierda **exacta** de la tabla.
- Z0 va arriba de la madera, lejos de clavos.
- Debajo va un MDF de sacrificio.

Orden de corte: canal del LED, líneas del dibujo, ranuras y agujeros, ventana del patín y al final los contornos con puentes.

## Verificación
- `python3 cad4.py`: 17 comprobaciones de geometría OK:
  - líneas separadas al menos 24 mm entre ejes;
  - líneas a 25 mm o más del borde;
  - ranuras con 30 mm o más de madera.
- `python3 verificar.py nc4/_geom.pkl`: TODO OK. Revisa que:
  - la fresa no corte donde no corresponde;
  - las líneas y el canal lleguen a su fondo;
  - los puentes sujeten.
- El filo de la fresa queda a 12.2 mm o más del borde de la plancha.
