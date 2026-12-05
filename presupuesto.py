#!/usr/bin/env python3
"""Cómputo métrico y presupuesto estimado por unidad (planta baja y planta alta) y del conjunto.

Las cantidades salen de la geometría de planos.py (muros, aberturas, recorridos de caños y cables);
los precios, de precios_py.json. Se ejecuta solo desde planos.py, o aparte:
    python3 presupuesto.py lambare.json
"""
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
SALIDA = RAIZ / "salida"

# Dosificaciones por unidad de obra (manuales de cómputo usuales en Paraguay; verificar con el constructor)
DOS = {
    "muro15":    {"ladrillo_comun": 60, "cemento_50kg": 0.22, "cal_25kg": 0.30, "arena_m3": 0.040},   # por m²
    "tabique10": {"ladrillo_comun": 45, "cemento_50kg": 0.15, "cal_25kg": 0.20, "arena_m3": 0.028},
    "ducto5":    {"ladrillo_comun": 30, "cemento_50kg": 0.08, "cal_25kg": 0.10, "arena_m3": 0.015},
    "revoque":   {"cemento_50kg": 0.10, "cal_25kg": 0.25, "arena_m3": 0.025},                          # 2 capas
    "revoque_ext": {"cemento_50kg": 0.14, "cal_25kg": 0.25, "arena_m3": 0.025, "hidrofugo_l": 0.25},
    "contrapiso": {"cemento_50kg": 0.30, "arena_m3": 0.05, "piedra_triturada_m3": 0.08},                 # 10 cm
    "carpeta":   {"cemento_50kg": 0.20, "arena_m3": 0.03},                                              # 3 cm
    "ciclopeo":  {"cemento_50kg": 3.5, "arena_m3": 0.40, "piedra_triturada_m3": 0.35, "piedra_bruta_m3": 0.55},  # por m³
    "hormigon":  {"cemento_50kg": 7.0, "arena_m3": 0.50, "piedra_triturada_m3": 0.80, "encofrado_m3": 1},  # por m³
}
# Rendimiento: días de cuadrilla (1 oficial + 1 ayudante) por unidad de obra
REND = {"muro15": 0.12, "tabique10": 0.09, "ducto5": 0.07, "revoque": 0.07, "revoque_ext": 0.08,
        "contrapiso": 0.05, "carpeta": 0.04, "piso": 0.08, "revestimiento": 0.10, "ciclopeo": 0.8,
        "hormigon": 2.5, "losa_vig": 0.10, "techo": 0.08, "cielorraso": 0.10, "pintura": 0.03,
        "excavacion": 0.35, "aberturas": 0.5}


class Computo:
    def __init__(self, P):
        self.P = P
        self.items = []     # (rubro, descripción, cant, unidad, materiales, mano de obra)
        jc = (P["jornal_oficial"]["precio"] + P["jornal_ayudante"]["precio"]) * P["factor_mano_obra"]["precio"]
        self.cuadrilla = jc

    def p(self, k):
        return self.P[k]["precio"]

    def mats(self, receta, q):
        m = sum(self.p(k) * v * q for k, v in receta.items())
        if "arena_m3" in receta or "piedra_triturada_m3" in receta:
            m += self.p("flete_arido_m3") * q * (receta.get("arena_m3", 0) + receta.get("piedra_triturada_m3", 0))
        return m

    def add(self, rubro, desc, q, u, mat=0.0, mo=0.0):
        if q > 0 or mat or mo:
            self.items.append((rubro, desc, q, u, mat, mo))

    def obra(self, rubro, desc, q, u, clave, extra_mat=0.0):
        """Ítem con receta de DOS y rendimiento de REND."""
        mat = self.mats(DOS[clave], q) if clave in DOS else 0.0
        self.add(rubro, desc, q, u, mat + extra_mat, REND.get(clave, 0) * q * self.cuadrilla)

    def total(self):
        return sum(i[4] + i[5] for i in self.items)

    def por_rubro(self):
        r = {}
        for rub, *_, mat, mo in self.items:
            a = r.setdefault(rub, [0.0, 0.0])
            a[0] += mat
            a[1] += mo
        return r


def largo_rect(r):
    return max(r[2] - r[0], r[3] - r[1])


