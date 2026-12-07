# Casita de ladrillo para perro

Casita de exterior hecha con ladrillo común y cemento, con materiales que se consiguen en Paraguay. Es anti lluvia y anti calor, y se lava con manguera.

- Interior terminado: 115 × 115 cm, con 90 cm de alto libre.
- Cimiento: hormigón ciclópeo.
- Muros: ladrillo de 12 cm con revoque hidrófugo.
- Techo: losa de H°A° de 8 cm con aleros, viga de encadenado y membrana blanca.
- Piso: alisado, con caída hacia una rejilla y un caño de desagüe.

```
python3 casita.py            # usa casita.json y precios.json
```

En `salida/` se generan:

- `casita_perro_guia.pdf`: la guía completa, con planos, materiales, presupuesto, mano de obra, calendario, paso a paso y mantenimiento.
- `planos.png`: planta, corte y vista de frente, con cotas.
- `paso1..7.png`, `casita_frente/fondo/corte.png`: el modelo 3D (OpenSCAD).
- `casita.scad`: el modelo, que se puede abrir y cambiar.
- `presupuesto_casita.xlsx`: el presupuesto en planilla.

Las medidas están expresadas en ladrillos e hiladas, en `casita.json`.

Los precios están en `precios.json`. Cada precio lleva su fuente o la marca `estimado`, que indica que hay que confirmarlo en la barraca.
