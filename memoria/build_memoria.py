# -*- coding: utf-8 -*-
"""
Ensambla la MEMORIA COMPLETA del TFG en un único PDF (formato UFV) con ÍNDICES
ESTÁTICOS y números de página reales (dos pasadas: construir -> medir -> reconstruir).
Reutiliza el contenido exacto de los build_*.py renumerando figuras/tablas en continuo.
Ejecutar: python memoria/build_memoria.py
"""
import os, re, subprocess
import fitz
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FIG = "figuras"
DOCX = "memoria/TFG_Memoria_completa.docx"
PDF = "memoria/TFG_Memoria_completa.pdf"
SOFFICE = r"C:\Program Files\LibreOffice\program\soffice.exe"
S = {}

def reset():
    d = Document()
    sec = d.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    sec.top_margin = sec.bottom_margin = Cm(2.5); sec.left_margin, sec.right_margin = Cm(3.0), Cm(2.5)
    nm = d.styles["Normal"]; nm.font.name = "Times New Roman"; nm.font.size = Pt(12)
    nm.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    pf = nm.paragraph_format; pf.line_spacing = 1.5; pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; pf.space_after = Pt(6)
    for h, sz in [("Heading 1", 14), ("Heading 2", 13), ("Heading 3", 12)]:
        st = d.styles[h]; st.font.name = "Times New Roman"; st.font.size = Pt(sz); st.font.bold = True
        st.font.color.rgb = RGBColor(0, 0, 0)
    S["doc"] = d; S["fig"] = 0; S["tab"] = 0; S["ENTRIES"] = []; S["LOF"] = []; S["LOT"] = []

def body(t, indent=True):
    p = S["doc"].add_paragraph(t)
    if indent: p.paragraph_format.first_line_indent = Cm(1)
    return p
def h1(t): S["ENTRIES"].append((1, t)); return S["doc"].add_heading(t, level=1)
def h2(t): S["ENTRIES"].append((2, t)); return S["doc"].add_heading(t, level=2)
def h3(t): S["ENTRIES"].append((3, t)); return S["doc"].add_heading(t, level=3)
def hraw(t, lvl=1): return S["doc"].add_heading(t, level=lvl)
def bullet(t):
    p = S["doc"].add_paragraph("•  " + t)
    p.paragraph_format.left_indent = Cm(1); p.paragraph_format.first_line_indent = Cm(-0.5); p.paragraph_format.space_after = Pt(3)
    return p
def quote(t):
    p = S["doc"].add_paragraph(); p.paragraph_format.left_indent = Cm(1); p.paragraph_format.right_indent = Cm(1)
    p.add_run(t).italic = True
    return p
def figura(path, caption, width=14):
    if not os.path.exists(path): body(f"[FALTA FIGURA: {path}]"); return
    S["fig"] += 1; n = S["fig"]; S["LOF"].append((n, caption))
    p = S["doc"].add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(path, width=Cm(width))
    c = S["doc"].add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = c.add_run(f"Figura {n}. {caption}"); r.italic = True; r.font.size = Pt(10)
    c.paragraph_format.line_spacing = 1.0; c.paragraph_format.space_after = Pt(10)