def computo_unidad(cfg, g, I, P, planta):
    """planta = 'PB' (con cimientos, contrapiso y la losa que será piso de la PA)
       o 'PA' (apoya sobre esa losa; techo liviano de chapa aislada)."""
    from planos import tendido_electrico, largo_poli
    u = cfg["unidad"]
    W, D, t, H, Pp = g["W"], g["D"], g["t"], u["altura_libre"], u["paso_entre_ejes"]
    X0, Y0, X1, Y1 = g["int"]
    n = len(I["unidades"])
    medianeras = (I["n_fila"]["S"] + 1 + I["n_fila"]["N"] + 1) / n     # muros laterales por unidad
    C = Computo(P)
    vanos = sum((b - a) * h for a, b, _, _, h in g["aberturas"])
    m_frente = W * H - vanos
    m_fondo = W * H
    m_lados = medianeras * (D - 2 * t) * H                         # medianeras compartidas, prorrateadas
    duct = [r for r in g["ductos_muros"]]
    tabs = [r for r in g["tabiques"] if r not in duct]
    a_tab = sum(largo_rect(r) for r in tabs) * H
    a_duct = sum(largo_rect(r) for r in duct) * H * 2           # los ductos siguen hasta el techo
    a_int = (X1 - X0) * (Y1 - Y0)
    bx0, by0, bx1, by1 = g["bano"]
    perim_int = 2 * ((X1 - X0) + (Y1 - Y0))

    # 1. Fundación / estructura
    l_muros = 2 * W + medianeras * (D - 2 * t)
    if planta == "PB":
        C.add("1 Trabajos preliminares", "Limpieza, replanteo y nivelación", W * D, "m²",
              0, 0.02 * W * D * C.cuadrilla)
        v_cim = l_muros * 0.40 * 0.60 + sum(largo_rect(r) for r in tabs) * 0.30 * 0.40
        C.add("2 Fundación", "Excavación de zanjas", v_cim, "m³", 0, REND["excavacion"] * v_cim * C.cuadrilla)
        C.obra("2 Fundación", "Cimiento de H° ciclópeo 0,40×0,60 (bajo tabiques 0,30×0,40)", v_cim, "m³", "ciclopeo")
        v_vi = l_muros * 0.15 * 0.25
        C.obra("2 Fundación", "Viga de fundación H°A° 0,15×0,25 (4 Ø10 + estribos Ø6)", v_vi, "m³", "hormigon",
               v_vi * 95 * C.p("hierro_kg"))
    pil = 4 * 0.20 * 0.20 * (H + u["espesor_losa"])                 # 4 pilares equivalentes por unidad
    C.obra("3 Estructura", "Pilares H°A° 0,20×0,20 (dimensionados para 2 plantas)", pil, "m³", "hormigon",
           pil * 120 * C.p("hierro_kg"))
    v_enc = l_muros * 0.15 * 0.25
    C.obra("3 Estructura", "Viga de encadenado superior H°A° 0,15×0,25", v_enc, "m³", "hormigon",
           v_enc * 95 * C.p("hierro_kg"))
    if planta == "PB":
        a_losa = Pp * D
        v_capa = a_losa * 0.05
        C.add("3 Estructura", "Losa de viguetas pretensadas + capa de compresión 5 cm + malla Ø6",
              a_losa, "m²", C.p("vigueta_losa_m2") * a_losa + C.mats(DOS["hormigon"], v_capa)
              + a_losa * 2.5 * C.p("hierro_kg"), REND["losa_vig"] * a_losa * C.cuadrilla)
        a_vol = Pp * cfg["conjunto"]["pasarela_ancho"]
        v_vol = a_vol * 0.12
        C.obra("3 Estructura", "Voladizo H°A° 12 cm (alero en etapa 1 = pasarela en etapa 2)", v_vol, "m³",
               "hormigon", v_vol * 90 * C.p("hierro_kg"))
        C.add("3 Estructura", "Pases en losa: S1 (Ø110 + Ø63 + Ø75 camisa A.A.), S2 (Ø63 + campana)", 2, "u",
              60000, 0.1 * C.cuadrilla)

    # 4. Mampostería
    C.obra("4 Mampostería", "Muro de ladrillo común 15 cm (frente y fondo)", m_frente + m_fondo, "m²", "muro15")
    C.obra("4 Mampostería", f"Medianeras 15 cm (compartidas, {medianeras:.2f} por unidad)", m_lados, "m²", "muro15")
    C.obra("4 Mampostería", "Tabiques 10 cm (baño, ropero)", a_tab - 0.70 * 2.0, "m²", "tabique10")
    C.obra("4 Mampostería", "Paredes de ductos S1/S2 (ladrillo de canto)", a_duct, "m²", "ducto5")

    # 5. Techo
    if planta == "PA":
        a_t = (W + 0.6) * (D + 0.6)
        C.add("5 Techo", "Estructura metálica + chapa trapezoidal galvanizada (pendiente al fondo) + canaleta",
              a_t, "m²", a_t * (C.p("chapa_techo_m2") + C.p("estructura_techo_m2")), REND["techo"] * a_t * C.cuadrilla)
        C.add("5 Techo", "Aislación térmica (membrana aluminizada + lana de vidrio)", a_t, "m²",
              a_t * C.p("aislante_techo_m2"), 0.02 * a_t * C.cuadrilla)
        C.add("5 Techo", "Cielorraso suspendido (registrable sobre baño y S1)", a_int, "m²",
              a_int * C.p("cielorraso_m2"), REND["cielorraso"] * a_int * C.cuadrilla)

    # 6. Revoques
    a_rev_int = perim_int * H - vanos + 2 * (a_tab - 1.4) + (a_int if planta == "PB" else 0)
    C.obra("6 Revoques", "Revoque interior a 2 capas (paredes" + (" y cielorraso)" if planta == "PB" else ")"),
           a_rev_int, "m²", "revoque")
    a_rev_ext = m_frente + m_fondo + D * H * 4 / n                 # 4 medianeras de extremo de fila
    C.obra("6 Revoques", "Revoque exterior hidrófugo (frente, fondo y medianeras extremas)", a_rev_ext, "m²",
           "revoque_ext")

    # 7. Pisos y revestimientos
    if planta == "PB":
        C.obra("7 Pisos", "Contrapiso de H° pobre 10 cm sobre terreno compactado", W * D, "m²", "contrapiso")
    else:
        C.obra("7 Pisos", "Relleno de losa rebajada del baño (15 cm, alivianado)", (bx1 - bx0) * (by1 - by0),
               "m²", "contrapiso")
    C.obra("7 Pisos", "Carpeta niveladora 3 cm", a_int, "m²", "carpeta")
    a_rv = 2 * ((bx1 - bx0) + (by1 - by0)) * 1.80 - 0.7 * 1.8 + 1.75 * 0.60
    C.add("7 Pisos", "Piso cerámico (con 10 % de corte) + zócalo", a_int * 1.10, "m²",
          a_int * 1.10 * C.p("ceramica_piso_m2") + a_int / 4 * C.p("pegamento_25kg"),
          REND["piso"] * a_int * C.cuadrilla)
    C.add("7 Pisos", "Revestimiento baño h 1,80 y frente de mesada", a_rv, "m²",
          a_rv * 1.10 * C.p("revestimiento_m2") + a_rv / 4 * C.p("pegamento_25kg"),
          REND["revestimiento"] * a_rv * C.cuadrilla)
    C.add("7 Pisos", "Mesada de cocina 1,75 m (granito económico) sobre bajo mesada de mampostería, sin puertas",
          1, "gl", 700000, 1.2 * C.cuadrilla)

    # 8. Aberturas
    vent = sum((b - a) * h for a, b, tipo, _, h in g["aberturas"] if tipo in ("ventana", "ventiluz"))
    C.add("8 Aberturas", "Puerta de entrada 0,90 chapa inyectada con cerradura", 1, "u", C.p("puerta_entrada"),
          REND["aberturas"] * C.cuadrilla)
    C.add("8 Aberturas", "Puerta placa baño 0,70", 1, "u", C.p("puerta_placa"), REND["aberturas"] * C.cuadrilla)
    C.add("8 Aberturas", "Ventana + ventiluz de aluminio con vidrio", vent, "m²", vent * C.p("ventana_alu_m2"),
          REND["aberturas"] * C.cuadrilla)
    C.add("8 Aberturas", "Registros de chapa S1 y S2 (acceso a instalaciones desde afuera)", 2, "u",
          2 * C.p("registro_chapa"), REND["aberturas"] * C.cuadrilla)

    # 9. Instalación sanitaria
    largos = {k: sum(largo_poli(p) for p in polis) for k, (_, _, polis) in g["san"].items()}
    h_nivel = H + u["espesor_losa"]
    # verticales: bajadas (PB baja a la cámara; PA baja un piso más) y montantes de agua desde el tanque
    pisos_bajo = 0 if planta == "PB" else 1
    v100 = 0.8 + pisos_bajo * h_nivel + 0.6               # bajada en S1 hasta la cámara
    v_vent = (1 - pisos_bajo) * h_nivel + h_nivel + 0.6   # ventilación Ø63 hasta sobre el techo de la PA
    v_af = (2 - pisos_bajo) * h_nivel + 1.0 + 4.0         # montante desde el tanque + colector de tanques
    cana = {
        "ppr20_m": (largos["AF"] + largos["AC"]) * 1.15 + 1.2 * 6,     # + bajadas a cada artefacto
        "ppr25_m": v_af,
        "pvc100_m": largos["D100"] + v100 + 1.5,
        "pvc50_m": largos["D50"] * 1.1 + 1.0 + (0.6 + pisos_bajo * h_nivel),   # + bajada en S2
        "pvc63_m": v_vent + (1 - pisos_bajo) * 0 + 1.5,
        "pvc75_m": h_nivel * (2 - pisos_bajo) + 1.0,                   # camisa para el cobre del A.A.
    }
    m_cana = sum(C.p(k) * q for k, q in cana.items())
    C.add("9 Instalación sanitaria", "Caños PPR Ø20/Ø25, PVC Ø100/Ø63/Ø50 y camisa Ø75 "
          f"({cana['ppr20_m'] + cana['ppr25_m']:.0f} m agua, {cana['pvc100_m'] + cana['pvc50_m'] + cana['pvc63_m']:.0f} m desagüe)",
          sum(cana.values()), "m", m_cana * (1 + C.p("accesorios_sanitarios")), 0)
    C.add("9 Instalación sanitaria", "Caja sifonada, rejilla, 3 llaves de paso (baño, cocina, registro)", 1, "gl",
          C.p("caja_sifonada") + 3 * C.p("llave_paso"), 0)
    C.add("9 Instalación sanitaria", "Tanque 500 l individual con flotante, sobre S1", 1, "u",
          C.p("tanque_500l") + 80000, 0)
    if planta == "PB":
        C.add("9 Instalación sanitaria", "Cámara de inspección 60×60 (recibe la columna S1 de PB y PA)", 1, "u",
              C.p("camara_inspeccion"), 0)
        C.add("9 Instalación sanitaria", "Interceptor de grasa 40×40 (columna S2 de PB y PA)", 1, "u",
              C.p("interceptor_grasa"), 0)
    C.add("9 Instalación sanitaria", "Mano de obra plomería (agua fría/caliente, desagües, ventilación)", 9, "puntos",
          0, 9 * C.p("plomero_punto"))
    C.add("10 Artefactos", "Inodoro con cisterna", 1, "u", C.p("inodoro"), 0)
    C.add("10 Artefactos", "Lavatorio con pedestal + grifería", 1, "u", C.p("lavatorio") + C.p("griferia_lavatorio"), 0)
    C.add("10 Artefactos", "Grifería de ducha", 1, "u", C.p("griferia_ducha"), 0)
    C.add("10 Artefactos", "Pileta de cocina con grifería", 1, "u", C.p("pileta_cocina"), 0)
    C.add("10 Artefactos", "Termocalefón 30 l", 1, "u", C.p("termocalefon_30l"), 0)

    # 11. Instalación eléctrica (cables según recorrido real del plano)
    tend = tendido_electrico(g, H)
    secc = {1.5: "cable_1_5_m", 2.5: "cable_2_5_m", 4.0: "cable_4_m"}
    m_caño = sum(l for _, l in tend.values())
    m_cable = 0.0
    det = []
    for cc, (desc, s, prot, pts) in g["elec"].items():
        lc = tend[cc][1] * 3 * 1.10 + 0.4 * len(pts) * 3      # F + N + PE, 10 % + chicotes
        m_cable += lc * C.p(secc[s])
        det.append(f"{cc} {lc:.0f} m de {s} mm²")
    reserva = sum(abs(x - g["tablero"][0]) + abs(y - g["tablero"][1]) + 2 * H - z for _, x, y, z in g["reservas"])
    m_caño += reserva
    acometida = 25.0 + (0 if planta == "PB" else h_nivel)         # desde el pilar de medición (promedio)
    bocas = sum(len(v[3]) for v in g["elec"].values())
    modulos = sum(1 for v in g["elec"].values() for p in v[3] if "llave" in p[0] or "toma" in p[0])
    luces = sum(1 for v in g["elec"].values() for p in v[3] if p[0].startswith("luz"))
    C.add("11 Instalación eléctrica", "Cables unipolares: " + ", ".join(det), m_caño, "m caño",
          m_cable + m_caño * C.p("corrugado_m") + (bocas + 4) * C.p("caja_electrica"), 0)
    C.add("11 Instalación eléctrica", "Acometida 2×6 mm² + PE desde el pilar de medición en caño Ø32", acometida, "m",
          acometida * (3 * C.p("cable_6_m") + 4000), 0)
    C.add("11 Instalación eléctrica", "Tablero 12 módulos: diferencial 2×40 A + TM general 2P + 5 TM 1P", 1, "u",
          C.p("tablero_12") + C.p("diferencial_2p") + C.p("tm_2p") + 5 * C.p("tm_1p"), 0)
    C.add("11 Instalación eléctrica", "Puesta a tierra (jabalina)", 1 if planta == "PB" else 0, "u",
          C.p("jabalina"), 0)
    C.add("11 Instalación eléctrica", f"Llaves y tomas ({modulos}) + plafones LED ({luces})", modulos + luces, "u",
          modulos * C.p("modulo_llave_toma") + luces * C.p("luminaria_led"), 0)
    C.add("11 Instalación eléctrica", f"Mano de obra electricista ({bocas} bocas + tablero)", bocas + 3, "bocas",
          0, (bocas + 3) * C.p("electricista_boca"))

    # 12. Pre-instalación de aire acondicionado
    C.add("12 Aire acondicionado (preinstalación)", "Circuito exclusivo 4 mm² (incluido arriba), camisa Ø75 en S1, "
          "condensado Ø20 a S1, base para condensadora en el techo", 1, "gl", 180000, 0.5 * C.cuadrilla)

    # 13. Pintura
    a_pint = a_rev_int - a_rv
    a_pint_ext = a_rev_ext
    C.add("13 Pintura", "Látex interior 2 manos + exterior acrílico 2 manos", a_pint + a_pint_ext, "m²",
          (a_pint + a_pint_ext) * 2 / 80 * C.p("pintura_18l") * 1.15, REND["pintura"] * (a_pint + a_pint_ext) * C.cuadrilla)
    C.add("14 Limpieza", "Limpieza final de obra", W * D, "m²", 0, 0.02 * W * D * C.cuadrilla)
    return C


