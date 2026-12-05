#!/usr/bin/env python3
"""Generador paramétrico: conjunto de monoambientes económicos en dos niveles, construido por lotes.

Etapa 1: una fila de monoambientes a cada lado de un pasillo común, con losa de hormigón.
Etapa 2: sobre cada unidad se construye OTRO monoambiente independiente (misma planta tipo),
         al que se llega por dos escaleras comunes y pasarelas sobre el pasillo.

Uso:  python3 planos.py [lambare.json]

Genera en salida/:
  unidad.pdf/.png/.dxf          planta tipo amoblada y acotada (igual en planta baja y alta)
  implantacion.pdf/.png/.dxf    conjunto en el lote: nivel planta baja y nivel planta alta
  corte.pdf/.png                corte transversal por el pasillo
  unidad.scad, conjunto.scad    modelos 3D para OpenSCAD
  *_3d.png                      vistas 3D (si están instalados openscad y xvfb-run)
  resumen.md                    verificación normativa, superficies y cómputo aproximado
"""
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import ezdxf
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Arc, Circle, Polygon as MplPolygon, Rectangle  # noqa: E402
from shapely.geometry import LineString, Point, Polygon, box  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

RAIZ = Path(__file__).resolve().parent
SALIDA = RAIZ / "salida"
AZUL = "#1f4e79"
GRIS = "#6b6b6b"


# =================================================================== planta tipo
def recortar(rect, eje, huecos):
    """Divide un muro rectangular quitando huecos [(a, b)] sobre el eje 'x' o 'y'."""
    x0, y0, x1, y1 = rect
    lo, hi = (x0, x1) if eje == "x" else (y0, y1)
    piezas, cur = [], lo
    for a, b in sorted(huecos):
        a, b = max(a, lo), min(b, hi)
        if b <= a:
            continue
        if a > cur:
            piezas.append((cur, a))
        cur = max(cur, b)
    if cur < hi:
        piezas.append((cur, hi))
    return [(p, y0, q, y1) if eje == "x" else (x0, p, x1, q) for p, q in piezas]


def unidad(u):
    """Planta tipo. Frente (pasillo o pasarela) en y=0, medianera de fondo en y=D.

    Criterios de mantenimiento:
      * Dos ductos técnicos verticales en fachada (S1 baño, S2 cocina), registrables desde el
        pasillo/pasarela. Al apilar la planta alta quedan alineados del cimiento al techo.
      * Todos los artefactos con agua están contra la fachada o a < 1.5 m de un ducto.
      * El tablero está pegado a S1 (por donde llega la acometida) y junto a la puerta.
    """
    W, D, t, ti = u["frente"], u["fondo"], u["espesor_muro"], u["espesor_tabique"]
    X0, X1, Y0, Y1 = t, W - t, t, D - t
    bx1, by1 = X0 + 1.60, Y0 + 1.90                       # baño 1.60 × 1.90 en la esquina frente-izq.
    S1 = (1.35, Y0, bx1, Y0 + 0.30)                       # ducto baño 0.40 × 0.30 (interior)
    S2 = (X1 - 0.30, Y0, X1, Y0 + 0.30)                   # ducto cocina 0.30 × 0.30
    ab = [(0.55, 1.15, "ventiluz", 1.60, 0.50),           # (inicio, fin, tipo, antepecho, alto)
          (S1[0] + 0.03, S1[2] - 0.03, "registro", 0.10, 2.30),
          (2.00, 2.90, "puerta", 0.00, 2.10),
          (3.80, 5.30, "ventana", 1.10, 1.00),
          (S2[0] + 0.03, S2[2] - 0.03, "registro", 0.10, 2.30)]
    muros = recortar((0, 0, W, t), "x", [(a, b) for a, b, *_ in ab])
    muros += [(0, D - t, W, D), (0, t, t, D - t), (W - t, t, W, D - t)]
    pb_ = (by1 - 0.80, by1 - 0.10)
    tabiques = recortar((bx1, Y0, bx1 + ti, by1 + ti), "y", [pb_]) + [(X0, by1, bx1 + ti, by1 + ti)]
    e_d = 0.05                                            # paredes de los ductos (ladrillo de canto)
    ductos_muros = [(S1[0] - e_d, Y0, S1[0], S1[3] + e_d), (S1[0] - e_d, S1[3], S1[2], S1[3] + e_d),
                    (S2[0] - e_d, Y0, S2[0], S2[3] + e_d), (S2[0] - e_d, S2[3], S2[2], S2[3] + e_d)]
    tabiques += ductos_muros
    puertas = [("bano", (bx1 + ti, pb_[1]), 0.70, "derecha"), ("entrada", (2.90, t), 0.90, "adentro_der")]
    # (tipo, geometría, rótulo, categoría). Se ENTREGA solo lo "fijo" (artefactos y mesada) y las conexiones
    # de los "espacio" (toma y canilla para heladera y lavarropas). Los "mueble" son referencia de uso.
    eq = [
        ("rect", (0.90, Y0, 1.30, Y0 + 0.70), "WC", "fijo"),
        ("rect", (bx1 - 0.42, 0.78, bx1, 1.22), "lav.", "fijo"),
        ("rect", (X0, by1 - 0.90, X0 + 0.80, by1), "ducha", "fijo"),
        ("circle", (X0 + 0.20, Y0 + 0.25, 0.17), "termo", "fijo"),
        # cocina lineal: heladera → lavarropas → pileta → mesada → anafe → ducto S2
        ("rect", (3.00, Y0, 3.65, Y0 + 0.67), "espacio\nheladera", "espacio"),
        ("rect", (3.65, Y0, 4.30, Y0 + 0.60), "espacio\nlava-\nrropas", "espacio"),
        ("rect", (4.30, Y0, 5.05, Y0 + 0.60), "pileta", "fijo"),
        ("rect", (5.05, Y0, S2[0] - e_d, Y0 + 0.60), "mesada\n(anafe)", "fijo"),
        ("circle", (4.55, 1.95, 0.40), "mesa", "mueble"),
        ("circle", (3.85, 1.95, 0.20), "", "mueble"), ("circle", (5.25, 1.95, 0.20), "", "mueble"),
        ("rect", (X1 - 0.85, 2.95, X1, 4.75), "sofá\n1.80", "mueble"),
        ("rect", (4.35, 3.45, 4.95, 4.25), "ratona", "mueble"),
        ("rect", (2.80, 3.15, 3.15, Y1), "biblio-\nteca", "mueble"),
        ("rect", (3.15, 3.50, 3.19, 4.50), "", "mueble"),
        ("rect", (X0, 2.15, 1.85, 2.75), "ropero 1.70", "mueble"),
        ("rect", (X0, Y1 - 1.40, X0 + 1.90, Y1), "cama 1.40×1.90", "mueble"),
    ]
    locales = [("BAÑO", (0.55, 0.75)), ("COCINA", (4.55, 1.10)), ("COMEDOR", (4.55, 2.60)),
               ("ESTAR", (4.65, 4.55)), ("DORMIR", (1.00, 3.10))]

    # ------------------------------------------------ instalaciones (x, y, z)
    T = (1.90, 0.50, 1.65)                                # tablero seccional, junto a S1 y a la puerta
    elec = {   # circuito: (descripción, sección mm², protección, [(rótulo, x, y, z), ...] en orden de tendido)
        "C1": ("Iluminación", 1.5, "TM 1×10 A", [
            ("llave triple entrada", 1.90, 0.95, 1.10), ("luz exterior", 2.45, 0.02, 2.20),
            ("luz hall", 2.40, 1.60, 2.60), ("luz cocina", 4.70, 0.80, 2.60),
            ("luz+vent. comedor", 4.55, 1.95, 2.60), ("luz+vent. estar", 4.60, 3.30, 2.60),
            ("llave estar", 3.20, 3.10, 1.10), ("llave doble baño/dorm.", 1.90, 2.08, 1.10),
            ("luz baño", 0.95, 1.10, 2.60), ("luz+vent. dormitorio", 1.10, 3.90, 2.60)]),
        "C2": ("Tomas generales", 2.5, "TM 1×16 A", [
            ("toma baño (IP44)", 1.73, 0.60, 1.10), ("toma cabecera", 0.17, 3.25, 0.60),
            ("toma pie de cama", 2.25, Y1 + 0.02 - 0.04, 0.30), ("toma TV doble", 3.25, Y1 - 0.02, 0.30),
            ("toma sofá", X1 - 0.02, 2.80, 0.30), ("toma comedor", X1 - 0.02, 1.95, 0.30)]),
        "C3": ("Cocina y lavarropas", 2.5, "TM 1×20 A", [
            ("toma heladera", 3.30, 0.17, 0.60), ("toma lavarropas", 4.00, 0.17, 0.60),
            ("toma mesada doble", 5.38, 0.17, 1.10), ("toma campana", 5.78, 0.17, 2.00)]),
        "C4": ("Termocalefón", 2.5, "TM 1×16 A", [("termocalefón", 0.30, 0.25, 1.95)]),
        "C5": ("Aire acondicionado", 4.0, "TM 1×20 A", [("split 12.000 BTU", 2.45, 0.20, 2.40)]),
    }
    reservas = [("caño vacío 3/4\" p/ 2.º split", 3.20, Y1 - 0.02, 2.30),
                ("caño vacío p/ datos-TV (débiles)", 3.25, Y1 - 0.02, 0.30)]
    # sanitaria: polilíneas en planta (z solo informativo)
    san = {
        "AF": ("Agua fría PPR Ø20", "#1f77d4", [
            [(1.55, 0.40), (1.55, 0.55), (1.10, 0.55), (1.10, 0.30)],             # S1 → WC
            [(1.55, 0.55), (1.55, 0.95)],                                       # → lavatorio
            [(1.10, 0.55), (0.35, 0.55), (0.35, 0.30)],                         # → termo
            [(6.25, 0.40), (6.25, 0.55), (4.00, 0.55), (4.00, 0.30)],           # S2 → pileta, lavarropas
        ]),
        "AC": ("Agua caliente PPR Ø20", "#d62728", [
            [(0.35, 0.30), (0.25, 0.30), (0.25, 1.60), (0.55, 1.60)],           # termo → ducha
            [(0.35, 0.30), (0.35, 0.70), (1.55, 0.70), (1.55, 0.95)],           # termo → lavatorio
        ]),
        "D100": ("Desagüe primario PVC Ø100", "#7b3f00", [
            [(1.10, 0.35), (1.10, 0.40), (1.40, 0.40)],                         # WC → S1
        ]),
        "D50": ("Desagüe secundario PVC Ø40/50", "#c58b4b", [
            [(0.55, 1.60), (0.95, 1.60), (0.95, 1.05), (1.10, 1.05)],           # ducha → caja sifonada
            [(1.55, 1.00), (1.10, 1.05)],                                       # lavatorio → caja sifonada
            [(1.10, 1.05), (1.10, 0.90), (1.45, 0.90), (1.45, 0.42)],           # caja sifonada → S1
            [(4.00, 0.35), (6.15, 0.35)],                                       # lavarropas+pileta → S2 (bajo mesada)
        ]),
        "COND": ("Condensado A.A. Ø20", "#17becf", [[(2.45, 0.22), (1.70, 0.22), (1.70, 0.30)]]),
    }
    nodos = [("caja sifonada", 1.10, 1.05), ("rejilla ducha", 0.55, 1.60)]
    return {"W": W, "D": D, "t": t, "ti": ti, "int": (X0, Y0, X1, Y1), "bano": (X0, Y0, bx1, by1),
            "aberturas": ab, "muros": muros, "tabiques": tabiques, "puertas": puertas,
            "equipamiento": eq, "locales": locales, "ductos": {"S1": S1, "S2": S2},
            "ductos_muros": ductos_muros, "tablero": T, "elec": elec, "reservas": reservas,
            "san": san, "nodos": nodos}


