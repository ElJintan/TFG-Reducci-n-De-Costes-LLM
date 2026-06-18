"""
Pilar 3 — Figuras EJECUTIVAS para el Análisis de Negocio (sustituto de Power BI).

Genera 5 figuras orientadas a decisión (no técnicas) en figuras/neg_*.png:
  neg_01  Ahorro total según el tipo de carga (+ punto de cruce 1,2x)
  neg_02  Elección de modelo = palanca dominante (coste por 1M prompts)
  neg_03  Reconciliación bruto vs neto (coste de cómputo como % de la factura)
  neg_04  Matriz de decisión: qué aplicar según carga x modelo
  neg_05  Sensibilidad tarifa x volumen (ahorro anual € por perfil, carga input-heavy)

Solo lectura de BD + tiktoken + matplotlib. Ejecutar:
    python src/03_analisis/figuras_negocio.py
"""
import sys, os
import psycopg2, tiktoken
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

sys.stdout.reconfigure(encoding="utf-8")
DB  = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
enc = tiktoken.get_encoding("o200k_base")
OUT = "figuras"; os.makedirs(OUT, exist_ok=True)

# Paleta sobria
AZUL, VERDE, AMBAR, ROJO, GRIS = "#1f4e79", "#2e7d32", "#f0a500", "#c0392b", "#888888"
plt.rcParams.update({"font.size": 11, "axes.titlesize": 13, "axes.titleweight": "bold",
                     "figure.dpi": 150, "savefig.bbox": "tight", "axes.grid": True,
                     "grid.alpha": 0.25})

PRECIOS = {  # USD por 1M tokens (in, out) — junio 2026
    "GPT-5.5": (5.00, 30.00), "GPT-5.4": (2.50, 15.00), "GPT-5.4-mini": (0.75, 4.50),
    "Gemini-3.5-Flash": (1.50, 9.00), "Gemini-3.1-Flash-Lite": (0.25, 1.50),
    "Claude-Haiku-4.5": (1.00, 5.00), "Claude-Sonnet-4.6": (3.00, 15.00),
}
PIN, POUT = PRECIOS["GPT-5.4"]
GPU_RATE = 0.70  # L4
LAT_TR, LAT_COMP = 0.428, 0.152

# ── Datos de la BD ──────────────────────────────────────────────────────
conn = psycopg2.connect(**DB); cur = conn.cursor()
# Tasas del pipeline D (o200k) y tokens baseline medidos
cur.execute("SELECT id, brazo, texto_enviado, respuesta FROM resultados_llm "
            "WHERE brazo IN ('A','D') AND respuesta IS NOT NULL AND respuesta<>''")
t = defaultdict(dict)
for i, b, env, resp in cur.fetchall():
    t[i][b] = (len(enc.encode(env)), len(enc.encode(resp)))
conn.close()
ids = [i for i in t if len(t[i]) == 2]
Ain = sum(t[i]["A"][0] for i in ids); Aout = sum(t[i]["A"][1] for i in ids)
Din = sum(t[i]["D"][0] for i in ids); Dout = sum(t[i]["D"][1] for i in ids)
f_in, f_out = Din/Ain, Dout/Aout
in_base, out_base = Ain/len(ids), Aout/len(ids)   # tokens medios baseline

def ahorro_carga(I, O):
    base = I*PIN + O*POUT
    return (1 - (I*f_in*PIN + O*f_out*POUT)/base) * 100

# ════════════════════════════ neg_01 ════════════════════════════════════
CARGAS = [("Chatbot", 38, 276), ("Equilibrada", 200, 200), ("Q&A", 800, 150),
          ("RAG", 2000, 200), ("Resumen", 4000, 150)]
nombres = [c[0] for c in CARGAS]
vals = [ahorro_carga(I, O) for _, I, O in CARGAS]
colors = [VERDE if v > 0 else ROJO for v in vals]
fig, ax = plt.subplots(figsize=(8, 4.6))
bars = ax.bar(nombres, vals, color=colors)
ax.axhline(0, color="black", lw=0.8)
for b, v in zip(bars, vals):
    ax.text(b.get_x()+b.get_width()/2, v + (0.6 if v >= 0 else -0.6),
            f"{v:+.1f}%", ha="center", va="bottom" if v >= 0 else "top", fontweight="bold")
ax.set_ylabel("Ahorro total de coste (%)")
ax.set_title("Ahorro total por tipo de carga — escenario\n(entrada exacta + salida de referencia medida en qwen)")
ax.text(0.02, 0.95, "Punto de cruce: entrada ≈ 1,2× salida", transform=ax.transAxes,
        fontsize=9, style="italic", color=GRIS, va="top")
fig.savefig(f"{OUT}/neg_01_ahorro_por_carga.png"); plt.close(fig)

# ════════════════════════════ neg_02 ════════════════════════════════════
costes = {m: (in_base*pin + out_base*pout) for m, (pin, pout) in PRECIOS.items()}
orden = sorted(costes, key=costes.get)
vals2 = [costes[m] for m in orden]
fig, ax = plt.subplots(figsize=(8.5, 4.8))
bars = ax.barh(orden, vals2, color=AZUL)
ax.set_xlabel("Coste por 1M prompts (USD, carga chatbot medida)")
ax.set_title("La elección de modelo es la palanca dominante")
for b, v in zip(bars, vals2):
    ax.text(v, b.get_y()+b.get_height()/2, f" ${v:,.0f}", va="center", fontsize=9)
