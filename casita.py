#!/usr/bin/env python3
"""Casita para perro de ladrillo común y cemento: modelo 3D por pasos, planos acotados,
cómputo de materiales, presupuesto en guaraníes y guía paso a paso en PDF.

Uso:  python3 casita.py [casita.json]
Todo en centímetros. Ejes: x = ancho (frente), y = profundidad (0 = cara del frente), z = altura (0 = suelo natural).
"""
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                      # noqa: E402
from matplotlib.patches import Polygon as MPoly, Rectangle, FancyArrowPatch, Circle   # noqa: E402

RAIZ = Path(__file__).resolve().parent
SALIDA = RAIZ / "salida"


# ============================================================== geometría
def geometria(c):
    lb, eb, hb = c["ladrillo"]
    j = c["junta"]
    m, h = lb + j, hb + j                                  # módulo horizontal y vertical (26 / 6,5)
    W = D = round(c["ladrillos_por_lado"] * m - j, 2)      # exterior en bruto (sin revoque)
    e = eb                                                 # muro de 12 (ladrillo de soga)
    ns = c["hiladas_sobreelevacion"]
    r = c["revoque"]
    lh, eh, hh_ = c["ladrillo_hueco"]
    mh, hh = lh + j, hh_ + j                               # módulo del ladrillo hueco (25 / 19)
    nc, nh = c["hiladas_comun"], c["hiladas_hueco"]
    zc = nc * h                                            # arriba del ladrillo común (empieza el hueco)
    # hiladas: (k, tipo, z de base, alto del módulo, largo de pieza, alto de pieza)
    hil = [(k, "comun", k * h, h, lb, hb) for k in range(nc)]
    hil += [(nc + i, "hueco", zc + i * hh, hh, lh, hh_) for i in range(nh)]
    FZ = ns * h                                            # piso terminado (atrás); adelante baja la caída
    zm = zc + nh * hh                                      # arriba de la última hilada
    zv = zm + c["viga_alto"]                               # arriba de la viga = abajo de la losa
    zl = zv + c["losa_espesor"]
    pz0 = c["puerta_hilada_umbral"] * h
    pz1 = zc + c["puerta_hiladas_hueco"] * hh
    px0 = c["puerta_desde_borde"]
    px1 = px0 + c["puerta_ancho"]
    g = dict(lb=lb, eb=eb, hb=hb, j=j, m=m, h=h, W=W, D=D, e=e, r=r, FZ=FZ, FZf=FZ - c["caida_piso"],
             zm=zm, zv=zv, zl=zl, puerta=(px0, px1, pz0, pz1), ns=ns, nc=nc, nh=nh, zc=zc, hh=hh, hil=hil,
             lh=lh, hh_=hh_)
    g["z_carpeta"] = FZ - c["carpeta"]
    g["z_contrapiso"] = g["z_carpeta"] - c["contrapiso"]
    g["libre"] = zv - FZ
    g["interior_bruto"] = W - 2 * e
    g["interior"] = W - 2 * e - 2 * r
    g["losa"] = (-c["alero_costados"], W + c["alero_costados"], -c["alero_frente"], D + c["alero_fondo"])
    g["k_vent"] = hil[-1][0]
    g["zv0"] = hil[-1][2] + j
    g["vent_alto"] = hil[-1][5]
    g["vent"] = [(mu, a, b) for mu, a, b in c["ventilaciones"]]
    g["desague"] = (c["desague_x"], g["FZf"] - 2.5, 2.5)            # x, z centro, radio (PVC Ø50)
    g["perim_eje"] = 4 * (W - e)                                     # perímetro por el eje del muro
    return g


def ladrillos(c, g):
    """Ladrillos hilada por hilada (traba). Devuelve [(k, muro, x0, y0, x1, y1, z0, tipo, alto)]."""
    W, D, e, j = g["W"], g["D"], g["e"], g["j"]
    px0, px1, pz0, pz1 = g["puerta"]
    xd, zd, rd = g["desague"]
    hue = {}
    for k, tipo, z, hm, lp, hp in g["hil"]:
        if z + 0.1 >= pz0 and z + hm <= pz1 + 0.1:
            hue[("frente", k)] = [(px0, px1)]
        if z <= zd - rd < z + hm:
            hue[("frente", k)] = [(xd - rd - 0.5, xd + rd + 0.5)]
    for mu, a, b in g["vent"]:
        hue.setdefault((mu, g["k_vent"]), []).append((a, b))
    out = []
    for k, tipo, z, hm, lp, hp in g["hil"]:
        par = k % 2 == 0
        tramos = {"frente": (0, W) if par else (e + j, W - e - j), "fondo": (0, W) if par else (e + j, W - e - j),
                  "izq": (e + j, D - e - j) if par else (0, D), "der": (e + j, D - e - j) if par else (0, D)}
        for muro, (a, b) in tramos.items():
            x = a
            while x < b - 0.01:
                piezas = [(x, min(x + lp, b))]
                for o0, o1 in hue.get((muro, k), []):
                    nuevas = []
                    for p0, p1 in piezas:
                        if p1 <= o0 or p0 >= o1:
                            nuevas.append((p0, p1))
                        else:
                            if o0 - p0 >= 3:
                                nuevas.append((p0, o0))
                            if p1 - o1 >= 3:
                                nuevas.append((o1, p1))
                    piezas = nuevas
                for p0, p1 in piezas:
                    if muro == "frente":
                        bx = (p0, 0, p1, e)
                    elif muro == "fondo":
                        bx = (p0, D - e, p1, D)
                    elif muro == "izq":
                        bx = (0, p0, e, p1)
                    else:
                        bx = (W - e, p0, W, p1)
                    out.append((k, muro) + bx + (z, tipo, hp))
                x += lp + j
    return out


def vent_caja(g, mu, a, b, pad):
    """Hueco de ventilación como caja (pos, tam) que atraviesa el muro, con 'pad' de más a cada lado."""
    W, D, e = g["W"], g["D"], g["e"]
    z0, hv = g["zv0"], g["vent_alto"]
    y0 = {"frente": 0, "fondo": D - e}.get(mu)
    x0 = {"izq": 0, "der": W - e}.get(mu)
    if y0 is not None:
        return (a, y0 - pad, z0), (b - a, e + 2 * pad, hv)
    return (x0 - pad, a, z0), (e + 2 * pad, b - a, hv)


