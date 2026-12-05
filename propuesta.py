#!/usr/bin/env python3
"""Propuesta comercial en un solo PDF (salida/propuesta_comercial.pdf).

Junta en un documento los planos, las vistas 3D, el presupuesto y el plan de expansión por lotes.
Se genera desde planos.py; el PDF se imprime con el Chromium de Playwright (Node).
"""
import html
import json
import subprocess
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                       # noqa: E402
from matplotlib.patches import Polygon as MPoly, Rectangle   # noqa: E402

RAIZ = Path(__file__).resolve().parent
SALIDA = RAIZ / "salida"
COL_LOTE = ["#2f6db5", "#e08a1e", "#3a9a5b", "#b8453b", "#7c5bb5", "#4aa3a8", "#a3803a", "#c25b9c"]


def gs(x):
    return f"{x:,.0f}".replace(",", ".")


def usd(x, tc):
    return f"{x / tc:,.0f}".replace(",", ".")


def dibujar_lotes(cfg, I, lotes):
    """Planta baja y planta alta del conjunto, cada unidad pintada con el color de su lote."""
    u = cfg["unidad"]
    W, D = u["frente"], u["fondo"]
    lote_de = {}
    for k, l in enumerate(lotes):
        for pl, i in l["unid"]:
            lote_de[(pl, i)] = k
    fig, axs = plt.subplots(2, 1, figsize=(11.0, 7.6))
    for ax, pl, titulo in ((axs[0], "PB", "PLANTA BAJA"), (axs[1], "PA", "PLANTA ALTA (sobre la planta baja)")):
        ax.add_patch(MPoly(list(I["lote"].exterior.coords), closed=True, fc="#f4f1ea", ec="#333", lw=1.0))
        if pl == "PB":
            for zona, txt in ((I["fondo"], "área recreativa"), (I["frente"], "acceso")):
                for gm in getattr(zona, "geoms", [zona]):
                    ax.add_patch(MPoly(list(gm.exterior.coords), closed=True, fc="#dcebd2", ec="none"))
                    c = gm.representative_point()
                    ax.text(c.x, c.y, txt, ha="center", va="center", fontsize=7, color="#4b6b3a")
        else:
            for r in I["pasarelas"]:
                ax.add_patch(Rectangle((r[0], r[1]), r[2] - r[0], r[3] - r[1], fc="#d9d9d9", ec="#888", lw=0.5))
        for i, q in enumerate(I["unidades"]):
            k = lote_de[(pl, i)]
            ax.add_patch(Rectangle((q["x"], q["y"]), W, D, fc=COL_LOTE[k % len(COL_LOTE)], ec="white", lw=1.2))
            ax.text(q["x"] + W / 2, q["y"] + D / 2, f"L{k + 1}", ha="center", va="center", fontsize=10,
                    color="white", weight="bold")
        ew = cfg["conjunto"]["escalera_ancho"]
        for j, e in enumerate(I["escaleras"]):
            k = min(k for k, l in enumerate(lotes) if l["n_pa"]) if j == 0 else \
                sorted(k for k, l in enumerate(lotes) if l["n_pa"])[min(1, sum(1 for l in lotes if l["n_pa"]) - 1)]
            ax.add_patch(Rectangle((e["x0"], I["yc"] - ew / 2), e["x1"] - e["x0"], ew, fc="white",
                                   ec=COL_LOTE[k % len(COL_LOTE)], lw=1.5, hatch="||"))
            if pl == "PA":
                ax.text((e["x0"] + e["x1"]) / 2, I["yc"] + ew / 2 + 0.25, f"escalera (L{k + 1})",
                        ha="center", fontsize=6.5)
        cx = sum(p[0] for p in I["calle"].coords) / 2
        cy = sum(p[1] for p in I["calle"].coords) / 2
        ax.text(cx - 1.2, cy, cfg["lote"].get("nombre_calle", "calle").upper(), rotation=72, ha="center",
                va="center", fontsize=8, color="#555")
        ax.text(I["ext"]["S"][1] + 0.6, I["unidades"][0]["y"] + D / 2, "fila A", fontsize=8, va="center")
        ax.text(I["ext"]["N"][1] + 0.6, I["techo"] - D / 2, "fila B", fontsize=8, va="center")
        ax.set_title(titulo, fontsize=10, loc="left")
        mx0, my0, mx1, my1 = I["lote"].bounds
        ax.set_xlim(mx0 - 2.5, mx1 + 3.5)
        ax.set_ylim(my0 - 0.8, my1 + 0.8)
        ax.set_aspect("equal")
        ax.axis("off")
    hs = [plt.Rectangle((0, 0), 1, 1, fc=COL_LOTE[k % len(COL_LOTE)]) for k in range(len(lotes))]
    fig.legend(hs, [f"Lote {k + 1}: {l['desc']}" for k, l in enumerate(lotes)], loc="lower center",
               ncol=2, fontsize=7.5, frameon=False)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(SALIDA / "lotes.png", dpi=170)
    plt.close(fig)