def computo_comun(cfg, I, P, etapa):
    """Obras comunes de cada etapa (se prorratean entre las unidades de esa etapa)."""
    C = Computo(P)
    n = len(I["unidades"])
    if etapa == 1:
        a_pas = I["circulacion"].area + I["frente"].area
        C.add("Comunes", "Pavimento de pasillo y acceso", a_pas, "m²", a_pas * C.p("pavimento_m2"), 0)
        C.add("Comunes", "Área recreativa: césped, árboles, bancos", I["fondo"].area, "m²",
              I["fondo"].area * C.p("parquizado_m2"), 0)
        l_col = sum(I["n_fila"][f] for f in "SN") * cfg["unidad"]["paso_entre_ejes"] + 2 * 8
        C.add("Comunes", "Colectores cloacales bajo el pasillo hasta la red ESSAP (dimensionados para 22)",
              l_col, "m", l_col * C.p("colector_m"), 0)
        C.add("Comunes", "Pilar de medición ANDE/ESSAP (con lugar para los medidores de la etapa 2)", 1, "gl",
              C.p("pilar_medicion") * 1.3, 0)
        frente = I["calle"].length if hasattr(I["calle"], "length") else 15.5
        C.add("Comunes", "Muro de frente con reja + portón", frente, "m",
              frente * C.p("muro_frente_m") + C.p("porton"), 0)
    else:
        l_bar = sum(r[2] - r[0] for r in I["pasarelas"]) + 2 * 2 * cfg["conjunto"]["descanso_puente"]
        C.add("Comunes", "Barandas metálicas de pasarelas y puentes", l_bar, "m", l_bar * C.p("baranda_m"), 0)
        for e in I["escaleras"]:
            largo = e["x1"] - e["x0"]
            v = largo * 1.0 * 0.15 + I["escalones"] * 0.27 * 0.175 / 2 * 1.0 + 1.2 * 1.0 * 0.15
            C.obra("Comunes", f"Escalera H°A° {largo:.2f} m + puente {cfg['conjunto']['descanso_puente']:.1f} m",
                   v, "m³", "hormigon", v * 90 * C.p("hierro_kg"))
        C.add("Comunes", "Pilar de medición: ampliación", 1, "gl", C.p("pilar_medicion") * 0.4, 0)
    C.add("Comunes", f"Conexiones ANDE + ESSAP ({n} unidades)", n, "u",
          n * (C.p("conexion_ande") + C.p("conexion_essap")), 0)
    return C