# ============================================================== 3D (OpenSCAD)
def scad(c, g, L_):
    W, D, e, h, FZ, zm, zv, zl = g["W"], g["D"], g["e"], g["h"], g["FZ"], g["zm"], g["zv"], g["zl"]
    px0, px1, pz0, pz1 = g["puerta"]
    lx0, lx1, ly0, ly1 = g["losa"]
    xd, zd, rd = g["desague"]
    ci = c["cimiento_ancho"]
    ce = e / 2 - ci / 2                                    # borde exterior del cimiento
    pa = c["pendiente_techo"]
    S = ["// casita.scad — generado por casita.py. Variables: paso (1..8), final, corte",
         "paso = 8; final = true; corte = false; cx = %.1f;" % ((px0 + px1) / 2),
         "$fn = 20;",
         'C_NUEVO = "#f2b134"; C_LAD = "#b5543a"; C_LAD2 = "#a8492f"; C_MORT = "#a7a196"; C_HUE = "#d27b52"; C_HUE2 = "#c86f47"; C_HORM = "#a3a19a";',
         'C_TIERRA = "#cbb68f"; C_RELL = "#8d6e4c"; C_MAD = "#c8a27a"; C_HIERRO = "#3d3d3d"; C_PVC = "#d8d8d8";',
         'C_REV = "#efe4cf"; C_INT = "#bcb7ad"; C_MEMB = "#f7f7f4";',
         "function col(p, base) = (!final && p == paso) ? C_NUEVO : base;",
         "module caja(p, pos, tam, base, hasta = 99) { if (paso >= p && paso <= hasta) color(col(p, base)) translate(pos) cube(tam); }",
         "module lad(p, pos, tam, c) { if (paso >= p) { color(c) translate(pos) cube(tam);",
         "  color(C_MORT) translate([pos[0] + 0.4, pos[1] + 0.4, pos[2] - 1]) cube([tam[0] - 0.8, tam[1] - 0.8, 1.01]); } }",
         "module barra(p, a, b, hasta = 7) { if (paso >= p && paso <= hasta) color(col(p, C_HIERRO)) hull() {",
         "  translate(a) cube(0.8, center = true); translate(b) cube(0.8, center = true); } }",
         "module todo() {"]
    # suelo con la zanja del cimiento
    S.append(f"color(C_TIERRA) translate([-70, -110, -2]) cube([{W + 140}, {D + 180}, 1.7]);")
    # 1. cimiento ciclópeo
    S.append(f"if (paso >= 1) color(col(1, C_HORM)) difference() {{ translate([{ce}, {ce}, {-c['cimiento_alto']}]) "
             f"cube([{W - 2 * ce}, {D - 2 * ce}, {c['cimiento_alto']}]);")
    S.append(f"  translate([{ce + ci}, {ce + ci}, {-c['cimiento_alto'] - 1}]) cube([{W - 2 * ce - 2 * ci}, "
             f"{D - 2 * ce - 2 * ci}, {c['cimiento_alto'] + 2}]); }}")
    # ladrillos: sobreelevación paso 2, muros paso 4 (hasta la hilada de la puerta) y 5 (resto)
    for i, (k, muro, x0, y0, x1, y1, z, tipo, hp) in enumerate(L_):
        p = 2 if k < g["ns"] else (4 if z < pz1 - 0.1 else 5)
        if tipo == "hueco":
            colr = "C_HUE" if (i * 7 + k * 3) % 5 else "C_HUE2"
        else:
            colr = "C_LAD" if (i * 7 + k * 3) % 5 else "C_LAD2"
        S.append(f"lad({p}, [{x0:.2f}, {y0:.2f}, {z + g['j']:.2f}], [{x1 - x0:.2f}, {y1 - y0:.2f}, {hp}], {colr});")
    # 2. relleno compactado
    S.append(f"caja(2, [{e}, {e}, 0], [{W - 2 * e}, {D - 2 * e}, {g['z_contrapiso']}], C_RELL);")
    # 3. contrapiso, carpeta, desagüe y vereda
    S.append(f"caja(3, [{e}, {e}, {g['z_contrapiso']}], [{W - 2 * e}, {D - 2 * e}, {c['contrapiso']}], C_HORM);")
    S.append(f"if (paso >= 8) color(col(8, C_INT)) hull() {{ translate([{e}, {e}, {g['z_carpeta']}]) "
             f"cube([{W - 2 * e}, 0.1, {g['FZf'] - g['z_carpeta']}]);")
    S.append(f"  translate([{e}, {D - e - 0.1}, {g['z_carpeta']}]) cube([{W - 2 * e}, 0.1, {FZ - g['z_carpeta']}]); }}")
    S.append(f"if (paso >= 3) color(col(3, C_PVC)) translate([{xd}, {-6}, {zd}]) rotate([-90, 0, 0]) "
             f"difference() {{ cylinder(h = {e + 8}, r = {rd}); translate([0, 0, -1]) cylinder(h = {e + 10}, r = {rd - 0.3}); }}")
    S.append(f"if (paso >= 3) color(\"#444\") translate([{xd - 4}, {e + 0.5}, {g['FZf'] + 0.05}]) cube([8, 8, 0.2]);")
    S.append(f"caja(3, [0, {-c['vereda_fondo']}, 0], [{W}, {c['vereda_fondo']}, 7], C_HORM);")
    # 5. dintel y malla de ventilación
    for y in (3, e - 3):
        S.append(f"barra(5, [{px0 - 20}, {y}, {pz1 + 0.4}], [{px1 + 20}, {y}, {pz1 + 0.4}], 99);")
    for mu, a, b in g["vent"]:
        (vx, vy, vz), (sx, sy, sz) = vent_caja(g, mu, a, b, 0)
        if mu in ("frente", "fondo"):
            vy, sy = vy + e / 2 - 0.1, 0.2
        else:
            vx, sx = vx + e / 2 - 0.1, 0.2
        S.append(f"if (paso >= 5) color(\"#555\", 0.7) translate([{vx}, {vy}, {vz}]) cube([{sx}, {sy}, {sz}]);")
    # 6. encofrado y armadura
    S += _encofrado(c, g)
    cv = 2.5
    for zz in (zm + cv, zv - cv):
        for o in (cv, e - cv):
            S.append(f"barra(6, [2, {o}, {zz}], [{W - 2}, {o}, {zz}]);")
            S.append(f"barra(6, [2, {D - o}, {zz}], [{W - 2}, {D - o}, {zz}]);")
            S.append(f"barra(6, [{o}, 2, {zz}], [{o}, {D - 2}, {zz}]);")
            S.append(f"barra(6, [{W - o}, 2, {zz}], [{W - o}, {D - 2}, {zz}]);")
    est = []
    for t in range(6, int(W) - 5, c["estribo_paso"]):
        est += [("x", t, 0), ("x", t, D - e), ("y", t, 0), ("y", t, W - e)]
    for ax, t, o in est:
        a, b = o + 2, o + e - 2
        for (u0, w0), (u1, w1) in (((a, zm + 2), (b, zm + 2)), ((a, zv - 2), (b, zv - 2)),
                                   ((a, zm + 2), (a, zv - 2)), ((b, zm + 2), (b, zv - 2))):
            if ax == "x":
                S.append(f"barra(6, [{t}, {u0}, {w0}], [{t}, {u1}, {w1}]);")
            else:
                S.append(f"barra(6, [{u0}, {t}, {w0}], [{u1}, {t}, {w1}]);")
    mp = c["malla_paso"]
    y = ly0 + 3
    while y <= ly1 - 3:
        S.append(f"barra(6, [{lx0 + 3}, {y}, {zv + 3}], [{lx1 - 3}, {y}, {zv + 3}]);")
        y += mp
    x = lx0 + 3
    while x <= lx1 - 3:
        S.append(f"barra(6, [{x}, {ly0 + 3}, {zv + 3.8}], [{x}, {ly1 - 3}, {zv + 3.8}]);")
        x += mp
    x = lx0 + 3
    while x <= lx1 - 3:
        S.append(f"barra(6, [{x}, {ly0 + 3}, {zl - 2.5}], [{x}, {e + 40}, {zl - 2.5}]);")
        x += mp
    # 7. hormigón: viga de encadenado + losa
    S.append(f"if (paso >= 7) color(col(7, C_HORM)) {{ difference() {{ translate([0, 0, {zm}]) cube([{W}, {D}, {zv - zm}]);")
    S.append(f"  translate([{e}, {e}, {zm - 1}]) cube([{W - 2 * e}, {D - 2 * e}, {zv - zm + 2}]); }}")
    S.append(f"  translate([{lx0}, {ly0}, {zv}]) cube([{lx1 - lx0}, {ly1 - ly0}, {zl - zv}]); }}")
    # 8. revoques, carpeta de pendiente, membrana, pintura
    r = g["r"]
    S.append(f"if (paso >= 8) color(col(8, C_REV)) difference() {{ translate([{-r}, {-r}, 0]) cube([{W + 2 * r}, {D + 2 * r}, {zv}]);")
    S.append(f"  translate([0, 0, -1]) cube([{W}, {D}, {zv + 2}]);")
    S.append(f"  translate([{px0}, -5, {pz0}]) cube([{px1 - px0}, 10, {pz1 - pz0}]);")
    S.append(f"  translate([{xd}, -5, {zd}]) rotate([-90, 0, 0]) cylinder(h = 10, r = {rd});")
    for mu, a, b in g["vent"]:
        (vx, vy, vz), (sx, sy, sz) = vent_caja(g, mu, a, b, 5)
        S.append(f"  translate([{vx}, {vy}, {vz}]) cube([{sx}, {sy}, {sz}]);")
    S.append("}")
    S.append(f"if (paso >= 8) color(col(8, C_INT)) difference() {{ translate([{e}, {e}, {g['z_carpeta']}]) "
             f"cube([{W - 2 * e}, {D - 2 * e}, {zv - g['z_carpeta']}]);")
    S.append(f"  translate([{e + r}, {e + r}, 0]) cube([{W - 2 * e - 2 * r}, {D - 2 * e - 2 * r}, {zv + 2}]);")
    S.append(f"  translate([{px0}, -5, {pz0}]) cube([{px1 - px0}, 40, {pz1 - pz0}]);")
    for mu, a, b in g["vent"]:
        (vx, vy, vz), (sx, sy, sz) = vent_caja(g, mu, a, b, 5)
        S.append(f"  translate([{vx}, {vy}, {vz}]) cube([{sx}, {sy}, {sz}]);")
    S.append("}")
    # revoque de las mochetas (jambas), dintel y umbral de la puerta, y de las ventilaciones
    S.append(f"if (paso >= 8) color(col(8, C_REV)) {{ translate([{px0}, -{r}, {pz0}]) cube([{r}, {e + 2 * r}, {pz1 - pz0}]);")
    S.append(f"  translate([{px1 - r}, -{r}, {pz0}]) cube([{r}, {e + 2 * r}, {pz1 - pz0}]);")
    S.append(f"  translate([{px0}, -{r}, {pz1 - r}]) cube([{px1 - px0}, {e + 2 * r}, {r}]);")
    S.append(f"  translate([{px0}, -{r}, {pz0}]) cube([{px1 - px0}, {e + 2 * r}, {r}]);")
    for mu, a, b in g["vent"]:
        (vx, vy, vz), (sx, sy, sz) = vent_caja(g, mu, a, b, r)
        S.append(f"  translate([{vx}, {vy}, {vz}]) cube([{sx}, {sy}, 0.6]);")
        if mu in ("frente", "fondo"):
            S.append(f"  translate([{vx}, {vy}, {vz}]) cube([0.6, {sy}, {sz}]);")
            S.append(f"  translate([{vx + sx - 0.6}, {vy}, {vz}]) cube([0.6, {sy}, {sz}]);")
        else:
            S.append(f"  translate([{vx}, {vy}, {vz}]) cube([{sx}, 0.6, {sz}]);")
            S.append(f"  translate([{vx}, {vy + sy - 0.6}, {vz}]) cube([{sx}, 0.6, {sz}]);")
    S.append("}")
    S.append(f"if (paso >= 8) color(col(8, C_MEMB)) hull() {{ translate([{lx0}, {ly0}, {zl}]) cube([{lx1 - lx0}, 0.1, {pa[0]}]);")
    S.append(f"  translate([{lx0}, {ly1 - 0.1}, {zl}]) cube([{lx1 - lx0}, 0.1, {pa[1]}]); }}")
    S.append("}")
    S.append('if (corte) intersection() { todo(); color("#6f6a62") translate([cx, -200, -50]) cube([400, 500, 300]); } else todo();')
    (SALIDA / "casita.scad").write_text("\n".join(S) + "\n")


