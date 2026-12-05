#!/usr/bin/env python3
"""Generador paramétrico de planos para casas monoambiente económicas.

Lee casas.json y genera en salida/:
  planta.pdf / planta.png / planta.dxf            planta acotada de un módulo
  implantacion.pdf / implantacion.png / .dxf      ubicación de N casas en el lote
  casa.scad / conjunto.scad                       modelos 3D para OpenSCAD
  resumen.md                                      superficies y cómputo aproximado

Uso: python3 planos.py [config.json]
"""
import json
import math
import sys
from pathlib import Path

import ezdxf
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Arc, Rectangle  # noqa: E402

RAIZ = Path(__file__).resolve().parent
SALIDA = RAIZ / "salida"


# ----------------------------------------------------------------- geometría
def recortar(rect, eje, huecos):
    """Divide un muro rectangular quitando los huecos [(inicio, fin), ...] sobre el eje 'x' o 'y'."""
    x0, y0, x1, y1 = rect
    a, b = (x0, x1) if eje == "x" else (y0, y1)
    piezas, cur = [], a
    for h0, h1 in sorted(huecos):
        h0, h1 = max(h0, a), min(h1, b)
        if h1 <= h0:
            continue
        if h0 > cur:
            piezas.append((cur, h0))
        cur = max(cur, h1)
    if cur < b:
        piezas.append((cur, b))
    if eje == "x":
        return [(p0, y0, p1, y1) for p0, p1 in piezas]
    return [(x0, p0, x1, p1) for p0, p1 in piezas]


def geometria(m):
    W, D = m["ancho_exterior"], m["fondo_exterior"]
    t, ti = m["espesor_muro_exterior"], m["espesor_muro_interior"]
    bano, coc, pp = m["bano"], m["cocina"], m["puerta_principal"]

    # aberturas sobre muros exteriores: (muro, inicio, fin, datos)
    aberturas = [("frente", pp["desde_izquierda"], pp["desde_izquierda"] + pp["ancho"],
                  {"tipo": "puerta", "alto": pp["alto"], "antepecho": 0.0})]
    for v in m["ventanas"]:
        ini = v.get("desde_izquierda", v.get("desde_frente"))
        aberturas.append((v["muro"], ini, ini + v["ancho"],
                          {"tipo": "ventana", "alto": v["alto"], "antepecho": v["antepecho"]}))

    def huecos(nombre):
        return [(a, b) for mu, a, b, _ in aberturas if mu == nombre]

    muros = []
    muros += recortar((0, 0, W, t), "x", huecos("frente"))
    muros += recortar((0, D - t, W, D), "x", huecos("fondo"))
    muros += recortar((0, t, t, D - t), "y", huecos("izquierda"))
    muros += recortar((W - t, t, W, D - t), "y", huecos("derecha"))

    # baño en la esquina trasera derecha
    bx1, by1 = W - t, D - t
    bx0, by0 = bx1 - bano["ancho_interior"], by1 - bano["fondo_interior"]
    pb0 = bx0 + 0.10
    pb1 = pb0 + bano["ancho_puerta"]
    muros_int = [(bx0 - ti, by0 - ti, bx0, by1)]
    muros_int += recortar((bx0 - ti, by0 - ti, bx1, by0), "x", [(pb0, pb1)])

    return {
        "W": W, "D": D, "t": t, "ti": ti, "aberturas": aberturas,
        "muros": muros, "muros_int": muros_int,
        "bano": (bx0, by0, bx1, by1), "puerta_bano": (pb0, pb1, by0 - ti, by0),
        "mesada": (t, D - t - coc["fondo_mesada"], t + coc["largo_mesada"], D - t),
    }


def pos_abertura(g, muro, a, b):
    """Rectángulo del vano en planta."""
    W, D, t = g["W"], g["D"], g["t"]
    return {"frente": (a, 0, b, t), "fondo": (a, D - t, b, D),
            "izquierda": (0, a, t, b), "derecha": (W - t, a, W, b)}[muro]


