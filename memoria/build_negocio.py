# -*- coding: utf-8 -*-
"""
Ensambla la sección 3.4 ANÁLISIS DE NEGOCIO de la memoria del TFG en formato UFV.
Contenido desde el vault (respuestas a objetivos, conclusiones, recomendaciones).
Coherente con el marco honesto de §3.3 (entrada exacta · qwen total real · salida
comercial = proyección/escenario). Ejecutar: python memoria/build_negocio.py
"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FIG = "figuras"
OUT = "memoria/TFG_3.4_Analisis_de_negocio.docx"
doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.top_margin = sec.bottom_margin = Cm(2.5); sec.left_margin, sec.right_margin = Cm(3.0), Cm(2.5)
normal = doc.styles["Normal"]; normal.font.name = "Times New Roman"; normal.font.size = Pt(12)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
pf = normal.paragraph_format; pf.line_spacing = 1.5; pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; pf.space_after = Pt(6)
for h, sz in [("Heading 1", 14), ("Heading 2", 13)]:
    st = doc.styles[h]; st.font.name = "Times New Roman"; st.font.size = Pt(sz); st.font.bold = True
    st.font.color.rgb = RGBColor(0, 0, 0)
_fig = {"n": 0}; _tab = {"n": 0}
def body(t, indent=True):
    p = doc.add_paragraph(t)
    if indent: p.paragraph_format.first_line_indent = Cm(1)
    return p
def h1(t): return doc.add_heading(t, level=1)
def h2(t): return doc.add_heading(t, level=2)
def figura(path, cap, width=13):
    if not os.path.exists(path): body(f"[FALTA {path}]"); return
    _fig["n"] += 1
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(path, width=Cm(width))
    c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = c.add_run(f"Figura {_fig['n']}. {cap}"); r.font.size = Pt(10); r.italic = True
    c.paragraph_format.space_after = Pt(10)
def _sc(cell, text, bold=False, align="left"):
    cell.text = ""; p = cell.paragraphs[0]
    p.alignment = {"left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER}[align]
    p.paragraph_format.line_spacing = 1.0; p.paragraph_format.space_after = Pt(2); p.paragraph_format.space_before = Pt(2)
    r = p.add_run(str(text)); r.font.name = "Times New Roman"; r.font.size = Pt(10); r.bold = bold
def _hb(cell, edge, sz=8):
    tcPr = cell._tc.get_or_add_tcPr(); tb = tcPr.find(qn("w:tcBorders"))
    if tb is None: tb = OxmlElement("w:tcBorders"); tcPr.append(tb)
    e = OxmlElement(f"w:{edge}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(sz))
    e.set(qn("w:space"), "0"); e.set(qn("w:color"), "000000"); tb.append(e)
def tabla(cap, headers, rows, widths=None):
    _tab["n"] += 1
    c = doc.add_paragraph(); c.paragraph_format.space_before = Pt(6)
    r = c.add_run(f"Tabla {_tab['n']}. {cap}"); r.bold = True; r.font.size = Pt(10)
    t = doc.add_table(rows=1, cols=len(headers)); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, htx in enumerate(headers):
        _sc(t.rows[0].cells[j], htx, bold=True, align="center"); _hb(t.rows[0].cells[j], "top"); _hb(t.rows[0].cells[j], "bottom")
    for row in rows:
        cells = t.add_row().cells
        for j, val in enumerate(row): _sc(cells[j], val, align="left" if j == 0 else "center")
    for j in range(len(headers)): _hb(t.rows[-1].cells[j], "bottom")
    if widths:
        for j, w in enumerate(widths):
            for row in t.rows: row.cells[j].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
def footer_pagenum():
    p = doc.sections[0].footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fld = OxmlElement("w:fldSimple"); fld.set(qn("w:instr"), "PAGE"); p._p.append(fld)

# ── Portada ──
for _ in range(3): doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("UNIVERSIDAD FRANCISCO DE VITORIA"); r.bold = True; r.font.size = Pt(13)
for _h, _it in [("Facultad de Derecho, Empresa y Gobierno", False), ("Grado en Business Analytics", False), ("Trabajo Fin de Grado", True)]:
    _hp = doc.add_paragraph(); _hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _hr = _hp.add_run(_h); _hr.italic = _it
for _ in range(2): doc.add_paragraph()
for txt in ["REDUCCIÓN DE COSTES OPERATIVOS EN SISTEMAS BASADOS EN MODELOS DE LENGUAJE A GRAN ESCALA MEDIANTE TRADUCCIÓN AUTOMÁTICA AL INGLÉS Y COMPRESIÓN SEMÁNTICA DE PROMPTS",
            "REDUCING OPERATIONAL COSTS IN LLM-BASED SYSTEMS THROUGH AUTOMATIC TRANSLATION INTO ENGLISH AND SEMANTIC PROMPT COMPRESSION"]:
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(txt); r.bold = True; r.font.size = Pt(14); r.font.name = "Times New Roman"
    if txt.startswith("REDUCING"): r.italic = True; r.font.size = Pt(12)
_sp = doc.add_paragraph(); _sp.alignment = WD_ALIGN_PARAGRAPH.CENTER
_sr = _sp.add_run("Un análisis de viabilidad técnica y de negocio"); _sr.italic = True
for _ in range(3): doc.add_paragraph()
for _d in ["Alumno: Álvaro Santamarina Almodóbar", "Email: 9205351@alumnos.ufv.es", "Tutor: [Por asignar]", "Curso académico 2025-2026"]:
    _dp = doc.add_paragraph(); _dp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    _dr = _dp.add_run(_d); _dr.bold = True; _dp.paragraph_format.space_after = Pt(2)
for _ in range(2): doc.add_paragraph()
_mp = doc.add_paragraph(); _mp.alignment = WD_ALIGN_PARAGRAPH.CENTER; _mp.add_run("Madrid, junio de 2026")
doc.add_page_break(); footer_pagenum()

# ════════════════════════ 3.4 ANÁLISIS DE NEGOCIO ══════════════════════
h1("3.4  Análisis de negocio")
body("El análisis de negocio traduce los resultados técnicos en decisiones de adopción. La IA "
     "generativa ya mueve un volumen económico de gran escala, estimado entre 2,6 y 4,4 billones de "
     "dólares anuales (McKinsey & Company, 2023), por lo que el coste de operarla deja de ser una "
     "nota a pie de página y se convierte en una palanca de margen. Ese coste se factura por token, "
     "de modo que el preprocesamiento propuesto actúa directamente sobre una variable de negocio. La "
     "pregunta relevante no es solo cuánto se ahorra, sino bajo qué condiciones conviene adoptar la "
     "solución, con qué riesgos y con qué retorno a escala. Este capítulo responde a los objetivos "
     "del trabajo desde esa perspectiva, cuantifica el coste en distintos escenarios y formula "
     "recomendaciones accionables.")

h2("3.4.1  Respuestas a los objetivos")
body("La Tabla 1 responde, uno a uno, a los objetivos planteados, traduciendo cada resultado "
     "técnico en su implicación de negocio.")
tabla("Respuesta de negocio a los objetivos del trabajo",
      ["Objetivo", "Resultado (KPI)", "Implicación de negocio"],
      [["General: viabilidad técnica y económica", "Viabilidad condicionada", "Ahorra donde la entrada domina; en chatbot moderno no compensa"],
       ["OE1 · Corpus", "13.511 prompts (×2,7 el mínimo)", "Base de pruebas creíble y reproducible"],
       ["OE2 · Traducción", "Entrada −34 a −42 %; calidad 0,71", "Recorta entrada, pero degrada algo la respuesta; uso condicional"],
       ["OE3 · Compresión", "Entrada −22 a −24 %; calidad 0,81", "Palanca segura: ahorra sin degradar"],
       ["OE4 · Infraestructura/router", "0 prompts rotos; −37 % entrada", "Capacidad desplegable con garantía de calidad"],
       ["OE5 · Modelos predictivos", "No predecible a priori (AUC≈0,60)", "Mejor política conservadora que router complejo"],
       ["OE6 · Ahorro bruto/neto", "Entrada exacta −45 a −52 %; cómputo 1-2 %", "El preproceso es barato; el total depende de la carga"],
       ["OE7 · Conclusiones", "Marco de decisión carga×modelo", "Recomendación accionable para dirección"]],
      widths=[5, 4.5, 5.5])

h2("3.4.2  Coste y escenarios")
body("La primera conclusión de coste es contraintuitiva: la mayor palanca no es el preprocesamiento, "
     "sino la elección de modelo. Entre el modelo comercial más caro y el más barato hay en torno a "
     "un 95 % de diferencia de coste por millón de prompts (Figura 1), frente al margen de un solo "
     "dígito que aporta el preproceso. La recomendación de dirección, por tanto, empieza por revisar "
     "qué modelo se asigna a cada caso de uso.")
figura(f"{FIG}/neg_02_eleccion_modelo.png", "Coste por millón de prompts por modelo: la elección de modelo "
       "es la palanca de coste dominante.", width=13)
body("El ahorro de ENTRADA del pipeline es exacto y notable, un 52 % con el tokenizador de GPT-4 y "
     "un 45 % con el de GPT-4o, porque el texto del prompt se controla y se tokeniza con el "
     "tokenizador real de cada modelo, aprovechando la conocida ineficiencia de la tokenización del "
     "español frente al inglés (Petrov et al., 2023; Ahia et al., 2023). De hecho, con el modelo que "
     "se ejecutó realmente (qwen), donde "
     "se midió también la salida, el pipeline logró un ahorro TOTAL del 10 %. El impacto en la factura "
     "comercial TOTAL, sin embargo, depende del tipo "
     "de carga, ya que la salida suele pesar más que la entrada y no se acorta. Proyectando el "
     "comportamiento de salida medido en el modelo ejecutado (qwen) sobre distintas formas de carga "
     "(un escenario, no una medición comercial), el ahorro total iría desde un −6 % en un chatbot "
     "(prompt corto, respuesta larga) hasta un +35 % en el resumen de documentos largos, con un punto "
     "de equilibrio en torno a una entrada 1,2 veces mayor que la salida (Figura 2, Tabla 2).")
figura(f"{FIG}/neg_01_ahorro_por_carga.png", "Ahorro total por tipo de carga (escenario proyectado con la "
       "salida medida en qwen). El método rinde cuando la entrada domina la factura.", width=13)
tabla("Ahorro total estimado según el tipo de carga (escenario)",
      ["Tipo de carga", "Ratio entrada/salida", "Ahorro total"],
      [["Chatbot", "0,1×", "−6 %"],
       ["Conversación equilibrada", "1,0×", "≈0 %"],
       ["Q&A sobre texto", "5,3×", "+17 %"],
       ["RAG / contexto", "10×", "+25 %"],
       ["Resumen de documentos", "26,7×", "+35 %"]],
      widths=[6, 4.5, 4])
body("El coste de operar el propio pipeline es reducido. Se estima multiplicando la latencia de "
     "cómputo medida por prompt (alrededor de 0,43 segundos para la traducción y 0,15 para la "
     "compresión, ejecutadas en GPU) por la tarifa horaria de una GPU en la nube (del orden de unos "
     "céntimos de dólar por hora). El resultado es de fracciones de céntimo por prompt: con hardware "
     "propio amortizado el coste marginal es casi nulo y, a tarifas de nube, supone solo entre el 1 % "
     "y el 2 % de la factura con modelos de gama alta, llegando al 20 % únicamente con los modelos "
     "más baratos (Figura 3). En consecuencia, allí donde el método rinde, el ahorro bruto y el neto "
     "son prácticamente equivalentes.")
figura(f"{FIG}/neg_03_bruto_vs_neto.png", "Coste de cómputo del pipeline como porcentaje de la factura del "
       "LLM: despreciable salvo con modelos muy baratos.", width=12)
body("A escala, donde el método aplica (cargas con entrada dominante), el ahorro absoluto crece con "
     "el volumen de la organización: desde cientos de dólares anuales en una empresa pequeña hasta "
     "cientos de miles en una grande (Figura 4), lo que justifica priorizar la adopción en empresas "
     "con alto volumen de cargas input-heavy.")
figura(f"{FIG}/neg_05_sensibilidad_volumen.png", "Ahorro anual por perfil de empresa y modelo en un "
       "escenario de carga input-heavy (RAG).", width=13)
body("La Tabla 3 concreta en euros este comportamiento para los tres perfiles de empresa (con un "
     "modelo de referencia, GPT-5.4), comparando el coste anual sin y con el pipeline en los dos "
     "escenarios extremos de carga. En chatbot el pipeline encarece ligeramente la factura, mientras "
     "que en una carga input-heavy el ahorro anual escala hasta seis cifras en la empresa grande.")
tabla("Coste anual estimado por perfil de empresa (USD, modelo de referencia GPT-5.4)",
      ["Perfil (volumen)", "Carga", "Coste baseline", "Coste con pipeline", "Ahorro anual"],
      [["Pequeña (30k/mes)", "Chatbot", "1.525", "1.614", "−89"],
       ["Mediana (300k/mes)", "Chatbot", "15.246", "16.139", "−893"],
       ["Grande (5M/mes)", "Chatbot", "254.100", "268.980", "−14.880"],
       ["Pequeña (30k/mes)", "RAG", "2.880", "2.164", "+716"],
       ["Mediana (300k/mes)", "RAG", "28.800", "21.636", "+7.164"],
       ["Grande (5M/mes)", "RAG", "480.000", "360.600", "+119.400"]],
      widths=[4.2, 2.6, 3, 3.2, 2.8])

h2("3.4.3  Conclusiones de negocio")
body("Las tres preguntas de negocio planteadas en el anteproyecto quedan respondidas. ¿Cuándo merece "
     "la pena adoptar la solución? Cuando la entrada domina la factura (Q&A sobre texto, RAG, "
     "resumen de documentos: ratio entrada/salida ≥ 1,2×) y/o cuando el modelo tiene un tokenizador "
     "ineficiente con el español; en un chatbot con un modelo moderno y barato, no compensa. ¿Qué "
     "riesgos introduce? La pérdida de calidad por la traducción, mitigada por el router con "
     "fallback, un coste de cómputo solo relevante con modelos muy baratos y, si el caso de uso "
     "exige respuesta en español, una segunda traducción de la salida que puede anular el ahorro. A "
     "ello se suma un deber de gobernanza: toda intervención sobre el prompt queda sujeta a las "
     "obligaciones de transparencia y trazabilidad del marco regulatorio europeo (Reglamento (UE) "
     "2024/1689). ¿Cómo evolucionar a producción? Procesando por lotes en GPU, activando la compresión por "
     "defecto y la traducción de forma condicional, monitorizando la fidelidad y empezando por los "
     "casos input-heavy, donde el retorno es inmediato.")
body("Respecto a la hipótesis del anteproyecto (ahorro del 35-60 % en casos favorables, 10-25 % en "
     "desfavorables), la reconciliación con la evidencia es doble. En magnitud, la banda favorable "
     "solo se alcanza en el caso más extremo (resumen de documentos); las cargas input-heavy "
     "intermedias caen en la banda 10-25 % y el chatbot queda por debajo. En dirección, y este es un "
     "hallazgo de valor, el anteproyecto preveía que las instrucciones cortas serían las más "
     "beneficiadas, cuando la evidencia muestra justo lo contrario: los casos favorables son los de "
     "entrada larga. Presentar esta corrección con honestidad, en lugar de un titular de ahorro "
     "único, es lo que convierte el análisis en una conclusión de negocio madura y defendible.")

h2("3.4.4  Recomendaciones accionables")
body("De las conclusiones se derivan recomendaciones concretas y ejecutables, no consejos genéricos. "
     "La principal es una matriz de decisión (Figura 5) que indica qué aplicar según el tipo de "
     "carga y la eficiencia del tokenizador del modelo.")
figura(f"{FIG}/neg_04_matriz_decision.png", "Matriz de decisión: qué aplicar según el tipo de carga y el "
       "modelo de destino.", width=13)
body("Además de la matriz, se proponen cuatro reglas de actuación. Primera, optimizar antes que nada "
     "la elección de modelo, que es la palanca de coste dominante. Segunda, activar la compresión "
     "por defecto (es segura y no degrada la respuesta) y reservar la traducción para cargas "
     "input-heavy o modelos de tokenizador ineficiente, y solo cuando una respuesta en inglés sea "
     "aceptable. Tercera, desplegar el router con fallback como garantía de calidad (cero prompts "
     "degradados), lo que permite ser agresivo en el ahorro sin riesgo para el cliente. Y cuarta, "
     "como regla de bolsillo, aplicar el pipeline cuando la entrada sea al menos 1,2 veces la "
     "salida. El componente de innovación del trabajo reside precisamente en este marco de decisión "
     "y en el router como mecanismo de garantía, más que en un porcentaje de ahorro aislado.")

# ── Referencias ──
doc.add_page_break()
h1("Referencias bibliográficas")
refs = [
 "Ahia, O., Kumar, S., Gonen, H., Kasai, J., Mortensen, D. R., Smith, N. A., & Tsvetkov, Y. (2023). Do all languages cost the same? Tokenization in the era of commercial language models. En Proceedings of EMNLP 2023 (pp. 9904–9923). ACL.",
 "McKinsey & Company. (2023). The economic potential of generative AI: The next productivity frontier. McKinsey Global Institute.",
 "Petrov, A., La Malfa, E., Torr, P. H. S., & Bibi, A. (2023). Language model tokenizers introduce unfairness between languages. En NeurIPS 2023.",
 "Reglamento (UE) 2024/1689 del Parlamento Europeo y del Consejo, de 13 de junio de 2024, por el que se establecen normas armonizadas en materia de inteligencia artificial. Diario Oficial de la Unión Europea, L 1689.",
]
for r in refs:
    p = doc.add_paragraph(r); p.paragraph_format.first_line_indent = Cm(-1)
    p.paragraph_format.left_indent = Cm(1); p.paragraph_format.space_after = Pt(6)

doc.save(OUT)
print("Guardado:", OUT)
print(f"Figuras: {_fig['n']} · Tablas: {_tab['n']}")