def _encofrado(c, g):
    W, D, e, FZ, zm, zv, zl = g["W"], g["D"], g["e"], g["FZ"], g["zm"], g["zv"], g["zl"]
    lx0, lx1, ly0, ly1 = g["losa"]
    t = 2
    S = ["// encofrado (paso 6 y 7)"]
    b = lambda pos, tam: S.append(f"caja(6, [{pos[0]}, {pos[1]}, {pos[2]}], [{tam[0]}, {tam[1]}, {tam[2]}], C_MAD, 7);")  # noqa: E731
    b((e, e, zm), (W - 2 * e, t, zv - zm))                       # costados interiores de la viga
    b((e, D - e - t, zm), (W - 2 * e, t, zv - zm))
    b((e, e + t, zm), (t, D - 2 * e - 2 * t, zv - zm))
    b((W - e - t, e + t, zm), (t, D - 2 * e - 2 * t, zv - zm))
    b((e + t, e + t, zv - t), (W - 2 * e - 2 * t, D - 2 * e - 2 * t, t))   # fondo de losa (adentro)
    b((-t, -t, zm), (W + 2 * t, t, zv - zm - t))                 # costados exteriores de la viga
    b((-t, D, zm), (W + 2 * t, t, zv - zm - t))
    b((-t, 0, zm), (t, D, zv - zm - t))
    b((W, 0, zm), (t, D, zv - zm - t))
    b((lx0, ly0, zv - t), (lx1 - lx0, -ly0 - t, t))              # fondo de aleros
    b((lx0, D + t, zv - t), (lx1 - lx0, ly1 - D - t, t))
    b((lx0, -t, zv - t), (-lx0 - t, D + 2 * t, t))
    b((W + t, -t, zv - t), (lx1 - W - t, D + 2 * t, t))
    b((lx0 - t, ly0 - t, zv - t), (lx1 - lx0 + 2 * t, t, zl - zv + t + 1))   # tablas de borde
    b((lx0 - t, ly1, zv - t), (lx1 - lx0 + 2 * t, t, zl - zv + t + 1))
    b((lx0 - t, ly0, zv - t), (t, ly1 - ly0, zl - zv + t + 1))
    b((lx1, ly0, zv - t), (t, ly1 - ly0, zl - zv + t + 1))
    for yy in (e + 25, D - e - 30):                               # tirantes y puntales interiores
        b((e + t, yy, zv - t - 7.5), (W - 2 * e - 2 * t, 5, 7.5))
        for xx in (e + 22, W - e - 28):
            S.append(f"if (paso >= 6 && paso <= 7) color(col(6, C_MAD)) translate([{xx + 2.5}, {yy + 2.5}, {FZ}]) "
                     f"cylinder(h = {zv - t - 7.5 - FZ}, r = 3);")
    for yy in (ly0 + 6, ly1 - 9):                                 # tirantes y puntales de los aleros
        b((lx0, yy, zv - t - 7.5), (lx1 - lx0, 5, 7.5))
        for xx in (lx0 + 15, lx1 - 20):
            z0 = 7 if yy < 0 else 0
            S.append(f"if (paso >= 6 && paso <= 7) color(col(6, C_MAD)) translate([{xx + 2.5}, {yy + 2.5}, {z0}]) "
                     f"cylinder(h = {zv - t - 7.5 - z0}, r = 3);")
    return S


VISTAS = [
    # archivo, paso, final, corte, cámara (ojo x,y,z, centro x,y,z)
    ("paso1.png", 1, False, False, "330,-250,250,71,71,-5"),
    ("paso2.png", 2, False, False, "330,-250,250,71,71,5"),
    ("paso3.png", 3, False, False, "330,-270,260,71,60,10"),
    ("paso4.png", 4, False, False, "350,-300,280,71,71,40"),
    ("paso5.png", 5, False, False, "350,-300,300,71,71,50"),
    ("paso6.png", 6, False, False, "370,-330,330,71,71,60"),
    ("paso7.png", 7, False, False, "370,-330,330,71,71,60"),
    ("casita_frente.png", 8, True, False, "380,-340,280,71,71,55"),
    ("casita_fondo.png", 8, True, False, "-230,450,260,71,71,55"),
    ("casita_corte.png", 8, True, True, "-260,-260,230,90,71,50"),
]


def render():
    if not (shutil.which("openscad") and shutil.which("xvfb-run")):
        print("openscad/xvfb-run no disponibles: se omiten las vistas 3D")
        return
    for nombre, paso, fin, corte, cam in VISTAS:
        cmd = ["xvfb-run", "-a", "openscad", "-o", nombre, "--imgsize=1400,1050", "--colorscheme=Tomorrow",
               "--projection=p", f"--camera={cam}", "-D", f"paso={paso}", "-D", f"final={'true' if fin else 'false'}",
               "-D", f"corte={'true' if corte else 'false'}", "casita.scad"]
        r = subprocess.run(cmd, cwd=SALIDA, capture_output=True, text=True)
        if r.returncode:
            print(f"Error en {nombre}: {r.stderr[-500:]}")
# ============================================================== 2D
AZUL = "#1f4e79"


def cota(ax, p1, p2, off, txt=None, fs=8):
    (x1, y1), (x2, y2) = p1, p2
    dx, dy = x2 - x1, y2 - y1
    n = math.hypot(dx, dy)
    nx, ny = -dy / n * off, dx / n * off
    a, b = (x1 + nx, y1 + ny), (x2 + nx, y2 + ny)
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="<->", mutation_scale=8, color=AZUL, lw=0.7))
    for p, q in ((p1, a), (p2, b)):
        ax.plot([p[0], q[0] + nx * 0.15], [p[1], q[1] + ny * 0.15], color=AZUL, lw=0.4)
    ang = math.degrees(math.atan2(dy, dx))
    if ang > 90 or ang < -90:
        ang += 180
    ax.text((a[0] + b[0]) / 2 + nx * 0.35, (a[1] + b[1]) / 2 + ny * 0.35, txt or f"{n:.1f}".replace(".0", ""),
            ha="center", va="center", rotation=ang, fontsize=fs, color=AZUL,
            bbox=dict(fc="white", ec="none", pad=0.6))


LAD, REV, HORM, TIE, HUE = "#c9694a", "#efe4cf", "#b9b6ae", "#d8c9a6", "#e39a72"


def _hatch_rect(ax, x, y, w, hh, fc, hatch=None, lw=0.6, ec="k", z=1):
    ax.add_patch(Rectangle((x, y), w, hh, fc=fc, ec=ec, lw=lw, hatch=hatch, zorder=z))