# ----------------------------------------------------------------- planta 2D
def cota(ax, p1, p2, off, texto=None, color="#1f4e79"):
    (x1, y1), (x2, y2) = p1, p2
    horiz = abs(y1 - y2) < 1e-9
    if horiz:
        y = y1 + off
        ax.plot([x1, x1], [y1, y + math.copysign(0.08, off)], lw=0.4, color=color)
        ax.plot([x2, x2], [y2, y + math.copysign(0.08, off)], lw=0.4, color=color)
        ax.annotate("", (x1, y), (x2, y), arrowprops=dict(arrowstyle="<->", lw=0.6, color=color))
        ax.text((x1 + x2) / 2, y + math.copysign(0.06, off), texto or f"{abs(x2 - x1):.2f}",
                ha="center", va="bottom" if off > 0 else "top", fontsize=7, color=color)
    else:
        x = x1 + off
        ax.plot([x1, x + math.copysign(0.08, off)], [y1, y1], lw=0.4, color=color)
        ax.plot([x2, x + math.copysign(0.08, off)], [y2, y2], lw=0.4, color=color)
        ax.annotate("", (x, y1), (x, y2), arrowprops=dict(arrowstyle="<->", lw=0.6, color=color))
        ax.text(x + math.copysign(0.06, off), (y1 + y2) / 2, texto or f"{abs(y2 - y1):.2f}",
                ha="left" if off > 0 else "right", va="center", rotation=90, fontsize=7, color=color)


def rect(ax, r, **kw):
    x0, y0, x1, y1 = r
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, **kw))


def dibujar_planta(cfg, g):
    m = cfg["modelo"]
    W, D, t = g["W"], g["D"], g["t"]
    fig, ax = plt.subplots(figsize=(8.27, 11.69))  # A4 vertical
    for r in g["muros"] + g["muros_int"]:
        rect(ax, r, fc="#333", ec="#000", lw=0.5)

    for muro, a, b, d in g["aberturas"]:
        x0, y0, x1, y1 = pos_abertura(g, muro, a, b)
        if d["tipo"] == "ventana":
            rect(ax, (x0, y0, x1, y1), fc="white", ec="#000", lw=0.5)
            if muro in ("frente", "fondo"):
                ax.plot([x0, x1], [(y0 + y1) / 2] * 2, color="#000", lw=0.5)
            else:
                ax.plot([(x0 + x1) / 2] * 2, [y0, y1], color="#000", lw=0.5)
        else:  # puerta principal abre hacia adentro
            ax.plot([x0, x0], [y1, y1 + (x1 - x0)], color="#000", lw=0.8)
            ax.add_patch(Arc((x0, y1), 2 * (x1 - x0), 2 * (x1 - x0), theta1=0, theta2=90, lw=0.5, ls="--"))

    # puerta del baño (abre hacia el ambiente)
    pb0, pb1, py0, _ = g["puerta_bano"]
    ax.plot([pb0, pb0], [py0, py0 - (pb1 - pb0)], color="#000", lw=0.8)
    ax.add_patch(Arc((pb0, py0), 2 * (pb1 - pb0), 2 * (pb1 - pb0), theta1=270, theta2=360, lw=0.5, ls="--"))

    # equipamiento orientativo
    gris = dict(fc="none", ec="#777", lw=0.6)
    bx0, by0, bx1, by1 = g["bano"]
    rect(ax, (bx1 - 0.90, by1 - 0.90, bx1, by1), **gris)                        # ducha
    ax.text(bx1 - 0.45, by1 - 0.45, "ducha", ha="center", va="center", fontsize=6, color="#777")
    rect(ax, (bx0 + 0.05, by1 - 0.70, bx0 + 0.45, by1 - 0.05), **gris)          # inodoro
    ax.text(bx0 + 0.25, by1 - 0.375, "WC", ha="center", va="center", fontsize=5, color="#777")
    rect(ax, (bx0 + 0.05, by0 + 0.75, bx0 + 0.45, by0 + 1.20), **gris)          # lavatorio
    ax.text(bx0 + 0.25, by0 + 0.975, "lav.", ha="center", va="center", fontsize=5, color="#777")
    rect(ax, g["mesada"], **gris)
    mx0, my0, mx1, my1 = g["mesada"]
    ax.text((mx0 + mx1) / 2, (my0 + my1) / 2, "mesada / anafe", ha="center", va="center", fontsize=6, color="#777")
    rect(ax, (W - t - 1.40, t + 0.30, W - t, t + 2.20), **gris)                  # cama 2 plazas
    ax.text(W - t - 0.70, t + 1.25, "cama\n1.40x1.90", ha="center", va="center", fontsize=6, color="#777")
    rect(ax, (t + 0.40, 2.6, t + 1.20, 3.4), **gris)                              # mesa
    ax.text(t + 0.80, 3.0, "mesa", ha="center", va="center", fontsize=6, color="#777")

    # rótulos de ambientes
    ai = (W - 2 * t) * (D - 2 * t)
    ab = (bx1 - bx0) * (by1 - by0)
    ax.text(W * 0.40, D * 0.45, f"ESTAR / DORMIR / COCINA\n{ai - ab - (bx1 - bx0 + g['ti']) * g['ti'] - (by1 - by0 + g['ti']) * g['ti']:.1f} m²",
            ha="center", va="center", fontsize=8, weight="bold")
    ax.text((bx0 + bx1) / 2, by0 + 0.35, f"BAÑO\n{ab:.1f} m²", ha="center", va="center", fontsize=7, weight="bold")

    # cotas
    cota(ax, (0, 0), (W, 0), -0.55)
    cota(ax, (0, 0), (0, D), -0.55)
    cota(ax, (t, D), (W - t, D), 0.35)
    cota(ax, (W, t), (W, D - t), 0.35)
    cota(ax, (bx0, D), (bx1, D), 0.75)
    cota(ax, (W, by0), (W, by1), 0.75)
    pp = m["puerta_principal"]
    cota(ax, (0, 0), (pp["desde_izquierda"], 0), -0.25)
    cota(ax, (pp["desde_izquierda"], 0), (pp["desde_izquierda"] + pp["ancho"], 0), -0.25)

    ax.set_xlim(-1.2, W + 1.4)
    ax.set_ylim(-1.6, D + 1.4)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(f"{m['nombre']} — PLANTA  ({W:.2f} x {D:.2f} m = {W * D:.1f} m² cubiertos)", fontsize=10)
    fig.text(0.5, 0.04, f"Muro ext. {t * 100:.0f} cm · muro int. {g['ti'] * 100:.0f} cm · altura {m['altura_muros']:.2f} m · "
             "cotas en metros · equipamiento orientativo", ha="center", fontsize=7)
    for ext in ("pdf", "png"):
        fig.savefig(SALIDA / f"planta.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def dxf_planta(cfg, g):
    doc = ezdxf.new("R2010", setup=True, units=6)  # 6 = metros
    for capa, color in (("MUROS", 7), ("ABERTURAS", 4), ("EQUIPAMIENTO", 8), ("COTAS", 5), ("TEXTO", 2)):
        doc.layers.add(capa, color=color)
    msp = doc.modelspace()

    def poly(r, capa):
        x0, y0, x1, y1 = r
        msp.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True, dxfattribs={"layer": capa})

    for r in g["muros"] + g["muros_int"]:
        poly(r, "MUROS")
    for muro, a, b, d in g["aberturas"]:
        poly(pos_abertura(g, muro, a, b), "ABERTURAS")
    poly(g["mesada"], "EQUIPAMIENTO")
    W, D, t = g["W"], g["D"], g["t"]
    for p1, p2, base in (((0, 0), (W, 0), (0, -0.6)), ((t, D), (W - t, D), (0, D + 0.4))):
        msp.add_linear_dim(base=base, p1=p1, p2=p2, dimstyle="EZDXF", dxfattribs={"layer": "COTAS"}).render()
    for p1, p2, base in (((0, 0), (0, D), (-0.6, 0)), ((W, t), (W, D - t), (W + 0.4, 0))):
        msp.add_linear_dim(base=base, p1=p1, p2=p2, angle=90, dimstyle="EZDXF", dxfattribs={"layer": "COTAS"}).render()
    msp.add_text(cfg["modelo"]["nombre"], height=0.2, dxfattribs={"layer": "TEXTO"}).set_placement((0, D + 1.0))
    doc.saveas(SALIDA / "planta.dxf")