def _sc(cell, text, bold=False, align="left"):
    cell.text = ""; p = cell.paragraphs[0]
    p.alignment = {"left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER, "right": WD_ALIGN_PARAGRAPH.RIGHT}[align]
    p.paragraph_format.line_spacing = 1.0; p.paragraph_format.space_after = Pt(2); p.paragraph_format.space_before = Pt(2)
    r = p.add_run(str(text)); r.font.name = "Times New Roman"; r.font.size = Pt(9.5); r.bold = bold
def _hb(cell, edge, sz=8):
    tcPr = cell._tc.get_or_add_tcPr(); tb = tcPr.find(qn("w:tcBorders"))
    if tb is None: tb = OxmlElement("w:tcBorders"); tcPr.append(tb)
    e = OxmlElement(f"w:{edge}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(sz))
    e.set(qn("w:space"), "0"); e.set(qn("w:color"), "000000"); tb.append(e)
def tabla(caption, headers, rows, widths=None):
    S["tab"] += 1; n = S["tab"]; S["LOT"].append((n, caption)); doc = S["doc"]
    cap = doc.add_paragraph(); cap.paragraph_format.space_before = Pt(6)
    r = cap.add_run(f"Tabla {n}. {caption}"); r.bold = True; r.font.size = Pt(10)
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

def idx_line(text, page, level=1):
    p = S["doc"].add_paragraph()
    p.paragraph_format.left_indent = Cm(0.6 * (level - 1))
    p.paragraph_format.tab_stops.add_tab_stop(Cm(15.0), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    rr = p.add_run(text + "\t" + str(page)); rr.font.size = Pt(11)
    if level == 1: rr.bold = True
    p.paragraph_format.line_spacing = 1.0; p.paragraph_format.space_after = Pt(3)

def extract(path):
    s = open(path, encoding="utf-8").read()
    a = s.index('h1("'); b = s.index('h1("Referencias')
    return s[a:b].rsplit("doc.add_page_break()", 1)[0]

def run_section(path):
    fo, to = S["fig"], S["tab"]
    content = extract(path)
    content = re.sub(r"Figura (\d+)", lambda m: f"Figura {int(m.group(1))+fo}", content)
    content = re.sub(r"Tabla (\d+)", lambda m: f"Tabla {int(m.group(1))+to}", content)
    exec(content, globals())

def portada():
    d = S["doc"]
    for _ in range(3): d.add_paragraph()
    p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("UNIVERSIDAD FRANCISCO DE VITORIA"); r.bold = True; r.font.size = Pt(13)
    for _h, _it in [("Facultad de Derecho, Empresa y Gobierno", False), ("Grado en Business Analytics", False), ("Trabajo Fin de Grado", True)]:
        hp = d.add_paragraph(); hp.alignment = WD_ALIGN_PARAGRAPH.CENTER; hr = hp.add_run(_h); hr.italic = _it
    for _ in range(2): d.add_paragraph()
    for txt in ["REDUCCIÓN DE COSTES OPERATIVOS EN SISTEMAS BASADOS EN MODELOS DE LENGUAJE A GRAN ESCALA MEDIANTE TRADUCCIÓN AUTOMÁTICA AL INGLÉS Y COMPRESIÓN SEMÁNTICA DE PROMPTS",
                "REDUCING OPERATIONAL COSTS IN LLM-BASED SYSTEMS THROUGH AUTOMATIC TRANSLATION INTO ENGLISH AND SEMANTIC PROMPT COMPRESSION"]:
        p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(txt); r.bold = True; r.font.size = Pt(14); r.font.name = "Times New Roman"
        if txt.startswith("REDUCING"): r.italic = True; r.font.size = Pt(12)
    sp = d.add_paragraph(); sp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sp.add_run("Un análisis de viabilidad técnica y de negocio").italic = True
    for _ in range(3): d.add_paragraph()
    for _d in ["Alumno: Álvaro Santamarina Almodóbar", "Email: 9205351@alumnos.ufv.es", "Tutor: [Por asignar]", "Curso académico 2025-2026"]:
        dp = d.add_paragraph(); dp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        dr = dp.add_run(_d); dr.bold = True; dp.paragraph_format.space_after = Pt(2)
    for _ in range(2): d.add_paragraph()
    mp = d.add_paragraph(); mp.alignment = WD_ALIGN_PARAGRAPH.CENTER; mp.add_run("Madrid, junio de 2026")

def resumen():
    d = S["doc"]
    hraw("Resumen")
    body("Los modelos de lenguaje a gran escala (LLM) facturan por token procesado, lo que convierte el "
         "coste por consulta en una variable de negocio crítica. Dos asimetrías documentadas permiten "
         "reducir ese coste: la sobrerrepresentación del inglés en los tokenizadores comerciales y la "
         "verbosidad de los prompts de producción. Este trabajo evalúa, desde los tres pilares del Grado "
         "en Business Analytics, la viabilidad técnica y económica de un pipeline de preprocesamiento que "
         "combina traducción automática español-inglés y compresión semántica antes de la llamada al LLM. "
         "Se construyó un corpus reproducible de 13.511 prompts en español, se implementaron los módulos "
         "con tecnologías abiertas (NLLB y LLMLingua-2) y un router adaptativo con fallback, se midieron "
         "coste y calidad con un modelo local de referencia y se compararon modelos de aprendizaje "
         "automático. El resultado es un marco de decisión accionable: el preproceso reduce el coste de "
         "entrada de forma exacta, pero su efecto sobre la factura total depende del tipo de carga y del "
         "modelo de destino, y la elección de modelo es la palanca de coste dominante.")
    p = d.add_paragraph(); p.add_run("Palabras clave: ").bold = True
    p.add_run("modelos de lenguaje a gran escala; compresión de prompts; traducción automática; tokenización; análisis de coste; Business Analytics.")
    hraw("Abstract")
    body("Large Language Models (LLMs) are priced per processed token, turning per-query cost into a "
         "critical business variable. Two well-documented asymmetries enable cost reductions: the "
         "over-representation of English in commercial tokenizers and the verbosity of production prompts. "
         "This work assesses, across the three pillars of the Business Analytics degree, the technical and "
         "economic feasibility of a preprocessing pipeline combining Spanish-English machine translation "
         "and semantic compression prior to the LLM call. A reproducible corpus of 13,511 Spanish prompts "
         "was built, the modules were implemented with open technologies (NLLB and LLMLingua-2) together "
         "with an adaptive router with fallback, cost and quality were measured with a local reference "
         "model, and machine-learning models were compared. The outcome is an actionable decision "
         "framework: preprocessing reduces input cost exactly, but its effect on the total bill depends on "
         "the workload and the target model, and model choice is the dominant cost lever.")
    p = d.add_paragraph(); p.add_run("Key words: ").bold = True
    p.add_run("large language models; prompt compression; machine translation; tokenization; cost analysis; Business Analytics.")
    d.add_page_break()

def indices(entries, lof, lot, pages):
    d = S["doc"]
    hraw("Índice")
    for lvl, txt in entries:
        idx_line(txt, pages.get(("H", txt), ""), lvl)
    d.add_page_break()
    hraw("Índice de figuras")
    for n, desc in lof:
        idx_line(f"Figura {n}. {desc}", pages.get(("F", n), ""), 1)
    d.add_paragraph()
    hraw("Índice de tablas")
    for n, desc in lot:
        idx_line(f"Tabla {n}. {desc}", pages.get(("T", n), ""), 1)
    d.add_page_break()

def conclusiones():
    h1("4.  Conclusiones generales del trabajo")
    h2("4.1  Síntesis de hallazgos")
    body("El preprocesamiento reduce el coste de entrada de forma exacta y notable (entre un 45 % y un "
         "52 % según el tokenizador). Con el modelo de lenguaje que se ejecutó realmente (qwen2.5:3b), "
         "donde se midió también la salida, el ahorro total fue del 10 %; para los modelos comerciales el "
         "ahorro de salida no puede afirmarse a partir de este experimento y queda como medición "
         "pendiente. De los dos módulos, la compresión es la palanca segura, pues recorta la entrada sin "
         "degradar la respuesta, mientras que la traducción degrada algo la calidad y su uso es "
         "condicional. Por encima de ambos, la mayor palanca de coste es la elección de modelo, con "
         "diferencias de hasta el 95 %.")
    body("La conclusión de negocio no es, por tanto, un porcentaje único de ahorro sino un marco de "
         "decisión: el método rinde cuando la entrada domina la factura (preguntas sobre texto, RAG, "
         "resumen de documentos) y/o con modelos de tokenizador ineficiente, y no compensa en un chatbot "
         "con un modelo moderno barato. El router con fallback aporta una garantía de calidad (cero "
         "prompts degradados) que permite desplegar la optimización sin riesgo. El principal valor del "
         "trabajo es haber diseccionado una idea plausible con rigor y honestidad, alcanzando una "
         "conclusión cuantificada y defendible en lugar de un titular de ahorro que no resistiría el "
         "análisis completo.")
    h2("4.2  Respuesta a la pregunta de investigación")
    body("Volviendo a la pregunta inicial, la evidencia indica que el pipeline reduce el coste operativo "
         "de forma condicionada: el ahorro de entrada es exacto y considerable, pero su traslado a la "
         "factura total depende del tipo de carga y del modelo de destino, y conlleva un coste de calidad "
         "cuando se traduce. La hipótesis del anteproyecto se cumple solo parcialmente y, además, corrige "
         "su dirección: no son las instrucciones cortas las más beneficiadas, como se preveía, sino las "
         "cargas de entrada larga.")
    h2("4.3  Problemas encontrados")
    body("El desarrollo dejó incidencias cuya resolución forma parte del rigor del trabajo y se detallan "
         "en cada capítulo: el rebalanceo del corpus para evitar el sesgo de translationese, la "
         "verificación de una falsa alarma de codificación antes de actuar, la normalización previa que "
         "resolvió un fallo del traductor con los signos de apertura del español, el cambio a un modelo "
         "local (Ollama) ante el bloqueo de la API gratuita, y la necesidad de introducir controles del "
         "ruido y de la retro-traducción para que las métricas de calidad fueran interpretables. El "
         "resultado negativo del aprendizaje automático (la calidad no es predecible a priori) se asumió "
         "como un hallazgo en sí mismo, que justifica la arquitectura conservadora adoptada.")
    h2("4.4  Aplicaciones y líneas futuras")
    body("El resultado más aplicable es un marco de decisión para responsables de adopción de IA "
         "generativa, especialmente útil en organizaciones con un volumen relevante de cargas de entrada "
         "dominante y contenido en español; el router con fallback ofrece, además, un patrón de "
         "despliegue con garantía de calidad. Como líneas futuras, la más inmediata es medir la salida de "
         "los modelos comerciales ejecutándolos directamente para cerrar el ahorro total exacto; en la "
         "misma dirección, incorporar los tokenizadores propios de Gemini y Claude, extender el estudio a "
         "otros pares de idioma, explorar una compresión adaptativa por tarea y ampliar la muestra "
         "experimental y el abanico de modelos de referencia.")

REFS = sorted(set([
 "Ahia, O., Kumar, S., Gonen, H., Kasai, J., Mortensen, D. R., Smith, N. A., & Tsvetkov, Y. (2023). Do all languages cost the same? Tokenization in the era of commercial language models. En Proceedings of EMNLP 2023 (pp. 9904–9923). ACL.",
 "Bender, E. M., Gebru, T., McMillan-Major, A., & Shmitchell, S. (2021). On the dangers of stochastic parrots: Can language models be too big? En Proceedings of FAccT 2021 (pp. 610–623). ACM.",
 "Bommasani, R., Hudson, D. A., Adeli, E., Altman, R., Arora, S., von Arx, S., et al. (2021). On the opportunities and risks of foundation models. arXiv:2108.07258.",
 "Brown, T. B., Mann, B., Ryder, N., Subbiah, M., Kaplan, J., Dhariwal, P., et al. (2020). Language models are few-shot learners. En NeurIPS (Vol. 33, pp. 1877–1901).",
 "Costa-jussà, M. R., Cross, J., Çelebi, O., Elbayad, M., Heafield, K., Heffernan, K., et al. (2022). No language left behind: Scaling human-centered machine translation. arXiv:2207.04672.",
 "Freitag, M., Foster, G., Grangier, D., Ratnakar, V., Tan, Q., & Macherey, W. (2021). Experts, errors, and context: A large-scale study of human evaluation for machine translation. TACL, 9, 1460–1474.",
 "Guiraud, P. (1960). Problèmes et méthodes de la statistique linguistique. Presses Universitaires de France.",
 "Honnibal, M., & Montani, I. (2017). spaCy 2: Natural language understanding with Bloom embeddings, convolutional neural networks and incremental parsing.",
 "Jiang, H., Wu, Q., Lin, C. Y., Yang, Y., & Qiu, L. (2023). LLMLingua: Compressing prompts for accelerated inference of large language models. En Proceedings of EMNLP 2023 (pp. 13358–13376). ACL.",
 "Jiang, H., Wu, Q., Luo, X., Li, D., Lin, C.-Y., Yang, Y., & Qiu, L. (2024). LongLLMLingua: Accelerating and enhancing LLMs in long context scenarios via prompt compression. En Proceedings of ACL 2024 (pp. 1658–1677). ACL.",
 "Kaplan, J., McCandlish, S., Henighan, T., Brown, T. B., Chess, B., Child, R., et al. (2020). Scaling laws for neural language models. arXiv:2001.08361.",
 "Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., & Liu, T.-Y. (2017). LightGBM: A highly efficient gradient boosting decision tree. En NeurIPS (Vol. 30, pp. 3146–3154).",
 "Köpf, A., Kilcher, S., von Rütte, D., Anagnostidis, S., Tam, Z.-R., Stevens, K., et al. (2023). OpenAssistant conversations: democratizing large language model alignment. En NeurIPS 2023 Datasets and Benchmarks.",
 "Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., et al. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. En NeurIPS (Vol. 33, pp. 9459–9474).",
 "Li, Y., Dong, B., Guerin, F., & Lin, C. (2023). Compressing context to enhance inference efficiency of large language models. En Proceedings of EMNLP 2023 (pp. 6342–6353). ACL.",
 "Liu, N. F., Lin, K., Hewitt, J., Paranjape, A., Bevilacqua, M., Petroni, F., & Liang, P. (2024). Lost in the middle: How language models use long contexts. TACL, 12, 157–173.",
 "Maslej, N., Fattorini, L., Perrault, R., et al. (2025). Artificial Intelligence Index Report 2025. Stanford Institute for Human-Centered Artificial Intelligence.",
 "McInnes, L., Healy, J., & Melville, J. (2018). UMAP: Uniform manifold approximation and projection for dimension reduction. arXiv:1802.03426.",
 "McKinsey & Company. (2023). The economic potential of generative AI: The next productivity frontier. McKinsey Global Institute.",
 "Mu, J., Li, X. L., & Goodman, N. (2023). Learning to compress prompts with gist tokens. En NeurIPS (Vol. 36).",
 "OpenAI. (2022). tiktoken [Software]. GitHub. https://github.com/openai/tiktoken",
 "Pan, Z., Wu, Q., Jiang, H., Xia, M., Luo, X., Zhang, J., et al. (2024). LLMLingua-2: Data distillation for efficient and faithful task-agnostic prompt compression. En Findings of the ACL 2024 (pp. 963–981). ACL.",
 "Patterson, D., Gonzalez, J., Le, Q., Liang, C., Munguia, L.-M., Rothchild, D., et al. (2021). Carbon emissions and large neural network training. arXiv:2104.10350.",
 "Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., et al. (2011). Scikit-learn: Machine learning in Python. JMLR, 12, 2825–2830.",
 "Petrov, A., La Malfa, E., Torr, P. H. S., & Bibi, A. (2023). Language model tokenizers introduce unfairness between languages. En NeurIPS 2023.",
 "Reglamento (UE) 2024/1689 del Parlamento Europeo y del Consejo, de 13 de junio de 2024, por el que se establecen normas armonizadas en materia de inteligencia artificial. DOUE, L 1689.",
 "Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using Siamese BERT-networks. En Proceedings of EMNLP-IJCNLP 2019 (pp. 3982–3992). ACL.",
 "Schick, T., Dwivedi-Yu, J., Dessì, R., Raileanu, R., Lomeli, M., Hambro, E., et al. (2023). Toolformer: Language models can teach themselves to use tools. En NeurIPS (Vol. 36).",
 "Sennrich, R., Haddow, B., & Birch, A. (2016). Neural machine translation of rare words with subword units. En Proceedings of ACL 2016 (pp. 1715–1725).",
 "Shi, F., Suzgun, M., Freitag, M., Wang, X., Srivats, S., Vosoughi, S., et al. (2023). Language models are multilingual chain-of-thought reasoners. En ICLR 2023.",
 "Singh, S., Vargus, F., Dsouza, D., Karlsson, B. F., Mahendiran, A., Ko, W.-Y., et al. (2024). Aya dataset: An open-access collection for multilingual instruction tuning. arXiv:2402.06619.",
 "Speer, R. (2019). ftfy [Software]. Zenodo. https://doi.org/10.5281/zenodo.2591652",
 "Taori, R., Gulrajani, I., Zhang, T., Dubois, Y., Li, X., Guestrin, C., Liang, P., & Hashimoto, T. B. (2023). Stanford Alpaca: An instruction-following LLaMA model. GitHub.",
 "Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., et al. (2017). Attention is all you need. En NeurIPS (Vol. 30, pp. 5998–6008).",
 "Wei, J., Wang, X., Schuurmans, D., Bosma, M., Ichter, B., Xia, F., et al. (2022). Chain-of-thought prompting elicits reasoning in large language models. En NeurIPS (Vol. 35, pp. 24824–24837).",
 "Zhao, W. X., Zhou, K., Li, J., Tang, T., Wang, X., Hou, Y., et al. (2023). A survey of large language models. arXiv:2303.18223.",
]))

def referencias():
    h1("5.  Referencias bibliográficas")
    for rr in REFS:
        p = S["doc"].add_paragraph(rr); p.paragraph_format.first_line_indent = Cm(-1)
        p.paragraph_format.left_indent = Cm(1); p.paragraph_format.space_after = Pt(6)

def anexo_credit():
    h1("Anexo I. Declaración de uso de inteligencia artificial (taxonomía CRediT)")
    body("De acuerdo con la normativa del TFG, que exige declarar y justificar el uso de herramientas de "
         "inteligencia artificial en cada parte del trabajo, se incluye esta declaración con criterio de "
         "transparencia total y manteniendo la autoría plena del alumno. La IA generativa se utilizó como "
         "copiloto bajo dirección del alumno: él decide, diseña, valida y asume la autoría, mientras la "
         "herramienta acelera la ejecución y la redacción; toda salida fue revisada y verificada, y el "
         "proceso es auditable al haber quedado registrado en un repositorio de conocimiento propio.")
    body("Conviene distinguir dos usos de la IA en este trabajo. Por un lado, la IA como objeto e "
         "instrumento del estudio (NLLB-200, LLMLingua-2, qwen2.5-3B y los modelos de embeddings), que es "
         "la metodología evaluada. Por otro, la IA generativa como herramienta de apoyo al alumno, que es "
         "lo que regula esta declaración y se detalla por fase en la tabla siguiente.")
    tabla("Uso de IA generativa por fase del trabajo",
          ["Fase", "Uso de IA generativa", "Justificación y supervisión"],
          [["Conceptualización y diseño", "Apoyo para discutir alternativas de diseño y viabilidad.", "Las decisiones de alcance, objetivos, hipótesis y arquitectura son del alumno."],
           ["Estado del arte", "Apoyo en búsqueda y resumen preliminar; no en la redacción final.", "Referencias verificadas en su fuente original e introducidas en APA 7ª."],
           ["Ingeniería del dato", "Asistencia en código (ETL, BD, enriquecimiento) y depuración.", "El alumno definió fuentes, esquema y criterios; revisó y validó los datos."],
           ["Análisis del dato", "Asistencia en código del pipeline, el experimento y el ML; apoyo en la interpretación.", "El alumno fijó el diseño, ejecutó los procesos y auditó las métricas."],
           ["Análisis de negocio", "Asistencia en el modelo de coste, las figuras y los borradores.", "El alumno fijó supuestos, validó cada cifra y decidió las conclusiones."],
           ["Gestión del conocimiento", "Mantenimiento asistido de un repositorio (Obsidian) con procesos y decisiones.", "Registro auditable que da trazabilidad y reproducibilidad."],
           ["Redacción de la memoria", "Apoyo en estructura, estilo y corrección.", "El contenido, los argumentos y las conclusiones son del alumno."]],
          widths=[3.6, 5.6, 5.6])
    body("A lo largo del trabajo se mantuvo un repositorio de conocimiento (Obsidian) que funcionó como "
         "segundo cerebro del proyecto, registrando de forma incremental procesos, decisiones y "
         "resultados con un registro fechado de cada operación. Esto aporta trazabilidad, "
         "reproducibilidad y transparencia sobre el propio uso de la IA. El alumno asume la autoría plena "
         "del trabajo y ha supervisado y verificado todas las salidas asistidas por inteligencia artificial.")

def body_section():
    d = S["doc"]
    bs = d.add_section(WD_SECTION.NEW_PAGE)
    bs.footer.is_linked_to_previous = False
    fp = bs.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fld = OxmlElement("w:fldSimple"); fld.set(qn("w:instr"), "PAGE"); fp._p.append(fld)
    pgnt = OxmlElement("w:pgNumType"); pgnt.set(qn("w:start"), "1"); bs._sectPr.append(pgnt)

def assemble(with_index, entries=None, lof=None, lot=None, pages=None):
    reset()
    portada()
    body_section()          # la numeración de páginas arranca aquí (Resumen = pág. 1)
    resumen()
    if with_index:
        indices(entries, lof, lot, pages or {})
    run_section("memoria/build_frontmatter.py")
    h1("3.  Trabajo técnico")
    h2("3.1  Herramientas empleadas")
    body("El desarrollo se apoyó en un conjunto de herramientas abiertas y reproducibles, resumidas en "
         "la tabla siguiente, elegidas por su madurez, su carácter local y gratuito y su integración con "
         "el ecosistema científico de Python.")
    tabla("Herramientas empleadas por ámbito",
          ["Ámbito", "Herramientas"],
          [["Lenguajes y BD", "Python 3.12, SQL, PostgreSQL 16, psycopg2"],
           ["Procesamiento del lenguaje", "transformers (NLLB-200), llmlingua (LLMLingua-2), Ollama (qwen2.5:3b), sentence-transformers, tiktoken, spaCy, ftfy, langdetect"],
           ["Aprendizaje automático", "scikit-learn, LightGBM, UMAP"],
           ["Visualización", "matplotlib, seaborn, Streamlit"],
           ["Cómputo y entorno", "GPU mediante CUDA, Git, Visual Studio Code"]],
          widths=[4.5, 11])
    run_section("memoria/build_ingenieria.py")
    run_section("memoria/build_analisis.py")
    run_section("memoria/build_negocio.py")
    conclusiones()
    d = S["doc"]; d.add_page_break(); referencias()
    d.add_page_break(); anexo_credit()
    return list(S["ENTRIES"]), list(S["LOF"]), list(S["LOT"])

def to_pdf():
    subprocess.run([SOFFICE, "--headless", "--convert-to", "pdf", "--outdir", "memoria", DOCX],
                   check=True, timeout=180, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def measure(entries, lof, lot):
    d = fitz.open(PDF)
    npg = len(d)
    def pages_with(txt):
        txt = re.sub(r"\s+", " ", txt).strip()
        out = []
        for i in range(npg):
            t = re.sub(r"\s+", " ", d[i].get_text())
            if txt and txt in t: out.append(i)
        return out
    # La numeración impresa arranca en el Resumen (pág. 1). 'num_start' fija el desfase.
    res = pages_with("una variable de negocio crítica")
    num_start = res[0] if res else 0
    # El cuerpo real (tras portada/resumen/índices) empieza en "1.  Objetivos": se usa
    # para descartar las apariciones de los títulos dentro del propio índice.
    obj = pages_with("1. Objetivos")
    body_start = obj[-1] if obj else num_start
    def printed(idx): return idx - num_start + 1
    pages = {}
    for lvl, txt in entries:
        hits = [h for h in pages_with(txt) if h >= body_start]
        if hits: pages[("H", txt)] = printed(hits[0])
    for n, desc in lof:
        hits = [h for h in pages_with(desc[:40]) if h >= body_start]
        if hits: pages[("F", n)] = printed(hits[0])
    for n, desc in lot:
        hits = [h for h in pages_with(desc[:40]) if h >= body_start]
        if hits: pages[("T", n)] = printed(hits[0])
    d.close()
    return pages

# ── Driver: colectar -> pasada placeholder -> medir -> pasada final ──
entries, lof, lot = assemble(False)                      # colecta entradas
assemble(True, entries, lof, lot, {})                    # pasada B (placeholder)
S["doc"].save(DOCX); to_pdf()
pages = measure(entries, lof, lot)                       # mide páginas reales
assemble(True, entries, lof, lot, pages)                 # pasada C (final)
S["doc"].save(DOCX); to_pdf()
print(f"OK. Figuras {S['fig']} · Tablas {S['tab']} · Refs {len(REFS)} · entradas índice {len(entries)} · páginas medidas {len(pages)}")
