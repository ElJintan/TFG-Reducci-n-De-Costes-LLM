# -*- coding: utf-8 -*-
"""
Genera las 4 ENTREGAS independientes del TFG (formato UFV), cada una como
documento autónomo con su propia portada, índices estáticos (general + figuras +
tablas), contenido, bibliografía (solo lo citado en esa entrega) y declaración
CRediT de uso de IA, conforme a la normativa (cada pilar se entrega individualmente).

  1. Anteproyecto                 (de build_frontmatter.py: §1 Objetivos + §2)
  2. Pilar I. Ingeniería del dato (de build_ingenieria.py:  §3.2)
  3. Pilar II. Análisis del dato  (de build_analisis.py:    §3.3)
  4. Pilar III. Análisis de negocio (de build_negocio.py:  §3.4)

Reutiliza el contenido EXACTO de los build_*.py. Dos pasadas por entrega
(construir -> medir páginas con PyMuPDF -> reconstruir) para índices con números
de página reales. Ejecutar desde D:\\TFG:  python memoria/build_entregas.py
"""
import os, re, ast, subprocess
import fitz
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FIG = "figuras"
SOFFICE = r"C:\Program Files\LibreOffice\program\soffice.exe"
S = {}

# ──────────────────────────── helpers de formato ────────────────────────────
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

# ──────────────────────────── portada / índices ─────────────────────────────
def portada(label):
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
    d.add_paragraph()
    lp = d.add_paragraph(); lp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    lr = lp.add_run(label); lr.bold = True; lr.font.size = Pt(13)
    for _ in range(2): d.add_paragraph()
    for _d in ["Alumno: Álvaro Santamarina Almodóbar", "Email: 9205351@alumnos.ufv.es", "Tutor: [Por asignar]", "Curso académico 2025-2026"]:
        dp = d.add_paragraph(); dp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        dr = dp.add_run(_d); dr.bold = True; dp.paragraph_format.space_after = Pt(2)
    for _ in range(2): d.add_paragraph()
    mp = d.add_paragraph(); mp.alignment = WD_ALIGN_PARAGRAPH.CENTER; mp.add_run("Madrid, junio de 2026")
    d.add_page_break()

def indices(entries, lof, lot, pages):
    d = S["doc"]
    hraw("Índice")
    for lvl, txt in entries:
        idx_line(txt, pages.get(("H", txt), ""), lvl)
    if lof:
        d.add_page_break(); hraw("Índice de figuras")
        for n, desc in lof:
            idx_line(f"Figura {n}. {desc}", pages.get(("F", n), ""), 1)
    if lot:
        d.add_paragraph() if lof else None
        if not lof: d.add_page_break()
        hraw("Índice de tablas")
        for n, desc in lot:
            idx_line(f"Tabla {n}. {desc}", pages.get(("T", n), ""), 1)
    d.add_page_break()

def body_section():
    d = S["doc"]
    bs = d.add_section(WD_SECTION.NEW_PAGE)
    bs.footer.is_linked_to_previous = False
    fp = bs.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fld = OxmlElement("w:fldSimple"); fld.set(qn("w:instr"), "PAGE"); fp._p.append(fld)
    pgnt = OxmlElement("w:pgNumType"); pgnt.set(qn("w:start"), "1"); bs._sectPr.append(pgnt)

# ──────────────────────────── contenido reutilizado ─────────────────────────
def extract(path):
    s = open(path, encoding="utf-8").read()
    a = s.index('h1("'); b = s.index('h1("Referencias')
    return s[a:b].rsplit("doc.add_page_break()", 1)[0]