# ----------------------------------------------------------------- implantación
def implantar(cfg):
    L, m = cfg["lote"], cfg["modelo"]
    W, D, n = m["ancho_exterior"], m["fondo_exterior"], cfg["cantidad_casas"]
    sep, lat = L["separacion_entre_casas"], L["retiro_lateral"]
    util = L["ancho"] - 2 * lat
    cols = max(1, int((util + sep) // (W + sep)))
    pos = []
    for i in range(n):
        f, c = divmod(i, cols)
        x = lat + c * (W + sep)
        y = L["retiro_frente"] + f * (D + L["pasillo_acceso"])
        pos.append((x, y))
    filas = math.ceil(n / cols)
    fondo_usado = L["retiro_frente"] + filas * D + (filas - 1) * L["pasillo_acceso"]
    entra = fondo_usado <= L["fondo"] - lat and (cols * W + (cols - 1) * sep) <= util
    return pos, cols, filas, fondo_usado, entra


def dibujar_implantacion(cfg, pos, entra):
    L, m = cfg["lote"], cfg["modelo"]
    W, D = m["ancho_exterior"], m["fondo_exterior"]
    fig, ax = plt.subplots(figsize=(8.27, 11.69))
    rect(ax, (0, 0, L["ancho"], L["fondo"]), fc="#eef5e9", ec="#2d6a2d", lw=1.2, ls="--")
    for i, (x, y) in enumerate(pos, 1):
        rect(ax, (x, y, x + W, y + D), fc="#d9d9d9", ec="#000", lw=1)
        ax.text(x + W / 2, y + D / 2, f"C{i}\n{W * D:.0f} m²", ha="center", va="center", fontsize=8, weight="bold")
    ax.annotate("CALLE / FRENTE", (L["ancho"] / 2, -0.8), ha="center", fontsize=9)
    cota(ax, (0, 0), (L["ancho"], 0), -1.6)
    cota(ax, (0, 0), (0, L["fondo"]), -1.0)
    x0, y0 = pos[0]
    cota(ax, (0, y0), (x0, y0), -0.5, f"{x0:.2f}")
    cota(ax, (x0, 0), (x0, y0), -0.4, f"{y0:.2f}")
    if len(pos) > 1 and pos[1][1] == y0:
        cota(ax, (x0 + W, y0 + D), (pos[1][0], y0 + D), 0.3, f"{pos[1][0] - x0 - W:.2f}")
    ax.set_xlim(-2.5, L["ancho"] + 1.5)
    ax.set_ylim(-2.8, L["fondo"] + 1.5)
    ax.set_aspect("equal")
    ax.axis("off")
    estado = "ENTRA en el lote" if entra else "NO ENTRA en el lote: ajustar cantidad o medidas"
    ax.set_title(f"IMPLANTACIÓN — {len(pos)} x {m['nombre']} en lote {L['ancho']:.1f} x {L['fondo']:.1f} m\n{estado}", fontsize=10,
                 color="black" if entra else "red")
    for ext in ("pdf", "png"):
        fig.savefig(SALIDA / f"implantacion.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)

    doc = ezdxf.new("R2010", setup=True, units=6)
    doc.layers.add("LOTE", color=3)
    doc.layers.add("CASAS", color=7)
    msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0), (L["ancho"], 0), (L["ancho"], L["fondo"]), (0, L["fondo"])], close=True,
                       dxfattribs={"layer": "LOTE"})
    for i, (x, y) in enumerate(pos, 1):
        msp.add_lwpolyline([(x, y), (x + W, y), (x + W, y + D), (x, y + D)], close=True, dxfattribs={"layer": "CASAS"})
        msp.add_text(f"C{i}", height=0.4, dxfattribs={"layer": "CASAS"}).set_placement((x + W / 2, y + D / 2))
    doc.saveas(SALIDA / "implantacion.dxf")


