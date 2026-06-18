"""
Pilar 1 — Figuras adicionales para cerrar la rúbrica de Ingeniería del Dato.

  07_limpieza_antes_despues.png : embudo de limpieza (waterfall) + distribución
                                  de longitud ANTES (bruto) vs DESPUÉS (final).
  08_correlaciones.png          : matriz de correlación de variables numéricas
                                  + dispersión palabras vs tokens (multivariante).

Solo lectura (raw/*.jsonl + BD). NO modifica nada del corpus. Aditivo.
Ejecutar: python src/03_analisis/figuras_pilar1_extra.py
"""
import sys, json
import psycopg2
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.stdout.reconfigure(encoding="utf-8")
DB = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
OUT = "figuras"
AZUL, VERDE, ROJO, GRIS = "#1f4e79", "#2e7d32", "#c0392b", "#888888"
plt.rcParams.update({"font.size": 10.5, "axes.titlesize": 12.5, "axes.titleweight": "bold",
                     "figure.dpi": 150, "savefig.bbox": "tight"})

# ── Datos: longitudes antes/después (en palabras) ────────────────────────
def palabras(fn):
    out = []
    with open(fn, encoding="utf-8") as f:
        for line in f:
            t = json.loads(line).get("texto", "")
            out.append(len(t.split()))
    return np.array(out)

w_antes = palabras("raw/corpus_bruto.jsonl")    # 15.250 (pre-limpieza)
w_desp  = palabras("raw/corpus_final.jsonl")    # 13.511 (final)

# Embudo de limpieza (registro auditado en la bitácora del Pilar 1)
FUNNEL = [("Bruto (rebalanceado)", 15250), ("Muy corto (<5 pal.)", -581),
          ("Muy largo (>1000)", -1), ("Idioma ≠ español", -459),
          ("Duplicado exacto", -471), ("Poco texto real", -11),
          ("Near-duplicate", -216), ("Corpus final", 13511)]

# ════════════════════════ FIGURA 07 ═════════════════════════════════════
fig, (axL, axR) = plt.subplots(1, 2, figsize=(13, 5.2))

# Panel izq: waterfall
labels = [f[0] for f in FUNNEL]
running = 15250; xs = []; bottoms = []; heights = []; colors = []
for i, (lab, val) in enumerate(FUNNEL):
    if i == 0 or i == len(FUNNEL)-1:
        bottoms.append(0); heights.append(val); colors.append(AZUL if i == 0 else VERDE)
    else:
        bottoms.append(running + val); heights.append(-val); colors.append(ROJO)
        running += val
axL.bar(range(len(FUNNEL)), heights, bottom=bottoms, color=colors, width=0.62)
for i, (lab, val) in enumerate(FUNNEL):
    if 0 < i < len(FUNNEL)-1:
        axL.text(i, bottoms[i] + heights[i] + 120, f"{val}", ha="center", va="bottom",
                 fontsize=8.5, color=ROJO)
axL.text(0, 15250+120, "15.250", ha="center", va="bottom", fontweight="bold")
axL.text(len(FUNNEL)-1, 13511+120, "13.511", ha="center", va="bottom", fontweight="bold", color=VERDE)
axL.set_xticks(range(len(FUNNEL))); axL.set_xticklabels(labels, rotation=35, ha="right", fontsize=8.5)
axL.set_ylabel("Prompts"); axL.set_title("Embudo de limpieza (88,6% retención)")
axL.set_ylim(12500, 15600); axL.grid(axis="y", alpha=0.25)

# Panel der: distribución longitud antes vs después
bins = np.logspace(0, np.log10(1000), 40)
axR.hist(w_antes, bins=bins, alpha=0.55, label=f"Antes (bruto, n={len(w_antes):,})", color=GRIS, density=True)
axR.hist(w_desp,  bins=bins, alpha=0.65, label=f"Después (final, n={len(w_desp):,})", color=AZUL, density=True)
axR.set_xscale("log"); axR.set_xlabel("Palabras por prompt (escala log)")
axR.set_ylabel("Densidad"); axR.set_title("Distribución de longitud: antes vs después")
axR.axvline(5, color=ROJO, ls="--", lw=1); axR.text(5, axR.get_ylim()[1]*0.9, " umbral <5", color=ROJO, fontsize=8)
axR.legend(fontsize=9); axR.grid(alpha=0.25)
fig.tight_layout(); fig.savefig(f"{OUT}/07_limpieza_antes_despues.png"); plt.close(fig)

