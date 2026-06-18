# -*- coding: utf-8 -*-
"""
Ensambla §4 CONCLUSIONES GENERALES + Declaración CRediT (uso de IA) de la memoria,
en formato UFV. Contenido desde el vault. Ejecutar: python memoria/build_conclusiones.py
"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = "memoria/TFG_4_Conclusiones_y_CRediT.docx"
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
_tab = {"n": 0}
def body(t, indent=True):
    p = doc.add_paragraph(t)
    if indent: p.paragraph_format.first_line_indent = Cm(1)
    return p
def h1(t): return doc.add_heading(t, level=1)
def h2(t): return doc.add_heading(t, level=2)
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
        for j, val in enumerate(row): _sc(cells[j], val, align="left")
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

# ════════════════════════ 4. CONCLUSIONES GENERALES ════════════════════
h1("4.  Conclusiones generales del trabajo")
body("Este Trabajo Fin de Grado ha evaluado, desde los tres pilares del Grado en Business Analytics "
     "(ingeniería del dato, análisis del dato y análisis de negocio), la viabilidad técnica y "
     "económica de un pipeline de preprocesamiento de prompts (traducción automática al inglés y "
     "compresión semántica) como estrategia para reducir el coste operativo de los modelos de "
     "lenguaje. Se recogen a continuación los hallazgos globales, los problemas encontrados durante "
     "el desarrollo, las aplicaciones del trabajo y las futuras líneas de investigación.")

h2("4.1  Hallazgos principales")
body("El preprocesamiento reduce el coste de ENTRADA de forma exacta y notable, entre un 45 % y un "
     "52 % según el tokenizador del modelo, porque el texto del prompt se controla y se tokeniza con "
     "el tokenizador real de cada modelo. Con el modelo de lenguaje que se ejecutó realmente "
     "(qwen2.5:3b), donde se midió también la salida, el ahorro TOTAL fue del 10 %. Para los modelos "
     "comerciales, en cambio, el ahorro de salida (y, por tanto, el total) no puede afirmarse a "
     "partir de este experimento: dependería de las respuestas que generara cada modelo, distintas "
     "de las de qwen, y medirlo exigiría ejecutarlos; queda como medición pendiente.")
body("De los dos módulos, la compresión es la palanca segura: reduce la entrada sin degradar la "
     "respuesta (su fidelidad se mantiene en el suelo de ruido). La traducción, en cambio, degrada "
     "la calidad de forma real, comprobada con un control que aísla el artefacto de la "
     "retro-traducción, y su beneficio es, por tanto, condicional. Más aún, el análisis económico "
     "revela que la mayor palanca de coste no es el preprocesamiento sino la elección de modelo: "
     "entre el modelo comercial más caro y el más barato hay en torno a un 95 % de diferencia, frente "
     "al margen de un solo dígito que aporta el pipeline.")
body("La conclusión de negocio, por ello, no es un porcentaje único de ahorro sino un marco de "
     "decisión: el método rinde cuando la entrada domina la factura (preguntas sobre texto, RAG, "
     "resumen de documentos) y/o con modelos de tokenizador ineficiente, mientras que en un chatbot "
     "con un modelo moderno y barato no compensa. Operar el pipeline es barato (entre el 1 % y el "
     "2 % de la factura a tarifas de nube, prácticamente nulo con hardware propio), de modo que el "
     "ahorro bruto y el neto coinciden allí donde el método aplica. Además, la seguridad del "
     "pipeline no es predecible a priori, los modelos supervisados y el análisis no supervisado "
     "convergen en ello, por lo que la solución desplegable es un router conservador con fallback "
     "que garantiza cero prompts degradados, y no un sistema predictivo complejo.")
body("Respecto a la hipótesis inicial (un ahorro del 35-60 % en casos favorables y del 10-25 % en "
     "los desfavorables), la evidencia la confirma solo parcialmente y, sobre todo, corrige su "
     "dirección: el anteproyecto preveía que las instrucciones cortas serían las más beneficiadas, "
     "cuando en realidad los casos favorables son los de entrada larga. El principal valor del "
     "trabajo es, precisamente, haber diseccionado una idea plausible con rigor, coste real de "
     "entrada y salida, calidad con controles del ruido y de la retro-traducción, aprendizaje "
     "automático supervisado y no supervisado, y haber alcanzado una conclusión honesta y "
     "cuantificada, más útil para la toma de decisiones que un titular de ahorro que no resistiría "
     "el análisis completo.")

h2("4.2  Problemas encontrados durante el desarrollo")
body("El desarrollo dejó varias incidencias cuya resolución forma parte del rigor del trabajo. En la "
     "ingeniería del dato, el corpus bruto estaba muy sesgado hacia material traducido, lo que obligó "
     "a un rebalanceo para no inflar el ahorro; una aparente corrupción de los caracteres acentuados "
     "resultó ser un mero artefacto de la consola (verificar antes de corregir evitó dañar datos "
     "íntegros); y la clasificación de tareas exigió varias iteraciones, priorizando la veracidad de "
     "las etiquetas sobre un porcentaje estéticamente menor. En el análisis del dato, el traductor "
     "NLLB copiaba sin traducir los prompts que empezaban por «¿» o «¡» (un fallo del tokenizador "
     "ante signos propios del español), resuelto con una normalización previa; el nivel gratuito de "
     "la API de Gemini quedó bloqueado, lo que llevó a emplear un modelo local (qwen mediante "
     "Ollama), gratuito y reproducible; y fue necesario introducir controles, el suelo de ruido y el "
     "circuito de ida y vuelta, para que las métricas de calidad fueran interpretables. Finalmente, "
     "el resultado «negativo» del aprendizaje automático (la fidelidad no es predecible a priori) se "
     "asumió como un hallazgo en sí mismo, que justifica la arquitectura conservadora adoptada.")

h2("4.3  Aplicaciones")
body("El resultado más aplicable del trabajo es un marco de decisión accionable para responsables de "
     "adopción de IA generativa: una matriz que indica, según el tipo de carga y el modelo de "
     "destino, cuándo aplicar el pipeline completo, cuándo solo comprimir y cuándo no intervenir, "
     "junto con la recomendación de optimizar primero la elección de modelo. Es especialmente útil "
     "para organizaciones con un volumen relevante de cargas con entrada dominante (asistentes sobre "
     "documentación, RAG, resumen) y contenido en español. Como patrón técnico, el router con "
     "fallback ofrece una forma de desplegar la optimización con una garantía de calidad explícita "
     "(ningún prompt degradado), lo que reduce el riesgo de adopción.")

h2("4.4  Futuras líneas de investigación")
body("El trabajo abre varias líneas de continuación. La más inmediata es medir la salida de los "
     "modelos comerciales ejecutándolos directamente, para cerrar el ahorro total exacto que aquí se "
     "ha dejado como proyección. En la misma línea, convendría incorporar los tokenizadores propios "
     "de Gemini y Claude (aquí aproximados con o200k) para afinar el ahorro de entrada en esos "
     "modelos. Más allá del coste, sería valioso extender el estudio a otros pares de idioma, "
     "explorar una compresión adaptativa por tipo de tarea, y ampliar la muestra experimental y el "
     "abanico de modelos de referencia para caracterizar mejor el comportamiento de la salida. "
     "Finalmente, el marco factual de medición de calidad con controles podría reutilizarse como "
     "herramienta de auditoría de otros pipelines de preprocesamiento de prompts.")

# ════════════════════════ DECLARACIÓN CRediT ═══════════════════════════
doc.add_page_break()
h1("5.  Declaración de uso de inteligencia artificial (taxonomía CRediT)")
body("De acuerdo con la normativa del TFG, que exige declarar y justificar el uso de herramientas de "
     "inteligencia artificial en cada una de las partes del trabajo, se incluye la siguiente "
     "declaración, redactada con criterio de transparencia total y manteniendo la autoría y "
     "responsabilidad plenas del alumno. La IA generativa se utilizó como copiloto bajo dirección "
     "del alumno: él decide, diseña, valida y asume la autoría, mientras que la herramienta acelera "
     "la ejecución y la redacción; toda salida fue revisada y verificada, y el proceso es auditable, "
     "pues cada operación quedó registrada en un repositorio de conocimiento propio.")
body("Conviene distinguir dos usos de la «IA» en este trabajo. Por un lado, la IA como objeto e "
     "instrumento del estudio (NLLB-200, LLMLingua-2, qwen2.5-3B y los modelos de embeddings), que "
     "constituye la metodología evaluada y se documenta en los capítulos técnicos. Por otro, la IA "
     "generativa como herramienta de apoyo al alumno (un asistente de programación y análisis), que "
     "es lo que regula esta declaración. La Tabla 1 detalla el uso por fase.")
tabla("Uso de IA generativa por fase del trabajo",
      ["Fase", "Uso de IA generativa", "Justificación y supervisión"],
      [["Conceptualización y diseño", "Apoyo puntual para discutir alternativas de diseño y viabilidad.",
        "Las decisiones de alcance, objetivos, hipótesis y arquitectura son del alumno."],
       ["Revisión bibliográfica / estado del arte", "Apoyo en búsqueda y resumen preliminar; no en la redacción final.",
        "Toda referencia verificada en su fuente original e introducida en APA 7ª."],
       ["Ingeniería del dato", "Asistencia en código (ETL, base de datos, enriquecimiento) y depuración.",
        "El alumno definió fuentes, esquema y criterios; revisó y validó los datos."],
       ["Análisis del dato", "Asistencia en código del pipeline, el experimento y los modelos de ML; apoyo en la interpretación.",
        "El alumno fijó el diseño, ejecutó los procesos y auditó las métricas frente a la BD."],
       ["Análisis de negocio", "Asistencia en el modelo de coste, las figuras y los borradores.",
        "El alumno fijó supuestos, validó cada cifra y decidió el marco de conclusiones."],
       ["Gestión del conocimiento", "Mantenimiento asistido de un repositorio (Obsidian) con procesos, decisiones y resultados.",
        "Registro auditable que da trazabilidad y reproducibilidad al trabajo."],
       ["Redacción de la memoria", "Apoyo en estructura, estilo y corrección.",
        "El contenido, los argumentos y las conclusiones son del alumno; toda cifra respaldada por los datos."]],
      widths=[3.8, 5.6, 5.6])
body("A lo largo del trabajo se mantuvo un repositorio de conocimiento en Obsidian que funcionó como "
     "«segundo cerebro» del proyecto: un registro vivo donde se almacenaron y conectaron de forma "
     "incremental los procesos, los experimentos, los resultados y las decisiones, con un registro "
     "fechado de cada operación. Esto aporta trazabilidad (permite reconstruir cuándo y por qué se "
     "tomó cada decisión), reproducibilidad (los resultados quedan ligados a los scripts y a las "
     "tablas de la base de datos que los generan) y transparencia sobre el propio uso de la IA, "
     "sirviendo de evidencia de esta declaración. Que un trabajo sobre el uso eficiente y "
     "responsable de los modelos de lenguaje declare abiertamente su propio uso de la IA es, además, "
     "coherente con su espíritu.")
body("El alumno asume la autoría plena del trabajo presentado, ha supervisado y verificado todas las "
     "salidas asistidas por inteligencia artificial y se compromete a documentar cualquier "
     "desviación respecto a esta declaración.")

doc.save(OUT)
print("Guardado:", OUT)
print(f"Tablas: {_tab['n']}")