# El §2.4 de la memoria es un marco "conceptos y métodos" extenso (memoria). Para la
# entrega del ANTEPROYECTO (documento previo a los resultados y con límite de 10-15 págs)
# se sustituye por el §2.4 conciso propio del anteproyecto.
CONCISE_24 = (
'h2("2.4  Marco teórico")\n'
'body("El marco teórico detalla el fundamento técnico de las metodologías empleadas y justifica su '
'elección frente a las alternativas consideradas (Tabla 1).")\n'
'body("La traducción se realiza con NLLB-200-distilled-600M (Costa-jussà et al., 2022), una variante '
'destilada que equilibra calidad y eficiencia para su ejecución local; se prefirió a OPUS-MT por su '
'cobertura y consistencia. La compresión emplea LLMLingua-2 (Pan et al., 2024), que trata la '
'compresión como una clasificación de tokens (conservar/eliminar) aprendida por destilación; frente '
'a los gist tokens (Mu et al., 2023), que exigen modificar el modelo, y a la LLMLingua original '
'(Jiang et al., 2023), que depende de un modelo de perplejidad, LLMLingua-2 es task-agnostic y '
'abierta. La medición de fidelidad y la posterior fase de aprendizaje automático se apoyan en '
'embeddings semánticos de tipo Sentence-BERT (Reimers & Gurevych, 2019), más robustos para comparar '
'significado que métricas de solape léxico como BLEU. Para los modelos predictivos se emplean '
'regresión logística y gradient boosting (LightGBM; Ke et al., 2017), adecuados para un corpus de '
'tamaño medio frente a redes profundas más exigentes en datos; y para el análisis no supervisado, '
'k-means y HDBSCAN con reducción UMAP (McInnes et al., 2018). Todo el desarrollo se apoya en el '
'ecosistema científico de Python (scikit-learn; Pedregosa et al., 2011).")\n'
'tabla("Metodologías empleadas, alternativas y justificación", '
'["Componente", "Fundamento", "Alternativa descartada", "Por qué la elección"], '
'[["Traducción", "NLLB-200 (NMT multilingüe)", "OPUS-MT; LLM destino como traductor", "Abierto, local, gran cobertura; no encarece"], '
'["Compresión", "LLMLingua-2 (clasificación de tokens)", "Gist tokens; LLMLingua v1", "Task-agnostic, abierta, no modifica el modelo"], '
'["Similitud semántica", "Embeddings Sentence-BERT", "BLEU / COMET", "Compara significado, no solape léxico"], '
'["ML supervisado", "Reg. logística + LightGBM", "Redes profundas", "Adecuado a corpus medio; interpretable"], '
'["ML no supervisado", "k-means / HDBSCAN + UMAP", "Sin alternativa", "Caracteriza la estructura del corpus"]], '
'widths=[3.2, 4, 4, 4.3])\n')

def antify(content):
    i = content.index('h2("2.4  Marco te')
    j = content.index('h2("2.5  Aproximaci')
    return content[:i] + CONCISE_24 + content[j:]

def section_content(e):
    content = extract(e["src"])
    if e.get("antify"): content = antify(content)
    return content

def run_section(e):
    exec(section_content(e), globals())   # numeración de figuras/tablas desde 1 (cada entrega es autónoma)

def cited_refs(content, master):
    """Refs de 'master' realmente citadas en 'content': el año debe seguir al apellido
    (contexto de cita APA), no basta con que ambos aparezcan sueltos. Se normalizan los
    artefactos del código fuente (comillas y saltos de línea) antes de comparar."""
    norm = re.sub(r"\s+", " ", content.replace('"', " "))
    out = []
    for r in master:
        sur = re.match(r"([A-Za-zÀ-ÿ\-]+)", r).group(1)
        ym = re.search(r"\((\d{4})", r) or re.search(r"(\d{4})", r)
        year = ym.group(1) if ym else ""
        if year and re.search(rf"(?<![A-Za-zÀ-ÿ]){re.escape(sur)}(?![A-Za-zÀ-ÿ]).{{0,40}}{year}", norm):
            out.append(r)
    return out

def read_list(path, var):
    tree = ast.parse(open(path, encoding="utf-8").read())
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == var for t in node.targets):
            v = node.value
            while isinstance(v, ast.Call):   # sorted(set([...]))
                v = v.args[0]
            return ast.literal_eval(v)
    return []

def referencias(refs):
    h1("Referencias bibliográficas")
    for rr in refs:
        p = S["doc"].add_paragraph(rr); p.paragraph_format.first_line_indent = Cm(-1)
        p.paragraph_format.left_indent = Cm(1); p.paragraph_format.space_after = Pt(6)