# ════════════════════════ FIGURA 08 ═════════════════════════════════════
conn = psycopg2.connect(**DB); cur = conn.cursor()
cols = ["n_palabras", "n_caracteres", "n_tok_gpt4", "n_tok_gpt4o", "n_tok_nllb",
        "fertilidad_gpt4", "complejidad_frase", "guiraud"]
cur.execute(f"SELECT {','.join(cols)} FROM prompts WHERE " +
            " AND ".join(f"{c} IS NOT NULL" for c in cols))
M = np.array(cur.fetchall(), dtype=float)
conn.close()
etiquetas = ["palabras", "caracteres", "tok GPT-4", "tok GPT-4o", "tok NLLB",
             "fertilidad", "complej. frase", "Guiraud"]
corr = np.corrcoef(M.T)

fig, (axA, axB) = plt.subplots(1, 2, figsize=(13, 5.4))
im = axA.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
axA.set_xticks(range(len(etiquetas))); axA.set_xticklabels(etiquetas, rotation=40, ha="right", fontsize=9)
axA.set_yticks(range(len(etiquetas))); axA.set_yticklabels(etiquetas, fontsize=9)
for i in range(len(etiquetas)):
    for j in range(len(etiquetas)):
        axA.text(j, i, f"{corr[i,j]:.2f}", ha="center", va="center", fontsize=7.5,
                 color="white" if abs(corr[i,j]) > 0.6 else "black")
axA.set_title("Correlación entre variables numéricas")
fig.colorbar(im, ax=axA, fraction=0.046, pad=0.04)

# Dispersión palabras vs tokens GPT-4, color = fertilidad
sc = axB.scatter(M[:, 0], M[:, 2], c=M[:, 5], s=6, alpha=0.35, cmap="viridis")
axB.set_xscale("log"); axB.set_yscale("log")
axB.set_xlabel("Palabras (log)"); axB.set_ylabel("Tokens GPT-4 (log)")
axB.set_title("Palabras vs tokens (color = fertilidad)")
fig.colorbar(sc, ax=axB, fraction=0.046, pad=0.04, label="fertilidad")
fig.tight_layout(); fig.savefig(f"{OUT}/08_correlaciones.png"); plt.close(fig)

# ════════════════════════ FIGURA 09 — TOKENIZADORES ════════════════════
conn = psycopg2.connect(**DB); cur = conn.cursor()
cur.execute("""SELECT sum(p.n_palabras), sum(p.n_tok_gpt4o), sum(p.n_tok_nllb),
                      sum(p.n_tok_gpt4), sum(q.n_tok_qwen)
               FROM prompts p JOIN tok_qwen q ON p.id=q.id""")
pal, g4o, nllb, g4, qw = cur.fetchone(); conn.close()
toks = [("GPT-4o\n(o200k)", g4o/pal, VERDE),
        ("NLLB", nllb/pal, GRIS),
        ("GPT-4\n(cl100k)", g4/pal, GRIS),
        ("qwen2.5\n(experimento)", qw/pal, AZUL)]
fig, ax = plt.subplots(figsize=(8, 4.8))
bars = ax.bar([t[0] for t in toks], [t[1] for t in toks], color=[t[2] for t in toks], width=0.6)
for b, (_, v, _c) in zip(bars, toks):
    ax.text(b.get_x()+b.get_width()/2, v+0.01, f"{v:.2f}".replace(".", ","),
            ha="center", va="bottom", fontweight="bold")