# =================================================================== dibujo 2D
def rect(ax, r, **kw):
    x0, y0, x1, y1 = r
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, **kw))


def cota(ax, p1, p2, off, texto=None, fs=6.5):
    (x1, y1), (x2, y2) = p1, p2
    s = math.copysign(1, off)
    if abs(y1 - y2) < 1e-9:
        y = y1 + off
        for x in (x1, x2):
            ax.plot([x, x], [y1, y + 0.08 * s], lw=0.4, color=AZUL)
        ax.annotate("", (x1, y), (x2, y), arrowprops=dict(arrowstyle="<->", lw=0.6, color=AZUL))
        ax.text((x1 + x2) / 2, y + 0.05 * s, texto or f"{abs(x2 - x1):.2f}", ha="center",
                va="bottom" if s > 0 else "top", fontsize=fs, color=AZUL)
    else:
        x = x1 + off
        for y in (y1, y2):
            ax.plot([x1, x + 0.08 * s], [y, y], lw=0.4, color=AZUL)
        ax.annotate("", (x, y1), (x, y2), arrowprops=dict(arrowstyle="<->", lw=0.6, color=AZUL))
        ax.text(x + 0.05 * s, (y1 + y2) / 2, texto or f"{abs(y2 - y1):.2f}", rotation=90,
                ha="left" if s > 0 else "right", va="center", fontsize=fs, color=AZUL)