def plan_lotes(cfg, I, U, K, P, tam=5):
    """Expansión de a `tam` unidades. Orden: planta baja fila S, planta baja fila N, planta alta fila S,
    planta alta fila N; lo que sobra de cada grupo (< tam) se junta en el último lote.
    Las obras comunes se asignan al lote que las necesita primero."""
    n_s, n_n = I["n_fila"]["S"], I["n_fila"]["N"]
    filas = {"S": list(range(n_s)), "N": list(range(n_s, n_s + n_n))}
    lotes, resto = [], []
    for pl in ("PB", "PA"):
        for f in ("S", "N"):
            ids = filas[f]
            for k in range(0, len(ids) - len(ids) % tam, tam):
                lotes.append({"unid": [(pl, i) for i in ids[k:k + tam]]})
            resto += [(pl, i) for i in ids[len(ids) - len(ids) % tam:]]
    if resto:
        lotes.append({"unid": resto})
    C = Computo(P)
    con_u = C.p("conexion_ande") + C.p("conexion_essap")
    pb_tot = n_s + n_n
    pa_lotes = [k for k, l in enumerate(lotes) if any(pl == "PA" for pl, _ in l["unid"])]
    for l in lotes:
        l["comunes"] = []
    it1 = {d.split()[0]: m + mo for _, d, _, _, m, mo in K[1].items}
    esc = [m + mo for _, d, _, _, m, mo in K[2].items if d.startswith("Escalera")]
    it2 = {d.split()[0]: m + mo for _, d, _, _, m, mo in K[2].items}
    lotes[0]["comunes"] += [("Pavimento de pasillo y acceso", it1["Pavimento"]),
                            ("Pilar de medición ANDE/ESSAP", it1["Pilar"]),
                            ("Muro de frente con reja y portón", it1["Muro"])]
    lotes[min(1, len(lotes) - 1)]["comunes"].append(("Área recreativa", it1["Área"]))
    for k, l in enumerate(lotes):
        n_pb = sum(1 for pl, _ in l["unid"] if pl == "PB")
        n_pa = len(l["unid"]) - n_pb
        if n_pb:
            l["comunes"].append((f"Colector cloacal (tramo de {n_pb} unidad{'es' if n_pb > 1 else ''})", it1["Colectores"] * n_pb / pb_tot))
        if n_pa:
            l["comunes"].append((f"Barandas de pasarela ({n_pa} unidad{'es' if n_pa > 1 else ''})", it2["Barandas"] * n_pa / pb_tot))
        if k in pa_lotes[:2] and esc:
            j = pa_lotes.index(k)
            l["comunes"].append(("Escalera común " + ("delantera" if j == 0 else "del fondo") + " y puente", esc[j]))
            if j == 0:
                l["comunes"].append(("Ampliación del pilar de medición", it2["Pilar"]))
        l["comunes"].append((f"Conexiones ANDE + ESSAP ({len(l['unid'])})", len(l["unid"]) * con_u))
        l["n_pb"], l["n_pa"] = n_pb, n_pa
        l["unidades"] = n_pb * U["PB"].total() + n_pa * U["PA"].total()
        l["comun"] = sum(v for _, v in l["comunes"])
        sub = l["unidades"] + l["comun"]
        l["hon"] = sub * P["honorarios_permisos"]["precio"]
        l["imp"] = (sub + l["hon"]) * P["imprevistos"]["precio"]
        l["total"] = sub + l["hon"] + l["imp"]
        dias = sum(it[5] for it in U["PB"].items) / U["PB"].cuadrilla * n_pb + \
            sum(it[5] for it in U["PA"].items) / U["PA"].cuadrilla * n_pa
        l["meses"] = max(2.0, math.ceil(dias / (3 * 22) * 2) / 2 + 0.5)     # 3 cuadrillas + gremios en paralelo
        partes = []
        for pl, nom in (("PB", "planta baja"), ("PA", "planta alta")):
            fs = sorted({{"S": "A", "N": "B"}[I["unidades"][i]["fila"]] for q, i in l["unid"] if q == pl})
            cant = sum(1 for q, _ in l["unid"] if q == pl)
            if cant:
                partes.append(f"{cant} en {nom} (fila {'/'.join(fs)})")
        l["desc"] = " + ".join(partes)
    return lotes