def planos(c, g):
    W, D, e, r, h = g["W"], g["D"], g["e"], g["r"], g["h"]
    FZ, FZf, zm, zv, zl = g["FZ"], g["FZf"], g["zm"], g["zv"], g["zl"]
    px0, px1, pz0, pz1 = g["puerta"]
    lx0, lx1, ly0, ly1 = g["losa"]
    xd, zd, rd = g["desague"]
    ci, ca = c["cimiento_ancho"], c["cimiento_alto"]
    ce = e / 2 - ci / 2
    pa = c["pendiente_techo"]
    fig = plt.figure(figsize=(11.7, 8.0))
    a1 = fig.add_axes([0.01, 0.05, 0.40, 0.86])
    a2 = fig.add_axes([0.43, 0.49, 0.56, 0.41])
    a3 = fig.add_axes([0.43, 0.02, 0.56, 0.45])
    # ---------- PLANTA (corte a 50 cm)
    a1.add_patch(Rectangle((lx0, ly0), lx1 - lx0, ly1 - ly0, fc="none", ec="#888", lw=0.7, ls="--"))
    a1.text(lx1 - 2, ly0 + 2, "borde de la losa (alero)", fontsize=6, color="#777", ha="right", va="bottom")
    a1.add_patch(Rectangle((ce, ce), W - 2 * ce, D - 2 * ce, fc="none", ec="#999", lw=0.5, ls=":"))
    a1.add_patch(Rectangle((ce + ci, ce + ci), W - 2 * ce - 2 * ci, D - 2 * ce - 2 * ci, fc="none", ec="#999", lw=0.5, ls=":"))
    _hatch_rect(a1, 0, -c["vereda_fondo"], W, c["vereda_fondo"], HORM, lw=0.5)
    a1.text(W / 2, -c["vereda_fondo"] / 2 - 4, "vereda de cemento", ha="center", fontsize=6.5)
    _hatch_rect(a1, -r, -r, W + 2 * r, D + 2 * r, REV, lw=0.4)
    _hatch_rect(a1, 0, 0, W, D, LAD, hatch="////", lw=0.8)
    _hatch_rect(a1, e, e, W - 2 * e, D - 2 * e, REV, lw=0.4)
    _hatch_rect(a1, e + r, e + r, W - 2 * e - 2 * r, D - 2 * e - 2 * r, "#f3f1ec", lw=0.6)
    a1.add_patch(Rectangle((px0, -r - 0.5), px1 - px0, e + 2 * r + 1, fc="white", ec="none", zorder=3))
    for x in (px0, px1):
        a1.plot([x, x], [-r, e + r], color="k", lw=0.8, zorder=4)
    for mu, a, b in g["vent"]:
        (vx, vy, _), (sx, sy, _) = vent_caja(g, mu, a, b, r)
        a1.add_patch(Rectangle((vx, vy), sx, sy, fc="none", ec="#1f4e79", lw=0.9, ls="--", zorder=4))
        yt = vy - 4 if mu == "frente" else vy - 3
        a1.text(vx + sx / 2, yt, "ventilación arriba\n(con malla)", fontsize=6, ha="center", va="top", color=AZUL,
                zorder=6, bbox=dict(fc="white", ec="none", pad=0.5, alpha=0.8))
    a1.add_patch(Rectangle((xd - 4, e + r + 0.5), 8, 8, fc="#555", ec="k", lw=0.5, zorder=4))
    a1.plot([xd, xd], [e + r, -c["vereda_fondo"] + 30], color="#777", lw=2.2, zorder=3.5)
    a1.annotate("rejilla + caño PVC Ø50\n(desagüe del lavado)", (xd + 4, e + r + 6), (xd + 30, e + 38), fontsize=6.5,
                arrowprops=dict(arrowstyle="->", lw=0.7), zorder=6)
    # caída del piso
    a1.annotate("", (W / 2, e + 22), (W / 2, D - e - 22), arrowprops=dict(arrowstyle="->", color="#2471a3", lw=1.2))
    a1.text(W / 2 + 3, D / 2, f"caída\n{c['caida_piso']:g} cm\nhacia\nadelante", fontsize=6.5, color="#2471a3", va="center")
    a1.text(W - e - r - 30, D - e - r - 18, "rincón para\ndormir", fontsize=7, ha="center", color="#555", style="italic")
    cota(a1, (0, D), (W, D), 10, f"{W:g}")
    cota(a1, (W, 0), (W, D), -10, f"{D:g}")
    cota(a1, (e + r, D - e - r), (W - e - r, D - e - r), -8, f"{g['interior']:g} libre", fs=7.5)
    cota(a1, (e + r, e + r), (e + r, D - e - r), -9, f"{g['interior']:g}", fs=7.5)
    cota(a1, (px0 + r, -c["vereda_fondo"]), (px1 - r, -c["vereda_fondo"]), -8, f"{px1 - px0 - 2 * r:g}", fs=7.5)
    cota(a1, (0, -c["vereda_fondo"]), (px0 + r, -c["vereda_fondo"]), -8, f"{px0 + r:g}", fs=7)
    cota(a1, (0, 0), (0, e), 10, f"{e:g}", fs=6.5)
    a1.text(W / 2, ly1 + 32, "PLANTA (cortada a 50 cm)", ha="center", fontsize=10, weight="bold")
    a1.plot([px0 + 20, px0 + 20], [ly0 - 8, ly1 + 8], color="#c0392b", lw=0.8, ls="-.")
    a1.text(px0 + 20, ly1 + 10, "A", color="#c0392b", fontsize=9, ha="center", weight="bold")
    a1.text(px0 + 20, ly0 - 14, "A", color="#c0392b", fontsize=9, ha="center", weight="bold")
    a1.set_xlim(lx0 - 25, lx1 + 25)
    a1.set_ylim(-c["vereda_fondo"] - 30, ly1 + 40)
    # ---------- CORTE A-A (y horizontal, frente a la izquierda)
    ax = a2
    ax.add_patch(Rectangle((-90, -40), D + 160, 40, fc=TIE, ec="none", zorder=0))
    ax.plot([-90, D + 70], [0, 0], color="#7a6a4a", lw=0.8)
    for y0 in (ce, D - ce - ci):
        _hatch_rect(ax, y0, -ca, ci, ca, HORM, hatch="..", lw=0.6)
    _hatch_rect(ax, -c["vereda_fondo"], 0, c["vereda_fondo"], 7, HORM, lw=0.5)
    _hatch_rect(ax, e, 0, D - 2 * e, g["z_contrapiso"], "#a68a64", hatch="xx", lw=0.4)
    _hatch_rect(ax, e, g["z_contrapiso"], D - 2 * e, c["contrapiso"], HORM, hatch="..", lw=0.4)
    ax.add_patch(MPoly([(e, g["z_carpeta"]), (D - e, g["z_carpeta"]), (D - e, FZ), (e, FZf)], closed=True,
                       fc="#9d9a92", ec="k", lw=0.5))
    # muro del frente cortado por la puerta: abajo del umbral y arriba del dintel
    zc = g["zc"]
    xs = px0 + 20                                          # el corte A-A pasa por acá
    _hatch_rect(ax, 0, 0, e, pz0, LAD, hatch="////")
    _hatch_rect(ax, 0, pz1, e, zm - pz1, HUE, hatch="||")
    _hatch_rect(ax, D - e, 0, e, zc, LAD, hatch="////")
    vf = [(a, b) for mu, a, b in g["vent"] if mu == "fondo" and a <= xs <= b]
    _hatch_rect(ax, D - e, zc, e, (g["zv0"] - g["j"] if vf else zm) - zc, HUE, hatch="||")
    if vf:
        ax.plot([D - e / 2, D - e / 2], [g["zv0"], g["zv0"] + g["vent_alto"]], color="#555", lw=1.2, ls=":")
        ax.annotate("ventilación\ncon malla", (D - e / 2, g["zv0"] + g["vent_alto"] / 2), (D + 32, zm - 14),
                    fontsize=6.5, arrowprops=dict(arrowstyle="->", lw=0.6))
    for y0 in (0, D - e):
        _hatch_rect(ax, y0, zm, e, zv - zm, HORM, hatch="..")
    _hatch_rect(ax, ly0, zv, ly1 - ly0, zl - zv, HORM, hatch="..")
    ax.add_patch(MPoly([(ly0, zl), (ly1, zl), (ly1, zl + pa[1]), (ly0, zl + pa[0])], closed=True, fc="#f4f4f0",
                       ec="k", lw=0.5))
    for y0, z0, z1 in ((-r, 0, pz0), (-r, pz1, zv), (e, FZf, pz0), (e, pz1, zv), (D - e, FZ, zv), (D, 0, zv)):
        ax.add_patch(Rectangle((y0, z0), r, z1 - z0, fc=REV, ec="k", lw=0.3))
    for (y0, y1) in ((2.5, e - 2.5),):
        for zz in (zm + 2.5, zv - 2.5):
            for yy in (2.5, e - 2.5, D - 2.5, D - e + 2.5):
                ax.add_patch(Circle((yy, zz), 0.8, color="k", zorder=5))
    ax.plot([ly0 + 3, ly1 - 3], [zv + 3, zv + 3], color="k", lw=0.8)
    ax.plot([ly0 + 3, e + 40], [zl - 2.5, zl - 2.5], color="k", lw=0.8)
    for yy in (3, e - 3):
        ax.add_patch(Circle((yy, pz1 + 0.5), 0.8, color="k", zorder=5))
    ax.annotate(f"losa H°A° {g['zl'] - g['zv']:g} cm, malla Ø6 c/{c['malla_paso']}\n+ carpeta con pendiente + membrana blanca",
                ((ly0 + ly1) / 2, zl + 2), ((ly0 + ly1) / 2 - 10, zl + 30), fontsize=6.5,
                arrowprops=dict(arrowstyle="->", lw=0.6))
    ax.annotate(f"viga de encadenado {e:g}×{g['zv'] - g['zm']:g}\n4 Ø8 + estribos Ø6 c/20", (D - e / 2, zm + 5), (D + 32, zm + 18),
                fontsize=6.5, arrowprops=dict(arrowstyle="->", lw=0.6))
    ax.annotate("dintel 2 Ø8\nen la junta", (e / 2, pz1 + 1), (-75, pz1 + 10), fontsize=6.5,
                arrowprops=dict(arrowstyle="->", lw=0.6))
    ax.annotate(f"muro de ladrillo hueco 12 cm\nsobre {g['nc']} hiladas de ladrillo común\nrevoque hidrófugo 1,5 cm",
                (D - e / 2, 55), (D + 32, 40),
                fontsize=6.5, arrowprops=dict(arrowstyle="->", lw=0.6))
    ax.annotate("carpeta alisada con hidrófugo\ncontrapiso 7 cm\nrelleno compactado", (D / 2 + 20, FZ - 2),
                (D / 2 - 10, -36), fontsize=6.5, arrowprops=dict(arrowstyle="->", lw=0.6))
    ax.annotate(f"cimiento de H° ciclópeo {ci:g}×{ca:g}", (D - ce - ci / 2, -ca / 2), (D + 32, -30), fontsize=6.5,
                arrowprops=dict(arrowstyle="->", lw=0.6))
    ax.annotate("goteo", (ly1, zv), (ly1 + 4, zv - 14), fontsize=6.5, color="#2471a3",
                arrowprops=dict(arrowstyle="<-", color="#2471a3", lw=0.8))
    cota(ax, (e + r, FZ), (e + r, zv), 0, None)
    ax.texts[-1].remove()
    cota(ax, (D / 2, FZ), (D / 2, zv), 0, f"{g['libre']:g} libre", fs=7.5)
    cota(ax, (0, 0), (0, FZ), 0, None)
    ax.texts[-1].remove()
    cota(ax, (-r, pz0), (-r, pz1), 9, f"{pz1 - pz0 - 2 * r:g}", fs=7)
    cota(ax, (e + r, FZf), (e + r, pz0), -6, f"{pz0 - FZf:g}", fs=7)
    ax.text(e + r + 9, (FZf + pz0) / 2 + 3, "umbral", fontsize=6, va="bottom")
    cota(ax, (D + r, 0), (D + r, FZ), -8, f"{FZ:g}", fs=7)
    cota(ax, (D + r, 0), (D + r, zl + pa[1]), -20, f"{zl + pa[1]:g}", fs=7.5)
    cota(ax, (ly0, zl + 6), (0, zl + 6), 4, f"{-ly0:g}", fs=6.5)
    cota(ax, (D, zl + 6), (ly1, zl + 6), 4, f"{ly1 - D:g}", fs=6.5)
    ax.set_title("CORTE A-A (frente a la izquierda)", fontsize=10, loc="left", weight="bold")
    ax.set_xlim(-100, D + 125)
    ax.set_ylim(-42, zl + 38)
    # ---------- VISTA DE FRENTE
    ax = a3
    ax.add_patch(Rectangle((-80, -14), W + 160, 14, fc=TIE, ec="none", zorder=0))
    _hatch_rect(ax, 0, 0, W, 7, HORM, lw=0.5)
    _hatch_rect(ax, -r, 7, W + 2 * r, zv - 7, REV, lw=0.8)
    ax.add_patch(Rectangle((px0 + r, pz0 + r), px1 - px0 - 2 * r, pz1 - pz0 - 2 * r, fc="#3a3530", ec="k", lw=0.6, zorder=3))
    ax.add_patch(Circle((xd, zd), rd, fc="#888", ec="k", lw=0.5, zorder=3))
    for mu, a, b in g["vent"]:
        if mu == "frente":
            ax.add_patch(Rectangle((a + r, g["zv0"] + r), b - a - 2 * r, g["vent_alto"] - 2 * r, fc="#666", ec="k",
                                   lw=0.5, hatch="++", zorder=3))
            ax.text((a + b) / 2, g["zv0"] - 3, "ventilación", fontsize=6.5, ha="center", va="top", zorder=4)
    _hatch_rect(ax, lx0, zv, lx1 - lx0, zl - zv, HORM, lw=0.6)
    _hatch_rect(ax, lx0, zl, lx1 - lx0, pa[0], "#f7f7f4", lw=0.6)
    cota(ax, (0, 0), (W, 0), -10, f"{W:g} (+ revoque)")
    cota(ax, (lx0, zl + pa[0]), (lx1, zl + pa[0]), 7, f"losa {lx1 - lx0:g}")
    cota(ax, (px0 + r, pz1), (px1 - r, pz1), 5, f"{px1 - px0 - 2 * r:g}", fs=7)
    cota(ax, (px1 - r, pz0 + r), (px1 - r, pz1 - r), -6, f"{pz1 - pz0 - 2 * r:g}", fs=7)
    cota(ax, (W + r, 0), (W + r, zl + pa[0]), -14, f"{zl + pa[0]:g}")
    ax.text(xd + 6, zd - 1, "desagüe", fontsize=6.5, va="center")
    ax.text(W / 2 + 20, 3.5, "vereda", fontsize=6.5, va="center")
    ax.set_title("VISTA DE FRENTE", fontsize=10, loc="left", weight="bold")
    ax.set_xlim(-60, W + 60)
    ax.set_ylim(-26, zl + 22)
    for a in (a1, a2, a3):
        a.set_aspect("equal")
        a.axis("off")
    fig.suptitle(f"Casita de ladrillo para perro — interior {g['interior']:g} × {g['interior']:g} cm terminado, "
                 f"{g['libre']:g} cm de alto libre · medidas en cm", fontsize=11)
    fig.savefig(SALIDA / "planos.png", dpi=170)
    plt.close(fig)