def guardar(fig, nombre):
    for ext in ("pdf", "png"):
        fig.savefig(SALIDA / f"{nombre}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def base_planta(ax, g, tenue=False):
    """Muros, aberturas, puertas, ductos y equipamiento. tenue=True para planos de instalaciones."""
    W, D, t = g["W"], g["D"], g["t"]
    cm = "#bdbdbd" if tenue else GRIS
    for r in g["muros"]:
        rect(ax, r, fc="#9a9a9a" if tenue else "#2b2b2b", ec="#555" if tenue else "#000", lw=0.5)
    for r in g["tabiques"]:
        rect(ax, r, fc="#c4c4c4" if tenue else "#7a7a7a", ec="#777" if tenue else "#000", lw=0.4)
    for nombre, r in g["ductos"].items():
        rect(ax, r, fc="#fff3c4", ec="#b8860b", lw=0.8, hatch="////")
        ax.text((r[0] + r[2]) / 2, r[3] + 0.12, nombre, ha="center", fontsize=6.5, color="#8a6d1f", weight="bold")
    for a, b, tipo, *_ in g["aberturas"]:
        if tipo == "puerta":
            continue
        if tipo == "registro":
            rect(ax, (a, 0, b, t), fc="#b8860b", ec="#000", lw=0.5)
        else:
            rect(ax, (a, 0, b, t), fc="white", ec="#000", lw=0.5)
            ax.plot([a, b], [t / 2, t / 2], color="#3a7bd5", lw=0.8)
    for _, (hx, hy), ancho, sentido in g["puertas"]:
        if sentido == "adentro_der":      # bisagra a la derecha, hoja hacia +y
            ax.plot([hx, hx], [hy, hy + ancho], color="#000", lw=0.9)
            ax.add_patch(Arc((hx, hy), 2 * ancho, 2 * ancho, theta1=90, theta2=180, lw=0.5, ls="--"))
        else:
            ax.plot([hx, hx + ancho], [hy, hy], color="#000", lw=0.9)
            ax.add_patch(Arc((hx, hy), 2 * ancho, 2 * ancho, theta1=270, theta2=360, lw=0.5, ls="--"))
    for tipo, geo, rot, cat in g["equipamiento"]:
        if tenue and cat == "mueble":
            continue
        estilo = {"fijo": dict(fc="#eef3f7", ec="#555" if not tenue else cm, lw=0.8, ls="-"),
                  "espacio": dict(fc="none", ec=cm, lw=0.6, ls=(0, (4, 2))),
                  "mueble": dict(fc="none", ec="#c8c8c8", lw=0.5, ls=(0, (2, 2)))}[cat]
        if tipo == "rect":
            rect(ax, geo, **estilo)
            cx, cy = (geo[0] + geo[2]) / 2, (geo[1] + geo[3]) / 2
        else:
            ax.add_patch(Circle(geo[:2], geo[2], **estilo))
            cx, cy = geo[:2]
        if rot and not tenue:
            ax.text(cx, cy, rot, ha="center", va="center", fontsize=5.5,
                    color="#aaaaaa" if cat == "mueble" else "#333")
    if not tenue:
        bx0, by0, bx1, by1 = g["bano"]
        for nombre, (x, y) in g["locales"]:
            extra = f"\n{(bx1 - bx0) * (by1 - by0):.2f} m²" if nombre == "BAÑO" else ""
            ax.text(x, y, nombre + extra, ha="center", va="center", fontsize=7, weight="bold")
    ax.set_xlim(-1.3, W + 1.0)
    ax.set_ylim(-1.6, D + 1.4)
    ax.set_aspect("equal")
    ax.axis("off")


def dibujar_unidad(cfg, g):
    u = cfg["unidad"]
    W, D, t = g["W"], g["D"], g["t"]
    X0, Y0, X1, Y1 = g["int"]
    bx0, by0, bx1, by1 = g["bano"]
    fig, ax = plt.subplots(figsize=(8.27, 8.27))
    base_planta(ax, g)
    cota(ax, (0, 0), (W, 0), -0.75)
    cuts = sorted({0.0, W} | {p for a, b, *_ in g["aberturas"] for p in (a, b)})
    for a, b in zip(cuts, cuts[1:]):
        cota(ax, (a, 0), (b, 0), -0.35, fs=5)
    cota(ax, (0, 0), (0, D), -0.75)
    cota(ax, (0, by0), (0, by1), -0.35)
    cota(ax, (X0, D), (X1, D), 0.35)
    cota(ax, (W, Y0), (W, Y1), 0.35)
    ax.text(W / 2, -1.30, "PASILLO COMÚN (planta baja)  ·  PASARELA (planta alta)", ha="center",
            fontsize=7, color=GRIS)
    ax.text(W / 2, D + 0.70, "MEDIANERA (fondo)", ha="center", fontsize=7, color=GRIS)
    ax.set_title(f"PLANTA TIPO — {u['nombre']} (igual en planta baja y planta alta)\n"
                 f"interior {(X1 - X0) * (Y1 - Y0):.1f} m² · se entrega SIN AMOBLAR: solo baño completo, "
                 "mesada con pileta y conexiones", fontsize=9)
    leyenda = [(dict(fc="#eef3f7", ec="#555", lw=0.8), "incluido: artefactos sanitarios, termocalefón, mesada con pileta"),
               (dict(fc="none", ec=GRIS, lw=0.6, ls=(0, (4, 2))), "espacio con toma y conexión (heladera, lavarropas)"),
               (dict(fc="none", ec="#c8c8c8", lw=0.5, ls=(0, (2, 2))), "amoblamiento posible del inquilino (NO incluido)")]
    for k, (st, txt) in enumerate(leyenda):
        rect(ax, (-1.2, D + 1.30 - 0.22 * k, -0.9, D + 1.42 - 0.22 * k), **st)
        ax.text(-0.82, D + 1.36 - 0.22 * k, txt, fontsize=6, va="center")
    fig.text(0.5, 0.06, f"{u['paso_entre_ejes']:.2f} × {D:.2f} m a ejes de medianeras = "
             f"{u['paso_entre_ejes'] * D:.1f} m² · muros {t * 100:.0f} cm · tabiques {g['ti'] * 100:.0f} cm · "
             f"altura libre {u['altura_libre']:.2f} m · S1/S2 = ductos técnicos registrables desde afuera · "
             "cotas en metros", ha="center", fontsize=6.5)
    guardar(fig, "unidad")


# --------------------------------------------------------------- instalaciones
COL_CIRC = {"C1": "#e6a100", "C2": "#1f77b4", "C3": "#2ca02c", "C4": "#d62728", "C5": "#9467bd"}


def tendido_electrico(g, H):
    """Recorridos por losa (cielorraso) desde el tablero, en cadena por circuito.
    Devuelve {circuito: (puntos_xy, metros_de_caño)}; cada punto suma su bajada (H - z)."""
    tx, ty, tz = g["tablero"]
    out = {}
    for c, (_, _, _, pts) in g["elec"].items():
        xy = [(tx, ty)]
        largo = H - tz                                        # subida del tablero a la losa
        for k, (_, x, y, z) in enumerate(pts):
            px, py = xy[-1]
            largo += abs(x - px) + abs(y - py)
            largo += (H - z) * (1 if k == len(pts) - 1 else 2)   # baja y vuelve a subir si sigue
            xy.append((x, y))
        out[c] = (xy, largo)
    return out


def dibujar_electrica(cfg, g):
    H = cfg["unidad"]["altura_libre"]
    fig, ax = plt.subplots(figsize=(11.69, 8.27))
    base_planta(ax, g, tenue=True)
    tend = tendido_electrico(g, H)
    tx, ty, _ = g["tablero"]
    for c, (xy, _) in tend.items():
        col = COL_CIRC[c]
        for (x0, y0), (x1, y1) in zip(xy, xy[1:]):
            ax.plot([x0, x1, x1], [y0, y0, y1], color=col, lw=1.1, alpha=0.9)
        for (rot, x, y, z) in g["elec"][c][3]:
            simbolo = "s" if "llave" in rot else ("o" if z >= 2.0 and "split" not in rot else "D")
            ax.plot(x, y, marker=simbolo, ms=5.5, mfc="white", mec=col, mew=1.3)
    for rot, x, y, z in g["reservas"]:
        ax.plot([tx, x, x], [ty, ty, y], color="#777", lw=0.9, ls=(0, (2, 2)))
        ax.plot(x, y, marker="x", ms=5, color="#555")
    rect(ax, (tx, ty - 0.20, tx + 0.10, ty + 0.20), fc="black", ec="black")
    ax.annotate("TABLERO\n(junto a S1:\nentra la acometida)", (tx + 0.1, ty), (3.4, -0.75),
                fontsize=6, arrowprops=dict(arrowstyle="->", lw=0.6))
    s1 = g["ductos"]["S1"]
    ax.annotate("acometida desde el medidor\n(por S1, registrable)", ((s1[0] + s1[2]) / 2, 0.0),
                ((s1[0] + s1[2]) / 2 - 0.8, -0.9), fontsize=6, arrowprops=dict(arrowstyle="->", lw=0.6))
    ax.annotate("split interior sobre la puerta:\ncañería de cobre y condensado\nentran a S1 y suben al techo",
                (2.45, 0.20), (4.9, -1.35), fontsize=6, arrowprops=dict(arrowstyle="->", lw=0.6))
    # leyenda / cuadro de cargas
    filas = []
    for c, (desc, sec, prot, pts) in g["elec"].items():
        filas.append(f"{c}  {desc:<20} {sec:>3} mm²  {prot:<10} {len(pts):>2} bocas  {tend[c][1]:5.1f} m caño")
    texto = ("CUADRO DE CIRCUITOS (cable unipolar F + N + PE verde-amarillo)\n" + "\n".join(filas) +
             "\nGeneral: disyuntor diferencial 2×40 A 30 mA + termomagnética 2×40 A"
             "\nAcometida medidor → tablero: 6 mm² (> 20 m) en caño Ø32 enterrado/por S1"
             "\nTomas a 0.30 m · llaves a 1.10 m · mesada a 1.10 m · baño IP44"
             "\nCaños corrugados Ø20 por losa, bajadas verticales, cajas de paso cada ≤ 10 m"
             "\n×  = caño vacío de reserva (2.º aire, datos/TV)")
    ax.text(g["W"] + 1.2, g["D"] - 0.1, texto, fontsize=6.2, family="monospace", va="top")
    for k, c in enumerate(COL_CIRC):
        ax.plot([g["W"] + 1.2, g["W"] + 1.6], [1.4 - 0.25 * k] * 2, color=COL_CIRC[c], lw=2)
        ax.text(g["W"] + 1.7, 1.4 - 0.25 * k, f"{c} {g['elec'][c][0]}", fontsize=6.5, va="center")
    ax.plot(g["W"] + 1.4, 0.05, "o", mfc="white", mec="k"); ax.text(g["W"] + 1.7, 0.05, "boca de techo", fontsize=6, va="center")
    ax.plot(g["W"] + 1.4, -0.2, "D", mfc="white", mec="k"); ax.text(g["W"] + 1.7, -0.2, "toma", fontsize=6, va="center")
    ax.plot(g["W"] + 1.4, -0.45, "s", mfc="white", mec="k"); ax.text(g["W"] + 1.7, -0.45, "llave", fontsize=6, va="center")
    ax.set_xlim(-1.3, g["W"] + 7.2)
    ax.set_ylim(-1.9, g["D"] + 0.3)
    ax.set_title("INSTALACIÓN ELÉCTRICA Y AIRE ACONDICIONADO — planta tipo (planta baja y alta iguales)", fontsize=10)
    guardar(fig, "instalacion_electrica")
    return tend


def largo_poli(poli):
    return sum(abs(x1 - x0) + abs(y1 - y0) for (x0, y0), (x1, y1) in zip(poli, poli[1:]))


def dibujar_sanitaria(cfg, g):
    fig, ax = plt.subplots(figsize=(11.69, 8.27))
    base_planta(ax, g, tenue=True)
    largos = {}
    for k, (desc, col, polis) in g["san"].items():
        lw = {"D100": 3.0, "D50": 1.8}.get(k, 1.3)
        ls = (0, (1, 1)) if k == "COND" else "-"
        for p in polis:
            xs, ys = zip(*p)
            ax.plot(xs, ys, color=col, lw=lw, ls=ls, solid_capstyle="round")
        largos[k] = sum(largo_poli(p) for p in polis)
    for rot, x, y in g["nodos"]:
        ax.plot(x, y, marker="s", ms=6, mfc="white", mec="#7b3f00", mew=1.2)
    s1, s2 = g["ductos"]["S1"], g["ductos"]["S2"]
    # cámaras exteriores
    for (r, txt) in ((s1, "cámara de inspección\n60×60 (pasillo)"), (s2, "interceptor de grasa\n40×40 (pasillo)")):
        cx = (r[0] + r[2]) / 2
        rect(ax, (cx - 0.25, -0.75, cx + 0.25, -0.25), fc="#efe3d3", ec="#7b3f00", lw=1)
        ax.plot([cx, cx], [0.0, -0.25], color="#7b3f00", lw=3)
        ax.text(cx, -0.95, txt, ha="center", va="top", fontsize=5.8)
    for k, (desc, col, _) in enumerate(g["san"].values()):
        y = g["D"] - 0.2 - 0.3 * k
        ax.plot([g["W"] + 1.2, g["W"] + 1.7], [y, y], color=col, lw=2.5)
        ax.text(g["W"] + 1.8, y, desc, fontsize=6.8, va="center")
    notas = ("CRITERIOS DE MANTENIMIENTO\n"
             "• S1 (baño): bajada cloacal Ø100, ventilación Ø63 al techo,\n"
             "  montante agua fría Ø25, caño camisa Ø75 para cobre del A.A.,\n"
             "  condensado y acometida eléctrica. Registro de chapa desde\n"
             "  el pasillo (PB) o la pasarela (PA): se repara sin entrar.\n"
             "• S2 (cocina): bajada Ø63, montante agua fría, conducto de la\n"
             "  campana. Registro exterior + acceso por el bajo mesada.\n"
             "• Desagües de cocina y lavarropas por dentro del bajo mesada\n"
             "  (visibles), sin caños dentro de la losa.\n"
             "• Caja sifonada con tapa en el baño; llaves de paso en baño,\n"
             "  cocina y en cada registro.\n"
             "• Planta alta: losa del baño rebajada 15 cm para los ramales.\n"
             "• Tanque 500 L por unidad sobre la columna S1 (techo).\n"
             "• Cada columna S1 desemboca en su cámara: un atasco en una\n"
             "  unidad no afecta al resto.")
    ax.text(g["W"] + 1.2, 2.2, notas, fontsize=6.2, va="top", family="monospace")
    ax.set_xlim(-1.3, g["W"] + 7.2)
    ax.set_ylim(-1.6, g["D"] + 0.3)
    ax.set_title("INSTALACIÓN SANITARIA (agua, desagües, ventilación) — planta tipo (planta baja y alta iguales)",
                 fontsize=10)
    guardar(fig, "instalacion_sanitaria")
    return largos


def nuevo_dxf(capas):
    doc = ezdxf.new("R2010", setup=True, units=6)
    for nombre, color in capas:
        doc.layers.add(nombre, color=color)
    return doc, doc.modelspace()


def dxf_rect(msp, r, capa):
    x0, y0, x1, y1 = r
    msp.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True, dxfattribs={"layer": capa})


