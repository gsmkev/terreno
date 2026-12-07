# Casita de ladrillo para perro

Casita de exterior con base de ladrillo común, muros de ladrillo hueco y techo de chapa con aislante, con materiales que se consiguen en Paraguay. Es anti lluvia y anti calor, y se lava con manguera.

- Interior terminado: 115 × 115 cm, con 91 cm de alto libre adelante y 75 cm atrás.
- Cimiento: hormigón ciclópeo.
- Muros: 4 hiladas de ladrillo común y encima ladrillo hueco de 12 × 18 × 24 cm, con revoque hidrófugo.
- Techo: chapa trapezoidal blanca con 13 % de pendiente sobre correas de perfil C, con telgopor debajo y cámara de aire ventilada, apoyada en una viga de encadenado.
- Piso: alisado, con caída hacia una rejilla y un caño de desagüe.

```
python3 casita.py            # usa casita.json y precios.json
```

En `salida/` se generan:

- `casita_perro_guia.pdf`: la guía completa, con planos, materiales, presupuesto, mano de obra, calendario, paso a paso y mantenimiento.
- `planos.png`: planta, corte y vista de frente, con cotas.
- `paso1..8.png`, `casita_frente/fondo/corte.png`: el modelo 3D (OpenSCAD).
- `casita.scad`: el modelo, que se puede abrir y cambiar.
- `presupuesto_casita.xlsx`: el presupuesto en planilla.

Las medidas están expresadas en ladrillos e hiladas, en `casita.json`.

Los precios están en `precios.json`. Cada precio lleva su fuente o la marca `estimado`, que indica que hay que confirmarlo en la barraca.