# ----------------------------------------------------------------- 3D OpenSCAD
def scad(cfg, g, pos):
    m = cfg["modelo"]
    H, a = m["altura_muros"], m["alero_techo"]
    W, D = g["W"], g["D"]

    def cubo(r, z0, h):
        x0, y0, x1, y1 = r
        return f"translate([{x0:.3f},{y0:.3f},{z0:.3f}]) cube([{x1 - x0:.3f},{y1 - y0:.3f},{h:.3f}]);"

    lineas = ["// Generado por planos.py — unidades en metros", "module casa() {",
              f"  color(\"#bbbbbb\") translate([0,0,-0.10]) cube([{W},{D},0.10]); // contrapiso",
              "  color(\"#c96f4a\") difference() {", "    union() {"]
    t = g["t"]
    ext = [(0, 0, W, t), (0, D - t, W, D), (0, t, t, D - t), (W - t, t, W, D - t)]
    lineas += [f"      {cubo(r, 0, H)}" for r in ext]
    lineas += ["    }"]
    for muro, a0, b0, d in g["aberturas"]:
        x0, y0, x1, y1 = pos_abertura(g, muro, a0, b0)
        r = (x0 - 0.01, y0 - 0.01, x1 + 0.01, y1 + 0.01)
        lineas.append(f"    {cubo(r, d['antepecho'], d['alto'])}")
    lineas += ["  }", "  color(\"#e0d6c8\") difference() {", "    union() {"]
    lineas += [f"      {cubo(r, 0, H)}" for r in g["muros_int"]]
    pb0, pb1, py0, py1 = g["puerta_bano"]
    lineas += ["    }", f"    {cubo((pb0, py0 - 0.01, pb1, py1 + 0.01), 0, 2.0)}", "  }",
               f"  // techo de chapa a un agua (pendiente hacia el fondo), alero {a} m",
               f"  color(\"#7a8a99\", 0.85) translate([{-a},{-a},{H + 0.25}]) rotate([-atan(0.25/{D}),0,0]) cube([{W + 2 * a},{D + 2 * a},0.05]);",
               "}", ""]
    (SALIDA / "casa.scad").write_text("\n".join(lineas + ["casa();", ""]))
    L = cfg["lote"]
    conj = ["use <casa.scad>", "// Conjunto en el lote",
            f"color(\"#9fcf8f\") translate([0,0,-0.12]) cube([{L['ancho']},{L['fondo']},0.01]);"]
    conj += [f"translate([{x:.2f},{y:.2f},0]) casa();" for x, y in pos]
    (SALIDA / "conjunto.scad").write_text("\n".join(conj) + "\n")