spread = (1 - vals2[0]/vals2[-1]) * 100
ax.text(0.97, 0.06, f"Entre el más caro y el más barato: {spread:.0f}% de diferencia\n"
        f"(el preproceso aporta ~0-12%)", transform=ax.transAxes, ha="right",
        fontsize=9, style="italic", color=ROJO,
        bbox=dict(boxstyle="round", fc="white", ec=ROJO, alpha=0.9))
fig.savefig(f"{OUT}/neg_02_eleccion_modelo.png"); plt.close(fig)

# ════════════════════════════ neg_03 ════════════════════════════════════
c_modulo = (LAT_TR + LAT_COMP)/3600 * GPU_RATE   # USD/prompt pipeline D
modelos3 = list(PRECIOS.keys())
pct_comp = []
for m in modelos3:
    pin, pout = PRECIOS[m]
    llm = (in_base*pin + out_base*pout)/1e6
    pct_comp.append(c_modulo/(llm + c_modulo)*100)
orden3 = sorted(range(len(modelos3)), key=lambda k: pct_comp[k])
modelos3 = [modelos3[k] for k in orden3]; pct_comp = [pct_comp[k] for k in orden3]
cols = [VERDE if p < 5 else (AMBAR if p < 15 else ROJO) for p in pct_comp]
fig, ax = plt.subplots(figsize=(8.5, 4.8))
bars = ax.barh(modelos3, pct_comp, color=cols)
ax.set_xlabel("Coste de cómputo del pipeline como % de la factura del LLM")
ax.set_title("Bruto ≈ Neto: operar el pipeline es barato\n(salvo en modelos muy baratos)")
for b, p in zip(bars, pct_comp):
    ax.text(p, b.get_y()+b.get_height()/2, f" {p:.1f}%", va="center", fontsize=9)
ax.legend(handles=[Patch(color=VERDE, label="despreciable (<5%)"),
                   Patch(color=AMBAR, label="moderado (5-15%)"),
                   Patch(color=ROJO, label="material (>15%)")], fontsize=8, loc="lower right")
fig.savefig(f"{OUT}/neg_03_bruto_vs_neto.png"); plt.close(fig)

# ════════════════════════════ neg_04 ════════════════════════════════════
filas = ["Chatbot", "Equilibrada", "Q&A / RAG / Resumen"]
cols_m = ["Modelo eficiente\n(GPT-4o/5, Gemini)", "Modelo ineficiente\n(clase GPT-4)"]
# 0=No aplicar 1=Solo comprimir 2=Pipeline completo
M = [[0, 1], [1, 2], [2, 2]]
TXT = {0: "No aplicar", 1: "Solo\ncomprimir", 2: "Pipeline\ncompleto"}
CLR = {0: ROJO, 1: AMBAR, 2: VERDE}
fig, ax = plt.subplots(figsize=(8, 4.2)); ax.set_axis_off()
ax.set_title("Matriz de decisión: qué aplicar según carga × modelo", pad=14)
for r in range(3):
    for c in range(2):
        v = M[r][c]
        ax.add_patch(plt.Rectangle((c, 2-r), 1, 1, facecolor=CLR[v], edgecolor="white", lw=3, alpha=0.85))
        ax.text(c+0.5, 2-r+0.5, TXT[v], ha="center", va="center", color="white", fontweight="bold")
for c in range(2):
    ax.text(c+0.5, 3.12, cols_m[c], ha="center", va="center", fontweight="bold", fontsize=9.5)
for r in range(3):
    ax.text(-0.05, 2-r+0.5, filas[r], ha="right", va="center", fontweight="bold", fontsize=9.5)
ax.set_xlim(-1.4, 2.1); ax.set_ylim(-0.1, 3.4)
fig.savefig(f"{OUT}/neg_04_matriz_decision.png"); plt.close(fig)

# ════════════════════════════ neg_05 ════════════════════════════════════
# Ahorro anual € (≈USD) por modelo × perfil, bajo carga RAG (input-heavy, favorable)
I_rag, O_rag = 2000, 200
PERFILES = {"Pequeña\n30k/mes": 30_000, "Mediana\n300k/mes": 300_000, "Grande\n5M/mes": 5_000_000}
modelos5 = ["GPT-5.5", "GPT-5.4", "Claude-Sonnet-4.6", "Gemini-3.5-Flash", "Gemini-3.1-Flash-Lite"]
fig, ax = plt.subplots(figsize=(9, 4.8))
x = range(len(modelos5)); w = 0.26
for j, (pn, vol) in enumerate(PERFILES.items()):
    ahorros = []
    for m in modelos5:
        pin, pout = PRECIOS[m]
        base = I_rag*pin + O_rag*pout
        pipe = I_rag*f_in*pin + O_rag*f_out*pout
        ahorros.append((base-pipe)/1e6 * vol * 12)   # USD/año
    ax.bar([xi + (j-1)*w for xi in x], ahorros, w, label=pn.replace("\n", " "))
ax.set_xticks(list(x)); ax.set_xticklabels(modelos5, rotation=20, ha="right", fontsize=8.5)
ax.set_ylabel("Ahorro anual (USD)")
ax.set_yscale("log")
ax.set_title("Ahorro anual por perfil × modelo — escenario carga input-heavy (RAG)")
ax.legend(title="Perfil de empresa", fontsize=8)
fig.savefig(f"{OUT}/neg_05_sensibilidad_volumen.png"); plt.close(fig)

print("Figuras generadas en figuras/:")
for f in ["neg_01_ahorro_por_carga", "neg_02_eleccion_modelo", "neg_03_bruto_vs_neto",
          "neg_04_matriz_decision", "neg_05_sensibilidad_volumen"]:
    print("  -", f + ".png")
print(f"\n(f_in={f_in:.2f} f_out={f_out:.2f} · baseline {in_base:.0f}/{out_base:.0f} tok)")
