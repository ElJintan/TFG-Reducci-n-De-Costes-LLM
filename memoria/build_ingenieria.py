# -*- coding: utf-8 -*-
"""
Ensambla la sección 3.2 INGENIERÍA DEL DATO de la memoria del TFG en formato UFV
(Times New Roman 12, interlineado 1,5, márgenes 3/2,5 cm, pies de figura/tabla,
citas APA 7) y la deja como .docx lista para exportar a PDF.

Contenido desde el vault (bitácoras Pilar 1) y figuras de D:/TFG/figuras.
Ejecutar: python memoria/build_ingenieria.py
"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FIG = "figuras"
OUT = "memoria/TFG_3.2_Ingenieria_del_dato.docx"

doc = Document()

# ── Formato base UFV ─────────────────────────────────────────────────────
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)         # A4
sec.top_margin = sec.bottom_margin = Cm(2.5)
sec.left_margin, sec.right_margin = Cm(3.0), Cm(2.5)

normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(12)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
pf = normal.paragraph_format
pf.line_spacing = 1.5
pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
pf.space_after = Pt(6)

for h, sz in [("Heading 1", 14), ("Heading 2", 13), ("Heading 3", 12)]:
    st = doc.styles[h]
    st.font.name = "Times New Roman"; st.font.size = Pt(sz)
    st.font.bold = True; st.font.color.rgb = RGBColor(0, 0, 0)

_fig = {"n": 0}; _tab = {"n": 0}

def body(text, indent=True):
    p = doc.add_paragraph(text)
    if indent:
        p.paragraph_format.first_line_indent = Cm(1)
    return p

def h1(text):
    return doc.add_heading(text, level=1)
def h2(text):
    return doc.add_heading(text, level=2)

def figura(path, caption, width=14):
    if not os.path.exists(path):
        body(f"[FALTA FIGURA: {path}]"); return
    _fig["n"] += 1
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(path, width=Cm(width))
    cap = doc.add_paragraph(); cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(f"Figura {_fig['n']}. {caption}")
    r.font.size = Pt(10); r.italic = True
    cap.paragraph_format.space_after = Pt(10)

def _set_cell(cell, text, bold=False, align="left"):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = {"left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "right": WD_ALIGN_PARAGRAPH.RIGHT}[align]
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_after = Pt(2); p.paragraph_format.space_before = Pt(2)
    r = p.add_run(str(text)); r.font.name = "Times New Roman"; r.font.size = Pt(10); r.bold = bold

def _hborder(cell, edge, sz=8):
    tcPr = cell._tc.get_or_add_tcPr()
    tb = tcPr.find(qn("w:tcBorders"))
    if tb is None:
        tb = OxmlElement("w:tcBorders"); tcPr.append(tb)
    e = OxmlElement(f"w:{edge}")
    e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(sz))
    e.set(qn("w:space"), "0"); e.set(qn("w:color"), "000000")
    tb.append(e)

def tabla(caption, headers, rows, widths=None):
    _tab["n"] += 1
    cap = doc.add_paragraph(); cap.paragraph_format.space_before = Pt(6)
    r = cap.add_run(f"Tabla {_tab['n']}. {caption}"); r.bold = True; r.font.size = Pt(10)
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, htxt in enumerate(headers):
        _set_cell(t.rows[0].cells[j], htxt, bold=True, align="center")
        _hborder(t.rows[0].cells[j], "top"); _hborder(t.rows[0].cells[j], "bottom")
    for row in rows:
        cells = t.add_row().cells
        for j, val in enumerate(row):
            _set_cell(cells[j], val, align="left" if j == 0 else "center")
    for j in range(len(headers)):
        _hborder(t.rows[-1].cells[j], "bottom")
    if widths:
        for j, w in enumerate(widths):
            for row in t.rows:
                row.cells[j].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)

def footer_pagenum():
    p = doc.sections[0].footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fld = OxmlElement("w:fldSimple"); fld.set(qn("w:instr"), "PAGE")
    p._p.append(fld)

# ════════════════════════ PORTADA ═══════════════════════════════════════
def portada():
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
    doc.add_page_break()

portada()
footer_pagenum()

# ════════════════════════ 3.2 INGENIERÍA DEL DATO ═══════════════════════
h1("3.2  Ingeniería del dato")
body("Este capítulo describe el proceso completo de ingeniería del dato (extracción, "
     "transformación y carga) con el que se construyó el corpus de prompts en español que sirve de "
     "base experimental al trabajo. Se detallan la extracción y combinación de las fuentes, el "
     "rebalanceo del corpus, la limpieza y transformación, el enriquecimiento con metadatos, la "
     "clasificación de tareas, el almacenamiento en una base de datos relacional, el análisis "
     "exploratorio y las incidencias metodológicas encontradas. La Figura 1 resume el pipeline "
     "completo, cuyas fases se desarrollan a continuación; el resultado es un corpus reproducible de "
     "13.511 prompts.")
figura(f"{FIG}/10_pipeline.png",
       "Pipeline de ingeniería del dato: de la extracción de las fuentes al corpus final y su "
       "análisis exploratorio.", width=15)

h2("3.2.1  Extracción y origen de los datos")
body("El corpus parte de la combinación de tres conjuntos de datos públicos de instrucciones y "
     "conversaciones en español, accesibles a través de Hugging Face: OpenAssistant (Köpf et al., "
     "2023) y el subconjunto en español del Aya Dataset (Singh et al., 2024), ambos de español "
     "nativo, y Alpaca-ES, adaptación al español de Stanford Alpaca (Taori et al., 2023), de "
     "naturaleza traducida. La extracción inicial reunió 63.191 registros (Tabla 1), unificados con "
     "ocho campos de procedencia por registro (identificador, fuente, texto, idioma de origen, tarea "
     "de origen, licencia, URL y fecha de descarga) para garantizar la trazabilidad. Se descartó el "
     "conjunto ShareGPT, pese a su volumen, por presentar una licencia dudosa, decisión coherente "
     "con el ángulo regulatorio del trabajo (Reglamento (UE) 2024/1689),. La combinación de varias "
     "fuentes heterogéneas constituye además una forma de aumento y diversificación del corpus frente "
     "a cualquier fuente aislada.")
tabla("Volumen de extracción inicial por fuente",
      ["Fuente", "Tipo", "Licencia", "Registros (bruto)"],
      [["Alpaca-ES (bertin-project)", "Traducido", "CC-BY-SA", "51.941"],
       ["OpenAssistant (oasst1)", "Nativo", "Apache-2.0", "7.396"],
       ["Aya (aya_dataset)", "Nativo", "Apache-2.0", "3.854"],
       ["Total bruto", "", "", "63.191"]],
      widths=[6.5, 3, 3.5, 3])

h2("3.2.2  Rebalanceo nativo/traducido")
body("El conjunto bruto presentaba un fuerte desequilibrio: el 82 % procedía de Alpaca-ES "
     "(instrucciones traducidas del inglés) y solo el 18 % era español nativo. Este sesgo es "
     "problemático para la tesis del trabajo: como el TFG mide el ahorro de traducir del español al "
     "inglés, un corpus dominado por «español de traducción» (translationese), que ya arrastra la "
     "estructura del inglés, haría artificialmente fácil la retraducción e inflaría el ahorro medido. "
     "Para corregirlo se conservaron íntegros los 11.250 prompts nativos (OpenAssistant y Aya) y se "
     "tomó una muestra aleatoria (semilla 42) de 4.000 prompts de Alpaca-ES, reduciendo el corpus de "
     "63.191 a 15.250 registros con un 74 % de español nativo. Se estableció, además, la regla "
     "metodológica de ejecutar el experimento central de ahorro de tokens únicamente sobre los "
     "prompts nativos, reservando los traducidos como material auxiliar.")

h2("3.2.3  Limpieza y transformación")
body("La exploración previa de la distribución de longitud del dataset crudo (Figura 2, derecha) "
     "reveló una acumulación de prompts muy cortos, saludos y mensajes de una sola palabra, poco "
     "útiles para el estudio, que orientó la elección de los umbrales. Sobre el corpus rebalanceado "
     "se aplicó entonces un embudo de limpieza cuantificado que descarta registros no aptos y deja un "
     "conjunto final de 13.511 prompts (88,6 % de retención). La Tabla 2 detalla cada filtro y la "
     "Figura 2 muestra su efecto sobre la distribución de longitud, comparando el dataset crudo con "
     "el final.")
tabla("Embudo de limpieza del corpus",
      ["Paso", "Eliminados", "Restantes"],
      [["Inicio (rebalanceado)", "n/a", "15.250"],
       ["Muy corto (<5 palabras)", "581", "14.669"],
       ["Muy largo (>1000 palabras)", "1", "14.668"],
       ["Idioma ≠ español (langdetect)", "459", "14.209"],
       ["Duplicado exacto (hash)", "471", "13.738"],
       ["Poco texto real (calidad)", "11", "13.727"],
       ["Near-duplicate (n-gramas, sim>0,7)", "216", "13.511"],
       ["Corpus final", "n/a", "13.511"]],
      widths=[8, 3, 3])
figura(f"{FIG}/07_limpieza_antes_despues.png",
       "Embudo de limpieza (izquierda) y distribución de la longitud del prompt antes y después de "
       "las transformaciones (derecha). Se aprecia la eliminación de los prompts de menos de cinco "
       "palabras.", width=15)
body("Además del filtrado, se aplicaron transformaciones de valor sobre el texto conservado: "
     "corrección de problemas de codificación con la herramienta ftfy (Speer, 2019), anonimización "
     "básica de datos personales (sustitución de correos y teléfonos por marcadores) y normalización "
     "de formato. En cuanto a la gestión de valores ausentes, en un corpus textual no procede la "
     "imputación estadística (interpolación): los registros incompletos se descartan o se recalculan. "
     "Por último, del conjunto de campos de procedencia del dato bruto se seleccionaron los "
     "relevantes para el estudio, descartando los redundantes en el esquema final.")
body("Durante la inspección de los datos se detectó una aparente corrupción de los caracteres "
     "acentuados. Una verificación programática (búsqueda del carácter de reemplazo U+FFFD) confirmó "
     "cero registros corruptos sobre los 13.511: se trataba de un artefacto de visualización de la "
     "consola, no de un problema del dato. Comprobar la sospecha antes de actuar evitó «corregir» un "
     "problema inexistente y, con ello, alterar texto íntegro y falsear todos los conteos de tokens.")
body("La Tabla 3 resume la composición del corpus final por fuente.")
tabla("Composición final del corpus por fuente",
      ["Fuente", "Tipo", "Prompts"],
      [["OpenAssistant (oasst1)", "Nativo", "6.739"],
       ["Aya (aya_dataset)", "Nativo", "2.961"],
       ["Alpaca-ES (bertin-project)", "Traducido", "3.811"],
       ["Total", "", "13.511"]],
      widths=[7, 3.5, 3])
body("De los 13.511 prompts finales, 9.700 son de español nativo; este subconjunto constituye la "
     "base sobre la que se ejecuta el experimento central de ahorro de tokens en los capítulos "
     "siguientes.")

h2("3.2.4  Enriquecimiento con metadatos")
body("Cada prompt se enriqueció con variables derivadas que habilitan el análisis posterior. Se "
     "calcularon los tokens reales con los tokenizadores comerciales mediante tiktoken, cl100k "
     "(GPT-4) y o200k (GPT-4o), y con el tokenizador de NLLB (Costa-jussà et al., 2022). A partir de "
     "ellos se obtuvo la fertilidad, definida como el cociente entre el número de tokens y el número de palabras y empleada como métrica de la ineficiencia de la tokenización (cuanto más fragmenta el tokenizador un texto, mayor es su valor),"
     "ampliamente documentada para lenguas distintas del inglés (Petrov et al., 2023; Ahia et al., "
     "2023). Se añadieron también la complejidad sintáctica (longitud media de frase, calculada con "
     "spaCy; Honnibal & Montani, 2017) y la riqueza léxica mediante el índice de Guiraud (Guiraud, "
     "1960), robusto frente a la longitud del texto.")
body("Conviene señalar una corrección metodológica: una primera versión estimaba los tokens de NLLB "
     "mediante una constante aproximada (palabras × 1,4). Al ser el número de tokens la variable "
     "económica central del estudio, esa aproximación se sustituyó por el conteo con el tokenizador "
     "real, recalculando la variable sobre todo el corpus. Las representaciones derivadas que genera "
     "el pipeline aguas abajo (traducción al inglés (back-translation) y compresión) constituyen, "
     "además, una forma habitual de aumento de datos en procesamiento del lenguaje natural, que "
     "multiplica aproximadamente por cuatro el volumen efectivo de representaciones almacenadas. "
     "Asimismo, el 99,67 % de los prompts cabe dentro del límite de 512 tokens de entrada del "
     "traductor NLLB, lo que anticipa la viabilidad de la fase de traducción sin truncamiento "
     "relevante.")

h2("3.2.5  Clasificación de tareas")
body("Para segmentar el análisis, cada prompt se etiquetó con su tipo de tarea. Se descartó una "
     "primera heurística por palabras clave (66 % sin clasificar), porque los prompts nativos son "
     "conversacionales y rara vez empiezan por un verbo imperativo. Se adoptó una clasificación por "
     "similitud semántica entre el embedding del prompt, obtenido con un modelo multilingüe de tipo "
     "Sentence-BERT (Reimers & Gurevych, 2019), y un prototipo por categoría. Tras ampliar los "
     "prototipos e incorporar dos categorías presentes en los datos (coding y brainstorming), la "
     "fracción sin clasificar bajó del 66 % al 48 % y finalmente al 28 %. Se decidió no forzar más el "
     "umbral para reducir ese porcentaje, ya que ello generaría etiquetas falsas: se priorizó la "
     "veracidad del metadato sobre una cifra estéticamente menor. La Figura 3 muestra la distribución "
     "resultante en diez categorías. Los vectores de embedding se almacenaron de forma persistente "
     "(embeddings.npy) y se reutilizan en el análisis del dato para el clustering y los modelos "
     "predictivos, evitando recalcularlos.")
figura(f"{FIG}/04_dist_tareas.png", "Distribución del corpus por tipo de tarea.", width=13)

h2("3.2.6  Almacenamiento e infraestructura")
body("El corpus se almacenó en una base de datos relacional PostgreSQL 16, con un esquema de dos "
     "tablas (un catálogo de fuentes y la tabla principal de prompts, unidas por clave foránea). La "
     "elección de PostgreSQL se justifica por su madurez, su soporte nativo de tipos JSON para "
     "metadatos flexibles y su compatibilidad directa con el stack de análisis y visualización "
     "empleado. El anteproyecto contemplaba la extensión pgvector para búsquedas por similitud; se "
     "pospuso al no disponer de instalador nativo en Windows, resolviéndose las operaciones "
     "vectoriales en la capa analítica de Python a partir de los embeddings precalculados. La "
     "Tabla 4 recoge el diccionario de datos de la tabla principal, que no presenta valores nulos en "
     "sus columnas clave. El esquema relacional está diseñado, además, para alojar las "
     "representaciones derivadas del pipeline (traducción y compresión) en tablas enlazadas por "
     "identificador, lo que da soporte directo al diseño experimental de los capítulos siguientes.")
tabla("Diccionario de datos (extracto) de la tabla de prompts",
      ["Columna", "Tipo", "Descripción"],
      [["id", "UUID", "Identificador único"],
       ["texto", "TEXT", "Prompt en español"],
       ["idioma_origen", "TEXT", "es_nativo / es_traducido"],
       ["n_palabras / n_caracteres", "INT", "Longitud del prompt"],
       ["n_tok_gpt4 / n_tok_gpt4o", "INT", "Tokens (cl100k / o200k)"],
       ["n_tok_nllb", "INT", "Tokens de entrada al traductor"],
       ["fertilidad_gpt4", "REAL", "Tokens por palabra"],
       ["complejidad_frase", "REAL", "Longitud media de frase"],
       ["guiraud", "REAL", "Riqueza léxica (índice de Guiraud)"],
       ["tarea / tarea_confianza", "TEXT/REAL", "Tipo de tarea y confianza"]],
      widths=[5.5, 3, 7])

h2("3.2.7  Análisis exploratorio")
body("El análisis exploratorio caracteriza el corpus y fija la línea base del estudio. La Tabla 5 "
     "resume los estadísticos descriptivos de las principales variables, incluido el número de "
     "caracteres. Dada la marcada asimetría de las distribuciones (la media supera ampliamente a la "
     "mediana, como ilustra la Figura 4), se emplean la mediana y la escala logarítmica como "
     "criterios de análisis descriptivo. El análisis intercuartílico (Figura 5) confirma esta "
     "concentración con una larga cola de valores atípicos: el 50 % central de los prompts tiene "
     "entre 10 y 23 palabras (entre 59 y 140 caracteres) y el percentil 90 se sitúa en 47 palabras. "
     "El corpus no posee dimensión temporal, por lo que no procede un análisis de series temporales.")
tabla("Estadísticos descriptivos del corpus",
      ["Variable", "Media", "Mediana", "Máx.", "Desv."],
      [["Palabras", "25,2", "14", "886", "41,7"],
       ["Caracteres", "150,9", "86", "5.327", "254,0"],
       ["Tokens GPT-4 (cl100k)", "40,3", "23", "1.658", "68,1"],
       ["Tokens GPT-4o (o200k)", "34,6", "19", "1.350", "58,0"],
       ["Fertilidad (tok/palabra)", "1,61", "1,58", "4,35", "0,25"],
       ["Complejidad de frase", "16,2", "13,5", "351", "10,6"],
       ["Índice de Guiraud", "3,75", "3,47", "13,44", "1,20"]],
      widths=[6, 2.6, 2.6, 2.6, 2.6])
figura(f"{FIG}/01_dist_tokens.png", "Distribución del número de tokens por prompt (escala logarítmica).", width=13)
figura(f"{FIG}/11_boxplots.png", "Diagramas de caja (rango intercuartílico) de la longitud del prompt en "
       "palabras, tokens y caracteres (escala logarítmica).", width=13)
body("La Tabla 6 compara el corpus completo con el subconjunto de español nativo que sirve de base al "
     "experimento. Los prompts nativos son sensiblemente más largos (29,1 palabras y 173 caracteres "
     "de media, frente a 25,2 y 151 del total), coherente con que las instrucciones traducidas de "
     "Alpaca tienden a ser más concisas; ambos subconjuntos comparten una fertilidad casi idéntica "
     "(~1,61), al ser una propiedad del idioma.")
tabla("Corpus completo frente al subconjunto de español nativo (experimental)",
      ["Conjunto", "Prompts", "Palabras (μ)", "Caracteres (μ)", "Tokens GPT-4 (μ)", "Fertilidad"],
      [["Corpus completo", "13.511", "25,2", "150,9", "40,3", "1,610"],
       ["Subconjunto nativo", "9.700", "29,1", "173,2", "46,6", "1,608"]],
      widths=[4.5, 2.2, 2.6, 2.8, 3, 2.3])
body("Del análisis se extraen cuatro hallazgos. Primero, la fertilidad media de 1,61 tokens por "
     "palabra (Figura 6) confirma empíricamente la ineficiencia de la tokenización del español y fija "
     "el objetivo del pipeline, que aspira a acercarla al rango del inglés (~1,1–1,3 tokens por "
     "palabra). Segundo, la eficiencia del tokenizador varía de forma notable entre modelos "
     "(Figura 7): o200k (GPT-4o) es el más eficiente con el español (1,37 tokens por palabra), "
     "mientras que cl100k (GPT-4) y el tokenizador de qwen2.5, el modelo de referencia empleado en "
     "el experimento, lo penalizan más (1,60 y 1,61, un 14-17 % por encima); todos quedan lejos del "
     "inglés. Esto evidencia que la mera elección de modelo ya mueve el coste y anticipa el "
     "comportamiento del modelo usado en los capítulos siguientes. Tercero, los prompts nativos casi "
     "duplican en tokens a los traducidos, lo que refuerza la decisión de basar el experimento en los "
     "nativos. Cuarto, el análisis multivariante (Figura 8) revela que la fertilidad es prácticamente "
     "independiente de la longitud del prompt (es una propiedad intrínseca del idioma), mientras que "
     "la riqueza léxica sí crece con ella.")
figura(f"{FIG}/02_fertilidad_tarea.png", "Fertilidad media por tipo de tarea.", width=13)
figura(f"{FIG}/09_tokenizadores.png", "Fertilidad (tokens por palabra) del español según el tokenizador, "
       "incluido el de qwen2.5 empleado en el experimento. La línea discontinua marca la referencia "
       "aproximada del inglés.", width=13)
figura(f"{FIG}/08_correlaciones.png", "Matriz de correlación entre variables numéricas (izquierda) y relación "
       "palabras-tokens coloreada por fertilidad (derecha).", width=15)
body("Dos análisis adicionales completan la caracterización. Primero, la curva de Pareto del coste "
     "(Figura 9) muestra que el gasto está muy concentrado: el 20 % de las consultas más largas "
     "acumula el 58 % de los tokens, de modo que el ahorro potencial se concentra en una minoría de "
     "prompts. Segundo, el mapa de calor de tarea por fuente (Figura 10) confirma que ninguna tarea "
     "depende de una sola fuente, lo que evita sesgos de procedencia en el corpus.")
figura(f"{FIG}/19_pareto_coste.png", "Curva de Pareto del coste: el 20 % de las consultas concentra el "
       "58 % de los tokens.", width=13)
figura(f"{FIG}/20_heatmap_tarea_fuente.png", "Distribución de consultas por tarea y fuente.", width=13)
body("Toda esta exploración se materializó, además, en un cuadro de mando interactivo desarrollado "
     "con Streamlit, organizado en cinco pestañas (composición del corpus, análisis de tokens, "
     "transformaciones antes/después, calidad lingüística y un explorador del corpus). Este panel "
     "constituye la capa de visualización exigida en el pilar y permite inspeccionar de forma "
     "dinámica todas las métricas anteriores, así como localizar las consultas más costosas o "
     "ineficientes del corpus.")

h2("3.2.8  Incidencias y aprendizajes metodológicos")
body("El desarrollo de este pilar dejó varios aprendizajes que conviene explicitar por su valor para "
     "la reproducibilidad y la fiabilidad del corpus. Primero, los datos nativos y traducidos no son "
     "intercambiables en un estudio sobre traducción, y mezclarlos sesga el resultado; de ahí el "
     "rebalanceo. Segundo, conviene verificar toda sospecha antes de actuar: la falsa alarma de "
     "codificación demostró que «corregir» un problema inexistente habría dañado datos íntegros. "
     "Tercero, una métrica de calidad como el porcentaje de prompts sin clasificar no debe "
     "optimizarse a ciegas: bajar el umbral para mejorarla habría generado etiquetas falsas, por lo "
     "que se priorizó la veracidad del metadato. Cuarto, la revisión sistemática previa al análisis "
     "permitió detectar y subsanar a tiempo un campo que se había quedado sin calcular (los tokens de "
     "entrada al traductor). Estas incidencias, lejos de ser anecdóticas, forman parte del proceso de "
     "ingeniería del dato y sustentan la confianza en el corpus resultante.")

# ════════════════════════ REFERENCIAS ═══════════════════════════════════
doc.add_page_break()
h1("Referencias bibliográficas")
refs = [
 "Ahia, O., Kumar, S., Gonen, H., Kasai, J., Mortensen, D. R., Smith, N. A., & Tsvetkov, Y. (2023). Do all languages cost the same? Tokenization in the era of commercial language models. En Proceedings of EMNLP 2023 (pp. 9904–9923). ACL.",
 "Costa-jussà, M. R., Cross, J., Çelebi, O., Elbayad, M., Heafield, K., Heffernan, K., et al. (2022). No language left behind: Scaling human-centered machine translation. arXiv:2207.04672.",
 "Guiraud, P. (1960). Problèmes et méthodes de la statistique linguistique. Presses Universitaires de France.",
 "Honnibal, M., & Montani, I. (2017). spaCy 2: Natural language understanding with Bloom embeddings, convolutional neural networks and incremental parsing.",
 "Köpf, A., Kilcher, S., von Rütte, D., Anagnostidis, S., Tam, Z.-R., Stevens, K., et al. (2023). OpenAssistant conversations, Democratizing large language model alignment. En NeurIPS 2023 Datasets and Benchmarks.",
 "OpenAI. (2022). tiktoken [Software]. GitHub. https://github.com/openai/tiktoken",
 "Petrov, A., La Malfa, E., Torr, P. H. S., & Bibi, A. (2023). Language model tokenizers introduce unfairness between languages. En NeurIPS 2023.",
 "Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using Siamese BERT-networks. En Proceedings of EMNLP-IJCNLP 2019 (pp. 3982–3992). ACL.",
 "Reglamento (UE) 2024/1689 del Parlamento Europeo y del Consejo, de 13 de junio de 2024, por el que se establecen normas armonizadas en materia de inteligencia artificial. Diario Oficial de la Unión Europea, L 1689.",
 "Singh, S., Vargus, F., Dsouza, D., Karlsson, B. F., Mahendiran, A., Ko, W.-Y., et al. (2024). Aya dataset: An open-access collection for multilingual instruction tuning. arXiv:2402.06619.",
 "Speer, R. (2019). ftfy [Software]. Zenodo. https://doi.org/10.5281/zenodo.2591652",
 "Taori, R., Gulrajani, I., Zhang, T., Dubois, Y., Li, X., Guestrin, C., Liang, P., & Hashimoto, T. B. (2023). Stanford Alpaca: An instruction-following LLaMA model. GitHub.",
]
for r in refs:
    p = doc.add_paragraph(r)
    p.paragraph_format.first_line_indent = Cm(-1)
    p.paragraph_format.left_indent = Cm(1)
    p.paragraph_format.space_after = Pt(6)

os.makedirs("memoria", exist_ok=True)
doc.save(OUT)
print("Guardado:", OUT)
print(f"Figuras incrustadas: {_fig['n']} · Tablas: {_tab['n']}")