# ============================================================== cómputo y presupuesto
# Dosificaciones por unidad (bolsas de cemento 50 kg, bolsas de cal 25 kg, m³ de áridos) — las mismas del
# presupuesto de Lambaré (presupuesto.py, rama ccr-f9b677ac-y0tr57).
RECETA = {
    "muro12": dict(cemento=0.22, cal=0.30, arena=0.040),               # por m² de muro de soga (mortero 1:2:10)
    "muro_hueco": dict(cemento=0.09, cal=0.12, arena=0.016),           # por m², hueco 12×18×24: ~21 u/m², pocas juntas
    "revoque": dict(cemento=0.14, cal=0.25, arena=0.025, hidrofugo=0.25),   # por m², hidrófugo en el azotado
    "alisado": dict(cemento=0.05),                                      # por m², enlucido/alisado a la llana
    "contrapiso10": dict(cemento=0.30, arena=0.05, piedra=0.08),        # por m² de 10 cm
    "carpeta3": dict(cemento=0.20, arena=0.03),                         # por m² de 3 cm
    "ciclopeo": dict(cemento=3.5, arena=0.40, piedra=0.35, bruta=0.55),  # por m³
    "hormigon": dict(cemento=7.0, arena=0.50, piedra=0.80),             # por m³ (≈ 1:2:3, para losa y viga)
}
# Rendimientos: días de cuadrilla (1 oficial + 1 ayudante) por unidad.
REND = {"muro_hueco": 0.07, "excavacion": 0.35, "ciclopeo": 0.8, "muro12": 0.12, "contrapiso10": 0.05, "carpeta3": 0.04,
        "revoque_int": 0.07, "revoque_ext": 0.08, "hormigon": 2.5, "pintura": 0.03}
KG_M = {6: 0.222, 8: 0.395}


def empaquetar(piezas, largo=1200):
    barras = []
    for p in sorted(piezas, reverse=True):
        for b in barras:
            if sum(b) + p <= largo:
                b.append(p)
                break
        else:
            barras.append([p])
    return len(barras)


