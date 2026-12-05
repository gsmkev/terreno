# Terreno: conjunto de monoambientes económicos (calle Ayoreos, Lambaré)

Generador paramétrico de planos. Los datos del lote, de la normativa y de la unidad están en
`lambare.json`. Para regenerar todo:

```bash
pip install ezdxf matplotlib shapely openpyxl
sudo apt-get install openscad xvfb      # para las vistas 3D
python3 planos.py lambare.json
```

## Propuesta
- **22 monoambientes de 32 m²:** 11 en planta baja, en dos filas enfrentadas (A y B) sobre un pasillo común
  de 3,54 m, y 11 independientes en planta alta, con los baños y cocinas alineados. A la planta alta se llega
  por 2 escaleras comunes y pasarelas (la losa volada de 1 m hace de alero hasta que se usa como pasarela).
- **Se construye por lotes de 5 unidades** (`conjunto.unidades_por_lote` en `lambare.json`): planta baja de la
  fila A, planta baja de la fila B, planta alta de la fila A, planta alta de la fila B y un último lote con las
  2 unidades restantes. Cada lote incluye las obras comunes que necesita.

## Archivos en `salida/`
| Archivo | Contenido |
|---|---|
| `unidad.pdf` / `.png` / `.dxf` | Planta tipo amoblada y acotada |
| `implantacion.pdf` / `.png` / `.dxf` | Conjunto en el lote: nivel planta baja y nivel planta alta |
| `corte.pdf` / `.png` | Corte transversal por el pasillo |
| `unidad_3d_entrega.png` | Unidad como se entrega (sin amoblar), en 3D |
| `unidad_3d_a.png`, `unidad_3d_b.png` | Ejemplo de amoblamiento del inquilino (no incluido), en 3D |
| `conjunto_etapa1_3d.png`, `conjunto_etapa2_3d.png`, `conjunto_pasillo_3d.png` | Vistas del conjunto |
| `unidad.scad`, `conjunto.scad` | Modelos para abrir y girar en OpenSCAD |
| `instalacion_electrica.pdf` / `.png` | Circuitos C1–C5, tablero, bocas, caños de reserva y aire acondicionado |
| `instalacion_sanitaria.pdf` / `.png` | Agua fría y caliente, desagües, ductos S1/S2, cámaras exteriores |
| `propuesta_comercial.pdf` | **Propuesta comercial completa en un solo PDF** (planos, 3D, entrega, lotes, inversión) |
| `lotes.png` | Plan de expansión: cada unidad con el color de su lote |
| `presupuesto.md` / `.xlsx` | Cómputo y presupuesto por unidad (PB y PA), por rubros, y obras comunes |
| `resumen.md` | Verificación normativa, superficies y cómputo aproximado |

## Instalaciones pensadas para el mantenimiento
- **Dos ductos técnicos en la fachada** (S1 del baño y S2 de la cocina), con puertas de chapa que se
  abren desde el pasillo o la pasarela. Pasan por ellos la columna cloacal, la ventilación, el agua,
  la acometida eléctrica y la cañería del aire acondicionado. Se repara sin romper ni entrar a la unidad.
- Los ductos están alineados de la fundación al techo. Así, cuando se construye la planta alta los caños de la planta alta se
  conectan a lo que ya se dejó preparado (pases en la losa).
- **Cinco circuitos separados** con su protección, diferencial, puesta a tierra, y caños vacíos de reserva
  para un 2.º aire acondicionado y para datos/TV.
- **Aire acondicionado ya preparado:** circuito propio de 4 mm², camisa en S1 para la cañería de cobre
  y caño de condensado. La condensadora va en el techo.
- Cada unidad tiene su **propia cámara de inspección y su interceptor de grasa**: si se tapa una, no
  afecta a las demás. Tanque, medidor ANDE y medidor ESSAP también son individuales.

## Presupuesto
`presupuesto.py` saca las cantidades de la geometría (m² de muro, metros de cable según el recorrido del
plano, metros de caño) y las multiplica por los precios de `precios_py.json`. Para actualizar, se cambian
los precios ahí y se vuelve a ejecutar `planos.py`. Los precios marcados `"estimado": true` no tienen
fuente publicada: hay que pedir cotización.

Los `.dxf` se abren en LibreCAD, QCAD, AutoCAD o FreeCAD.

## Supuestos que hay que verificar
- **Forma del lote:** las medidas del aviso (15,50 / 45,90 / 14,75 / 48,60) con 648 m² no cierran como
  rectángulo (darían unos 714 m²). Se modeló un lote sesgado. Hay que cargar las coordenadas del
  **plano de mensura** en `lote.vertices`.
- **Normativa:** el 25 % de área libre y el 50 % de ese mínimo como área recreativa salen de la
  Ley 3966/10, art. 261. El mínimo de 32 m² por unidad, el retiro frontal de 3 m y lo demás son
  supuestos: Lambaré los regula en la Ord. 10/2011 (modificada por 6/2016 y 17/2016), que no se pudo leer.
  Antes de diseñar en firme hay que pedir a la Municipalidad el **certificado de parámetros urbanísticos**
  del lote, que indica retiros, FOS, FOT, altura, estacionamiento y superficie mínima.
- La estructura (fundaciones y columnas para dos plantas, losa con voladizo) debe calcularla un
  ingeniero o arquitecto matriculado.