def dxf_unidad(g):
    doc, msp = nuevo_dxf([("MUROS", 7), ("TABIQUES", 8), ("ABERTURAS", 4), ("EQUIPAMIENTO", 9),
                          ("COTAS", 5), ("TEXTO", 2)])
    for r in g["muros"]:
        dxf_rect(msp, r, "MUROS")
    for r in g["tabiques"]:
        dxf_rect(msp, r, "TABIQUES")
    for a, b, *_ in g["aberturas"]:
        dxf_rect(msp, (a, 0, b, g["t"]), "ABERTURAS")
    for tipo, geo, _, _ in g["equipamiento"]:
        if tipo == "circle":
            msp.add_circle(geo[:2], geo[2], dxfattribs={"layer": "EQUIPAMIENTO"})
        else:
            dxf_rect(msp, geo, "EQUIPAMIENTO")
    W, D = g["W"], g["D"]
    msp.add_linear_dim(base=(0, -0.8), p1=(0, 0), p2=(W, 0), dimstyle="EZDXF", dxfattribs={"layer": "COTAS"}).render()
    msp.add_linear_dim(base=(-0.8, 0), p1=(0, 0), p2=(0, D), angle=90, dimstyle="EZDXF",
                       dxfattribs={"layer": "COTAS"}).render()
    for nombre, (x, y) in g["locales"]:
        msp.add_text(nombre, height=0.12, dxfattribs={"layer": "TEXTO"}).set_placement((x, y))
    doc.saveas(SALIDA / "unidad.dxf")