# ----------------------------------------------------------------- resumen
def resumen(cfg, g, cols, filas, fondo_usado, entra):
    m, L, e, n = cfg["modelo"], cfg["lote"], cfg["estimacion"], cfg["cantidad_casas"]
    W, D, t, ti, H = g["W"], g["D"], g["t"], g["ti"], m["altura_muros"]
    perim_eje = 2 * ((W - t) + (D - t))
    bx0, by0, bx1, by1 = g["bano"]
    largo_int = (by1 - by0 + ti) + (bx1 - bx0 + ti)
    vanos = sum((b - a) * d["alto"] for _, a, b, d in g["aberturas"])
    vano_pb = (g["puerta_bano"][1] - g["puerta_bano"][0]) * 2.0
    muro_ext = perim_eje * H - vanos
    muro_int = largo_int * H - vano_pb
    ladr = (muro_ext + muro_int) * e["ladrillos_por_m2_muro"] * (1 + e["desperdicio"])
    techo = (W + 2 * m["alero_techo"]) * (D + 2 * m["alero_techo"])
    cub = W * D
    util = (W - 2 * t) * (D - 2 * t)
    nv = sum(1 for _, _, _, d in g["aberturas"] if d["tipo"] == "ventana")
    txt = f"""# Resumen — {m['nombre']}

## Por casa
| Concepto | Cantidad |
|---|---|
| Superficie cubierta | {cub:.2f} m² |
| Superficie interior útil (bruta) | {util:.2f} m² |
| Baño | {(bx1 - bx0) * (by1 - by0):.2f} m² |
| Muro exterior (descontando vanos) | {muro_ext:.2f} m² |
| Muro interior | {muro_int:.2f} m² |
| Ladrillos aprox. ({e['ladrillos_por_m2_muro']}/m² + {e['desperdicio'] * 100:.0f}% desperdicio) | {ladr:,.0f} u |
| Contrapiso / piso | {cub:.2f} m² |
| Techo (con alero {m['alero_techo']} m) | {techo:.2f} m² |
| Revoque interior + exterior (ambas caras aprox.) | {2 * muro_ext + 2 * muro_int:.2f} m² |
| Puertas | 1 exterior {m['puerta_principal']['ancho']:.2f} m + 1 baño {m['bano']['ancho_puerta']:.2f} m |
| Ventanas | {nv} |

## Conjunto ({n} casas)
| Concepto | Cantidad |
|---|---|
| Superficie cubierta total | {n * cub:.2f} m² |
| Ladrillos aprox. | {n * ladr:,.0f} u |
| Techo total | {n * techo:.2f} m² |
| Lote | {L['ancho']:.2f} x {L['fondo']:.2f} m = {L['ancho'] * L['fondo']:.2f} m² |
| Ocupación del suelo (FOS) | {n * cub / (L['ancho'] * L['fondo']) * 100:.1f} % |
| Distribución | {cols} por fila, {filas} fila(s); fondo usado {fondo_usado:.2f} m |
| ¿Entra en el lote? | {'Sí' if entra else '**NO** — ajustar'} |

> Cómputo orientativo para anteproyecto. Verificar retiros, FOS y normativa con la municipalidad,
> y estructura (vigas, pilares, fundación) con un profesional matriculado.
"""
    (SALIDA / "resumen.md").write_text(txt)
    return txt


def main():
    cfg = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else RAIZ / "casas.json").read_text())
    SALIDA.mkdir(exist_ok=True)
    g = geometria(cfg["modelo"])
    dibujar_planta(cfg, g)
    dxf_planta(cfg, g)
    pos, cols, filas, fondo_usado, entra = implantar(cfg)
    dibujar_implantacion(cfg, pos, entra)
    scad(cfg, g, pos)
    print(resumen(cfg, g, cols, filas, fondo_usado, entra))
    print(f"Archivos generados en {SALIDA}")


if __name__ == "__main__":
    main()