def credit(intro, rows):
    h1("Anexo. Declaración de uso de inteligencia artificial (taxonomía CRediT)")
    body(intro)
    tabla("Uso de IA generativa en esta entrega",
          ["Fase", "Uso de IA generativa", "Justificación y supervisión"], rows,
          widths=[3.6, 5.6, 5.6])
    body("El alumno asume la autoría plena del trabajo y ha supervisado y verificado todas las "
         "salidas asistidas por inteligencia artificial. El proceso es auditable: se mantuvo un "
         "repositorio de conocimiento (Obsidian) que registró de forma fechada cada operación, "
         "decisión y resultado, aportando trazabilidad y reproducibilidad.")

# ──────────────────────────── refs por entrega ──────────────────────────────
MASTER = read_list("memoria/build_memoria.py", "REFS")
REFS_ING = read_list("memoria/build_ingenieria.py", "refs")
REFS_ANA = read_list("memoria/build_analisis.py", "refs")
REFS_NEG = read_list("memoria/build_negocio.py", "refs")
# La bibliografía del anteproyecto se deriva de lo realmente citado en su §2.4 conciso.
REFS_ANTE = cited_refs(antify(extract("memoria/build_frontmatter.py")), MASTER)

CR_ANTE = [
    ["Conceptualización y diseño", "Apoyo para discutir alternativas de diseño, alcance y viabilidad.", "Objetivos, hipótesis, alcance y arquitectura definidos por el alumno."],
    ["Estado del arte", "Apoyo en la búsqueda y el resumen preliminar de la literatura.", "Referencias verificadas en su fuente original y redactadas en APA 7ª."],
    ["Redacción", "Apoyo en estructura, estilo y corrección del texto.", "El contenido, los argumentos y las conclusiones son del alumno."],
]
CR_ING = [
    ["Ingeniería del dato", "Asistencia en código (ETL, base de datos, limpieza y enriquecimiento) y depuración.", "El alumno definió fuentes, esquema y criterios; revisó y validó los datos."],
    ["Visualización", "Asistencia en el código de las figuras y del cuadro de mando.", "El alumno fijó las métricas y validó cada gráfico."],
    ["Gestión del conocimiento", "Mantenimiento asistido de un repositorio (Obsidian) con procesos y decisiones.", "Registro auditable que da trazabilidad y reproducibilidad."],
]
CR_ANA = [
    ["Análisis del dato", "Asistencia en el código del pipeline, el experimento y el aprendizaje automático; apoyo en la interpretación.", "El alumno fijó el diseño, ejecutó los procesos y auditó las métricas."],
    ["Visualización", "Asistencia en el código de las figuras.", "El alumno fijó las métricas y validó cada gráfico."],
    ["Gestión del conocimiento", "Mantenimiento asistido de un repositorio (Obsidian) con procesos y resultados.", "Registro auditable que da trazabilidad y reproducibilidad."],
]
CR_NEG = [
    ["Análisis de negocio", "Asistencia en el modelo de coste, las figuras ejecutivas y los borradores.", "El alumno fijó los supuestos, validó cada cifra y decidió las conclusiones."],
    ["Redacción", "Apoyo en estructura, estilo y corrección del texto.", "El contenido, los argumentos y las recomendaciones son del alumno."],
    ["Gestión del conocimiento", "Mantenimiento asistido de un repositorio (Obsidian) con procesos y decisiones.", "Registro auditable que da trazabilidad y reproducibilidad."],
]
CR_INTRO = ("De acuerdo con la normativa del TFG, que exige declarar y justificar el uso de "
            "herramientas de inteligencia artificial en cada parte del trabajo, se incluye esta "
            "declaración con criterio de transparencia total. La IA generativa se utilizó como "
            "copiloto bajo dirección del alumno: él decide, diseña, valida y asume la autoría, "
            "mientras la herramienta acelera la ejecución y la redacción.")