# =================================================================== implantación
def implantar(cfg):
    L, N, C, u = cfg["lote"], cfg["normas"], cfg["conjunto"], cfg["unidad"]
    lote = Polygon(L["vertices"])
    lote_b = lote.buffer(1e-6)
    i, j = L["lado_calle"]
    calle = LineString([L["vertices"][i], L["vertices"][j]])
    W, D, P, t = u["frente"], u["fondo"], u["paso_entre_ejes"], u["espesor_muro"]
    pw, ew, ld = C["pasarela_ancho"], C["escalera_ancho"], C["descanso_puente"]
    nivel = u["altura_libre"] + u["espesor_losa"]
    escalones = math.ceil(nivel / C["escalera_contrahuella"] - 1e-9)
    largo_esc = (escalones - 1) * C["escalera_huella"]
    minx, miny, maxx, maxy = lote.bounds
    techo = min(y for x, y in L["vertices"] if y > (miny + maxy) / 2)   # borde del lado superior
    pasillo = techo - miny - 2 * D
    if pasillo - 2 * pw < ew + 0.2:
        raise SystemExit(f"Pasillo de {pasillo:.2f} m: no entran 2 pasarelas de {pw} m y la escalera.")
    filas = [("S", miny, miny + D), ("N", techo - D, techo)]
    yc = (miny + D + techo - D) / 2

    def ok(x, ys):
        return all(lote_b.contains(Point(x, y)) and Point(x, y).distance(calle) >= N["retiro_frente"] - 1e-6
                   for y in ys)

    lim = {}
    for nombre, ya, yb in filas:
        xs = minx
        while not ok(xs, (ya, yb)):
            xs += 0.01
        xe = maxx
        while not (lote_b.contains(Point(xe, ya)) and lote_b.contains(Point(xe, yb))):
            xe -= 0.01
        lim[nombre] = (xs, xe - N["retiro_fondo"], int((xe - N["retiro_fondo"] - xs - (W - P)) // P))

    def armar(n_s, n_n):
        unidades = []
        for (nombre, ya, _), n in zip(filas, (n_s, n_n)):
            for m in range(n):
                unidades.append({"fila": nombre, "x": lim[nombre][0] + m * P, "y": ya, "espejo": nombre == "S"})
        ext = {f: (lim[f][0], lim[f][0] + n * P + (W - P)) for f, n in (("S", n_s), ("N", n_n))}
        huellas = [box(q["x"], q["y"], q["x"] + W, q["y"] + D) for q in unidades]
        ocupado = unary_union(huellas)
        # pasarelas (nivel +2.80) delante de cada fila
        pasarelas = [(ext["S"][0], miny + D, ext["S"][1], miny + D + pw),
                     (ext["N"][0], techo - D - pw, ext["N"][1], techo - D)]
        # escalera delantera: sube hacia el fondo y llega a un puente que une ambas pasarelas
        xb = max(ext["S"][0], ext["N"][0])
        while not ok(xb - largo_esc, (yc - ew / 2, yc + ew / 2)):
            xb += 0.05
        esc_f = {"x0": xb - largo_esc, "x1": xb, "sube": +1, "puente": (xb, xb + ld)}
        xf = min(ext["S"][1], ext["N"][1])
        esc_b = {"x0": xf, "x1": xf + largo_esc, "sube": -1, "puente": (xf - ld, xf)}
        dentro = lote_b.contains(box(esc_b["x0"], yc - ew / 2, esc_b["x1"], yc + ew / 2))
        franja = box(minx - 10, miny + D, maxx + 10, techo - D).intersection(lote)
        corte_fondo = box(esc_b["x1"], miny - 1, maxx + 10, maxy + 1)
        circulacion = franja.difference(corte_fondo)
        resto = lote.difference(ocupado).difference(franja)
        resto = resto.buffer(-0.4, join_style=2).buffer(0.4, join_style=2).intersection(lote)  # sin franjas finas
        partes = list(getattr(resto, "geoms", [resto]))
        xc = (xb + xf) / 2
        frente = unary_union([p for p in partes if p.centroid.x < xc])
        fondo = unary_union([p for p in partes if p.centroid.x >= xc] + [franja.intersection(corte_fondo)])
        return {"unidades": unidades, "huellas": huellas, "ocupado": ocupado, "pasarelas": pasarelas,
                "escaleras": [esc_f, esc_b], "esc_dentro": dentro, "circulacion": circulacion,
                "frente": frente, "fondo": fondo, "ext": ext}

    rec_min = N["area_recreativa_min_de_libre"] * N["area_libre_min"] * lote.area
    if C.get("unidades_por_fila"):
        n_s, n_n = C["unidades_por_fila"]
        R = armar(n_s, n_n)
    else:
        n_s, n_n = lim["S"][2], lim["N"][2]
        while True:
            R = armar(n_s, n_n)
            if (R["fondo"].area >= rec_min and R["esc_dentro"]) or n_s + n_n <= 2:
                break
            if n_s >= n_n:
                n_s -= 1
            else:
                n_n -= 1
    R.update({"lote": lote, "calle": calle, "pasillo": pasillo, "techo": techo, "miny": miny, "yc": yc,
              "nivel": nivel, "escalones": escalones, "largo_esc": largo_esc, "lim": lim,
              "n_fila": {"S": n_s, "N": n_n}, "rec_min": rec_min})
    return R


def poly_patch(ax, geom, **kw):
    for g in getattr(geom, "geoms", [geom]):
        if not g.is_empty and g.geom_type == "Polygon":
            ax.add_patch(MplPolygon(list(g.exterior.coords), closed=True, **kw))


def dibujar_escalera(ax, e, yc, ew, huella, rotulo=True):
    rect(ax, (e["x0"], yc - ew / 2, e["x1"], yc + ew / 2), fc="#f7e2c4", ec="#8a5a20", lw=0.7)
    x = e["x0"]
    while x < e["x1"] - 1e-6:
        ax.plot([x, x], [yc - ew / 2, yc + ew / 2], color="#8a5a20", lw=0.3)
        x += huella
    xa, xb = (e["x0"], e["x1"]) if e["sube"] > 0 else (e["x1"], e["x0"])
    ax.annotate("", (xb - 0.3 * e["sube"], yc), (xa + 0.2 * e["sube"], yc),
                arrowprops=dict(arrowstyle="->", lw=0.8, color="#8a5a20"))
    if rotulo:
        ax.text((e["x0"] + e["x1"]) / 2, yc + ew / 2 + 0.15, "escalera común", ha="center", va="bottom",
                fontsize=5.5, color="#8a5a20")


def dibujar_lote(ax, cfg, I):
    L = cfg["lote"]
    poly_patch(ax, I["lote"], fc="#eef5e9", ec="#2d6a2d", lw=1.4, ls="--")
    V = L["vertices"]
    for k in range(len(V)):
        a, b = V[k], V[(k + 1) % len(V)]
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        ang = ang + 180 if (ang > 90 or ang < -90) else ang
        dy = (0.8 if my > 7 else -0.8) if abs(math.sin(math.radians(ang))) < 0.5 else 0
        dx = 0 if dy else (0.8 if mx > 25 else -0.8)
        ax.text(mx + dx, my + dy, f"{math.dist(a, b):.2f}", rotation=ang, ha="center", va="center",
                fontsize=7, color="#2d6a2d")
    i, j = L["lado_calle"]
    (x1, y1), (x2, y2) = V[i], V[j]
    ax.text((x1 + x2) / 2 - 2.2, (y1 + y2) / 2, L["nombre_calle"].upper(),
            rotation=math.degrees(math.atan2(y2 - y1, x2 - x1)) - 180, ha="center", va="center",
            fontsize=9, weight="bold")
    ax.set_xlim(-4, max(v[0] for v in V) + 2)
    ax.set_ylim(-1.8, max(v[1] for v in V) + 1.8)
    ax.set_aspect("equal")
    ax.axis("off")


def dibujar_implantacion(cfg, I, chk):
    u, C = cfg["unidad"], cfg["conjunto"]
    W, D, P = u["frente"], u["fondo"], u["paso_entre_ejes"]
    n = len(I["unidades"])
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(11.69, 10.5))
    # ---------------- nivel planta baja
    dibujar_lote(a1, cfg, I)
    poly_patch(a1, I["circulacion"], fc="#e3e3e3", ec="none")
    poly_patch(a1, I["frente"], fc="#fdf1d6", ec="none")
    poly_patch(a1, I["fondo"], fc="#cfe8c3", ec="none")
    for k, q in enumerate(I["unidades"], 1):
        rect(a1, (q["x"], q["y"], q["x"] + W, q["y"] + D), fc="#d0d0d0", ec="#000", lw=0.9)
        yp = q["y"] + D if q["espejo"] else q["y"]
        a1.plot([q["x"] + 2.0, q["x"] + 2.9], [yp, yp], color="#c0392b", lw=2.2)
        a1.text(q["x"] + W / 2, q["y"] + D / 2, f"PB-{k}", ha="center", va="center", fontsize=7, weight="bold")
    for e in I["escaleras"]:
        dibujar_escalera(a1, e, I["yc"], C["escalera_ancho"], C["escalera_huella"])
    x_ini = max(I["ext"]["S"][0], I["ext"]["N"][0])
    a1.text(x_ini + 12, I["yc"], f"PASILLO COMÚN {I['pasillo']:.2f} m", ha="center", va="center",
            fontsize=8, color="#444")
    for zona, txt, col in ((I["frente"], "ACCESO\nmotos · bicis", "#8a6d1f"),
                           (I["fondo"], "ÁREA COMÚN\nRECREATIVA", "#2d6a2d")):
        if zona.is_empty:
            continue
        c = max(getattr(zona, "geoms", [zona]), key=lambda g: g.area).representative_point()
        a1.text(c.x, c.y, f"{txt}\n{zona.area:.0f} m²", ha="center", va="center", fontsize=6.5, color=col)
    calle = I["calle"]
    for lado in ("left", "right"):
        off = calle.parallel_offset(cfg["normas"]["retiro_frente"], lado)
        if not off.is_empty and off.intersects(I["lote"]):
            xs, ys = off.xy
            a1.plot(xs, ys, color="#c0392b", lw=0.7, ls=":")
            a1.text(sum(xs) / 2 + 0.5, sum(ys) / 2 - 3, f"retiro {cfg['normas']['retiro_frente']:.0f} m",
                    rotation=61, fontsize=6, color="#c0392b")
            break
    a1.set_title(f"NIVEL PLANTA BAJA — {n} monoambientes", fontsize=9, loc="left")
    # ---------------- nivel planta alta
    dibujar_lote(a2, cfg, I)
    for q in I["unidades"]:
        rect(a2, (q["x"], q["y"], q["x"] + W, q["y"] + D), fc="#e9d9c4", ec="#000", lw=0.9)
    for k, q in enumerate(I["unidades"], 1):
        yp = q["y"] + D if q["espejo"] else q["y"]
        a2.plot([q["x"] + 2.0, q["x"] + 2.9], [yp, yp], color="#c0392b", lw=2.2)
        a2.text(q["x"] + W / 2, q["y"] + D / 2, f"PA-{k}", ha="center", va="center", fontsize=7, weight="bold")
    for r in I["pasarelas"]:
        rect(a2, r, fc="#b9c7d6", ec="#34495e", lw=0.6)
    yg0, yg1 = I["miny"] + D + C["pasarela_ancho"], I["techo"] - D - C["pasarela_ancho"]
    for e in I["escaleras"]:
        rect(a2, (e["puente"][0], yg0, e["puente"][1], yg1), fc="#b9c7d6", ec="#34495e", lw=0.6)
        dibujar_escalera(a2, e, I["yc"], C["escalera_ancho"], C["escalera_huella"], rotulo=False)
    a2.text(x_ini + 12, I["yc"], f"vacío sobre el pasillo  ·  pasarelas de {C['pasarela_ancho']:.2f} m",
            ha="center", va="center", fontsize=7, color="#34495e")
    a2.set_title(f"NIVEL PLANTA ALTA +{I['nivel']:.2f} — {n} monoambientes más, "
                 "independientes", fontsize=9, loc="left")
    ok = all(v for _, v, _ in chk)
    fig.suptitle(f"{cfg['proyecto']}\n{2 * n} monoambientes de {P * D:.1f} m² "
                 f"({n} en planta baja + {n} en planta alta)  —  "
                 + ("cumple los parámetros cargados" if ok else "NO cumple algún parámetro: ver resumen.md"),
                 fontsize=11, color="black" if ok else "red")
    fig.text(0.5, 0.02, "Geometría del lote reconstruida con las medidas del aviso: verificar con el plano de "
             "mensura. Línea roja = puerta de cada unidad. Flecha de escalera = sentido de subida.",
             ha="center", fontsize=7)
    guardar(fig, "implantacion")

    doc, msp = nuevo_dxf([("LOTE", 3), ("UNIDADES", 7), ("PASILLO", 8), ("PASARELAS", 5),
                          ("ESCALERAS", 30), ("TEXTO", 2)])
    msp.add_lwpolyline(cfg["lote"]["vertices"], close=True, dxfattribs={"layer": "LOTE"})
    for k, q in enumerate(I["unidades"], 1):
        dxf_rect(msp, (q["x"], q["y"], q["x"] + W, q["y"] + D), "UNIDADES")
        msp.add_text(f"U{k}", height=0.4, dxfattribs={"layer": "TEXTO"}).set_placement((q["x"] + 2.5, q["y"] + 2.3))
    for g in getattr(I["circulacion"], "geoms", [I["circulacion"]]):
        msp.add_lwpolyline(list(g.exterior.coords), close=True, dxfattribs={"layer": "PASILLO"})
    for r in I["pasarelas"]:
        dxf_rect(msp, r, "PASARELAS")
    for e in I["escaleras"]:
        dxf_rect(msp, (e["x0"], I["yc"] - 0.5, e["x1"], I["yc"] + 0.5), "ESCALERAS")
        dxf_rect(msp, (e["puente"][0], yg0, e["puente"][1], yg1), "PASARELAS")
    doc.saveas(SALIDA / "implantacion.dxf")


def dibujar_corte(cfg, I):
    """Corte transversal esquemático por el pasillo (mirando hacia el fondo)."""
    u, C = cfg["unidad"], cfg["conjunto"]
    D, H, e, t = u["fondo"], u["altura_libre"], u["espesor_losa"], u["espesor_muro"]
    pw, pas = C["pasarela_ancho"], I["pasillo"]
    fig, ax = plt.subplots(figsize=(11.69, 5.2))
    total = 2 * D + pas
    ax.add_patch(Rectangle((-1.5, -0.6), total + 3, 0.6, fc="#d9cbb3", ec="none"))
    for x0 in (0, D + pas):
        frente = D if x0 == 0 else x0           # lado que mira al pasillo
        for nivel_ in (0, H + e):
            ax.add_patch(Rectangle((x0, nivel_), D, H, fc="#fbfaf7", ec="none"))
            for xm in (x0, x0 + D - t):
                ax.add_patch(Rectangle((xm, nivel_), t, H, fc="#555", ec="none"))
            xv = frente - t if x0 == 0 else frente
            ax.add_patch(Rectangle((xv, nivel_ + 1.0), t, 1.1, fc="#9cc9f0", ec="#555", lw=0.5))
            ax.text(x0 + D / 2, nivel_ + H / 2, "monoambiente\n32 m²", ha="center", va="center", fontsize=8)
        ax.add_patch(Rectangle((x0, H), D, e, fc="#999", ec="none"))          # losa / entrepiso
        ax.add_patch(Rectangle((x0 - 0.3, 2 * H + e), D + 0.6, 0.08, fc="#7f8c99", ec="none"))  # techo
    # pasarelas voladas
    for xp in (D, D + pas - pw):
        ax.add_patch(Rectangle((xp, H), pw, e, fc="#7d93a8", ec="none"))
        xb = xp + pw if xp == D else xp
        ax.plot([xb, xb], [H + e, H + e + 1.0], color="#34495e", lw=1.5)
        ax.plot([xb - 0.05, xb + 0.05], [H + e + 1.0] * 2, color="#34495e", lw=1.5)
    cota(ax, (0, -0.6), (D, -0.6), -0.5, fs=8)
    cota(ax, (D, -0.6), (D + pas, -0.6), -0.5, fs=8)
    cota(ax, (D + pas, -0.6), (total, -0.6), -0.5, fs=8)
    cota(ax, (D, 2 * H + e), (D + pw, 2 * H + e), 0.4, fs=8)
    cota(ax, (D + pw, 2 * H + e), (D + pas - pw, 2 * H + e), 0.4, f"{pas - 2 * pw:.2f} vacío", fs=8)
    cota(ax, (D + pas - pw, 2 * H + e), (D + pas, 2 * H + e), 0.4, fs=8)
    cota(ax, (total, 0), (total, H), 0.5, fs=8)
    cota(ax, (total, H + e), (total, 2 * H + e), 0.5, fs=8)
    ax.text(D + pas / 2, 0.9, "PASILLO\nCOMÚN", ha="center", fontsize=8, color="#444")
    ax.text(D + pas / 2, H + e + 0.3, "pasarela · vacío · pasarela", ha="center", fontsize=7, color="#34495e")
    for xm, txt in ((-0.2, "medianera"), (total + 0.2, "medianera")):
        ax.text(xm, 2.5, txt, rotation=90, ha="center", va="center", fontsize=7, color=GRIS)
    ax.text(-1.2, 0.2, "±0.00", fontsize=7)
    ax.text(-1.2, H + e + 0.05, f"+{H + e:.2f}", fontsize=7)
    ax.set_xlim(-1.6, total + 1.8)
    ax.set_ylim(-1.8, 2 * H + e + 1.2)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("CORTE TRANSVERSAL (planta baja + planta alta independientes)", fontsize=10)
    guardar(fig, "corte")


# =================================================================== OpenSCAD
def c(r, z0, h):
    x0, y0, x1, y1 = r
    return f"translate([{x0:.3f},{y0:.3f},{z0:.3f}]) cube([{x1 - x0:.3f},{y1 - y0:.3f},{h:.3f}]);"


EQUIPO_SCAD = r"""
// ------------------------------------------------------------ equipamiento (m)
module caja(p, s, col) { color(col) translate(p) cube(s); }
module ducha(x,y)   { caja([x,y,0],[0.80,0.90,0.04],"#dddddd");
                      color("#bfe3ff",0.4) translate([x+0.80,y,0.04]) cube([0.01,0.90,1.90]);
                      caja([x+0.35,y+0.02,1.90],[0.10,0.10,0.02],"#999"); }
module inodoro(x,y) { color("white") { translate([x+0.42,y+0.20,0]) cylinder(h=0.42,r=0.19);
                      translate([x,y,0]) cube([0.20,0.40,0.80]); } }
module lavatorio(x,y){ color("white") { translate([x+0.25,y+0.25,0]) cylinder(h=0.80,r=0.07);
                      translate([x,y,0.78]) cube([0.50,0.42,0.10]); } }
module termo(x,y)   { color("white") translate([x,y,1.75]) rotate([0,90,0]) cylinder(h=0.60,r=0.20); }
module lavarropas(x,y){ caja([x,y,0],[0.60,0.58,0.85],"#f4f4f4");
                      color("#444") translate([x+0.30,y+0.585,0.45]) rotate([-90,0,0]) cylinder(h=0.01,r=0.19); }
module mesada(x0,x1,y,alta){ caja([x0,y,0],[x1-x0,0.60,0.86],"#c7b299");
                      caja([x0,y,0.86],[x1-x0,0.62,0.04],"#3d3d3d");
                      if (alta) caja([x0,y,1.55],[x1-x0,0.35,0.60],"#c7b299"); }
module pileta(x,y)  { color("#d0d0d0") translate([x+0.12,y+0.10,0.87]) cube([0.50,0.40,0.04]);
                      color("#888") translate([x+0.37,y+0.06,0.90]) cylinder(h=0.30,r=0.015); }
module anafe(x,y)   { caja([x+0.08,y+0.06,0.90],[0.62,0.48,0.02],"#111");
                      for (dx=[0.24,0.54]) color("#777") translate([x+dx,y+0.30,0.92]) cylinder(h=0.01,r=0.09); }
module heladera(x,y){ caja([x,y,0],[0.65,0.67,1.75],"#e8e8e8");
                      caja([x+0.56,y+0.675,0.9],[0.02,0.02,0.40],"#777"); }
module mesa(x,y)    { color("#a0703c") { translate([x,y,0.73]) cylinder(h=0.03,r=0.40);
                      translate([x,y,0]) cylinder(h=0.73,r=0.04); } }
module silla(x,y)   { caja([x-0.20,y-0.20,0.44],[0.40,0.40,0.04],"#5b3a1e");
                      for (dx=[-0.18,0.15], dy=[-0.18,0.15]) caja([x+dx,y+dy,0],[0.03,0.03,0.44],"#5b3a1e"); }
module sofa(x,y)    { caja([x,y,0],[0.80,1.60,0.42],"#4a6670");
                      caja([x,y,0.42],[0.22,1.60,0.40],"#3c565f");
                      caja([x,y,0.42],[0.80,0.15,0.22],"#3c565f");
                      caja([x,y+1.45,0.42],[0.80,0.15,0.22],"#3c565f"); }
module ratona(x,y)  { caja([x,y,0.38],[0.50,0.60,0.04],"#a0703c"); caja([x+0.05,y+0.05,0],[0.40,0.50,0.38],"#7a5230"); }
module tv(x,y)      { caja([x,y,0],[0.40,1.20,0.50],"#3b2a1a");
                      caja([x+0.15,y+0.10,0.55],[0.04,1.00,0.58],"#111");
                      caja([x+0.12,y+0.50,0.50],[0.10,0.20,0.05],"#222"); }
module cama(x,y)    { caja([x,y,0],[1.40,1.90,0.30],"#6d4c33");
                      caja([x+0.02,y+0.02,0.30],[1.36,1.86,0.22],"#f5f5f0");
                      caja([x,y+1.86,0],[1.40,0.06,1.00],"#5a3d28");
                      for (dx=[0.15,0.75]) caja([x+dx,y+1.45,0.52],[0.50,0.35,0.10],"white");
                      caja([x+0.02,y+0.02,0.52],[1.36,1.15,0.03],"#c96f4a"); }
module mesaluz(x,y) { caja([x,y,0],[0.40,0.40,0.50],"#7a5230");
                      color("#ffe9a8") translate([x+0.2,y+0.2,0.5]) cylinder(h=0.25,r1=0.08,r2=0.05); }
module ropero(x,y,l,p) { caja([x,y,0],[l,p,2.10],"#c9a97a");   // puertas hacia +y
                      for (k=[1:2]) caja([x+k*l/3-0.005,y+p-0.005,0.05],[0.01,0.02,2.0],"#8a6d45");
                      for (k=[0:2]) caja([x+(k+0.5)*l/3-0.06,y+p,1.0],[0.02,0.02,0.20],"#555"); }
module cama_izq(x,y) { translate([x+1.90,y,0]) rotate([0,0,90]) cama(0,0); }   // cabecera contra x
module sofa_der(x,y,l) { translate([x+0.85,y,0]) mirror([1,0,0]) {               // respaldo contra x+0.85
                      caja([0,0,0],[0.85,l,0.42],"#4a6670");
                      caja([0,0,0.42],[0.22,l,0.42],"#3c565f");
                      caja([0,0,0.42],[0.85,0.15,0.22],"#3c565f");
                      caja([0,l-0.15,0.42],[0.85,0.15,0.22],"#3c565f");
                      for (k=[0:2]) caja([0.24,0.20+k*(l-0.40)/3,0.42],[0.55,(l-0.40)/3-0.03,0.10],"#56747e"); } }
module biblioteca(x,y,p,l,h) { color("#e2d3b8") {
                      caja([x,y,0],[p,0.03,h],"#e2d3b8"); caja([x,y+l-0.03,0],[p,0.03,h],"#e2d3b8");
                      for (z=[0,0.40,0.80,1.20,h-0.03]) caja([x,y,z],[p,l,0.03],"#e2d3b8");
                      caja([x+p/2-0.01,y+0.30,0],[0.02,l-0.60,h],"#cbb894"); }
                      for (k=[0:5]) caja([x+0.04,y+0.06+k*0.07,0.43],[p-0.08,0.05,0.25+0.03*(k%3)],
                                         ["#8e3b2f","#2f5d8e","#d9a441","#3d7a4a","#7d4f9e","#444"][k]);
                      for (k=[0:3]) caja([x+0.04,y+l-0.40+k*0.08,0.03],[p-0.08,0.06,0.30],
                                         ["#2f5d8e","#d9a441","#8e3b2f","#3d7a4a"][k]); }
module tv_pared(x,y) { caja([x,y,0.90],[0.04,1.00,0.58],"#111"); }
module alfombra(x,y,a,b) { caja([x,y,0.005],[a,b,0.01],"#b9a78f"); }
module planta(x,y)  { color("#e0e0e0") translate([x,y,0]) cylinder(h=0.35,r1=0.12,r2=0.16);
                      color("#4f8a3c") translate([x,y,0.65]) sphere(r=0.32); }
module repisa(x,y,l) { caja([x,y,1.30],[l,0.20,0.03],"#c9a97a");
                      caja([x+0.2,y+0.03,1.33],[0.25,0.15,0.20],"#d9a441"); }
module escritorio(x,y,l){ caja([x,y,0.72],[l,0.50,0.04],"#d9c7a7");
                      caja([x,y,0],[0.04,0.50,0.72],"#999"); caja([x+l-0.04,y,0],[0.04,0.50,0.72],"#999");
                      caja([x+l/2-0.25,y+0.30,0.76],[0.50,0.02,0.32],"#111"); }
module inodoro_f(x,y) { color("white") { translate([x,y,0]) cube([0.40,0.20,0.80]);      // mochila contra fachada
                      translate([x+0.20,y+0.42,0]) cylinder(h=0.42,r=0.19); } }
module lavatorio_o(x1,y) { color("white") { translate([x1-0.20,y+0.22,0]) cylinder(h=0.80,r=0.07);
                      translate([x1-0.42,y,0.78]) cube([0.42,0.44,0.10]); } }  // contra el tabique en x1
module termo_v(x,y) { color("white") translate([x,y,1.15]) cylinder(h=0.80,r=0.18); }
module registro(x0,x1) { caja([x0,-0.02,0.10],[x1-x0,0.03,2.30],"#8c8c8c");
                      for (z=[0.5,1.2,1.9]) caja([x0+0.04,-0.04,z],[x1-x0-0.08,0.02,0.03],"#6e6e6e"); }
module tablero(x,y,z) { caja([x,y-0.15,z-0.20],[0.06,0.30,0.40],"#f0f0f0");
                      caja([x+0.06,y-0.12,z-0.05],[0.005,0.24,0.10],"#333"); }
module split(x,y,z) { caja([x,y,z],[0.90,0.22,0.30],"white"); }
module ventilador(x,y,h){ color("#eeeeee") { translate([x,y,h-0.35]) cylinder(h=0.35,r=0.02);
                      translate([x,y,h-0.40]) cylinder(h=0.10,r=0.10);
                      for (a=[0,120,240]) translate([x,y,h-0.36]) rotate([0,0,a]) cube([0.55,0.12,0.01]); } }
"""


def scad_unidad(cfg, g):
    u = cfg["unidad"]
    W, D, t = g["W"], g["D"], g["t"]
    H, e = u["altura_libre"], u["espesor_losa"]
    X0, Y0, X1, Y1 = g["int"]
    L = ["// Generado por planos.py — unidades en metros. Frente en y=0 (pasillo/pasarela), medianera en y=D.",
         "$fn = 36;",
         "// unidad_tipo(corte, equipo, techo): corte = muros cortados a 1.50 m para ver el interior"]
    L.append(EQUIPO_SCAD)
    L += ["module muros(hc) {",
          "  intersection() {",
          f"    color(\"#555555\") translate([-1,-1,-1]) cube([{W + 2},{D + 2},hc + 1]);",
          "    union() {",
          "      color(\"#f3efe6\") difference() {", "        union() {"]
    L += [f"          {c(r, 0, H)}" for r in g["muros"]]
    L += ["        }"]
    for a, b, tipo, sill, alto in g["aberturas"]:
        L.append(f"        {c((a, -0.01, b, t + 0.01), sill, alto)}")
    L += ["      }", "      color(\"#ffffff\") difference() {", "        union() {"]
    L += [f"          {c(r, 0, H)}" for r in g["tabiques"]]
    L += ["        }"]
    for _, (hx, hy), ancho, sentido in g["puertas"]:
        if sentido == "derecha":
            L.append(f"        {c((hx - 0.2, hy - ancho, hx + 0.01, hy), 0, 2.05)}")
    L += ["      }"]
    for a, b, tipo, sill, alto in g["aberturas"]:
        if tipo == "registro":
            L.append(f"      registro({a:.3f},{b:.3f});")
        elif tipo != "puerta":
            L.append(f"      color(\"#8fc1ec\", 0.5) {c((a, t / 2 - 0.01, b, t / 2 + 0.01), sill, alto)}")
            L.append(f"      color(\"#444444\") {c((a, -0.02, b, t + 0.02), sill - 0.04, 0.04)}")
    for nom, (hx, hy), ancho, sentido in g["puertas"]:
        if sentido == "adentro":   # puerta de entrada abierta 90°
            L.append(f"      color(\"#8b5a2b\") {c((hx, hy, hx + 0.04, hy + ancho), 0, 2.05)}")
        elif sentido == "adentro_der":   # bisagra a la derecha, abierta 90°
            L.append(f"      color(\"#8b5a2b\") {c((hx - 0.04, hy, hx, hy + ancho), 0, 2.05)}")
        else:                      # puerta del baño abierta 90° hacia el ambiente
            L.append(f"      color(\"#d9c7a7\") {c((hx, hy - 0.04, hx + ancho, hy), 0, 2.0)}")
    L += ["    }", "  }", "}"]
    S2 = g["ductos"]["S2"]
    bx1, by1 = g["bano"][2], g["bano"][3]
    tx, ty, tz = g["tablero"]
    L += ["module equipo(alto, muebles=true) {",
          "  // --- lo que se entrega: artefactos, mesada con pileta, termocalefón, tablero",
          f"  ducha({X0},{by1 - 0.90:.2f}); inodoro_f(0.90,{Y0}); lavatorio_o({bx1},0.78);",
          f"  mesada(4.30,{S2[0] - 0.05:.2f},{Y0},false); pileta(4.30,{Y0});",
          f"  tablero({tx - 0.05:.2f},{ty},{tz});",
          f"  if (alto) termo_v({X0 + 0.20},{Y0 + 0.25});",
          "  // --- lo que pone el inquilino",
          "  if (muebles) {",
          f"  heladera(3.00,{Y0}); lavarropas(3.67,{Y0}); anafe(5.40,{Y0});",
          "  mesa(4.55,1.95); silla(3.85,1.95); silla(5.25,1.95);",
          f"  alfombra(3.45,3.05,2.0,1.65); sofa_der({X1 - 0.85},2.95,1.80); ratona(4.35,3.45); planta(5.10,4.55);",
          f"  biblioteca(2.80,3.15,0.35,{Y1 - 3.15:.2f},1.80); tv_pared(3.15,3.50);",
          f"  ropero({X0},2.15,1.70,0.60); cama_izq({X0},{Y1 - 1.40}); repisa(0.40,{Y1 - 0.20},1.40);",
          f"  if (alto) {{ split(2.00,{Y0},2.22); ventilador(4.6,3.1,{H}); ventilador(1.1,4.1,{H}); }}",
          "  }",
          "}",
          "module unidad_tipo(corte=false, equipo=true, techo=true, muebles=true) {",
          f"  color(\"#9e9e9e\") translate([0,0,-0.10]) cube([{W},{D},0.10]);",
          f"  color(\"#d8c6a3\") translate([{t},{t},0]) cube([{X1 - X0},{Y1 - Y0},0.01]);",
          f"  muros(corte ? 1.50 : {H});",
          "  if (equipo) intersection() { equipo(!corte, muebles); "
          f"color(\"#555555\") translate([-1,-1,-1]) cube([{W + 2},{D + 2},(corte ? 1.85 : 9) + 1]); }}",
          f"  if (techo) color(\"#a9a9a9\") translate([0,0,{H}]) cube([{W},{D},{e}]);",
          "}",
          "",
          "corte = true; equipo = true; techo = false; muebles = true;  // muebles=false: como se entrega",
          "unidad_tipo(corte, equipo, techo, muebles);", ""]
    (SALIDA / "unidad.scad").write_text("\n".join(L))


def scad_conjunto(cfg, I):
    u, C = cfg["unidad"], cfg["conjunto"]
    W, D, H, e = u["frente"], u["fondo"], u["altura_libre"], u["espesor_losa"]
    niv = I["nivel"]
    pw, ew = C["pasarela_ancho"], C["escalera_ancho"]
    yg0, yg1 = I["miny"] + D + pw, I["techo"] - D - pw
    yc = I["yc"]
    V = [[round(a, 3), round(b, 3)] for a, b in I["lote"].exterior.coords]
    L = ["// Generado por planos.py — conjunto en el lote. etapa = 1 (solo planta baja) o 2 (con planta alta)",
         "use <unidad.scad>", "$fn = 24;", "etapa = 2;",
         f"color(\"#a9d18e\") translate([0,0,-0.16]) linear_extrude(0.02) polygon({V});"]
    for g in getattr(I["circulacion"], "geoms", [I["circulacion"]]):
        L.append(f"color(\"#cfcfcf\") translate([0,0,-0.14]) linear_extrude(0.03) "
                 f"polygon({[[round(a, 3), round(b, 3)] for a, b in g.exterior.coords]});")

    def colocar(q, z, extra=""):
        if q["espejo"]:
            return f"translate([{q['x']:.3f},{q['y'] + D:.3f},{z:.2f}]) mirror([0,1,0]) {extra}"
        return f"translate([{q['x']:.3f},{q['y']:.3f},{z:.2f}]) {extra}"

    for q in I["unidades"]:
        L.append(colocar(q, 0, "unidad_tipo(false, false, true);"))
        L.append("if (etapa == 2) " + colocar(q, niv, "{ unidad_tipo(false, false, false); "
                 f"color(\"#7f8c99\") translate([-0.05,-0.30,{H}]) cube([{W + 0.1},{D + 0.30},0.06]); }}"))
    # pasarelas (losa volada construida en etapa 1: hoy funciona como alero)
    for r in I["pasarelas"]:
        L.append(f"color(\"#9aa5b1\") {c(r, H, e)}")
    L.append("if (etapa == 2) {")
    for (x0, y0, x1, y1), borde in zip(I["pasarelas"], (I["pasarelas"][0][3], I["pasarelas"][1][1])):
        L.append(f"  color(\"#2c3e50\") {c((x0, borde - 0.02, x1, borde + 0.02), niv + 0.95, 0.05)}")
        n_p = int((x1 - x0) // 1.5) + 1
        for k in range(n_p + 1):
            xp = min(x0 + k * 1.5, x1 - 0.04)
            L.append(f"  color(\"#2c3e50\") {c((xp, borde - 0.02, xp + 0.04, borde + 0.02), niv, 0.95)}")
    nesc = I["escalones"]
    h_esc = niv / nesc
    for esc in I["escaleras"]:
        x0, x1 = esc["x0"], esc["x1"]
        hu = (x1 - x0) / (nesc - 1)
        for k in range(nesc - 1):
            z = (k + 1) * h_esc if esc["sube"] > 0 else (nesc - 1 - k) * h_esc
            L.append(f"  color(\"#c8a27a\") {c((x0 + k * hu, yc - ew / 2, x0 + (k + 1) * hu, yc + ew / 2), z - 0.05, 0.05)}")
        # zanca
        ang = math.degrees(math.atan2(niv, x1 - x0)) * (1 if esc["sube"] > 0 else -1)
        for ys in (yc - ew / 2, yc + ew / 2 - 0.05):
            z0 = 0 if esc["sube"] > 0 else niv
            L.append(f"  color(\"#2c3e50\") translate([{x0:.3f},{ys:.3f},{z0:.3f}]) rotate([0,{-ang:.3f},0]) "
                     f"cube([{math.hypot(x1 - x0, niv):.3f},0.05,0.12]);")
        p0, p1 = esc["puente"]
        L.append(f"  color(\"#9aa5b1\") {c((p0, yg0, p1, yg1), H, e)}")
    L.append("}")
    (SALIDA / "conjunto.scad").write_text("\n".join(L) + "\n")


def render_3d(I):
    if not (shutil.which("openscad") and shutil.which("xvfb-run")):
        print("openscad/xvfb-run no disponibles: se omiten las vistas 3D")
        return
    cx = (I["lote"].bounds[0] + I["lote"].bounds[2]) / 2
    cam_aerea = f"--camera=-36,{I['yc'] - 30:.1f},44,{cx + 4:.1f},{I['yc']:.1f},0"
    vistas = [
        # (archivo, fuente, definiciones, cámara ojo_x,y,z,centro_x,y,z)
        ("unidad_3d_a.png", "unidad.scad", [], "--camera=9.5,-6.0,9.0,3.2,2.5,0.4"),
        ("unidad_3d_b.png", "unidad.scad", [], "--camera=-3.5,10.5,9.0,3.4,2.2,0.4"),
        ("unidad_3d_entrega.png", "unidad.scad", ["-D", "muebles=false"], "--camera=-3.5,10.5,9.0,3.4,2.2,0.4"),
        ("conjunto_etapa1_3d.png", "conjunto.scad", ["-D", "etapa=1"], cam_aerea),
        ("conjunto_etapa2_3d.png", "conjunto.scad", ["-D", "etapa=2"], cam_aerea),
        ("conjunto_pasillo_3d.png", "conjunto.scad", ["-D", "etapa=2"],
         f"--camera={I['ext']['N'][0] - 7:.2f},{I['yc'] - 0.6:.2f},4.2,{I['ext']['N'][0] + 12:.2f},{I['yc']:.2f},2.2"),
    ]
    for salida, fuente, defs, cam in vistas:
        cmd = ["xvfb-run", "-a", "openscad", "-o", salida, "--imgsize=1600,1100", "--colorscheme=Tomorrow",
               "--projection=p", cam, *defs, fuente]
        r = subprocess.run(cmd, cwd=SALIDA, capture_output=True, text=True)
        if r.returncode:
            print(f"Error renderizando {salida}:\n{r.stderr[-800:]}")


# =================================================================== resumen
def resumen(cfg, I, g):
    u, N, L, e, C = cfg["unidad"], cfg["normas"], cfg["lote"], cfg["estimacion"], cfg["conjunto"]
    W, D, t, H, P = u["frente"], u["fondo"], u["espesor_muro"], u["altura_libre"], u["paso_entre_ejes"]
    n = len(I["unidades"])
    A_lote = I["lote"].area
    A_u = P * D
    huella = I["ocupado"].area
    libre = A_lote - huella
    rec = I["fondo"].area
    chk = [
        ("Superficie por unidad ≥ mínimo", A_u >= N["superficie_min_unidad"] - 1e-6,
         f"{A_u:.2f} m² ≥ {N['superficie_min_unidad']:.0f} m²"),
        ("Área libre ≥ 25 % del terreno (Ley 3966 art. 261)", libre >= N["area_libre_min"] * A_lote,
         f"{libre:.1f} m² = {libre / A_lote * 100:.1f} % (mín. {N['area_libre_min'] * A_lote:.0f} m²)"),
        ("Área recreativa ≥ 50 % del área libre mínima (art. 261)", rec >= I["rec_min"],
         f"{rec:.1f} m² (mín. {I['rec_min']:.0f} m²)"),
        (f"Retiro frontal ≥ {N['retiro_frente']:.1f} m", True, "aplicado a unidades y escaleras"),
        ("Escaleras dentro del lote", I["esc_dentro"], f"{I['escalones']} escalones de "
         f"{I['nivel'] / I['escalones'] * 100:.1f} cm, largo {I['largo_esc']:.2f} m"),
    ]
    perim = 2 * (W + D)
    vanos = sum((b - a) * h for a, b, _, _, h in g["aberturas"])
    muro = perim * H - vanos
    tab = (1.60 + 0.10 + 1.90 + 0.10) * H - 0.70 * 2.0
    ladr = (muro + tab) * e["ladrillos_por_m2_muro"] * (1 + e["desperdicio"])
    ahorro = (n - 2) * D * H * e["ladrillos_por_m2_muro"]
    filas = "\n".join(f"| {nom} | {'✅' if ok else '❌'} | {det} |" for nom, ok, det in chk)
    txt = f"""# {cfg['proyecto']}

## Resultado
- **Etapa 1:** {n} monoambientes de **{A_u:.1f} m²** en planta baja ({I['n_fila']['S']} + {I['n_fila']['N']}),
  en dos filas enfrentadas sobre un pasillo común de **{I['pasillo']:.2f} m**.
- **Etapa 2:** {n} monoambientes **independientes** más en planta alta, con la misma planta tipo,
  apilados para que coincidan los baños y las cocinas. Se llega por **2 escaleras comunes**, una adelante
  y otra al fondo, y **pasarelas de {C['pasarela_ancho']:.2f} m**.
- **Total: {2 * n} monoambientes.**
- Superficie del lote (polígono modelado): {A_lote:.1f} m² (título: {L['superficie_titulo']:.0f} m²).

## Verificación con los parámetros cargados
| Requisito | | Detalle |
|---|---|---|
{filas}
| FOS (ocupación del suelo) | ℹ️ | {huella / A_lote * 100:.1f} % |
| FOT etapa 1 / etapa 2 | ℹ️ | {huella / A_lote:.2f} / {2 * huella / A_lote:.2f} |

## Por unidad
| Concepto | Cantidad |
|---|---|
| Superficie (a ejes de medianeras) | {A_u:.2f} m² |
| Superficie interior | {(W - 2 * t) * (D - 2 * t):.2f} m² |
| Baño | {1.60 * 1.90:.2f} m² |
| Muros (descontando vanos) | {muro:.1f} m² |
| Tabiques | {tab:.1f} m² |
| Ladrillos aprox. ({e['ladrillos_por_m2_muro']}/m² + {e['desperdicio'] * 100:.0f} %) | {ladr:,.0f} u |

## Conjunto
| Concepto | Etapa 1 | Etapa 2 (acumulado) |
|---|---|---|
| Unidades | {n} | {2 * n} |
| Superficie cubierta | {n * A_u:.0f} m² | {2 * n * A_u:.0f} m² |
| Ladrillos aprox. (medianeras compartidas) | {n * ladr - ahorro:,.0f} u | {2 * (n * ladr - ahorro):,.0f} u |
| Pasarelas | losa volada {C['pasarela_ancho']:.2f} m (alero) | + barandas, 2 escaleras y 2 puentes |

Áreas en planta baja: acceso {I['frente'].area:.0f} m² · área común recreativa {rec:.0f} m² ·
pasillo {I['circulacion'].area:.0f} m².
"""
    (SALIDA / "resumen.md").write_text(txt)
    return chk, txt


def main():
    cfg = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else RAIZ / "lambare.json").read_text())
    if SALIDA.exists():
        shutil.rmtree(SALIDA)
    SALIDA.mkdir()
    g = unidad(cfg["unidad"])
    dibujar_unidad(cfg, g)
    dibujar_electrica(cfg, g)
    dibujar_sanitaria(cfg, g)
    dxf_unidad(g)
    I = implantar(cfg)
    chk, txt = resumen(cfg, I, g)
    dibujar_implantacion(cfg, I, chk)
    dibujar_corte(cfg, I)
    scad_unidad(cfg, g)
    scad_conjunto(cfg, I)
    render_3d(I)
    import presupuesto
    pres = presupuesto.generar(cfg, I, g)
    import propuesta
    propuesta.generar(cfg, I, g, pres, chk)
    print(txt)
    print("Presupuesto por unidad: PB Gs {:,.0f} · PA Gs {:,.0f}".format(pres["PB"]["total"], pres["PA"]["total"]))
    print(f"Archivos en {SALIDA}")


if __name__ == "__main__":
    main()
