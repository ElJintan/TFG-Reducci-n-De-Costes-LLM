# -*- coding: utf-8 -*-
"""
Front matter de la memoria: §1 Objetivos + §2 Cuerpo (Introducción, Motivación,
Estado del arte, Marco teórico) en formato UFV. Reestructurado a partir del
anteproyecto de Álvaro, con las lecciones del anteproyecto del compañero.
Ejecutar: python memoria/build_frontmatter.py
"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = "memoria/TFG_1-2_Front_matter.docx"
doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.top_margin = sec.bottom_margin = Cm(2.5); sec.left_margin, sec.right_margin = Cm(3.0), Cm(2.5)
normal = doc.styles["Normal"]; normal.font.name = "Times New Roman"; normal.font.size = Pt(12)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
pf = normal.paragraph_format; pf.line_spacing = 1.5; pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; pf.space_after = Pt(6)
for h, sz in [("Heading 1", 14), ("Heading 2", 13), ("Heading 3", 12)]:
    st = doc.styles[h]; st.font.name = "Times New Roman"; st.font.size = Pt(sz); st.font.bold = True
    st.font.color.rgb = RGBColor(0, 0, 0)
_tab = {"n": 0}
def body(t, indent=True):
    p = doc.add_paragraph(t)
    if indent: p.paragraph_format.first_line_indent = Cm(1)
    return p
def bullet(t):
    p = doc.add_paragraph("•  " + t)
    p.paragraph_format.left_indent = Cm(1); p.paragraph_format.first_line_indent = Cm(-0.5)
    p.paragraph_format.space_after = Pt(3)
    return p
def quote(t):
    p = doc.add_paragraph(); p.paragraph_format.left_indent = Cm(1); p.paragraph_format.right_indent = Cm(1)
    r = p.add_run(t); r.italic = True
    return p
def h1(t): return doc.add_heading(t, level=1)
def h2(t): return doc.add_heading(t, level=2)
def h3(t): return doc.add_heading(t, level=3)
def _sc(cell, text, bold=False):
    cell.text = ""; p = cell.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.0; p.paragraph_format.space_after = Pt(2); p.paragraph_format.space_before = Pt(2)
    r = p.add_run(str(text)); r.font.name = "Times New Roman"; r.font.size = Pt(9.5); r.bold = bold
def _hb(cell, edge, sz=8):
    tcPr = cell._tc.get_or_add_tcPr(); tb = tcPr.find(qn("w:tcBorders"))
    if tb is None: tb = OxmlElement("w:tcBorders"); tcPr.append(tb)
    e = OxmlElement(f"w:{edge}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(sz))
    e.set(qn("w:space"), "0"); e.set(qn("w:color"), "000000"); tb.append(e)
def tabla(cap, headers, rows, widths):
    _tab["n"] += 1
    c = doc.add_paragraph(); c.paragraph_format.space_before = Pt(6)
    r = c.add_run(f"Tabla {_tab['n']}. {cap}"); r.bold = True; r.font.size = Pt(10)
    t = doc.add_table(rows=1, cols=len(headers)); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, htx in enumerate(headers):
        _sc(t.rows[0].cells[j], htx, bold=True); _hb(t.rows[0].cells[j], "top"); _hb(t.rows[0].cells[j], "bottom")
    for row in rows:
        cells = t.add_row().cells
        for j, val in enumerate(row): _sc(cells[j], val)
    for j in range(len(headers)): _hb(t.rows[-1].cells[j], "bottom")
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

# ════════════════════════ 1. OBJETIVOS ═════════════════════════════════
h1("1.  Objetivos")
body("Este trabajo se articula en torno a una pregunta de investigación y a un conjunto de objetivos "
     "derivados de ella.")
quote("Pregunta de investigación: ¿en qué condiciones, y en qué medida, un pipeline de "
      "preprocesamiento de prompts que combina traducción automática al inglés y compresión "
      "semántica reduce el coste operativo de los sistemas basados en modelos de lenguaje, y con qué "
      "efecto sobre la calidad de las respuestas?")
body("Objetivo general: evaluar la viabilidad técnica y económica de un sistema de preprocesamiento "
     "de prompts basado en la combinación de traducción automática al inglés y compresión semántica, "
     "como estrategia para reducir el coste operativo de aplicaciones empresariales que dependen de "
     "modelos de lenguaje a gran escala.")
body("Objetivos específicos:", indent=False)
for t in [
 "Construir un dataset reproducible de al menos 5.000 prompts en español, representativos de tareas empresariales (clasificación, resumen, extracción, redacción asistida y preguntas y respuestas).",
 "Implementar un módulo de traducción automática neuronal español–inglés sobre arquitecturas abiertas y medir su latencia, coste de cómputo y fidelidad semántica.",
 "Implementar un módulo de compresión de prompts basado en variantes públicas de LLMLingua y parametrizar los niveles de compresión.",
 "Diseñar la infraestructura de datos (almacenamiento en bruto, base de datos relacional y capa de visualización) que soporte el ciclo completo de experimentación.",
 "Comparar al menos dos modelos predictivos para estimar la calidad de la respuesta en función de las características del prompt original.",
 "Cuantificar el ahorro económico bruto y neto, descontando el coste de cómputo de los módulos, para distintos escenarios de tráfico.",
 "Elaborar conclusiones de negocio con recomendaciones, riesgos y propuestas de evolución del sistema."]:
    bullet(t)

# ════════════════════════ 2. CUERPO DE LA MEMORIA ══════════════════════
h1("2.  Cuerpo de la memoria")

h2("2.1  Introducción")
body("Desde la irrupción comercial de los asistentes conversacionales a finales de 2022, los modelos "
     "de lenguaje a gran escala (en adelante, LLM) han dejado de ser una curiosidad académica para "
     "convertirse en una capa de software transversal a numerosos procesos de negocio: atención al "
     "cliente, generación de contenidos, análisis documental o asistencia al desarrollo, entre otros. "
     "Lo que en su día fueron proyectos piloto son hoy líneas de producto con presupuesto recurrente.")
body("Esa normalización ha traído una preocupación operativa que al principio pasaba inadvertida: el "
     "coste por uso. A diferencia del software tradicional, cuyo coste marginal es prácticamente nulo "
     "una vez desplegado, los LLM se facturan por token procesado. Cada consulta tiene, por tanto, un "
     "precio, y un mismo caso de uso puede costar varias veces más o menos según el proveedor, el "
     "modelo y, sobre todo, el contenido del prompt. Este trabajo estudia una palanca concreta para "
     "actuar sobre ese coste (preprocesar el prompt antes de enviarlo al modelo) y, sobre todo, "
     "determina en qué condiciones esa palanca realmente compensa.")

h2("2.2  Motivación")
body("La relevancia del problema no es una intuición, sino que se sustenta en datos. La adopción de "
     "la IA generativa en las organizaciones se ha disparado: según el informe de McKinsey, alrededor "
     "de dos tercios de las organizaciones declaran emplear IA generativa de forma regular, y el "
     "AI Index de Stanford sitúa en torno al 78 % las organizaciones que usaban IA en 2024, frente al "
     "55 % del año anterior (McKinsey & Company, 2023; Maslej et al., 2025). El coste de operar estos "
     "modelos ha pasado, así, de ser una nota a pie de página a una línea de presupuesto recurrente.")
body("Ese coste tiene una mecánica concreta. La factura de un LLM se calcula multiplicando el número "
     "de tokens de entrada y de salida por sus precios respectivos, de modo que la tokenización une "
     "la lingüística con la economía. Y aquí aparece una asimetría documentada: los tokenizadores "
     "comerciales, entrenados mayoritariamente sobre corpus en inglés, fragmentan el español en más "
     "piezas, de forma que un mismo contenido consume entre un 30 % y un 60 % más de tokens que su "
     "equivalente inglés, y hasta cinco veces más en lenguas no latinas (Petrov et al., 2023; Ahia "
     "et al., 2023). Para una empresa que procesa millones de prompts al mes en español, esa "
     "ineficiencia se traduce en un sobrecoste estructural.")
body("A la cuestión idiomática se suma un segundo eje: la verbosidad de los prompts de producción, "
     "que tienden a incluir redundancias y contexto innecesario. La línea de investigación abierta "
     "por LLMLingua ha mostrado que es viable comprimir prompts manteniendo la calidad de la "
     "respuesta, con ratios de hasta 20× en escenarios favorables (Jiang et al., 2023). Existen, por "
     "tanto, dos palancas (traducir y comprimir) que este trabajo combina y, sobre todo, evalúa de "
     "forma honesta.")
body("Combinar ambas técnicas en un mismo pipeline previo a la llamada al LLM no es una idea nueva en "
     "términos individuales, pero su análisis conjunto desde la doble perspectiva técnica y de "
     "negocio sigue siendo un terreno escasamente explorado. A ello se añade un ángulo regulatorio: "
     "el Reglamento Europeo de IA introduce obligaciones de transparencia y trazabilidad que afectan "
     "también a cualquier intervención sobre el prompt (Reglamento (UE) 2024/1689). La motivación de "
     "este trabajo es, en suma, cubrir ese vacío con evidencia: medir cuándo el preproceso reduce el "
     "coste neto, cuándo no, y a qué precio en calidad.")

h2("2.3  Estado del arte")
body("Este trabajo se sitúa en la intersección de varias líneas de investigación: la economía de la "
     "inferencia en modelos de lenguaje, las asimetrías de la tokenización entre idiomas, la "
     "compresión de prompts, la traducción automática neuronal y el análisis económico de la IA "
     "generativa. A continuación se revisa cada una conectándola con las decisiones de diseño del "
     "trabajo, y se cierra con una síntesis crítica de los huecos que esta memoria pretende cubrir.")

h3("2.3.1  Modelos de lenguaje a gran escala: arquitectura, tokenización y economía")
body("El nacimiento moderno de los LLM se sitúa en la publicación de Vaswani et al. (2017), que "
     "introdujo la arquitectura Transformer y abrió la puerta al escalado masivo de modelos basados "
     "en mecanismos de atención. Brown et al. (2020) demostraron con GPT-3 que el tamaño del modelo "
     "y la cantidad de datos de entrenamiento desbloquean capacidades emergentes de few-shot "
     "learning sin necesidad de ajuste fino específico por tarea. Kaplan et al. (2020) formalizaron "
     "las leyes de escalado que vinculan parámetros, datos y cómputo con el rendimiento medido en "
     "pérdida de entrenamiento. Trabajos posteriores han matizado estas leyes incorporando el efecto "
     "del tamaño del corpus de instrucción y de las técnicas de alineamiento, pero la intuición "
     "fundamental se mantiene: con más datos, más cómputo y más parámetros se obtienen mejores "
     "modelos, hasta el punto en que otros cuellos de botella (calidad de los datos, sesgos, "
     "capacidad de razonamiento) se vuelven dominantes.")
body("Más allá del rendimiento, la dimensión económica de los LLM ha sido objeto de atención "
     "creciente. Patterson et al. (2021) cuantificaron la huella de carbono y el coste energético "
     "del entrenamiento de grandes modelos, evidenciando que el coste no se limita a la fase de "
     "inferencia sino que comienza mucho antes. Bommasani et al. (2021) sistematizaron en su informe "
     "sobre modelos fundacionales las oportunidades y riesgos de una clase de modelos cuyo coste de "
     "desarrollo concentra el mercado en pocas manos.")
body("Para el presente trabajo interesa especialmente el coste en inferencia, que es el que recae "
     "sobre el cliente empresarial. La factura se calcula multiplicando el número de tokens de "
     "entrada y de salida por el precio unitario fijado por el proveedor. La tokenización es, por "
     "tanto, la pieza que une la lingüística con la economía: cuántos tokens consume un texto "
     "depende del algoritmo de tokenización utilizado por el modelo, no de la cantidad de "
     "información que ese texto transmite.")
body("Los tokenizadores actuales se basan mayoritariamente en variantes de Byte-Pair Encoding "
     "(Sennrich et al., 2016), que aprenden subpalabras frecuentes a partir del corpus de "
     "entrenamiento. Cuando ese corpus está sesgado hacia el inglés, los subtokens aprendidos "
     "representan eficientemente palabras inglesas comunes, mientras que las palabras del español, "
     "del portugués o del japonés se fragmentan en piezas más pequeñas. Es una asimetría aprendida, "
     "no una decisión de diseño consciente, pero sus efectos económicos son tangibles.")
body("Conviene también recordar que el coste por token no es uniforme dentro de un mismo proveedor. "
     "Habitualmente los tokens de entrada se facturan a un precio inferior a los de salida, en "
     "proporciones que oscilan entre uno a tres y uno a cinco según el proveedor. Esta dualidad "
     "implica que cualquier estrategia de optimización debe considerar por separado los efectos "
     "sobre cada categoría. La compresión, por ejemplo, actúa principalmente sobre el prompt de "
     "entrada; la traducción, en cambio, puede tener efectos cruzados, ya que los modelos "
     "comerciales tienden a generar respuestas en el idioma del prompt, y una respuesta en inglés "
     "(si el caso de uso lo permite) consumirá menos tokens de salida que su equivalente en español.")

h3("2.3.2  Asimetrías lingüísticas: el sesgo del inglés en la tokenización")
body("Petrov et al. (2023) han documentado de forma sistemática esta asimetría: midiendo el ratio "
     "de tokens por palabra para más de cien idiomas, demostraron que los tokenizadores de modelos "
     "comerciales como GPT-3.5 son hasta quince veces más ineficientes para lenguas distantes del "
     "inglés, con un sobrecoste mínimo de 2,5 veces incluso para las lenguas peor pagadas. Esta "
     "ineficiencia no es solo una cuestión de coste: también reduce la longitud útil del contexto "
     "disponible y empeora la latencia.")
body("En paralelo, Ahia et al. (2023) abordaron la misma cuestión desde una perspectiva ética y "
     "económica, planteando si el cobro por token no constituye en sí mismo una forma de desigualdad "
     "lingüística. Su análisis se centra en los modelos de OpenAI y muestra que los hablantes de "
     "lenguas minoritarias pagan, en términos efectivos, un sobrecoste significativo por acceder a "
     "la misma capacidad.")
body("Estos hallazgos son la base empírica que motiva la primera mitad del presente trabajo. Si "
     "traducir un prompt al inglés antes de enviarlo al modelo permite reducir el número de tokens "
     "en un factor relevante, la pregunta no es ya si esa reducción existe, algo ya documentado, "
     "sino bajo qué condiciones el ahorro compensa los costes adicionales de traducción y la posible "
     "pérdida de calidad en la respuesta. Ese es, precisamente, el hueco que el presente trabajo "
     "pretende cubrir.")
body("Conviene matizar, no obstante, que la traducción introduce un riesgo conocido: la pérdida de "
     "matices propios del idioma original, especialmente en tareas que dependen del registro, del "
     "humor, de modismos o de contenido culturalmente situado. Investigaciones sobre evaluación de "
     "traducción automática han mostrado que las métricas automáticas como BLEU o COMET sobrestiman "
     "la calidad para idiomas con abundantes datos de entrenamiento y la subestiman para pares con "
     "menos recursos (Freitag et al., 2021).")
body("Existe además un fenómeno relevante para los objetivos de este trabajo: la calidad del "
     "razonamiento del LLM puede variar entre idiomas. Shi et al. (2023) mostraron que tareas "
     "complejas de razonamiento producen mejores resultados cuando se formulan en inglés, incluso "
     "cuando la pregunta original venía en otro idioma. La hipótesis explicativa apunta a la "
     "sobrerrepresentación del inglés en los corpus de instrucciones supervisadas (RLHF, instruct "
     "tuning) más que al volumen de preentrenamiento. Si esto se confirma, la traducción al inglés "
     "podría tener un efecto positivo no solo sobre el coste sino también sobre la calidad, lo que "
     "invertiría la relación habitual entre ambos factores.")

h3("2.3.3  Compresión de prompts: técnicas y modelos")
body("La segunda línea de optimización pasa por reducir la longitud del prompt sin perder "
     "información relevante. Mu et al. (2023) propusieron una técnica de compresión basada en gist "
     "tokens, en la que un modelo aprende a destilar el contenido de instrucciones largas en un "
     "puñado de tokens especiales reutilizables. Su enfoque, aunque elegante, requiere modificar el "
     "modelo huésped y no es aplicable a LLM cerrados accesibles solo vía API.")
body("Jiang et al. (2023) presentaron LLMLingua, un método de compresión que opera de forma externa "
     "al modelo objetivo. Utilizan un modelo pequeño y rápido para estimar la perplejidad token a "
     "token y eliminar aquellos cuya supresión menos afecta a la coherencia, manteniendo los más "
     "informativos. El método logra ratios de compresión de hasta 20x con caídas mínimas en la "
     "calidad de la respuesta en tareas de razonamiento, resumen y conversación.")
body("La evolución de la idea continúa con LongLLMLingua (Jiang et al., 2024), que extiende el "
     "enfoque a contextos largos donde el problema de «lost in the middle» descrito por Liu et al. "
     "(2024) afecta especialmente al rendimiento, y con LLMLingua-2 (Pan et al., 2024), que abandona "
     "la dependencia de un modelo pequeño en favor de un clasificador de tokens entrenado mediante "
     "destilación de datos. Esta última variante es task-agnostic y, sobre todo, libera código y "
     "modelos preentrenados, lo que la convierte en una candidata natural para una implementación "
     "reproducible como la que se plantea aquí.")
body("Otros enfoques complementarios incluyen el resumen automático del contexto previo a la "
     "consulta (Li et al., 2023), el filtrado por relevancia mediante recuperación (Lewis et al., "
     "2020) o el uso de modelos de embeddings para descartar fragmentos redundantes. La elección "
     "entre uno u otro depende de la tarea: las tareas de respuesta sobre documentos largos se "
     "benefician más de la recuperación, mientras que las tareas conversacionales o de instrucción "
     "se prestan mejor a la compresión token a token.")
body("Un aspecto clave que la literatura ha empezado a tratar solo recientemente es el efecto "
     "combinado de la compresión sobre las técnicas de prompting avanzado, como chain-of-thought "
     "(Wei et al., 2022). Comprimir un prompt que incluye una cadena de razonamiento explícita "
     "podría destruir precisamente los elementos que dan calidad a la respuesta. Los resultados "
     "publicados hasta el momento sugieren que las versiones más recientes de LLMLingua preservan "
     "razonablemente bien estas estructuras, pero el comportamiento no está completamente "
     "caracterizado en español, ya que la práctica totalidad de las evaluaciones se han realizado en "
     "inglés.")

h3("2.3.4  Traducción automática neuronal aplicada a flujos con LLM")
body("La traducción automática neuronal ha vivido en la última década una transformación comparable "
     "a la de los propios LLM. Los modelos secuencia a secuencia con atención dieron paso a "
     "arquitecturas Transformer dedicadas y, más recientemente, a modelos multilingües masivos como "
     "NLLB (Costa-jussà et al., 2022), entrenados sobre más de doscientas lenguas con calidad "
     "comparable a la de sistemas dedicados bilingües.")
body("Para el presente trabajo, la traducción se utiliza no como fin sino como medio: el objetivo no "
     "es producir una traducción literaria sino una versión inglesa funcionalmente equivalente que "
     "el LLM destino pueda interpretar correctamente. Esto relaja los criterios habituales de "
     "evaluación y abre la puerta a usar modelos relativamente ligeros, ejecutables localmente, con "
     "tiempos de inferencia compatibles con un pipeline en tiempo real.")
body("Existen además aproximaciones híbridas: algunos trabajos recientes proponen utilizar el propio "
     "LLM destino como traductor en un paso previo, aprovechando que los grandes modelos comerciales "
     "son ya competitivos en traducción, e incluso enseñar al modelo a invocar herramientas externas "
     "de traducción de forma autónoma (Schick et al., 2023). Esta opción, sin embargo, contradice el "
     "objetivo de reducir coste, salvo que se utilice un modelo pequeño y barato para esa primera "
     "fase y se reserve el modelo principal para la tarea final.")

h3("2.3.5  Análisis económico de sistemas basados en IA generativa")
body("El estudio del retorno de inversión de las soluciones de IA generativa es todavía una "
     "literatura en formación. Informes recientes de consultoras como McKinsey han estimado el "
     "impacto económico agregado de la IA generativa entre 2,6 y 4,4 billones de dólares anuales "
     "(McKinsey & Company, 2023), pero descienden con menos detalle al nivel operativo de coste por "
     "consulta. En el ámbito académico, Bender et al. (2021) plantearon una crítica influyente sobre "
     "los costes económicos, sociales y ambientales de los modelos cada vez más grandes, y Zhao "
     "et al. (2023), en su revisión exhaustiva del estado del arte en LLM, dedican una sección a los "
     "desafíos de despliegue en producción y mencionan explícitamente la optimización de costes como "
     "un área de investigación activa pero con pocos resultados consolidados.")
body("Conviene mencionar finalmente el ángulo regulatorio. La entrada en vigor del Reglamento "
     "Europeo de IA (Reglamento (UE) 2024/1689) introduce obligaciones de transparencia, "
     "trazabilidad y documentación que se aplican también a los sistemas que integran LLM de "
     "terceros. Cualquier intervención sobre el prompt (traducción, compresión o reformulación) "
     "forma parte del flujo de tratamiento de datos y, en algunos casos, puede tener implicaciones "
     "en términos de explicabilidad y derechos de los usuarios afectados.")

h3("2.3.6  Síntesis crítica y huecos identificados en la literatura")
body("De la revisión anterior se extraen tres observaciones que articulan la propuesta de este "
     "trabajo. Primero, las dos técnicas que aquí se combinan, traducción y compresión, han sido "
     "estudiadas por separado con resultados sólidos, pero su aplicación conjunta es marginal en la "
     "literatura: los pocos trabajos que mencionan la combinación lo hacen de pasada, sin "
     "caracterizar los efectos cruzados ni medir el ahorro neto. Segundo, los estudios existentes "
     "priorizan métricas de calidad lingüística sobre métricas económicas; es habitual encontrar "
     "comparativas con BLEU, ROUGE o evaluación humana, pero menos frecuente ver un análisis "
     "riguroso del coste total que incluya el cómputo añadido por los preprocesos. Tercero, las "
     "recomendaciones para responsables de decisión empresarial son escasas: existe una abundante "
     "literatura para investigadores y desarrolladores, pero pocos materiales que traduzcan los "
     "resultados técnicos al lenguaje del comité de dirección que aprueba presupuestos.")
body("El presente trabajo propone abordar simultáneamente los tres huecos: integrar técnicamente "
     "ambas técnicas, medir su efecto económico neto y articular las conclusiones en términos "
     "accionables para la dirección de una empresa de tamaño medio o grande.")

h2("2.4  Marco teórico: conceptos y métodos")
body("Este apartado cumple una doble función. Por un lado, fija los conceptos imprescindibles para "
     "seguir el trabajo (qué es un token, qué es un embedding, qué significa medir la fidelidad o la "
     "calidad de una respuesta) de modo que el lector pueda interpretar sin ambigüedad las métricas "
     "que aparecen en el capítulo técnico. Por otro, explica cómo funciona cada método empleado y "
     "justifica su elección frente a las alternativas consideradas (Tabla 1). Se ha preferido "
     "introducir cada concepto en el punto en que resulta relevante para una decisión de diseño, en "
     "lugar de en un glosario aislado.")

h3("2.4.1  Tokenización: del texto a la unidad de coste")
body("Un modelo de lenguaje no procesa caracteres ni palabras, sino tokens: fragmentos de texto "
     "(subpalabras) que el modelo trata como unidad mínima. El tokenizador es el componente que "
     "parte una cadena de texto en esa secuencia de piezas, y cada modelo trae el suyo propio. Los "
     "tokenizadores modernos se entrenan con variantes de Byte-Pair Encoding (Sennrich et al., "
     "2016): partiendo de caracteres sueltos, fusionan iterativamente los pares más frecuentes hasta "
     "construir un vocabulario de subpalabras. Las secuencias frecuentes en el corpus de "
     "entrenamiento acaban representadas por un único token; las raras se fragmentan en varios.")
body("La métrica que resume esta eficiencia es la fertilidad: el número medio de tokens en que se "
     "divide cada palabra. Una fertilidad de 1,0 significa un token por palabra; valores mayores "
     "indican fragmentación. Como los tokenizadores comerciales se entrenan mayoritariamente con "
     "texto en inglés, su fertilidad es baja para el inglés y más alta para el español, que se parte "
     "en más piezas para transmitir el mismo significado. Puesto que la factura se paga por token, "
     "esa mayor fertilidad se traduce directamente en un sobrecoste estructural por escribir en "
     "español, que es justamente la asimetría que este trabajo intenta aprovechar.")
body("Para que las cifras de ahorro sean exactas y no estimaciones, los tokens se cuentan con el "
     "tokenizador real de cada modelo y no con aproximaciones. Se emplean los tokenizadores de la "
     "biblioteca tiktoken (OpenAI, 2022): cl100k_base, propio de GPT-3.5 y GPT-4, y o200k_base, "
     "propio de GPT-4o; y, para el modelo local utilizado en el experimento, su tokenizador nativo "
     "(qwen). Medir con cada tokenizador es lo que permite afirmar el ahorro de entrada por modelo "
     "sin extrapolar, y reportar entrada y salida por separado, dado que se facturan a precios "
     "distintos.")

h3("2.4.2  Traducción automática neuronal: NLLB-200")
body("La traducción español-inglés se realiza con NLLB-200-distilled-600M (Costa-jussà et al., "
     "2022). Es un modelo neuronal de tipo codificador-decodificador: el codificador transforma la "
     "frase de origen en una representación interna y el decodificador genera la frase de destino a "
     "partir de ella, token a token. La variante destilada de 600 millones de parámetros comprime un "
     "modelo mayor en uno más ligero que conserva la mayor parte de su calidad, lo que permite "
     "ejecutarlo en local con latencias compatibles con un pipeline. Se prefirió a OPUS-MT por su "
     "mayor cobertura y consistencia. Como aquí la traducción es un medio (producir una entrada "
     "funcionalmente equivalente) y no un fin literario, su efecto se controla midiendo la fidelidad "
     "semántica descrita más adelante.")

h3("2.4.3  Compresión semántica de prompts: LLMLingua-2")
body("La compresión emplea LLMLingua-2 (Pan et al., 2024). En lugar de resumir o reescribir, trata "
     "la compresión como un problema de clasificación token a token: un clasificador, entrenado por "
     "destilación de datos, decide para cada token si conservarlo o eliminarlo, descartando el "
     "relleno y la redundancia y preservando los elementos informativos. El grado de reducción se "
     "controla con un ratio de compresión objetivo (por ejemplo, conservar el 50 % de los tokens). "
     "La técnica actúa principalmente sobre el prompt de entrada y es task-agnostic, es decir, no "
     "está atada a una tarea concreta. Frente a los gist tokens (Mu et al., 2023), que exigen "
     "modificar el modelo huésped, y a la LLMLingua original (Jiang et al., 2023), basada en un "
     "modelo de perplejidad, LLMLingua-2 tiene la ventaja decisiva de ser abierta, reproducible y "
     "aplicable a modelos accesibles solo por API.")

h3("2.4.4  Embeddings y medición de la fidelidad semántica")
body("Un embedding es la representación de un texto como un vector numérico de varios cientos de "
     "dimensiones, construido de forma que textos con significado parecido queden cerca en ese "
     "espacio. Para obtenerlos se usan modelos de tipo Sentence-BERT (Reimers & Gurevych, 2019), "
     "especializados en producir un único vector por frase comparable con otros. La cercanía entre "
     "dos textos se mide con la similitud del coseno, que es el coseno del ángulo entre sus vectores "
     "y toma valores entre -1 y 1; un valor próximo a 1 indica significados casi idénticos.")
body("Con esta herramienta se define la fidelidad semántica, que es la métrica clave para saber si "
     "una transformación (traducir o comprimir) ha alterado el significado. El procedimiento evita "
     "un error sutil: comparar directamente un texto en español con su traducción al inglés "
     "mezclaría diferencias de idioma con diferencias de significado. Por eso la fidelidad se mide "
     "sobre una retro-traducción: el texto procesado se devuelve al español y se compara, mediante "
     "similitud del coseno de sus embeddings, con el original. Así la métrica aísla la pérdida de "
     "significado real. Se prefiere esta vía a métricas de solape léxico como BLEU o ROUGE porque "
     "dos paráfrasis igualmente fieles pueden compartir muy pocas palabras: lo que importa no es "
     "repetir términos sino conservar el sentido.")

h3("2.4.5  Caracterización lingüística del corpus")
body("Para describir el corpus y alimentar los modelos predictivos se calculan, además de la "
     "longitud, dos familias de rasgos. La complejidad sintáctica se aproxima con indicadores "
     "estructurales (longitud media de frase y de oración, densidad de subordinación) extraídos con "
     "un analizador lingüístico (spaCy; Honnibal & Montani, 2017). La riqueza léxica se mide con el "
     "índice de Guiraud (Guiraud, 1960), definido como el número de palabras distintas dividido por "
     "la raíz cuadrada del total de palabras; a diferencia del cociente simple tipos/tokens, esta "
     "normalización por la raíz cuadrada lo hace mucho más estable frente a la longitud del texto, "
     "lo que permite comparar prompts de tamaños dispares.")

h3("2.4.6  Modelos predictivos supervisados y sus métricas")
body("Una de las preguntas del trabajo es si la calidad de la respuesta del LLM puede predecirse a "
     "partir de las características del prompt. Para responderla se entrenan modelos supervisados: la "
     "regresión logística, lineal e interpretable, y el gradient boosting de árboles (LightGBM; Ke "
     "et al., 2017), muy eficaz con variables tabulares mixtas y mejor adaptado a un corpus de "
     "tamaño medio que las redes profundas, más exigentes en datos. La evaluación se hace con "
     "validación cruzada, que entrena y prueba en particiones distintas para estimar el rendimiento "
     "sin engañarse con los datos vistos.")
body("Las métricas empleadas tienen significados concretos. El F1 combina precisión y exhaustividad "
     "en un solo número y es adecuado para la clasificación binaria de aceptabilidad de una "
     "respuesta. El AUC (área bajo la curva ROC) mide la capacidad de ordenar correctamente los "
     "casos: vale 0,5 cuando el modelo no distingue mejor que el azar y 1,0 cuando separa "
     "perfectamente. Para objetivos continuos se usa el RMSE, el error cuadrático medio. Un concepto "
     "transversal es el suelo de ruido: el rendimiento que alcanzaría un modelo trivial o aleatorio "
     "(un AUC en torno a 0,5). Un modelo solo aporta valor si supera con claridad ese suelo; cuando "
     "no lo hace, la conclusión correcta no es que falte ajuste, sino que la señal no es predecible, "
     "y ese resultado negativo es en sí mismo un hallazgo con consecuencias de diseño.")

h3("2.4.7  Modelos no supervisados")
body("Para caracterizar la estructura del corpus sin etiquetas se recurre al clustering sobre los "
     "embeddings de los prompts. Se comparan k-means, que reparte los datos en un número fijo de "
     "grupos previamente elegido, y HDBSCAN, que detecta grupos por densidad sin fijar su número de "
     "antemano y es capaz de marcar puntos atípicos. Como los embeddings tienen cientos de "
     "dimensiones, para visualizarlos se reduce su dimensionalidad con UMAP (McInnes et al., 2018), "
     "que proyecta los datos a dos dimensiones preservando la estructura de vecindad. La calidad de "
     "una partición se valora con el coeficiente de silueta, que va de -1 a 1 y mide cuánto más "
     "cerca está cada punto de su propio grupo que del más próximo.")

h3("2.4.8  El router adaptativo con fallback")
body("Las técnicas anteriores se integran en un router que decide, consulta a consulta, si aplicar "
     "el preprocesamiento. La pieza que aporta la garantía de calidad es el mecanismo de fallback: "
     "antes de enviar el prompt transformado, el sistema comprueba la fidelidad semántica frente al "
     "original y, si no alcanza un umbral, revierte a la entrada sin procesar. De este modo el "
     "ahorro se obtiene solo cuando es seguro y ninguna consulta se degrada por debajo de lo "
     "aceptable, lo que permite desplegar la optimización sin asumir un riesgo de calidad. El detalle "
     "de su comportamiento y los resultados se presentan en el capítulo técnico.")

body("La Tabla 1 resume las metodologías escogidas, las alternativas descartadas y el motivo de "
     "cada decisión. Todo el desarrollo se apoya en el ecosistema científico de Python "
     "(scikit-learn; Pedregosa et al., 2011).")
tabla("Metodologías empleadas, alternativas y justificación",
      ["Componente", "Fundamento", "Alternativa descartada", "Por qué la elección"],
      [["Traducción", "NLLB-200 (NMT multilingüe)", "OPUS-MT; LLM destino como traductor", "Abierto, local, gran cobertura; no encarece"],
       ["Compresión", "LLMLingua-2 (clasificación de tokens)", "Gist tokens; LLMLingua v1", "Task-agnostic, abierta, no modifica el modelo"],
       ["Similitud semántica", "Embeddings Sentence-BERT", "BLEU / COMET", "Compara significado, no solape léxico"],
       ["ML supervisado", "Reg. logística + LightGBM", "Redes profundas", "Adecuado a corpus medio; interpretable"],
       ["ML no supervisado", "k-means / HDBSCAN + UMAP", "Sin alternativa", "Caracteriza la estructura del corpus"]],
      widths=[3.2, 4, 4, 4.3])

h2("2.5  Aproximación metodológica")
body("El trabajo se organiza en los tres pilares del Grado en Business Analytics, que estructuran "
     "tanto el desarrollo como esta memoria.")

h3("2.5.1  Pilar de ingeniería del dato")
body("El primer pilar cubre la extracción, transformación, carga y visualización del corpus de "
     "prompts. La estrategia se basa en la combinación de varias fuentes públicas, lo que permite "
     "construir un dataset heterogéneo y representativo:")
bullet("Datasets abiertos de prompts en español, como subconjuntos en español de Awesome ChatGPT Prompts, OASST o ShareGPT, filtrados y traducidos cuando procede.")
bullet("Conversaciones anonimizadas procedentes de repositorios académicos liberados bajo licencias compatibles.")
bullet("Generación sintética controlada para cubrir tareas concretas (clasificación, extracción, redacción) en las que el dataset combinado sea insuficiente.")
body("Sobre el conjunto bruto se aplican procesos de limpieza (eliminación de duplicados, "
     "normalización de codificación, anonimización adicional si es necesaria), transformaciones de "
     "formato y enriquecimiento con metadatos: tarea inferida, longitud original en tokens según "
     "varios tokenizadores, dominio temático y puntuación de complejidad sintáctica.")
body("El almacenamiento se planifica en dos capas: una zona en bruto sobre almacenamiento de "
     "objetos (o sistema de archivos plano, según disponibilidad) y una base de datos relacional "
     "PostgreSQL como primera opción para la zona procesada. La elección de PostgreSQL se justifica "
     "por su madurez, su soporte de tipos JSON nativo para almacenar metadatos flexibles y su "
     "compatibilidad inmediata con las herramientas de visualización contempladas.")
body("La capa de visualización contempla paneles individualizados para inspeccionar la distribución "
     "de longitudes de prompt, el reparto por tareas, la comparativa antes/después de las "
     "transformaciones y los resultados experimentales. Se evalúan Power BI y Streamlit como "
     "candidatos, decidiendo en función del peso relativo entre facilidad de despliegue y "
     "profundidad analítica.")

h3("2.5.2  Pilar de análisis del dato")
body("Sobre el corpus preparado se ejecuta un programa experimental dividido en tres bloques. El "
     "bloque de modelos predictivos se centra en estimar la calidad de la respuesta del LLM en "
     "función de las características del prompt y del preprocesamiento aplicado. Se comparan al menos "
     "dos familias de modelos: un modelo basado en árboles (XGBoost o LightGBM) por su buen "
     "desempeño con variables tabulares mixtas, y un modelo basado en embeddings de texto pasados "
     "por un clasificador lineal o por una red densa. La comparación se hace con validación cruzada "
     "y reportando varias métricas (RMSE para regresión sobre puntuaciones continuas, F1 para "
     "clasificación binaria de aceptabilidad y AUC como medida agregada de discriminación).")
body("El bloque de modelos no supervisados se utiliza para caracterizar el corpus: clustering de "
     "prompts por dominio (k-means o HDBSCAN sobre embeddings) y reducción de dimensionalidad con "
     "t-SNE o UMAP para visualización. El objetivo es identificar segmentos de uso con "
     "comportamientos de ahorro diferenciados.")
body("El bloque de procesamiento de lenguaje natural incluye la implementación práctica de los dos "
     "módulos principales: traducción utilizando uno de los modelos públicos mencionados y "
     "compresión utilizando LLMLingua-2 o una variante equivalente. Se miden para cada uno latencia, "
     "coste de cómputo, número de tokens producidos y, mediante una rúbrica establecida a priori, "
     "fidelidad semántica con respecto al original.")
body("Como medidas de adecuación de los modelos se definen al menos tres métricas distintas: una "
     "métrica de calidad de respuesta del LLM (evaluada por un juez automático y validada en una "
     "submuestra mediante evaluación humana), una métrica de coste por consulta y una métrica de "
     "latencia total del pipeline.")

h3("2.5.3  Pilar de análisis de negocio")
body("El tercer pilar traduce los resultados técnicos en decisiones. Partiendo del coste por "
     "consulta medido para cada configuración, se construyen escenarios de uso que reflejan perfiles "
     "realistas de empresa: una empresa pequeña con un caso de uso ligero (decenas de miles de "
     "consultas mensuales), una empresa mediana con varios casos de uso integrados (cientos de miles "
     "de consultas) y una empresa grande con uso intensivo (millones de consultas).")
body("Para cada escenario se calcula el ahorro bruto, el coste de la infraestructura adicional "
     "necesaria para correr el pipeline propuesto y el ahorro neto. Se realiza un análisis de "
     "sensibilidad sobre las dos variables más volátiles (la tarifa por token y el volumen mensual "
     "de consultas) para identificar a partir de qué umbral la inversión se vuelve rentable.")
body("Las conclusiones se articulan en torno a tres preguntas concretas: en qué condiciones merece "
     "la pena adoptar la solución, qué riesgos operativos introduce y qué pasos serían razonables si "
     "la organización decidiera evolucionar el prototipo hacia un sistema en producción. El cierre "
     "del trabajo incluye una propuesta de recomendación específica, con criterios de adopción y "
     "contraindicaciones explícitas.")

h3("2.5.4  Herramientas previstas")
body("Para cada pilar se prevén las siguientes herramientas, alineadas con las vistas durante el "
     "grado y con criterios de reproducibilidad:")
bullet("Lenguajes: Python 3.11 (pandas, scikit-learn, PyTorch, Hugging Face Transformers) y SQL para consultas analíticas.")
bullet("Modelos abiertos: NLLB-200-distilled-600M u OPUS-MT (traducción); LLMLingua-2 (compresión); embeddings con BGE-M3 o MiniLM multilingüe.")
bullet("APIs comerciales: OpenAI (GPT-4o-mini, GPT-4o), Anthropic (Claude Haiku/Sonnet) y, si la disponibilidad lo permite, Google (Gemini Flash) como puntos de referencia de coste.")
bullet("Almacenamiento: PostgreSQL 16 con extensión pgvector para embeddings; almacenamiento de objetos local para la zona raw.")
bullet("Visualización y cuadros de mando: Streamlit como prototipo rápido y Power BI para el cuadro de mando ejecutivo del análisis de negocio.")
bullet("Control de versiones y reproducibilidad: Git, DVC para versionado de datasets, MLflow para seguimiento de experimentos.")

h2("2.6  Planificación temporal")
body("El proyecto se desarrolla entre abril y junio de 2026. La Tabla 2 recoge la planificación por "
     "fases en forma de diagrama de Gantt simplificado, marcando los meses en que cada tarea "
     "permanece activa.")
tabla("Planificación temporal del proyecto (abril-junio 2026)",
      ["Tarea", "Abril", "Mayo", "Junio"],
      [["Revisión bibliográfica y anteproyecto", "X", "", ""],
       ["Pilar 1: ingeniería del dato", "X", "X", ""],
       ["Pilar 2: análisis del dato", "", "X", "X"],
       ["Pilar 3: análisis de negocio", "", "", "X"],
       ["Redacción de la memoria", "X", "X", "X"],
       ["Revisión final y defensa", "", "", "X"]],
      widths=[7.0, 2.7, 2.7, 2.7])
body("La carga de trabajo está distribuida de modo que las tareas de los pilares de ingeniería y "
     "análisis del dato se completan a principios de junio, dejando margen para la fase de análisis "
     "de negocio, que es la que la normativa exige tener consolidada como condición para la defensa. "
     "La redacción avanza en paralelo desde abril para evitar el embudo clásico del último mes.")

# ── Referencias ──
doc.add_page_break()
h1("Referencias bibliográficas")
refs = [
 "Ahia, O., Kumar, S., Gonen, H., Kasai, J., Mortensen, D. R., Smith, N. A., & Tsvetkov, Y. (2023). Do all languages cost the same? Tokenization in the era of commercial language models. En Proceedings of EMNLP 2023 (pp. 9904–9923). ACL.",
 "Bender, E. M., Gebru, T., McMillan-Major, A., & Shmitchell, S. (2021). On the dangers of stochastic parrots: Can language models be too big? En Proceedings of FAccT 2021 (pp. 610–623). ACM.",
 "Brown, T. B., Mann, B., Ryder, N., Subbiah, M., Kaplan, J., Dhariwal, P., et al. (2020). Language models are few-shot learners. En NeurIPS (Vol. 33, pp. 1877–1901).",
 "Costa-jussà, M. R., Cross, J., Çelebi, O., Elbayad, M., Heafield, K., Heffernan, K., et al. (2022). No language left behind: Scaling human-centered machine translation. arXiv:2207.04672.",
 "Freitag, M., Foster, G., Grangier, D., Ratnakar, V., Tan, Q., & Macherey, W. (2021). Experts, errors, and context: A large-scale study of human evaluation for machine translation. TACL, 9, 1460–1474.",
 "Jiang, H., Wu, Q., Lin, C. Y., Yang, Y., & Qiu, L. (2023). LLMLingua: Compressing prompts for accelerated inference of large language models. En Proceedings of EMNLP 2023 (pp. 13358–13376). ACL.",
 "Kaplan, J., McCandlish, S., Henighan, T., Brown, T. B., Chess, B., Child, R., et al. (2020). Scaling laws for neural language models. arXiv:2001.08361.",
 "Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., & Liu, T.-Y. (2017). LightGBM: A highly efficient gradient boosting decision tree. En NeurIPS (Vol. 30, pp. 3146–3154).",
 "Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., et al. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. En NeurIPS (Vol. 33, pp. 9459–9474).",
 "Liu, N. F., Lin, K., Hewitt, J., Paranjape, A., Bevilacqua, M., Petroni, F., & Liang, P. (2024). Lost in the middle: How language models use long contexts. TACL, 12, 157–173.",
 "Maslej, N., Fattorini, L., Perrault, R., et al. (2025). Artificial Intelligence Index Report 2025. Stanford Institute for Human-Centered Artificial Intelligence.",
 "McInnes, L., Healy, J., & Melville, J. (2018). UMAP: Uniform manifold approximation and projection for dimension reduction. arXiv:1802.03426.",
 "McKinsey & Company. (2023). The economic potential of generative AI: The next productivity frontier. McKinsey Global Institute.",
 "Mu, J., Li, X. L., & Goodman, N. (2023). Learning to compress prompts with gist tokens. En NeurIPS (Vol. 36).",
 "Pan, Z., Wu, Q., Jiang, H., Xia, M., Luo, X., Zhang, J., et al. (2024). LLMLingua-2: Data distillation for efficient and faithful task-agnostic prompt compression. En Findings of the ACL 2024 (pp. 963–981). ACL.",
 "Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., et al. (2011). Scikit-learn: Machine learning in Python. JMLR, 12, 2825–2830.",
 "Petrov, A., La Malfa, E., Torr, P. H. S., & Bibi, A. (2023). Language model tokenizers introduce unfairness between languages. En NeurIPS 2023.",
 "Reglamento (UE) 2024/1689 del Parlamento Europeo y del Consejo, de 13 de junio de 2024, por el que se establecen normas armonizadas en materia de inteligencia artificial. DOUE, L 1689.",
 "Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using Siamese BERT-networks. En Proceedings of EMNLP-IJCNLP 2019 (pp. 3982–3992). ACL.",
 "Schick, T., Dwivedi-Yu, J., Dessì, R., Raileanu, R., Lomeli, M., Hambro, E., et al. (2023). Toolformer: Language models can teach themselves to use tools. En NeurIPS (Vol. 36).",
 "Sennrich, R., Haddow, B., & Birch, A. (2016). Neural machine translation of rare words with subword units. En Proceedings of ACL 2016 (pp. 1715–1725).",
 "Shi, F., Suzgun, M., Freitag, M., Wang, X., Srivats, S., Vosoughi, S., et al. (2023). Language models are multilingual chain-of-thought reasoners. En ICLR 2023.",
 "Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., et al. (2017). Attention is all you need. En NeurIPS (Vol. 30, pp. 5998–6008).",
 "Wei, J., Wang, X., Schuurmans, D., Bosma, M., Ichter, B., Xia, F., et al. (2022). Chain-of-thought prompting elicits reasoning in large language models. En NeurIPS (Vol. 35, pp. 24824–24837).",
 "Zhao, W. X., Zhou, K., Li, J., Tang, T., Wang, X., Hou, Y., et al. (2023). A survey of large language models. arXiv:2303.18223.",
]
for r in refs:
    p = doc.add_paragraph(r); p.paragraph_format.first_line_indent = Cm(-1)
    p.paragraph_format.left_indent = Cm(1); p.paragraph_format.space_after = Pt(6)

doc.save(OUT)
print("Guardado:", OUT)
print(f"Tablas: {_tab['n']} · Referencias: {len(refs)}")