def gs(x):
    return f"{x:,.0f}".replace(",", ".")


def generar(cfg, I, g):
    P = json.loads((RAIZ / "precios_py.json").read_text())
    usd = P["tipo_cambio_usd"]["precio"]
    n = len(I["unidades"])
    U = {pl: computo_unidad(cfg, g, I, P, pl) for pl in ("PB", "PA")}
    K = {e: computo_comun(cfg, I, P, e) for e in (1, 2)}
    hon = P["honorarios_permisos"]["precio"]
    imp = P["imprevistos"]["precio"]
    res = {}
    for e, pl in ((1, "PB"), (2, "PA")):
        directo = U[pl].total()
        comun = K[e].total() / n
        sub = directo + comun
        h = sub * hon
        i = (sub + h) * imp
        res[pl] = {"directo": directo, "comun": comun, "hon": h, "imp": i, "total": sub + h + i}
    area = cfg["unidad"]["paso_entre_ejes"] * cfg["unidad"]["fondo"]
    tam = cfg["conjunto"].get("unidades_por_lote", 5)
    lotes = plan_lotes(cfg, I, U, K, P, tam)
    res["lotes"] = lotes
    total = sum(l["total"] for l in lotes)
    res["total"] = total
    res["rubros"] = (U["PB"].por_rubro(), U["PA"].por_rubro())

    # ------------------------------------------------------------- markdown
    L = [f"# Presupuesto estimado — {cfg['proyecto']}", "",
         f"Precios de referencia de Paraguay ({P['_fecha']}), IVA incluido, en guaraníes. "
         f"US$ 1 = Gs {gs(usd)}. Mano de obra: cuadrilla oficial + ayudante = Gs {gs(U['PB'].cuadrilla)}/día "
         f"(jornales MTESS × {P['factor_mano_obra']['precio']} por cargas sociales y herramientas).", "",
         "## Resumen por unidad", "",
         "| | Planta baja (etapa 1) | Planta alta (etapa 2) |", "|---|---:|---:|"]
    for k, nom in (("directo", "Costo directo de la unidad"), ("comun", f"Obras comunes prorrateadas (÷ {n})"),
                   ("hon", f"Honorarios, proyecto y permisos ({hon * 100:.0f} %)"),
                   ("imp", f"Imprevistos ({imp * 100:.0f} %)")):
        L.append(f"| {nom} | {gs(res['PB'][k])} | {gs(res['PA'][k])} |")
    L.append(f"| **Total por unidad (Gs)** | **{gs(res['PB']['total'])}** | **{gs(res['PA']['total'])}** |")
    L.append(f"| **Total por unidad (US$)** | **{res['PB']['total'] / usd:,.0f}** | **{res['PA']['total'] / usd:,.0f}** |")
    L.append(f"| Por m² ({area:.0f} m²) | Gs {gs(res['PB']['total'] / area)} · US$ {res['PB']['total'] / area / usd:,.0f} "
             f"| Gs {gs(res['PA']['total'] / area)} · US$ {res['PA']['total'] / area / usd:,.0f} |")
    L += ["", f"## Plan de expansión por lotes de {tam} unidades", "",
          "Cada lote se habilita completo (unidades terminadas, conexiones y accesos) antes de empezar el siguiente.", "",
          "| Lote | Unidades | Obras comunes del lote | Total (Gs) | US$ | Plazo est. |", "|---|---|---|---:|---:|---:|"]
    for k, l in enumerate(lotes, 1):
        com = "; ".join(d for d, _ in l["comunes"] if not d.startswith("Conexiones")) or "—"
        L.append(f"| {k} | {l['desc']} | {com} | {gs(l['total'])} | {l['total'] / usd:,.0f} | {l['meses']:.1f} meses |")
    L.append(f"| **Total** | **{2 * n} unidades** | | **{gs(total)}** | **{total / usd:,.0f}** | |")
    L += ["", "## Qué se entrega (unidad sin amoblar)", "",
          "- **Incluido:** baño completo (inodoro, lavatorio, ducha, termocalefón 30 l), mesada de 1,75 m con pileta, "
          "pisos, revestimientos, pintura, puertas, ventanas, tablero, luces LED, tomas, tanque y medidores propios.",
          "- **Solo la conexión:** heladera, lavarropas y anafe (toma y canilla/desagüe), aire acondicionado "
          "(preinstalación completa).",
          "- **No incluido:** muebles, ropero, electrodomésticos, equipo de aire acondicionado, ventiladores, "
          "cortinas, terreno y financiación.",
          f"- Opcional por unidad: split 12.000 BTU Gs {gs(P['split_12000']['precio'])} + instalación "
          f"Gs {gs(P['instalacion_split']['precio'])} (con la preinstalación hecha, se cuelga en medio día).", ""]
    L += ["## Por rubros (costo directo por unidad)", "", "| Rubro | PB materiales | PB mano de obra | PA materiales | PA mano de obra |",
          "|---|---:|---:|---:|---:|"]
    rb, ra = U["PB"].por_rubro(), U["PA"].por_rubro()
    for r in sorted(set(rb) | set(ra), key=lambda s: int(s.split()[0])):
        b, a = rb.get(r, [0, 0]), ra.get(r, [0, 0])
        L.append(f"| {r} | {gs(b[0])} | {gs(b[1])} | {gs(a[0])} | {gs(a[1])} |")
    for pl, nom in (("PB", "planta baja"), ("PA", "planta alta")):
        L += ["", f"## Cómputo detallado — unidad de {nom}", "",
              "| Rubro | Ítem | Cant. | Un. | Materiales | Mano de obra |", "|---|---|---:|---|---:|---:|"]
        for rub, d, q, un, m, mo in U[pl].items:
            L.append(f"| {rub} | {d} | {q:.2f} | {un} | {gs(m)} | {gs(mo)} |")
    for e in (1, 2):
        L += ["", f"## Obras comunes — etapa {e}", "", "| Ítem | Cant. | Un. | Total |", "|---|---:|---|---:|"]
        for _, d, q, un, m, mo in K[e].items:
            L.append(f"| {d} | {q:.1f} | {un} | {gs(m + mo)} |")
    L += ["", "## Medidas estándar usadas", "",
          "- **Cemento:** bolsa de 50 kg (CP II / CP IV, INC, Yguazú, Vallemí). **Cal:** bolsa de 25 kg.",
          "- **Ladrillo común:** 5,5 × 12 × 25 cm (Tobatí). Muro de 15 cm: unos 60 ladrillos por m². Tabique de 10 cm: unos 45.",
          "- **Hierro:** barras de 12 m. Ø6 pesa 0,222 kg/m, Ø8 0,395 kg/m, Ø10 0,617 kg/m, Ø12 0,888 kg/m.",
          "- **Hormigón para H°A°:** 1:2:3, unas 7 bolsas de cemento por m³ (≈ fck 18–21 MPa).",
          "- **Cables (IRAM NM 247-3):** iluminación 1,5 mm², tomas 2,5 mm², aire acondicionado 4 mm², acometida 6 mm². "
          "Colores: fase marrón/rojo, neutro celeste, tierra verde-amarillo.",
          "- **Caño corrugado:** Ø20 (3/4\") para circuitos y Ø25 para el aire acondicionado. Caja de paso cada 10 m como máximo.",
          "- **Agua:** PPR de termofusión. Ø25 (3/4\") en el montante desde el tanque, Ø20 (1/2\") en los ramales.",
          "- **Desagüe:** PVC Ø100 para el inodoro y la columna, Ø63 para la ventilación y la cocina, Ø40/50 para los secundarios. "
          "Pendiente de 1 a 2 %.",
          "- **Condensado del aire acondicionado:** PVC Ø20 con pendiente hacia S1.", "",
          "## Fuentes y supuestos", ""]
    for k, v in P.items():
        if isinstance(v, dict):
            marca = " *(estimado: pedir cotización)*" if v.get("estimado") else ""
            pr = gs(v["precio"]) if v["precio"] >= 10 else v["precio"]
            L.append(f"- `{k}`: {pr} {v.get('unidad', '')} — {v.get('fuente', '')}{marca}")
    L.append("")
    (SALIDA / "presupuesto.md").write_text("\n".join(L))
    excel(cfg, U, K, res, P, n)
    return res