# ──────────────────────────── entregas ──────────────────────────────────────
ENTREGAS = [
    dict(key="0_Anteproyecto", label="Entrega 1 de 4: Anteproyecto",
         src="memoria/build_frontmatter.py", anchor="1. Objetivos", antify=True,
         refs=REFS_ANTE, credit=CR_ANTE,
         docx="memoria/Entrega_1_Anteproyecto.docx", pdf="memoria/Entrega_1_Anteproyecto.pdf"),
    dict(key="1_Ingenieria", label="Entrega 2 de 4: Pilar I. Ingeniería del dato",
         src="memoria/build_ingenieria.py", anchor="3.2 Ingeniería del dato",
         refs=REFS_ING, credit=CR_ING,
         docx="memoria/Entrega_2_Ingenieria_del_dato.docx", pdf="memoria/Entrega_2_Ingenieria_del_dato.pdf"),
    dict(key="2_Analisis", label="Entrega 3 de 4: Pilar II. Análisis del dato",
         src="memoria/build_analisis.py", anchor="3.3 Análisis del dato",
         refs=REFS_ANA, credit=CR_ANA,
         docx="memoria/Entrega_3_Analisis_del_dato.docx", pdf="memoria/Entrega_3_Analisis_del_dato.pdf"),
    dict(key="3_Negocio", label="Entrega 4 de 4: Pilar III. Análisis de negocio",
         src="memoria/build_negocio.py", anchor="3.4 Análisis de negocio",
         refs=REFS_NEG, credit=CR_NEG,
         docx="memoria/Entrega_4_Analisis_de_negocio.docx", pdf="memoria/Entrega_4_Analisis_de_negocio.pdf"),
]

def assemble(e, with_index, entries=None, lof=None, lot=None, pages=None):
    reset()
    portada(e["label"])
    if with_index:
        indices(entries, lof, lot, pages or {})
    body_section()
    run_section(e)
    d = S["doc"]; d.add_page_break(); referencias(e["refs"])
    d.add_page_break(); credit(CR_INTRO, e["credit"])
    return list(S["ENTRIES"]), list(S["LOF"]), list(S["LOT"])

def to_pdf(docx, pdf):
    subprocess.run([SOFFICE, "--headless", "--convert-to", "pdf", "--outdir", "memoria", docx],
                   check=True, timeout=180, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def measure(pdf, entries, lof, lot, anchor):
    d = fitz.open(pdf); npg = len(d)
    def pages_with(txt):
        txt = re.sub(r"\s+", " ", txt).strip(); out = []
        for i in range(npg):
            if txt and txt in re.sub(r"\s+", " ", d[i].get_text()): out.append(i)
        return out
    hits = pages_with(anchor)
    body_start = hits[-1] if hits else 0          # última aparición = en el cuerpo, no en el índice
    def printed(idx): return idx - body_start + 1
    pages = {}
    for lvl, txt in entries:
        hh = [h for h in pages_with(txt) if h >= body_start]
        if hh: pages[("H", txt)] = printed(hh[0])
    for n, desc in lof:
        hh = [h for h in pages_with(desc[:40]) if h >= body_start]
        if hh: pages[("F", n)] = printed(hh[0])
    for n, desc in lot:
        hh = [h for h in pages_with(desc[:40]) if h >= body_start]
        if hh: pages[("T", n)] = printed(hh[0])
    d.close(); return pages

for e in ENTREGAS:
    entries, lof, lot = assemble(e, False)                       # colecta
    assemble(e, True, entries, lof, lot, {})                     # pasada B (placeholder)
    S["doc"].save(e["docx"]); to_pdf(e["docx"], e["pdf"])
    pages = measure(e["pdf"], entries, lof, lot, e["anchor"])    # mide
    assemble(e, True, entries, lof, lot, pages)                  # pasada C (final)
    S["doc"].save(e["docx"]); to_pdf(e["docx"], e["pdf"])
    print(f"OK {e['key']}: figs {S['fig']} · tablas {S['tab']} · refs {len(e['refs'])} · entradas {len(entries)}")
print("Entregas generadas en memoria/Entrega_*.{docx,pdf}")