CSS = """
@page { size: A4; margin: 16mm 15mm 16mm 15mm; }
* { box-sizing: border-box; }
body { font-family: 'DejaVu Sans', 'Liberation Sans', Arial, sans-serif; color: #222; font-size: 10pt;
       line-height: 1.42; margin: 0; }
h1 { font-size: 25pt; margin: 0 0 4mm; color: #1d3c5a; line-height: 1.15; }
h2 { font-size: 15pt; color: #1d3c5a; border-bottom: 2px solid #1d3c5a; padding-bottom: 1.5mm;
     margin: 0 0 4mm; }
h3 { font-size: 11pt; color: #1d3c5a; margin: 5mm 0 2mm; }
p { margin: 0 0 2.5mm; }
.page { page-break-after: always; }
.page:last-child { page-break-after: auto; }
.portada { display: flex; flex-direction: column; height: 263mm; }
.portada .sub { font-size: 12.5pt; color: #555; margin-bottom: 6mm; }
.portada img { width: 100%; border-radius: 2mm; }
.portada .pie { margin-top: auto; font-size: 8.5pt; color: #777; }
.cifras { display: grid; grid-template-columns: repeat(4, 1fr); gap: 3mm; margin: 6mm 0; }
.cifra { background: #eef3f8; border-radius: 2mm; padding: 3mm; }
.cifra b { display: block; font-size: 13pt; color: #1d3c5a; white-space: nowrap; }
.cifra span { font-size: 8pt; color: #555; }
img.full { width: 100%; display: block; margin: 1mm auto 2mm; object-fit: contain; }
.dos { display: grid; grid-template-columns: 1fr 1fr; gap: 4mm; }
.dos img { width: 100%; }
.cap { font-size: 8pt; color: #666; margin-top: -1mm; margin-bottom: 3mm; }
table { width: 100%; border-collapse: collapse; margin: 1mm 0 4mm; font-size: 8.8pt; }
th { background: #1d3c5a; color: white; text-align: left; padding: 1.6mm 2mm; font-weight: 600; }
td { padding: 1.4mm 2mm; border-bottom: 1px solid #ddd; vertical-align: top; }
td.n, th.n { text-align: right; white-space: nowrap; }
tr.tot td { font-weight: bold; border-top: 2px solid #1d3c5a; background: #eef3f8; }
ul { margin: 0 0 3mm; padding-left: 5mm; }
li { margin-bottom: 1mm; }
.nota { font-size: 8.3pt; color: #555; background: #f7f7f7; border-left: 3px solid #bbb; padding: 2mm 3mm;
        margin: 2mm 0 3mm; }
.ok { color: #2a7a3a; font-weight: bold; }
.mal { color: #b23; font-weight: bold; }
"""


def tabla(cab, filas, num=(), tot=None):
    h = "<table><tr>" + "".join(f"<th class='{'n' if i in num else ''}'>{c}</th>" for i, c in enumerate(cab)) + "</tr>"
    for f in filas:
        h += "<tr>" + "".join(f"<td class='{'n' if i in num else ''}'>{c}</td>" for i, c in enumerate(f)) + "</tr>"
    if tot:
        h += "<tr class='tot'>" + "".join(f"<td class='{'n' if i in num else ''}'>{c}</td>" for i, c in enumerate(tot)) + "</tr>"
    return h + "</table>"