def excel(cfg, U, K, res, P, n):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "Resumen"
    usd = P["tipo_cambio_usd"]["precio"]
    ws.append([cfg["proyecto"] + " — presupuesto estimado (Gs)"])
    ws["A1"].font = Font(bold=True, size=13)
    ws.append([])
    ws.append(["Concepto", "Planta baja", "Planta alta"])
    for k, nom in (("directo", "Costo directo"), ("comun", "Comunes prorrateados"), ("hon", "Honorarios y permisos"),
                   ("imp", "Imprevistos"), ("total", "TOTAL por unidad")):
        ws.append([nom, round(res["PB"][k]), round(res["PA"][k])])
    ws.append(["TOTAL por unidad (US$)", round(res["PB"]["total"] / usd), round(res["PA"]["total"] / usd)])
    ws.append([f"Etapa ({n} unidades)", round(n * res["PB"]["total"]), round(n * res["PA"]["total"])])
    for c in ws[3]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="DDDDDD")
    for pl in ("PB", "PA"):
        w = wb.create_sheet(f"Unidad {pl}")
        w.append(["Rubro", "Ítem", "Cantidad", "Unidad", "Materiales", "Mano de obra", "Total"])
        for i, (rub, d, q, un, m, mo) in enumerate(U[pl].items, start=2):
            w.append([rub, d, round(q, 2), un, round(m), round(mo), f"=E{i}+F{i}"])
        k = len(U[pl].items) + 1
        w.append(["", "TOTAL COSTO DIRECTO", "", "", f"=SUM(E2:E{k})", f"=SUM(F2:F{k})", f"=SUM(G2:G{k})"])
        w.column_dimensions["A"].width = 30
        w.column_dimensions["B"].width = 80
        for col in "EFG":
            w.column_dimensions[col].width = 15
            for c in w[col]:
                c.number_format = "#,##0"
        for c in w[1]:
            c.font = Font(bold=True)
    for e in (1, 2):
        w = wb.create_sheet(f"Comunes etapa {e}")
        w.append(["Ítem", "Cantidad", "Unidad", "Total"])
        for _, d, q, un, m, mo in K[e].items:
            w.append([d, round(q, 1), un, round(m + mo)])
        w.column_dimensions["A"].width = 80
    w = wb.create_sheet("Lotes")
    w.append(["Lote", "Unidades", "Costo unidades", "Obras comunes", "Honorarios", "Imprevistos", "Total Gs", "Total US$", "Plazo (meses)"])
    for k, l in enumerate(res["lotes"], 1):
        w.append([k, l["desc"], round(l["unidades"]), round(l["comun"]), round(l["hon"]), round(l["imp"]),
                  round(l["total"]), round(l["total"] / usd), l["meses"]])
    w.column_dimensions["B"].width = 50
    w = wb.create_sheet("Precios")
    w.append(["Clave", "Precio", "Unidad", "Fuente", "Estimado"])
    for k, v in P.items():
        if isinstance(v, dict):
            w.append([k, v["precio"], v.get("unidad", ""), v.get("fuente", ""), "sí" if v.get("estimado") else ""])
    w.column_dimensions["A"].width = 24
    w.column_dimensions["D"].width = 80
    for s in wb.worksheets:
        for row in s.iter_rows():
            for c in row:
                if isinstance(c.value, (int, float)) and abs(c.value) > 100:
                    c.number_format = "#,##0"
    wb.save(SALIDA / "presupuesto.xlsx")


if __name__ == "__main__":
    import planos
    cfg = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else RAIZ / "lambare.json").read_text())
    g = planos.unidad(cfg["unidad"])
    I = planos.implantar(cfg)
    SALIDA.mkdir(exist_ok=True)
    r = generar(cfg, I, g)
    for pl in ("PB", "PA"):
        print(pl, gs(r[pl]["total"]))