def computo(c, g, L_):
    W, D, e, r = g["W"], g["D"], g["e"], g["r"]
    lx0, lx1, ly0, ly1 = g["losa"]
    px0, px1, pz0, pz1 = g["puerta"]
    m = lambda x: x / 100                                                   # noqa: E731
    P = m(g["perim_eje"])
    ib = m(g["interior_bruto"])
    a_puerta = m(px1 - px0) * m(pz1 - pz0)
    a_vent = sum(m(b - a) for _, a, b in g["vent"]) * m(g["vent_alto"])
    losa_m2 = m(lx1 - lx0) * m(ly1 - ly0)
    q = {}
    q["excavacion"] = P * m(c["cimiento_ancho"]) * m(c["cimiento_alto"])
    q["ciclopeo"] = q["excavacion"]
    q["muro12"] = P * m(g["zc"])                                            # ladrillo común
    q["muro_hueco"] = P * m(g["zm"] - g["zc"]) - a_puerta - a_vent
    q["contrapiso_int"] = ib * ib
    q["vereda"] = m(W) * m(c["vereda_fondo"])
    q["revoque_int"] = 4 * ib * m(g["zv"] - g["FZ"]) - a_puerta + 2 * (m(px1 - px0) + m(pz1 - pz0)) * m(e)
    q["revoque_ext"] = 4 * m(W) * m(g["zv"]) - a_puerta - a_vent + 2 * (m(lx1 - lx0) + m(ly1 - ly0)) * m(g["zl"] - g["zv"]) \
        + (losa_m2 - m(W) * m(D))
    q["hormigon"] = P * m(e) * m(g["zv"] - g["zm"]) + losa_m2 * m(g["zl"] - g["zv"])
    q["losa_m2"] = losa_m2
    q["carpeta_techo_cm"] = sum(c["pendiente_techo"]) / 2
    q["ladrillos"] = sum(1 for x in L_ if x[7] == "comun")
    q["huecos"] = sum(1 for x in L_ if x[7] == "hueco")
    # acero
    lv = 4 * (W - 4)
    p8 = [W - 4] * 16 + [80] * 8 + [c["dintel_largo"]] * 2                 # viga: 4 barras por lado + escuadras
    n_est = 4 * len(range(6, int(W) - 5, c["estribo_paso"]))
    mp = c["malla_paso"]
    nx = int((ly1 - ly0 - 6) // mp) + 1
    ny = int((lx1 - lx0 - 6) // mp) + 1
    p6 = [2 * (e - 4) * 2 + 10] * n_est + [lx1 - lx0 - 6] * nx + [ly1 - ly0 - 6] * ny + [e + 40 - ly0 - 3] * ny
    q["barras8"], q["barras6"] = empaquetar(p8), empaquetar(p6)
    q["n_estribos"], q["malla"] = n_est, (nx, ny)
    q["kg_acero"] = q["barras8"] * 12 * KG_M[8] + q["barras6"] * 12 * KG_M[6]
    # encofrado: fondo de losa + costados de viga + bordes
    q["encofrado_m2"] = losa_m2 + 4 * ib * m(g["zv"] - g["zm"]) + 2 * (m(lx1 - lx0) + m(ly1 - ly0)) * 0.10
    q["pintura_m2"] = q["revoque_ext"]
    del lv
    return q


def materiales(c, q):
    t = {k: 0.0 for k in ("cemento", "cal", "arena", "piedra", "bruta", "hidrofugo")}

    def suma(receta, cant, f=1.0):
        for k, v in RECETA[receta].items():
            t[k] += v * cant * f
    suma("muro12", q["muro12"])
    suma("muro_hueco", q["muro_hueco"])
    suma("ciclopeo", q["ciclopeo"])
    suma("contrapiso10", q["contrapiso_int"], c["contrapiso"] / 10)
    suma("contrapiso10", q["vereda"], 0.5)
    suma("carpeta3", q["contrapiso_int"])
    suma("carpeta3", q["vereda"], 2 / 3)
    suma("carpeta3", q["losa_m2"], q["carpeta_techo_cm"] / 3)
    suma("revoque", q["revoque_int"] + q["revoque_ext"])
    suma("alisado", q["revoque_int"] + q["contrapiso_int"])
    suma("hormigon", q["hormigon"])
    t["hidrofugo"] += 0.25 * (q["contrapiso_int"] + q["losa_m2"])          # en las carpetas
    return t


def presupuesto(c, g, q, t):
    PR = json.loads((RAIZ / "precios.json").read_text())
    pr = lambda k: PR[k]["precio"]                                          # noqa: E731
    est = lambda k: PR[k].get("estimado", False)                            # noqa: E731
    dz = 1 + c["desperdicio"]
    a025 = lambda x: math.ceil(x * dz / 0.25 - 1e-9) * 0.25                  # noqa: E731
    f = lambda x: f"{x:.2f}".rstrip("0").rstrip(".").replace(".", ",")      # noqa: E731
    mem_kg = q["losa_m2"] * c["rinde_membrana_kg_m2"]
    pint_l = q["pintura_m2"] * 2 / (80 / 18)
    tablas = math.ceil(q["encofrado_m2"] / (0.15 * 3) * 1.1)
    M = [  # (material, cantidad, unidad, precio unitario, clave de precio, para qué)
        ("Cemento portland (bolsa 50 kg)", math.ceil(t["cemento"] * dz), "bolsas", pr("cemento_50kg"), "cemento_50kg",
         f"{f(t['cemento'])} calculadas + {c['desperdicio']:.0%}"),
        ("Cal hidratada (bolsa 25 kg)", math.ceil(t["cal"] * dz), "bolsas", pr("cal_25kg"), "cal_25kg", "mortero de muros y revoques"),
        ("Arena lavada", a025(t["arena"]), "m³", pr("arena_m3"), "arena_m3", f"{f(t['arena'])} m³ calculados"),
        ("Piedra triturada 5ª/6ª", a025(t["piedra"]), "m³", pr("piedra_triturada_m3"), "piedra_triturada_m3",
         "hormigón de losa y viga, contrapiso"),
        ("Cascote limpio (o piedra bruta)", a025(t["bruta"]), "m³", pr("cascote_m3"), "cascote_m3",
         "cimiento ciclópeo; si tenés escombro de ladrillo, es gratis"),
        ("Ladrillo común", math.ceil(q["ladrillos"] * dz / 10) * 10, "u", pr("ladrillo_comun"), "ladrillo_comun",
         f"{q['ladrillos']} contados, + {c['desperdicio']:.0%}: base de {g['nc']} hiladas"),
        ("Ladrillo hueco 6 agujeros 12×18×24", math.ceil(q["huecos"] * dz / 5) * 5, "u", pr("ladrillo_hueco"),
         "ladrillo_hueco", f"{q['huecos']} contados, + {c['desperdicio']:.0%}: muros"),
        ("Varilla Ø8 mm × 12 m", q["barras8"], "barras", round(12 * KG_M[8] * pr("hierro_kg"), -2), "hierro_kg",
         "viga de encadenado (4 Ø8) y dintel"),
        ("Varilla Ø6 mm × 12 m", q["barras6"], "barras", round(12 * KG_M[6] * pr("hierro_kg"), -2), "hierro_kg",
         f"malla de la losa c/{c['malla_paso']}, bastones y {q['n_estribos']} estribos"),
        ("Alambre de atar", 1, "kg", pr("alambre_atar_kg"), "alambre_atar_kg", "atar la armadura"),
        ("Hidrófugo inorgánico", math.ceil(t["hidrofugo"]), "l", pr("hidrofugo_l"), "hidrofugo_l",
         "en revoques y carpetas (1 parte cada 10 de agua de amasado)"),
        ("Membrana líquida acrílica blanca", math.ceil(mem_kg / 4), "balde 4 kg", pr("membrana_4kg"), "membrana_4kg",
         f"{f(mem_kg)} kg para {f(q['losa_m2'])} m² de techo, 3 manos"),
        ("Látex exterior color claro", math.ceil(pint_l / 4), "lata 4 l", pr("latex_ext_4l"), "latex_ext_4l",
         f"{f(q['pintura_m2'])} m² × 2 manos"),
        ("Caño PVC Ø50 + rejilla de piso", 1, "juego", pr("pvc50_m") + pr("rejilla"), "rejilla", "desagüe del lavado"),
        ("Malla metálica (mosquitero)", 1, "trozo", pr("malla_mosquitero"), "malla_mosquitero", f"{len(g['vent'])} ventilaciones"),
        ("Tablas de encofrado 1\"×6\" × 3 m", tablas, "u", pr("tabla_encofrado"), "tabla_encofrado",
         f"{f(q['encofrado_m2'])} m² de encofrado; se recuperan"),
        ("Tirantes 2\"×3\" × 3 m", 4, "u", pr("tirante_2x3"), "tirante_2x3", "soleras bajo el encofrado"),
        ("Puntales de eucalipto", 8, "u", pr("puntal"), "puntal", "4 adentro + 4 bajo los aleros"),
        ("Clavos 2\" y 2 ½\"", 1, "kg", pr("clavos_kg"), "clavos_kg", "encofrado"),
        ("Nylon 200 µ", 6, "m²", pr("nylon_m2"), "nylon_m2", "bajo la losa (queda lisa) y para el curado"),
        ("Flete", 1, "viaje", pr("flete_viaje"), "flete_viaje", "ladrillos, arena y piedra"),
    ]
    filas = [dict(mat=a, cant=b, uni=u, pu=p, sub=b * p, est=est(k), nota=n) for a, b, u, p, k, n in M]
    tot_mat = sum(x["sub"] for x in filas)
    tareas = [
        ("Replanteo, limpieza y excavación de zanjas", q["excavacion"] * REND["excavacion"] + 0.25),
        ("Cimiento de H° ciclópeo", q["ciclopeo"] * REND["ciclopeo"]),
        ("Muros: ladrillo común (base) y ladrillo hueco", q["muro12"] * REND["muro12"] + q["muro_hueco"] * REND["muro_hueco"]),
        ("Relleno, contrapiso, carpeta, desagüe y vereda",
         (q["contrapiso_int"] + q["vereda"]) * (REND["contrapiso10"] + REND["carpeta3"]) + 0.25),
        ("Encofrado y armadura de viga y losa", q["encofrado_m2"] * 0.15 + q["kg_acero"] * 0.02),
        ("Hormigonado de viga y losa", q["hormigon"] * REND["hormigon"]),
        ("Desencofrado", 0.25),
        ("Revoques hidrófugos (interior alisado y exterior)",
         q["revoque_int"] * REND["revoque_int"] + q["revoque_ext"] * REND["revoque_ext"]),
        ("Carpeta de pendiente y membrana del techo", q["losa_m2"] * (REND["carpeta3"] + 0.05)),
        ("Pintura exterior", q["pintura_m2"] * REND["pintura"] * 2),
    ]
    dias_calc = sum(d for _, d in tareas)
    dias = math.ceil(dias_calc * 1.25 * 2) / 2               # +25 % obra chica (mezclas chicas, traslados, esperas)
    jornal = (pr("jornal_oficial") + pr("jornal_ayudante")) * pr("factor_mano_obra")
    mo = dias * jornal
    imp = 0.10
    res = dict(filas=filas, tot_mat=tot_mat, tareas=tareas, dias_calc=dias_calc, dias=dias, jornal=jornal, mo=mo,
               imp=imp, total_diy=tot_mat * (1 + imp), total_alb=(tot_mat + mo) * (1 + imp),
               usd=pr("tipo_cambio_usd"), PR=PR, mem_kg=mem_kg)
    return res


def gs(x):
    return f"{x:,.0f}".replace(",", ".")


def xlsx(c, q, t, B):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font
    except ImportError:
        return
    wb = Workbook()
    ws = wb.active
    ws.title = "Materiales"
    ws.append(["Material", "Cantidad", "Unidad", "Precio unit. (Gs)", "Subtotal (Gs)", "Precio estimado", "Detalle"])
    for x in B["filas"]:
        ws.append([x["mat"], x["cant"], x["uni"], x["pu"], x["sub"], "sí" if x["est"] else "", x["nota"]])
    ws.append(["Total materiales", None, None, None, B["tot_mat"]])
    ws2 = wb.create_sheet("Mano de obra")
    ws2.append(["Tarea", "Días de cuadrilla"])
    for a, d in B["tareas"]:
        ws2.append([a, round(d, 2)])
    ws2.append(["Suma", round(B["dias_calc"], 2)])
    ws2.append(["Con +25 % por obra chica, redondeado", B["dias"]])
    ws2.append(["Jornal de cuadrilla (oficial + ayudante, con cargas)", round(B["jornal"])])
    ws2.append(["Mano de obra", round(B["mo"])])
    ws3 = wb.create_sheet("Resumen")
    for fila in (["Concepto", "Gs", "US$"],
                 ["Materiales", round(B["tot_mat"]), round(B["tot_mat"] / B["usd"])],
                 ["Mano de obra", round(B["mo"]), round(B["mo"] / B["usd"])],
                 ["Lo hacés vos (materiales + 10 % imprevistos)", round(B["total_diy"]), round(B["total_diy"] / B["usd"])],
                 ["Con albañil (todo + 10 % imprevistos)", round(B["total_alb"]), round(B["total_alb"] / B["usd"])]):
            ws3.append(fila)
    for w in (ws, ws2, ws3):
        for cel in w[1]:
            cel.font = Font(bold=True)
        w.column_dimensions["A"].width = 52
        for col in "BCDEFG":
            w.column_dimensions[col].width = 16
    ws.column_dimensions["G"].width = 60
    wb.save(SALIDA / "presupuesto_casita.xlsx")


# ============================================================== guía PDF
CSS = """
@page { size: A4; margin: 15mm 15mm 15mm 15mm; }
body { font-family: 'DejaVu Sans', Arial, sans-serif; color: #222; font-size: 10pt; line-height: 1.42; margin: 0; }
h1 { font-size: 24pt; color: #6b3a1e; margin: 0 0 2mm; }
h2 { font-size: 14pt; color: #6b3a1e; border-bottom: 2px solid #6b3a1e; padding-bottom: 1mm; margin: 0 0 3mm; }
h3 { font-size: 11pt; color: #6b3a1e; margin: 3mm 0 1.5mm; }
p { margin: 0 0 2mm; } ul, ol { margin: 0 0 2.5mm; padding-left: 5mm; } li { margin-bottom: 0.8mm; }
.page { page-break-after: always; } .page:last-child { page-break-after: auto; }
img { display: block; max-width: 100%; margin: 0 auto; }
.sub { font-size: 12pt; color: #666; margin-bottom: 4mm; }
.tres { display: grid; grid-template-columns: repeat(3, 1fr); gap: 3mm; margin: 4mm 0; }
.ficha { background: #f6efe6; border-radius: 2mm; padding: 2.5mm 3mm; font-size: 9pt; }
.ficha b { display: block; color: #6b3a1e; font-size: 10.5pt; margin-bottom: 1mm; }
table { width: 100%; border-collapse: collapse; font-size: 8.6pt; margin: 1mm 0 2.5mm; line-height: 1.25; }
th { background: #6b3a1e; color: #fff; text-align: left; padding: 1mm 2mm; }
td { border-bottom: 1px solid #ddd; padding: 0.8mm 2mm; vertical-align: top; } td.n { text-align: right; white-space: nowrap; }
.paso { display: grid; grid-template-columns: 70mm 1fr; gap: 4mm; margin-bottom: 3mm; font-size: 9.2pt; line-height: 1.33; page-break-inside: avoid; }
.paso img { width: 70mm; border: 1px solid #ddd; border-radius: 1.5mm; }
.paso h3 { margin-top: 0; }
.nota { background: #fff7e0; border-left: 3px solid #e0a800; padding: 2mm 3mm; font-size: 8.8pt; margin: 2mm 0; }
.dos { display: grid; grid-template-columns: 1fr 1fr; gap: 3mm; }
.tot td { font-weight: bold; background: #f6efe6; }
.chico { font-size: 7.6pt; color: #666; line-height: 1.25; }
.caja { border: 2px solid #6b3a1e; border-radius: 2mm; padding: 2.5mm 4mm; margin: 3mm 0; }
"""




def mezcla(receta):
    """Mezcla expresada por bolsa de cemento: bolsas de cal y baldes de 10 l de arena y piedra."""
    R = RECETA[receta]
    cem = R["cemento"]
    p = [f"{R['cal'] / cem:.1f} bolsas de cal".replace(".", ",")] if "cal" in R else []
    p += [f"{round(R['arena'] / cem * 100)} baldes de arena"]
    if "piedra" in R:
        p += [f"{round(R['piedra'] / cem * 100)} baldes de piedra"]
    return "1 bolsa de cemento + " + " + ".join(p)


def guia(c, g, q, t, B):
    W, D, e, r, h = g["W"], g["D"], g["e"], g["r"], g["h"]
    px0, px1, pz0, pz1 = g["puerta"]
    lx0, lx1, ly0, ly1 = g["losa"]
    f = lambda x: f"{x:.2f}".rstrip("0").rstrip(".").replace(".", ",")     # noqa: E731
    usd = B["usd"]
    pa_ = px1 - px0 - 2 * r
    pal = pz1 - pz0 - 2 * r
    diag = math.hypot(W, D)
    ce = e / 2 - c["cimiento_ancho"] / 2
    herr = ("Pala de punta y pala ancha, pico, carretilla, baldes, cuchara de albañil, fratacho, llana metálica, "
            "regla de aluminio de 2 m, nivel de burbuja, plomada, hilo y estacas, cinta métrica, escuadra, pisón, "
            "sierra para hierro o cizalla, tenaza, martillo, serrucho, pincel y rodillo. Hormigonera: opcional "
            "(se alquila por día); para este volumen se puede mezclar a mano.")
    pasos = [
        ("paso1.png", "1. Replanteo y cimiento", [
            f"Elegí un lugar a la sombra y algo alto. Marcá con estacas e hilo un cuadrado de {f(W)} × {f(D)} cm "
            f"(cara exterior de los muros). Escuadrá midiendo las diagonales: las dos deben dar {f(diag)} cm.",
            f"Cavá una zanja de {c['cimiento_ancho']:g} cm de ancho y {c['cimiento_alto']:g} cm de hondo, centrada en "
            f"el muro (su borde exterior queda {f(-ce)} cm afuera del hilo). Si el fondo es tierra suelta, compactalo.",
            f"Mojá la zanja y llenala con hormigón ciclópeo: capas de mezcla ({mezcla('ciclopeo')}) y piedra bruta "
            "acomodada a mano, sin que las piedras se toquen entre sí ni toquen la tierra. Enrasá a nivel."]),
        ("paso2.png", "2. Base de ladrillo común, caño de desagüe y relleno", [
            f"Al día siguiente asentá {g['nc']} hiladas de ladrillo común de soga (muro de {e:g} cm) con mortero "
            f"({mezcla('muro12')}). Mojá los ladrillos antes; juntas de 1 cm; trabá las esquinas alternando. "
            "Abajo va ladrillo común (macizo) porque aguanta la humedad del suelo y las salpicaduras; el hueco, no.",
            f"En la 3.ª hilada, a {f(c['desague_x'])} cm de la esquina izquierda, dejá embutido un trozo de caño PVC Ø50 "
            "que atraviese el muro del frente y asome 4 cm afuera.",
            f"Arriba de la {g['ns']}.ª hilada (nivel del piso) pasá la capa aisladora: 2 cm de mortero 1:3 "
            "(cemento:arena) con hidrófugo, en todo el ancho del muro. Corta la humedad que sube del suelo. "
            f"La hilada {g['nc']} hace de umbral de la puerta.",
            f"Rellená el interior con la tierra de la zanja y cascote, en capas de 10 cm, mojando y apisonando, hasta "
            f"{f(g['z_contrapiso'])} cm de altura."]),
        ("paso3.png", "3. Contrapiso y vereda", [
            f"Hacé el contrapiso de {c['contrapiso']:g} cm adentro, con caída de {f(c['caida_piso'])} cm hacia el frente "
            "y hacia el caño (marcá la caída con un hilo y tacos de mortero).",
            f"Afuera, una vereda de {c['vereda_fondo']:g} cm de ancho, 5 cm de contrapiso + 2 cm de carpeta: recibe el "
            "agua del lavado y evita el barro en la entrada.",
            "El piso fino (carpeta alisada) se hace al final, para no estropearlo mientras se trabaja."]),
        ("paso4.png", "4. Muros de ladrillo hueco y puerta", [
            f"Seguí con ladrillo hueco de 6 agujeros ({g['lh']:g} × {e:g} × {g['hh_']:g}), con los agujeros horizontales, "
            f"mortero ({mezcla('muro_hueco')}) y juntas de 1 cm. Cada hilada sube {f(g['hh'])} cm: son "
            f"{g['nh']} hiladas. Las piezas cortas de las puntas se cortan con amoladora.",
            f"La puerta es un vano de {f(px1 - px0)} cm en bruto (queda {f(pa_)} × {f(pal)} cm revocada), a {f(px0)} cm "
            f"de la esquina izquierda, y ocupa {c['puerta_hiladas_hueco']} hiladas de hueco. Abajo queda un umbral de "
            f"{f(pz0 - g['FZf'])} cm sobre el piso que frena el agua y el viento.",
            "La puerta corrida a un costado deja un rincón protegido para que el perro duerma. Controlá cada hilada con "
            "nivel y plomada."]),
        ("paso5.png", "5. Dintel y ventilaciones", [
            f"Sobre la puerta poné 2 varillas Ø8 de {c['dintel_largo']:g} cm en una junta de mortero 1:3 de 2 cm (que "
            f"apoyen {f((c['dintel_largo'] - (px1 - px0)) / 2)} cm a cada lado) y apuntalá con una tabla 3 días.",
            "En la última hilada dejá sin poner un ladrillo hueco arriba a la derecha del frente y otro arriba a la "
            "izquierda del fondo: son las ventilaciones cruzadas (en diagonal) por donde sale el aire caliente. "
            "Quedan bajo los aleros, protegidas de la lluvia. Tapalas con malla metálica.",
            "Antes de la viga, tapá los agujeros de arriba de la última hilada con una tira de nylon o papel de bolsa "
            "de cemento para que el hormigón no se escurra adentro."]),
        ("paso6.png", "6. Encofrado y armadura de viga y losa", [
            f"Adentro, 4 puntales con 2 tirantes y un piso de tablas a ras de la última hilada + {g['zv'] - g['zm']:g} cm. "
            f"Afuera, tablas a los costados de la viga y el fondo de los aleros ({f(-ly0)} adelante, {f(ly1 - D)} atrás, "
            f"{f(-lx0)} a los costados) sobre tirantes y 4 puntales. Bordes de {g['zl'] - g['zv'] + 2:g} cm. Cubrí "
            "el fondo con nylon.",
            f"Viga de encadenado {e:g} × {g['zv'] - g['zm']:g} sobre los muros: 4 Ø8 con estribos Ø6 c/{c['estribo_paso']}, "
            "esquinas con escuadras de 40 + 40 cm.",
            f"Losa: malla Ø6 c/{c['malla_paso']} en los dos sentidos ({q['malla'][0]} + {q['malla'][1]} varillas) sobre "
            "pastillas de mortero de 2,5 cm; arriba, bastones Ø6 en el alero del frente, que pasen 40 cm sobre el muro."]),
        ("paso7.png", "7. Hormigonado y curado", [
            f"Llená viga y losa el mismo día, de corrido: {f(q['hormigon'])} m³ de hormigón "
            f"({mezcla('hormigon')}, unos 2 baldes de agua: mezcla plástica, no aguada).",
            "Chuseá con una varilla y golpeá el encofrado para que no queden huecos. Enrasá con la regla.",
            "Curado: cubrí con nylon y mojá 2 veces por día durante 7 días. Costados a los 3 días; fondo y puntales "
            "recién a los 14 días. No te metas debajo mientras está fresco: la losa pesa unos 750 kg."]),
        ("casita_frente.png", "8. Revoques, piso, techo y pintura", [
            f"Revoque hidrófugo de 1,5 cm adentro y afuera ({mezcla('revoque')}, hidrófugo en el agua). Adentro "
            "terminalo alisado con llana (enlucido de cemento) y hacé media caña en los rincones piso-pared: no "
            "junta pelo y se lava con manguera.",
            "Piso: carpeta de 3 cm con hidrófugo, alisada, respetando la caída hacia la rejilla.",
            f"Techo: carpeta con pendiente hacia atrás ({f(c['pendiente_techo'][0])} cm adelante → "
            f"{f(c['pendiente_techo'][1])} cm atrás) y un goterón (ranura de 1 cm bajo el borde de los aleros). "
            f"A las 2 semanas, membrana líquida blanca en 3 manos cruzadas ({f(B['mem_kg'])} kg).",
            "Afuera, látex exterior claro (2 manos) cuando el revoque esté seco (2–3 semanas)."]),
    ]
    S = []
    fichas = f"""<div class="tres">
<div class="ficha"><b>Anti lluvia</b>Piso {f(g['FZ'])} cm sobre el terreno, capa aisladora, revoques y carpetas con
hidrófugo, losa con pendiente hacia atrás, membrana, aleros de {f(-ly0)} cm adelante y umbral de {f(pz0 - g['FZf'])} cm.</div>
<div class="ficha"><b>Anti calor</b>Techo blanco (refleja el sol), aleros que sombrean los muros, muros de ladrillo hueco
(el aire de los agujeros aísla del calor del día) y ventilaciones cruzadas arriba, por donde escapa el aire caliente.</div>
<div class="ficha"><b>Fácil de lavar</b>Interior revocado y alisado, rincones redondeados (media caña), piso con caída
hacia una rejilla y caño de desagüe a la vereda: se lava con manguera y escoba.</div></div>"""
    S.append(f"""<section class="page">
<h1>Casita de ladrillo para perro</h1>
<div class="sub">Ladrillo hueco, ladrillo común y cemento · de exterior, anti lluvia, fresca y fácil de lavar · paso a paso y presupuesto</div>
<img src="casita_frente.png" style="width:100%;max-height:118mm;object-fit:contain">
{fichas}
<p><b>Medidas:</b> interior terminado {f(g['interior'])} × {f(g['interior'])} cm (más de 1 × 1 m) y {f(g['libre'])} cm
de alto libre; exterior {f(W + 2 * r)} × {f(D + 2 * r)} cm revocado; losa {f(lx1 - lx0)} × {f(ly1 - ly0)} cm.
Puerta {f(pa_)} × {f(pal)} cm: para un perro mediano o grande (hasta ~30 kg).</p>
<div class="caja"><b>Presupuesto (dic. 2026):</b> materiales Gs {gs(B['tot_mat'])}. Si la hacés vos:
<b>Gs {gs(B['total_diy'])}</b> (≈ US$ {B['total_diy'] / usd:,.0f}). Con albañil ({f(B['dias'])} jornadas de oficial +
ayudante): <b>Gs {gs(B['total_alb'])}</b> (≈ US$ {B['total_alb'] / usd:,.0f}). Ambos con 10 % de imprevistos.</div>
</section>""".replace("US$ ", "US$&nbsp;"))
    S.append("""<section class="page">
<h2>Planos</h2>
<img src="planos.png" style="width:100%">
<div class="dos" style="margin-top:3mm"><img src="casita_corte.png"><img src="casita_fondo.png"></div>
<p class="chico" style="text-align:center">Corte por la puerta: umbral, piso con caída, losa con aleros · Vista de atrás:
ventilaciones con malla y goterón.</p>
</section>""")
    filas = "".join(f"<tr><td>{x['mat']}{' *' if x['est'] else ''}<div class='chico'>{x['nota']}</div></td>"
                    f"<td class='n'>{f(x['cant'])} {x['uni']}</td><td class='n'>{gs(x['pu'])}</td>"
                    f"<td class='n'>{gs(x['sub'])}</td></tr>" for x in B["filas"])
    S.append(f"""<section class="page">
<h2>Materiales y presupuesto</h2>
<table><tr><th>Material</th><th>Cantidad</th><th>Precio unit. Gs</th><th>Subtotal Gs</th></tr>{filas}
<tr class="tot"><td>Total materiales</td><td></td><td></td><td class="n">{gs(B['tot_mat'])}</td></tr></table>
<p class="chico">Cantidades calculadas del modelo (ladrillos contados hilada por hilada) con las mismas dosificaciones del
presupuesto de Lambaré, + {c['desperdicio']:.0%} de desperdicio, redondeadas a como se venden. * = precio estimado,
sin fuente pública: confirmalo en la barraca. Las tablas, tirantes y puntales ({gs(sum(x['sub'] for x in B['filas'] if x['mat'].startswith(('Tablas', 'Tirantes', 'Puntales', 'Clavos'))))} Gs)
se recuperan: si los conseguís prestados o usados, el costo baja.</p>
</section>""")
    tareas = "".join(f"<tr><td>{a}</td><td class='n'>{f(round(d, 2))}</td></tr>" for a, d in B["tareas"])
    S.append(f"""<section class="page">
<h2>Mano de obra y total</h2>
<table><tr><th>Tarea</th><th>Días de cuadrilla</th></tr>{tareas}
<tr><td>Suma</td><td class="n">{f(round(B['dias_calc'], 2))}</td></tr>
<tr><td>+25 % por ser obra chica (mezclas pequeñas, traslados, esperas), redondeado</td><td class="n">{f(B['dias'])}</td></tr></table>
<p>Cuadrilla = 1 oficial (Gs {gs(B['PR']['jornal_oficial']['precio'])}) + 1 ayudante (Gs {gs(B['PR']['jornal_ayudante']['precio'])}),
jornales mínimos MTESS 2026, × {f(B['PR']['factor_mano_obra']['precio'])} por cargas sociales y herramientas =
Gs {gs(B['jornal'])} por día. En la práctica muchos albañiles cobran "por trabajo": usá este número para comparar.</p>
<table><tr><th>Resumen</th><th>Guaraníes</th><th>US$ (Gs {gs(usd)})</th></tr>
<tr><td>Materiales</td><td class="n">{gs(B['tot_mat'])}</td><td class="n">{B['tot_mat'] / usd:,.0f}</td></tr>
<tr><td>Mano de obra ({f(B['dias'])} días de cuadrilla)</td><td class="n">{gs(B['mo'])}</td><td class="n">{B['mo'] / usd:,.0f}</td></tr>
<tr class="tot"><td>Si la hacés vos: materiales + 10 % imprevistos</td><td class="n">{gs(B['total_diy'])}</td><td class="n">{B['total_diy'] / usd:,.0f}</td></tr>
<tr class="tot"><td>Con albañil: todo + 10 % imprevistos</td><td class="n">{gs(B['total_alb'])}</td><td class="n">{B['total_alb'] / usd:,.0f}</td></tr></table>
<h3>Calendario (≈ 5 semanas por los tiempos de fraguado)</h3>
<table><tr><th>Cuándo</th><th>Qué</th></tr>
<tr><td>Día 1</td><td>Replanteo, zanja y cimiento ciclópeo</td></tr>
<tr><td>Día 2</td><td>Sobreelevación, caño, capa aisladora y relleno</td></tr>
<tr><td>Días 3–4</td><td>Contrapiso, vereda, muros de ladrillo hueco, dintel y ventilaciones</td></tr>
<tr><td>Día 5</td><td>Encofrado y armadura</td></tr>
<tr><td>Día 6</td><td>Hormigonado de viga y losa (temprano, sin pronóstico de lluvia)</td></tr>
<tr><td>Días 7–19</td><td>Curado: mojar 2 veces por día la primera semana; esperar</td></tr>
<tr><td>Días 20–22</td><td>Desencofrado, revoques, piso alisado, carpeta del techo</td></tr>
<tr><td>Día ~35</td><td>Membrana del techo y pintura exterior. Lista para usar.</td></tr></table>
<h3>Herramientas</h3><p>{herr}</p>
</section>""".replace("US$ ", "US$&nbsp;"))
    bloques = []
    for img, tit, items in pasos:
        li = "".join(f"<li>{x}</li>" for x in items)
        bloques.append(f"<div class='paso'><img src='{img}'><div><h3>{tit}</h3><ul>{li}</ul></div></div>")
    for k in range(0, len(bloques), 3):
        S.append(f"<section class='page'><h2>Paso a paso{' (sigue)' if k else ''}</h2>{''.join(bloques[k:k + 3])}"
                 + ("<p class='chico'>En amarillo, lo que se agrega en cada paso.</p>" if not k else "")
                 + "</section>")
    fuentes = "".join(f"<li>{k.replace('_', ' ')}: Gs {gs(v['precio'])} / {v.get('unidad', '')} — {v['fuente']}</li>"
                      for k, v in B["PR"].items() if isinstance(v, dict) and v.get("fuente"))
    S.append(f"""<section class="page">
<h2>Dónde ponerla, cómo lavarla y mantenimiento</h2>
<h3>Ubicación</h3>
<ul>
<li>A la sombra de un árbol o de la casa: una losa al sol pleno del verano paraguayo se calienta aunque esté pintada de blanco.</li>
<li>Puerta hacia el norte o el este y espalda al sur: las tormentas fuertes suelen venir del sur y sudoeste, y en invierno
entra el sol de la mañana.</li>
<li>En una parte alta del patio, donde no se junte agua. La vereda y la salida del caño, hacia donde escurra el patio.</li>
</ul>
<h3>Limpieza (una vez por semana o cuando haga falta)</h3>
<ol>
<li>Sacá la manta o colchoneta y barré.</li>
<li>Mojá con manguera, fregá con cepillo y agua con jabón neutro (o lavandina diluida 1 en 20) y enjuagá. El agua corre
hacia la rejilla y sale por el caño a la vereda.</li>
<li>Dejá secar con la puerta al sol antes de volver a poner la manta. Revisá que la rejilla no tenga pelos.</li>
</ol>
<h3>Mantenimiento</h3>
<ul>
<li>Cada año, antes del verano: revisá la membrana del techo (fisuras, sobre todo en los bordes) y dale una mano nueva cada 3–4 años.</li>
<li>Repasá la pintura exterior cada 2–3 años; limpiá el goterón y la malla de las ventilaciones.</li>
<li>En invierno podés colgar en la puerta una cortina de lona o goma cortada en tiras y poner una tarima de madera adentro.</li>
</ul>
<h3>Para otro tamaño de perro</h3>
<p class="chico" style="font-size:9pt;color:#222">Medí al perro parado: el ancho de la puerta = pecho + 5 cm; el alto = 3/4 de la altura a la cruz. Adentro tiene que
poder darse vuelta y echarse estirado. Las medidas (en ladrillos y hiladas) están en <code>casita.json</code>: al cambiarlas
y ejecutar <code>python3 casita.py</code> se rehacen el 3D, los planos, el cómputo, el presupuesto y esta guía.</p>
<h3>Fuentes de precios</h3>
<ul class="chico">{fuentes}<li>Rendimiento de la membrana líquida: 1–1,5 kg/m² en 3 manos (fichas de producto).</li></ul>
</section>""")
    doc = ("<!DOCTYPE html><html lang='es'><head><meta charset='utf-8'><title>Casita de ladrillo para perro</title>"
           f"<style>{CSS}</style></head><body>{''.join(S)}</body></html>")
    hfile = SALIDA / "guia.html"
    hfile.write_text(doc)
    pdf = SALIDA / "casita_perro_guia.pdf"
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
          "const p=await b.newPage();await p.goto('file://'+process.argv[1],{waitUntil:'load'});"
          "await p.pdf({path:process.argv[2],format:'A4',printBackground:true,preferCSSPageSize:true});"
          "await b.close();})().catch(e=>{console.error(e);process.exit(1);});")
    rr = subprocess.run(["node", "-e", js, str(hfile), str(pdf)], capture_output=True, text=True)
    if rr.returncode:
        print("No se pudo generar el PDF:", rr.stderr[-600:])
    else:
        hfile.unlink()


def main():
    c = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else RAIZ / "casita.json").read_text())
    if SALIDA.exists():
        shutil.rmtree(SALIDA)
    SALIDA.mkdir()
    g = geometria(c)
    assert g["interior"] >= 100, "el interior tiene que medir al menos 1 × 1 m"
    L_ = ladrillos(c, g)
    q = computo(c, g, L_)
    t = materiales(c, q)
    B = presupuesto(c, g, q, t)
    scad(c, g, L_)
    render()
    planos(c, g)
    xlsx(c, q, t, B)
    guia(c, g, q, t, B)
    print(f"Interior {g['interior']:g} × {g['interior']:g} cm, {g['libre']:g} cm libre · {q['ladrillos']} ladrillos · "
          f"{q['hormigon']:.2f} m³ de hormigón · {math.ceil(t['cemento'] * 1.05)} bolsas de cemento")
    print(f"Materiales Gs {gs(B['tot_mat'])} · mano de obra {B['dias']:g} días Gs {gs(B['mo'])}")
    print(f"Total vos Gs {gs(B['total_diy'])} (US$ {B['total_diy'] / B['usd']:,.0f}) · "
          f"con albañil Gs {gs(B['total_alb'])} (US$ {B['total_alb'] / B['usd']:,.0f})")


if __name__ == "__main__":
    main()
