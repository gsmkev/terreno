# Terreno: planos de casas monoambiente económicas

Generador paramétrico de planos. Edita las medidas en `casas.json` y ejecuta:

```bash
pip install ezdxf matplotlib          # una vez
sudo apt-get install openscad xvfb    # opcional, para el modelo 3D
python3 planos.py
```

Archivos que se generan en `salida/`:

| Archivo | Para qué |
|---|---|
| `planta.pdf` / `.png` | Planta acotada de una casa, para imprimir |
| `planta.dxf` | La misma planta en CAD (LibreCAD, AutoCAD, QCAD, FreeCAD) |
| `implantacion.pdf` / `.png` / `.dxf` | Ubicación de N casas en el lote, con retiros |
| `casa.scad` / `conjunto.scad` | Modelo 3D en OpenSCAD |
| `resumen.md` | Superficies y cómputo aproximado (muros, ladrillos, techo) |

Para generar las vistas 3D en PNG:

```bash
cd salida
xvfb-run -a openscad -o casa_3d.png --imgsize=1200,900 --camera=2.5,3,1,55,0,35,22 casa.scad
xvfb-run -a openscad -o conjunto_3d.png --imgsize=1200,900 --autocenter --viewall conjunto.scad
```

Es un anteproyecto. Hay que verificar los retiros y el FOS con la municipalidad, y la
estructura con un profesional matriculado.