ax.axhline(1.2, color=ROJO, ls="--", lw=1.2)
ax.text(3.45, 1.21, "referencia inglés ≈1,1-1,3", color=ROJO, fontsize=8.5, ha="right", va="bottom")
ax.set_ylabel("Fertilidad (tokens / palabra)")
ax.set_ylim(0, 1.85)
ax.set_title("Ineficiencia de tokenización del español por tokenizador")
ax.grid(axis="y", alpha=0.25)
fig.tight_layout(); fig.savefig(f"{OUT}/09_tokenizadores.png"); plt.close(fig)

# ════════════════════════ FIGURA 10 — PIPELINE ETL ═════════════════════
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
etapas = [("Extracción", "3 fuentes HF\n63.191", AZUL),
          ("Rebalanceo", "nativo/traducido\n15.250", AZUL),
          ("Limpieza", "embudo\n13.511", AZUL),
          ("Enriquecimiento", "metadatos\n(tokens, fertilidad)", GRIS),
          ("Clasificación", "tareas\n(embeddings)", GRIS),
          ("Carga", "PostgreSQL", VERDE),
          ("EDA", "+ dashboard", VERDE)]
fig, ax = plt.subplots(figsize=(15, 3.2)); ax.set_axis_off()
ax.set_xlim(0, len(etapas)*2); ax.set_ylim(0, 2)
for i, (tit, sub, col) in enumerate(etapas):
    x = i*2 + 0.15; w = 1.7
    ax.add_patch(FancyBboxPatch((x, 0.5), w, 1.0, boxstyle="round,pad=0.04",
                 fc=col, ec="none", alpha=0.9))
    ax.text(x+w/2, 1.18, tit, ha="center", va="center", color="white", fontweight="bold", fontsize=10)
    ax.text(x+w/2, 0.82, sub, ha="center", va="center", color="white", fontsize=8)
    if i < len(etapas)-1:
        ax.add_patch(FancyArrowPatch((x+w, 1.0), (x+2+0.13, 1.0),
                     arrowstyle="-|>", mutation_scale=14, color="#555"))
ax.text(len(etapas), 0.18, "ETL: extracción → transformación → carga, y análisis exploratorio",
        ha="center", fontsize=8.5, style="italic", color=GRIS)
fig.tight_layout(); fig.savefig(f"{OUT}/10_pipeline.png"); plt.close(fig)

# ════════════════════════ FIGURA 11 — BOXPLOTS (IQR) ═══════════════════
conn = psycopg2.connect(**DB); cur = conn.cursor()
cur.execute("SELECT n_palabras, n_tok_gpt4, n_caracteres FROM prompts")
import numpy as _np
M2 = _np.array(cur.fetchall(), dtype=float); conn.close()
fig, ax = plt.subplots(figsize=(9, 4.2))
datos = [M2[:, 0], M2[:, 1], M2[:, 2]]
labels = ["Palabras", "Tokens GPT-4", "Caracteres"]
bp = ax.boxplot(datos, vert=False, tick_labels=labels, showfliers=True, widths=0.6,
                patch_artist=True, flierprops=dict(marker=".", markersize=2, alpha=0.2))
for patch, col in zip(bp["boxes"], [AZUL, GRIS, VERDE]):
    patch.set_facecolor(col); patch.set_alpha(0.7)
for med in bp["medians"]:
    med.set_color("black"); med.set_linewidth(1.5)
ax.set_xscale("log"); ax.set_xlabel("Valor (escala logarítmica)")
ax.set_title("Distribución y rango intercuartílico por longitud del prompt")
ax.grid(axis="x", alpha=0.25)
fig.tight_layout(); fig.savefig(f"{OUT}/11_boxplots.png"); plt.close(fig)

print("Generadas: 07_limpieza_antes_despues, 08_correlaciones, 09_tokenizadores, 10_pipeline, 11_boxplots")
print(f"  longitudes antes media={w_antes.mean():.1f} / después media={w_desp.mean():.1f}")
print("  correlaciones clave:")
print(f"    palabras–tok_gpt4 = {corr[0,2]:.2f}")
print(f"    fertilidad–complejidad = {corr[5,6]:.2f}")
print(f"    fertilidad–palabras = {corr[5,0]:.2f}")
