# -*- coding: utf-8 -*-
"""
Ensambla la sección 3.3 ANÁLISIS DEL DATO de la memoria del TFG en formato UFV
(Times New Roman 12, interlineado 1,5, márgenes 3/2,5, pies de figura/tabla, APA 7).
Contenido desde el vault (bitácora Pilar 2) y figuras de D:/TFG/figuras.
Ejecutar: python memoria/build_analisis.py
"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FIG = "figuras"
OUT = "memoria/TFG_3.3_Analisis_del_dato.docx"
doc = Document()

sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.top_margin = sec.bottom_margin = Cm(2.5)
sec.left_margin, sec.right_margin = Cm(3.0), Cm(2.5)
normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"; normal.font.size = Pt(12)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
pf = normal.paragraph_format
pf.line_spacing = 1.5; pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; pf.space_after = Pt(6)
for h, sz in [("Heading 1", 14), ("Heading 2", 13), ("Heading 3", 12)]:
    st = doc.styles[h]; st.font.name = "Times New Roman"; st.font.size = Pt(sz)
    st.font.bold = True; st.font.color.rgb = RGBColor(0, 0, 0)

_fig = {"n": 0}; _tab = {"n": 0}
def body(text, indent=True):
    p = doc.add_paragraph(text)
    if indent: p.paragraph_format.first_line_indent = Cm(1)
    return p
def h1(t): return doc.add_heading(t, level=1)
def h2(t): return doc.add_heading(t, level=2)
def figura(path, caption, width=14):
    if not os.path.exists(path):
        body(f"[FALTA FIGURA: {path}]"); return
    _fig["n"] += 1
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(path, width=Cm(width))
    cap = doc.add_paragraph(); cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(f"Figura {_fig['n']}. {caption}"); r.font.size = Pt(10); r.italic = True
    cap.paragraph_format.space_after = Pt(10)
def _set_cell(cell, text, bold=False, align="left"):
    cell.text = ""; p = cell.paragraphs[0]
    p.alignment = {"left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER}[align]
    p.paragraph_format.line_spacing = 1.0; p.paragraph_format.space_after = Pt(2); p.paragraph_format.space_before = Pt(2)
    r = p.add_run(str(text)); r.font.name = "Times New Roman"; r.font.size = Pt(10); r.bold = bold
def _hb(cell, edge, sz=8):
    tcPr = cell._tc.get_or_add_tcPr(); tb = tcPr.find(qn("w:tcBorders"))
    if tb is None: tb = OxmlElement("w:tcBorders"); tcPr.append(tb)
    e = OxmlElement(f"w:{edge}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(sz))
    e.set(qn("w:space"), "0"); e.set(qn("w:color"), "000000"); tb.append(e)
def tabla(caption, headers, rows, widths=None):
    _tab["n"] += 1
    cap = doc.add_paragraph(); cap.paragraph_format.space_before = Pt(6)
    r = cap.add_run(f"Tabla {_tab['n']}. {caption}"); r.bold = True; r.font.size = Pt(10)
    t = doc.add_table(rows=1, cols=len(headers)); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, htx in enumerate(headers):
        _set_cell(t.rows[0].cells[j], htx, bold=True, align="center")
        _hb(t.rows[0].cells[j], "top"); _hb(t.rows[0].cells[j], "bottom")
    for row in rows:
        cells = t.add_row().cells
        for j, val in enumerate(row):
            _set_cell(cells[j], val, align="left" if j == 0 else "center")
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
doc.add_page_break()
footer_pagenum()

# ════════════════════════ 3.3 ANÁLISIS DEL DATO ════════════════════════
h1("3.3  Análisis del dato")
body("Sobre el corpus construido en la fase de ingeniería del dato se ejecuta un programa "
     "experimental que evalúa, de forma técnica y empírica, el pipeline de preprocesamiento "
     "propuesto (traducción al inglés y compresión semántica). Este capítulo describe el diseño "
     "factorial, los módulos de procesamiento del lenguaje, el router adaptativo, el experimento con "
     "un modelo de lenguaje real para medir coste y calidad, y los modelos de aprendizaje automático "
     "(supervisado y no supervisado) que caracterizan el comportamiento del sistema. Todas las "
     "operaciones se ejecutan sobre la base de datos PostgreSQL.")

h2("3.3.1  Diseño experimental")
body("Para aislar el efecto de cada técnica se adoptó un diseño factorial 2×2, generando cuatro "
     "representaciones de cada prompt (Tabla 1), unidas por identificador en la base de datos. El "
     "corpus completo tiene 13.511 prompts; de ellos, 9.700 son de español nativo y 3.811 son "
     "traducciones del inglés (Alpaca-ES). El experimento se ejecuta únicamente sobre los 9.700 "
     "nativos: traducir al inglés un texto que ya es traducción del inglés (translationese) daría un "
     "ahorro artificialmente alto, por lo que los 3.811 traducidos se reservan como material "
     "auxiliar. Los 9.700 nativos son, por tanto, la base experimental de todo este capítulo.")
tabla("Brazos del diseño factorial 2×2",
      ["Brazo", "Transformación", "Herramienta"],
      [["A (baseline)", "Prompt en español original", "Ninguna"],
       ["B (traducción)", "Español a inglés", "NLLB-200"],
       ["C (compresión)", "Español comprimido", "LLMLingua-2"],
       ["D (pipeline)", "Español a inglés, comprimido", "NLLB-200 + LLMLingua-2"]],
      widths=[3.5, 6.5, 5])

h2("3.3.2  Procesamiento del lenguaje (text mining)")
body("El módulo de traducción emplea NLLB-200-distilled-600M (Costa-jussà et al., 2022), un modelo "
     "multilingüe abierto, ejecutado en local sobre GPU mediante CUDA. Sobre los 9.700 prompts logra "
     "un ahorro de entrada del 41,6 % (tokenizador cl100k) con una fidelidad semántica de 0,91 "
     "(mediana). Esa fidelidad se mide como la similitud del coseno entre los vectores de embedding "
     "(representaciones numéricas del significado) de los dos textos, en una escala de 0 a 1 en la que "
     "un valor próximo a 1 indica un significado casi idéntico. Durante el desarrollo se "
     "detectó una incidencia sistemática: NLLB copiaba sin traducir los prompts que comienzan por los "
     "signos de apertura «¿» o «¡» (presentes en el 53 % del corpus), un fallo del tokenizador "
     "SentencePiece ante caracteres exclusivos del español. Se resolvió normalizando esos signos "
     "únicamente en la entrada al traductor (el texto almacenado no se altera), lo que requirió "
     "re-traducir el corpus y elevó las traducciones válidas del 89,0 % al 90,8 %.")
body("El módulo de compresión emplea LLMLingua-2 (Pan et al., 2024), que estima la importancia de "
     "cada token con un clasificador y elimina los menos informativos. Se fijó una tasa objetivo de "
     "0,67 (se conservan en torno a dos tercios de los tokens) y un umbral de 30 tokens, por debajo "
     "del cual los prompts no se comprimen al no tener apenas redundancia que eliminar; con estos "
     "parámetros preserva una fidelidad muy alta (0,945 sobre español). Un hallazgo relevante es que "
     "los módulos no son aditivos: comprimir "
     "sobre el español original rinde más (−21,7 %) que comprimir sobre el texto ya traducido "
     "(−17,3 %), porque la traducción consume parte del margen de compresión. La Figura 1 y la "
     "Tabla 2 resumen el ahorro de entrada por brazo y tokenizador.")
figura(f"{FIG}/12_ahorro_2x2.png", "Ahorro de tokens de entrada por estrategia (B/C/D) y tokenizador.", width=13)
tabla("Resultado de los módulos: ahorro de entrada y fidelidad",
      ["Módulo", "Ahorro de entrada (cl100k)", "Fidelidad"],
      [["Traducción (B)", "41,6 %", "0,91"],
       ["Compresión sobre ES (C)", "21,7 %", "0,945"],
       ["Compresión sobre EN (en D)", "17,3 %", "0,935"],
       ["Pipeline completo (D)", "51,7 %", "n/a"]],
      widths=[6, 5, 4])

h2("3.3.3  Router adaptativo en cascada")
body("La idea central del trabajo no es aplicar el pipeline a ciegas, sino decidir por prompt qué "
     "transformaciones conviene aplicar. El router opera en cascada: traduce el prompt y, si la "
     "traducción rompe el significado (fidelidad por debajo de un umbral), lo deja en español; "
     "después intenta comprimir y, si la compresión rompe el significado, lo deja sin comprimir. Este "
     "mecanismo de fallback garantiza cero prompts degradados, lo que permite ser agresivo en el "
     "ahorro sin riesgo para la respuesta final. La Figura 2 muestra el reparto de los cuatro estados "
     "finales resultantes.")
figura(f"{FIG}/14_router_distribucion.png", "Distribución de los estados finales del router en cascada.", width=12)
body("La elección del umbral de fidelidad es un compromiso entre ahorro y calidad. La Figura 3 "
     "muestra el barrido del umbral: cuanto más exigente, mayor fidelidad media pero menor ahorro. La "
     "curva presenta una rodilla en torno a 0,75-0,80, a partir de la cual exigir más fidelidad "
     "sacrifica ahorro de forma acelerada. Se fijó un umbral conservador de 0,80, que rinde un ahorro "
     "de entrada del 37,1 % con una fidelidad media de 0,93 y, por construcción, ningún prompt roto.")
figura(f"{FIG}/15_router_sensibilidad.png", "Sensibilidad del router al umbral: compromiso entre ahorro de "
       "entrada y fidelidad media.", width=13)

h2("3.3.4  Experimento con un modelo de lenguaje real")
body("Para medir coste y calidad reales se ejecutó cada uno de los cuatro brazos sobre una muestra "
     "estratificada de 1.000 prompts (4.000 generaciones, sin errores). Durante el desarrollo, el "
     "nivel gratuito de la API de Gemini quedó bloqueado para la cuenta, por lo que se empleó un "
     "modelo de lenguaje local, qwen2.5:3b mediante Ollama, gratuito y reproducible. El coste "
     "económico se calcula re-tokenizando las respuestas con los tokenizadores comerciales, de modo "
     "que las conclusiones de coste no dependen del modelo concreto empleado para generar.")
body("Conviene separar el ahorro de entrada del de salida. El ahorro de ENTRADA es exacto para "
     "cualquier modelo de destino: como el texto del prompt lo controlamos, basta tokenizarlo con el "
     "tokenizador real de cada modelo. El pipeline completo reduce la entrada un 51,7 % con cl100k "
     "(GPT-4), un 45,5 % con o200k (GPT-4o) y un 30 % con el tokenizador de qwen. La salida, en "
     "cambio, la genera el modelo y no la controlamos.")
body("Con el modelo que realmente se ejecutó (qwen2.5:3b), donde se midieron tanto la entrada como "
     "la salida, el pipeline produce un ahorro TOTAL del 10,4 % (Figura 4): la entrada cae un 30 % y "
     "la salida un 6 %, porque qwen tokeniza el español de forma ineficiente y traducir y comprimir "
     "ahorran en ambos lados. Es un resultado medido de extremo a extremo, no una estimación: con un "
     "modelo de tokenizador ineficiente, el pipeline sí reduce el coste total.")
figura(f"{FIG}/18_qwen_endtoend.png", "Ahorro real con el modelo ejecutado (qwen2.5): entrada, salida y "
       "total del pipeline completo, medido de extremo a extremo.", width=11)
body("Para los modelos comerciales no es posible afirmar el ahorro de SALIDA, ni, por tanto, el "
     "total, a partir de este experimento. La salida supone en torno al 88 % de la factura y "
     "dependería de las respuestas que generara cada modelo, distintas de las de qwen en contenido y "
     "longitud; reutilizar las respuestas de qwen como sustituto no sería válido, porque otro modelo "
     "respondería de otra forma. Medir el ahorro total en GPT-4 o GPT-4o exigiría ejecutar esos "
     "modelos, lo que queda fuera del alcance. En consecuencia, para los comerciales se reporta el "
     "ahorro de entrada (exacto y notable) y el de salida queda como medición pendiente; el análisis "
     "económico (sección 3.4) trabaja explícitamente con esta distinción.")
body("La calidad de la respuesta se evaluó por similitud de embeddings frente a la respuesta del "
     "brazo A. Esta medida exige un control, porque el propio modelo no es determinista: el suelo de "
     "ruido (la similitud entre dos generaciones del mismo prompt) es 0,825, y marca el techo "
     "alcanzable. Para las rutas con traducción se añade un segundo control: pasar la respuesta de A "
     "por un circuito de ida y vuelta (español a inglés y de nuevo a español) con NLLB da 0,872, lo que aísla el "
     "artefacto de la retro-traducción. Los resultados (Figura 5, Tabla 3) son concluyentes: la "
     "compresión preserva la calidad (0,812, en el suelo de ruido), mientras que la traducción la "
     "degrada de forma real (0,714, claramente por debajo de su propio control de 0,872).")
figura(f"{FIG}/13_calidad_ruido.png", "Calidad de la respuesta frente al suelo de ruido y al control "
       "round-trip de traducción.", width=12)
tabla("Calidad de respuesta por brazo (similitud frente a A)",
      ["Brazo", "Fidelidad", "Lectura"],
      [["Suelo de ruido (A vs A')", "0,825", "techo alcanzable"],
       ["C (compresión)", "0,812", "preserva"],
       ["B (traducción)", "0,714", "degrada"],
       ["D (pipeline)", "0,713", "degrada"]],
      widths=[6, 3.5, 5])
body("Estas diferencias son estadísticamente robustas. Con intervalos de confianza al 95 % que no se "
     "solapan, la compresión (0,812; IC [0,806–0,819]) no difiere de forma significativa del suelo de "
     "ruido (prueba t de Welch, t = −1,34), por lo que se concluye que preserva la respuesta; la "
     "traducción (0,714; IC [0,703–0,724]), en cambio, queda muy por debajo (t = −11,0; p ≪ 0,001), y "
     "la diferencia entre compresión y traducción es amplia (t = 15,6). El contraste estadístico "
     "confirma, por tanto, la conclusión central de calidad y no la deja en una mera observación.")

h2("3.3.5  Modelos predictivos (aprendizaje supervisado)")
body("Una pregunta natural es si se puede predecir, sin ejecutar el LLM, qué prompts son «seguros» "
     "para el pipeline (es decir, mantienen una fidelidad ≥ 0,80). Se planteó como un problema de "
     "clasificación binaria y se abordó con dos familias de modelos, regresión logística y gradient "
     "boosting sobre árboles (LightGBM; Ke et al., 2017), y dos representaciones del prompt: "
     "variables de superficie (fertilidad, complejidad, riqueza léxica, longitud y tarea) y "
     "embeddings semánticos de 384 dimensiones. La evaluación se realizó con validación cruzada de "
     "cinco particiones y cuatro métricas: AUC, F1, precisión y recall (Tabla 4).")
tabla("Métricas de los modelos supervisados (validación cruzada k=5)",
      ["Objetivo / features", "Modelo", "AUC", "F1", "Precisión", "Recall"],
      [["Comprimir / superficie", "LightGBM", "0,60", "0,70", "0,68", "0,72"],
       ["Comprimir / embeddings", "LightGBM", "0,61", "0,73", "0,66", "0,82"],
       ["Traducir / superficie", "Reg. logística", "0,59", "0,49", "0,40", "0,62"],
       ["Traducir / embeddings", "LightGBM", "0,64", "0,38", "0,55", "0,30"]],
      widths=[5.5, 3, 2, 2, 2.3, 2])
body("Los resultados son consistentes: el AUC se mantiene en torno a 0,60 en todas las "
     "configuraciones, apenas por encima del azar (0,5) y lejos del umbral de utilidad (0,7), y los "
     "embeddings apenas mejoran a las variables de superficie (Figura 6). El hallazgo es relevante: "
     "la seguridad del pipeline no es predecible a priori a partir de las características del prompt, "
     "porque depende en gran medida del no-determinismo del propio modelo de lenguaje. Esto tiene una "
     "consecuencia de diseño directa: no compensa construir un router predictivo complejo, sino "
     "aplicar una política conservadora de prueba-y-verificación con fallback, que es justamente el "
     "router de la sección 3.3.3.")
figura(f"{FIG}/16_ml_auc.png", "AUC de los modelos supervisados: la seguridad del pipeline apenas es "
       "predecible (AUC≈0,6).", width=12)

h2("3.3.6  Modelo no supervisado")
body("Para caracterizar la estructura del corpus se aplicó un análisis no supervisado sobre los "
     "embeddings: agrupamiento con k-means y con HDBSCAN, y reducción de dimensionalidad con UMAP "
     "(McInnes et al., 2018) para su visualización. El coeficiente de silueta de k-means es muy bajo "
     "(0,031) y HDBSCAN no identifica ningún grupo (clasifica el 100 % como ruido): el corpus se "
     "comporta como un continuo semántico, sin clusters bien definidos (Figura 7). La fidelidad de "
     "compresión es además bastante uniforme entre los grupos explorados (0,76-0,85), con una señal "
     "débil (los prompts de generación se comprimen algo peor que los de extracción). Este resultado "
     "es coherente con el del análisis supervisado: si el corpus no tiene segmentos nítidos, difícil "
     "será predecir el comportamiento del pipeline a partir de la posición de un prompt en ese "
     "espacio.")
figura(f"{FIG}/06_umap_clusters.png", "Proyección UMAP de los embeddings del corpus; el corpus forma un "
       "continuo sin clusters definidos.", width=12)

h2("3.3.7  Conclusiones técnicas")
body("Del análisis del dato se extraen cinco conclusiones. Primera, la compresión es la palanca "
     "segura: ahorra entrada sin degradar la respuesta. Segunda, la traducción es un mal compromiso "
     "en modelos de tokenizador eficiente con cargas conversacionales: degrada la calidad y su "
     "ahorro de salida no está garantizado. Tercera, el ahorro de entrada es exacto y notable "
     "(−45 a −52 % según el tokenizador) y, con el modelo ejecutado (qwen), el ahorro total medido "
     "es de ~10 %; en modelos comerciales el ahorro de salida queda pendiente de medir (requeriría "
     "ejecutarlos) y el resultado dependerá de su tokenizador y del tipo de carga, brillando en "
     "cargas con entrada dominante. Cuarta, la seguridad del pipeline no es predecible a priori, los análisis "
     "supervisado y no supervisado convergen en ello, por lo que la solución desplegable es una "
     "política conservadora con fallback, no un router basado en aprendizaje automático. Quinta, en "
     "el plano metodológico, el valor del trabajo reside en haber diseccionado una idea plausible con "
     "rigor, coste real entrada+salida, calidad con control del ruido y de la retro-traducción, "
     "aprendizaje supervisado en dos iteraciones y no supervisado, y en haber alcanzado una "
     "conclusión honesta y cuantificada, más útil que un «ahorro X %» que no resistiría el análisis "
     "completo.")
body("Como limitaciones, la salida se midió con un modelo local (qwen2.5:3b), que es verboso en "
     "inglés y constituye un escenario conservador; la muestra del experimento es de 1.000 prompts; "
     "y el umbral de fidelidad de 0,80 está ligado al modelo de embeddings empleado. Estas "
     "limitaciones se asumen explícitamente y se discuten en las conclusiones generales.")

# ── Referencias ──
doc.add_page_break()
h1("Referencias bibliográficas")
refs = [
 "Ahia, O., Kumar, S., Gonen, H., Kasai, J., Mortensen, D. R., Smith, N. A., & Tsvetkov, Y. (2023). Do all languages cost the same? Tokenization in the era of commercial language models. En Proceedings of EMNLP 2023 (pp. 9904–9923). ACL.",
 "Costa-jussà, M. R., Cross, J., Çelebi, O., Elbayad, M., Heafield, K., Heffernan, K., et al. (2022). No language left behind: Scaling human-centered machine translation. arXiv:2207.04672.",
 "Jiang, H., Wu, Q., Lin, C. Y., Yang, Y., & Qiu, L. (2023). LLMLingua: Compressing prompts for accelerated inference of large language models. En Proceedings of EMNLP 2023 (pp. 13358–13376). ACL.",
 "Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., & Liu, T.-Y. (2017). LightGBM: A highly efficient gradient boosting decision tree. En Advances in Neural Information Processing Systems (Vol. 30, pp. 3146–3154).",
 "McInnes, L., Healy, J., & Melville, J. (2018). UMAP: Uniform manifold approximation and projection for dimension reduction. arXiv:1802.03426.",
 "Pan, Z., Wu, Q., Jiang, H., Xia, M., Luo, X., Zhang, J., et al. (2024). LLMLingua-2: Data distillation for efficient and faithful task-agnostic prompt compression. En Findings of the ACL 2024 (pp. 963–981). ACL.",
 "Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., et al. (2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, 12, 2825–2830.",
 "Petrov, A., La Malfa, E., Torr, P. H. S., & Bibi, A. (2023). Language model tokenizers introduce unfairness between languages. En NeurIPS 2023.",
 "Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using Siamese BERT-networks. En Proceedings of EMNLP-IJCNLP 2019 (pp. 3982–3992). ACL.",
]
for r in refs:
    p = doc.add_paragraph(r)
    p.paragraph_format.first_line_indent = Cm(-1); p.paragraph_format.left_indent = Cm(1)
    p.paragraph_format.space_after = Pt(6)

doc.save(OUT)
print("Guardado:", OUT)
print(f"Figuras: {_fig['n']} · Tablas: {_tab['n']}")