def generar(cfg, I, g, pres, chk):
    P = json.loads((RAIZ / "precios_py.json").read_text())
    tc = P["tipo_cambio_usd"]["precio"]
    u = cfg["unidad"]
    lotes = pres["lotes"]
    tam = cfg["conjunto"].get("unidades_por_lote", 5)
    dibujar_lotes(cfg, I, lotes)
    n = len(I["unidades"])
    area_u = u["paso_entre_ejes"] * u["fondo"]
    total = pres["total"]
    X0, Y0, X1, Y1 = g["int"]
    e = html.escape
    meses = sum(l["meses"] for l in lotes)

    S = []
    # ------------------------------------------------------------------ portada
    S.append(f"""<section class="page portada">
<h1>Conjunto de {2 * n} monoambientes<br>{e(cfg['lote'].get('nombre_calle', ''))}, Lambaré</h1>
<div class="sub">Propuesta de desarrollo inmobiliario en lotes de {tam} unidades · anteproyecto y presupuesto estimado</div>
<img src="conjunto_etapa2_3d.png">
<div class="cifras">
 <div class="cifra"><b>{2 * n}</b><span>unidades independientes de {area_u:.0f} m²</span></div>
 <div class="cifra"><b>{len(lotes)} lotes</b><span>de hasta {tam} unidades, cada uno habilitado por separado</span></div>
 <div class="cifra"><b>US$ {usd(total, tc)}</b><span>inversión total estimada (Gs {gs(total / 1e6)} millones)</span></div>
 <div class="cifra"><b>US$ {usd(total / (2 * n), tc)}</b><span>costo promedio por unidad, con obras comunes</span></div>
</div>
<div class="pie">Lote de {cfg['lote']['superficie_titulo']:.0f} m² según título · Precios de referencia de Paraguay
({e(P['_fecha'])}), IVA incluido, US$ 1 = Gs {gs(tc)} · Documento generado el {date.today():%d/%m/%Y}.
Anteproyecto: requiere verificación municipal y cálculo estructural por profesional matriculado.</div>
</section>""")

    # ------------------------------------------------------------- 1. propuesta
    filas_chk = [(e(nom), f"<span class='{'ok' if ok else 'mal'}'>{'Cumple' if ok else 'No cumple'}</span>", e(det))
                 for nom, ok, det in chk]
    S.append(f"""<section class="page">
<h2>1. La propuesta</h2>
<p>Un conjunto de <b>{2 * n} monoambientes de {area_u:.0f} m²</b> en dos niveles, ordenados en dos filas (A y B)
enfrentadas sobre un pasillo común de {I['pasillo']:.2f} m. Cada unidad es independiente: entrada propia, baño
completo, cocina, medidor de ANDE y de ESSAP, tanque de agua y cámara cloacal propios.</p>
<p>La obra se hace <b>en lotes de {tam} unidades</b>. Cada lote se termina, se conecta y se puede alquilar o vender
antes de empezar el siguiente, de modo que la inversión se escalona y los primeros ingresos ayudan a
financiar los lotes siguientes. La planta baja se construye con losa y fundaciones preparadas para la planta
alta; las instalaciones de arriba llegan por ductos que quedan listos desde el primer lote.</p>
<img class="full" src="implantacion.png" style="max-height:112mm">
<div class="cap">Implantación en el lote: planta baja (accesos, pasillo, área recreativa) y planta alta (pasarelas y escaleras comunes).</div>
<h3>Verificación con la normativa considerada</h3>
{tabla(["Requisito", "", "Detalle"], filas_chk)}
<div class="nota">El 25 % de área libre y el área recreativa salen de la Ley 3966/10 (art. 261). El mínimo de
{cfg['normas']['superficie_min_unidad']:.0f} m² por unidad y el retiro frontal de {cfg['normas']['retiro_frente']:.0f} m
son supuestos a confirmar con el <b>certificado de parámetros urbanísticos</b> de la Municipalidad de Lambaré.
La forma del lote se reconstruyó con las medidas del aviso: se ajusta con el plano de mensura.</div>
</section>""")

    # ------------------------------------------------------------- 2. la unidad
    S.append(f"""<section class="page">
<h2>2. La unidad tipo</h2>
<p>{area_u:.0f} m² a ejes ({(X1 - X0) * (Y1 - Y0):.1f} m² interiores), altura libre {u['altura_libre']:.2f} m.
Cocina-comedor al frente con ventana de 1,50 m, baño de {(g['bano'][2] - g['bano'][0]) * (g['bano'][3] - g['bano'][1]):.1f} m²
con ventiluz, y al fondo el área de estar y dormir. Igual en planta baja y planta alta.</p>
<img class="full" src="unidad.png" style="max-height:140mm">
<div class="cap">Planta acotada. En gris claro, un amoblamiento posible del inquilino (no incluido).</div>
<div class="dos"><div><img src="unidad_3d_entrega.png"><div class="cap">Como se entrega (sin amoblar).</div></div>
<div><img src="unidad_3d_b.png"><div class="cap">Ejemplo de uso amoblado.</div></div></div>
</section>""")

    # ------------------------------------------------------- 3. especificaciones
    S.append(f"""<section class="page">
<h2>3. Qué se entrega</h2>
{tabla(["Rubro", "Especificación"], [
        ("Estructura", "Fundación de H° ciclópeo con viga de H°A°, pilares 20×20 y encadenados; losa de viguetas "
                       "pretensadas (piso de la planta alta) con voladizo de 1 m que hace de alero y luego de pasarela."),
        ("Muros", "Ladrillo común de 15 cm (medianeras compartidas), tabiques de 10 cm; revoque a 2 capas, "
                  "exterior hidrófugo."),
        ("Techo planta alta", "Chapa trapezoidal galvanizada con aislación térmica y cielorraso suspendido."),
        ("Pisos y revestimientos", "Piso cerámico con zócalo; baño revestido hasta 1,80 m; frente de mesada."),
        ("Baño", "Inodoro con cisterna, lavatorio con pedestal y grifería, ducha, termocalefón de 30 l."),
        ("Cocina", "Mesada de granito de 1,75 m con pileta y grifería; espacios con toma y conexión para "
                   "heladera, lavarropas y anafe."),
        ("Electricidad", "Tablero con disyuntor diferencial y 5 circuitos (luces, tomas, cocina, termocalefón, "
                         "aire acondicionado), puesta a tierra, plafones LED, medidor ANDE propio."),
        ("Aire acondicionado", "Preinstalación completa: circuito de 4 mm², caños para cobre y condensado; "
                               "condensadora en el techo."),
        ("Agua y desagüe", "Tanque de 500 l propio, medidor ESSAP propio, agua fría y caliente en PPR, desagües "
                           "en PVC, cámara de inspección e interceptor de grasa por unidad."),
        ("Aberturas", "Puerta de entrada de chapa inyectada, puerta placa en el baño, ventanas de aluminio."),
        ("Pintura", "Látex interior y acrílico exterior, 2 manos."),
        ("No incluido", "Muebles, electrodomésticos, equipo de aire acondicionado, cortinas."),
    ])}
<h3>Pensado para el mantenimiento</h3>
<ul>
<li><b>Dos ductos técnicos en la fachada</b> (baño y cocina) con puerta de chapa hacia el pasillo o la pasarela:
desagües, ventilación, agua, acometida eléctrica y caños del aire acondicionado se revisan y reparan
<b>sin entrar a la unidad ni romper paredes</b>.</li>
<li>Los ductos están alineados desde la fundación hasta el techo: la planta alta se conecta a pases que ya
quedan hechos en la losa.</li>
<li>Cada unidad tiene su propia cámara cloacal, interceptor de grasa, tanque y medidores: un problema en una
unidad no afecta a las demás, y cada inquilino paga su consumo.</li>
<li>Circuitos separados con protección propia y caños de reserva para un 2.º aire y para internet/TV.</li>
</ul>
</section>""")

    # ------------------------------------------------------- 4. instalaciones
    S.append("""<section class="page">
<h2>4. Instalaciones</h2>
<img class="full" src="instalacion_electrica.png" style="max-height:118mm">
<div class="cap">Instalación eléctrica y de aire acondicionado (igual en ambas plantas).</div>
<img class="full" src="instalacion_sanitaria.png" style="max-height:118mm">
<div class="cap">Instalación sanitaria: agua, desagües, ductos registrables y cámaras exteriores.</div>
</section>""")

    # ------------------------------------------------------- 5. lotes
    filas = []
    acum = 0
    for k, l in enumerate(lotes, 1):
        acum += l["total"]
        com = ", ".join(e(d.split(" (")[0]) for d, _ in l["comunes"]
                        if not d.startswith(("Conexiones", "Colector", "Barandas"))) or "colector y barandas de su tramo"
        filas.append((f"<b>L{k}</b>", e(l["desc"]), com, gs(l["total"] / 1e6), usd(l["total"], tc),
                      usd(acum, tc), f"{l['meses']:.1f}".replace(".", ",")))
    S.append(f"""<section class="page">
<h2>5. Plan de expansión por lotes de {tam} unidades</h2>
<p>Primero se completa la planta baja de cada fila y después la planta alta. Las obras comunes se hacen cuando
el lote las necesita: el pasillo, el portón y el pilar de medición con el primer lote; cada escalera con el
primer lote de planta alta que la usa.</p>
<img class="full" src="lotes.png" style="max-height:98mm">
{tabla(["Lote", "Unidades", "Obras comunes incluidas", "Gs (millones)", "US$", "US$ acumulado", "Meses"],
       filas, num=(3, 4, 5, 6),
       tot=("", f"{2 * n} unidades", "", gs(total / 1e6), usd(total, tc), "", f"{meses:.1f}".replace(".", ",")))}
<div class="nota">Plazos estimados con 3 cuadrillas de albañilería y los gremios trabajando en paralelo, sin contar
trámites. Si los lotes se encadenan sin pausa, el conjunto completo lleva unos {meses:.0f} meses.
Con {n_pb_fila(I)} unidades por fila, el último lote reúne las {lotes[-1]['n_pb'] + lotes[-1]['n_pa']} unidades restantes.</div>
</section>""")

    # ------------------------------------------------------- 6. inversión
    U = pres["PB"], pres["PA"]
    S.append(f"""<section class="page">
<h2>6. Inversión estimada</h2>
<h3>Costo promedio por unidad</h3>
{tabla(["Concepto", "Planta baja", "Planta alta"], [
        ("Construcción de la unidad", gs(U[0]['directo']), gs(U[1]['directo'])),
        ("Obras comunes prorrateadas", gs(U[0]['comun']), gs(U[1]['comun'])),
        (f"Proyecto, dirección y permisos ({P['honorarios_permisos']['precio'] * 100:.0f} %)", gs(U[0]['hon']), gs(U[1]['hon'])),
        (f"Imprevistos ({P['imprevistos']['precio'] * 100:.0f} %)", gs(U[0]['imp']), gs(U[1]['imp'])),
    ], num=(1, 2), tot=("Total por unidad (Gs)", gs(U[0]['total']), gs(U[1]['total'])))}
{tabla(["", "Planta baja", "Planta alta"], [
        ("Total por unidad (US$)", usd(U[0]['total'], tc), usd(U[1]['total'], tc)),
        (f"Por m² ({area_u:.0f} m²)", f"US$ {usd(U[0]['total'] / area_u, tc)}", f"US$ {usd(U[1]['total'] / area_u, tc)}"),
    ], num=(1, 2))}
<p>La planta baja cuesta más porque lleva la fundación, el contrapiso y la losa con su voladizo, que después son el
piso y la pasarela de la planta alta.</p>
<h3>Costo de construcción por rubros (una unidad)</h3>
{tabla_rubros(pres)}
<div class="nota">Cantidades calculadas desde los planos (m² de muro, metros de cable y de caño según su recorrido)
y precios de referencia de Paraguay. Varios precios no tienen fuente publicada y están marcados como
estimados en el presupuesto detallado (planilla Excel adjunta): deben cotizarse antes de contratar.
No incluye terreno, muebles, electrodomésticos, equipos de aire acondicionado ni costos financieros.</div>
</section>""")

    # ------------------------------------------------------- 7. vistas
    S.append("""<section class="page">
<h2>7. Imágenes del conjunto</h2>
<img class="full" src="conjunto_pasillo_3d.png" style="max-height:105mm">
<div class="cap">El pasillo común con las pasarelas de la planta alta.</div>
<div class="dos"><div><img src="conjunto_etapa1_3d.png"><div class="cap">Con la planta baja completa.</div></div>
<div><img src="unidad_3d_a.png"><div class="cap">Unidad tipo amoblada (ejemplo).</div></div></div>
<img class="full" src="corte.png" style="max-height:62mm">
<div class="cap">Corte transversal por el pasillo.</div>
</section>""")

    # ------------------------------------------------------- 8. condiciones
    S.append(f"""<section class="page">
<h2>8. Supuestos y próximos pasos</h2>
<ul>
<li><b>Normativa:</b> pedir a la Municipalidad de Lambaré el certificado de parámetros urbanísticos del lote
(retiros, FOS, FOT, altura, estacionamiento y superficie mínima) antes del proyecto ejecutivo.</li>
<li><b>Lote:</b> cargar las coordenadas del plano de mensura; las medidas del aviso no cierran como rectángulo.</li>
<li><b>Estructura:</b> fundaciones, pilares y losa deben ser calculados por un ingeniero o arquitecto
matriculado, para dos plantas desde el primer lote.</li>
<li><b>Precios:</b> referencias de {e(P['_fecha'])}; los marcados como estimados deben cotizarse. Se incluye un 10 %
de imprevistos.</li>
<li><b>Servicios:</b> confirmar con ANDE y ESSAP la factibilidad de {2 * n} medidores y la conexión cloacal.</li>
</ul>
<h3>Fuentes de precios</h3>
<ul style="font-size:8.5pt">
<li>Tecnosurf: precios de materiales y mano de obra en Paraguay, abril 2026 (cemento, arena, piedra, ladrillo, hierro).</li>
<li>Costeo.com.py e Industria Nacional del Cemento (INC): cemento.</li>
<li>Ministerio de Trabajo (MTESS), Resolución 670/2026: jornales de oficial y ayudante.</li>
<li>Comercios: Ferretería Total (hierro), Clasipar (viguetas), Villagra y Nissei (sanitarios), Blascor (pintura),
Luminotecnia (cables), todoluz y Fonoluz (protecciones), Tupi (caños, instalación de aire), Bristol (equipos de aire).</li>
</ul>
<div class="nota">Este documento es un anteproyecto con fines de evaluación comercial. No reemplaza al proyecto
ejecutivo, a los cálculos estructurales ni a la aprobación municipal.</div>
</section>""")

    doc = f"<!DOCTYPE html><html lang='es'><head><meta charset='utf-8'><title>Propuesta comercial</title>" \
          f"<style>{CSS}</style></head><body>{''.join(S)}</body></html>"
    h = SALIDA / "propuesta.html"
    h.write_text(doc)
    pdf = SALIDA / "propuesta_comercial.pdf"
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
          "const p=await b.newPage();await p.goto('file://'+process.argv[1],{waitUntil:'load'});"
          "await p.pdf({path:process.argv[2],format:'A4',printBackground:true,preferCSSPageSize:true});"
          "await b.close();})().catch(e=>{console.error(e);process.exit(1);});")
    r = subprocess.run(["node", "-e", js, str(h), str(pdf)], capture_output=True, text=True)
    if r.returncode:
        print("No se pudo generar el PDF:", r.stderr[-600:])
    else:
        h.unlink()
    return pdf


def n_pb_fila(I):
    return " y ".join(str(v) for v in I["n_fila"].values())


def tabla_rubros(pres):
    rb, ra = pres["rubros"]
    filas, tb, ta = [], 0, 0
    for r in sorted(set(rb) | set(ra), key=lambda s: int(s.split()[0])):
        b, a = sum(rb.get(r, [0, 0])), sum(ra.get(r, [0, 0]))
        tb += b
        ta += a
        filas.append((html.escape(r.split(" ", 1)[1]), gs(b), gs(a)))
    return tabla(["Rubro (materiales + mano de obra)", "Planta baja", "Planta alta"], filas, num=(1, 2),
                 tot=("Costo de construcción", gs(tb), gs(ta)))
