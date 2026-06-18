# -*- coding: utf-8 -*-
"""
Dos figuras del Pilar 1 derivadas del dashboard, que aportan información nueva:
  19_pareto_coste.png        Curva de Pareto del coste (concentración de tokens)
  20_heatmap_tarea_fuente.png Mapa de calor tarea x fuente (sin sesgo de procedencia)
Solo lectura de BD + matplotlib. Ejecutar: python src/03_analisis/figuras_pareto_heatmap.py
"""
import sys, psycopg2, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.stdout.reconfigure(encoding="utf-8")
DB = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
OUT = "figuras"; AZUL = "#1f4e79"; ROJO = "#c0392b"
plt.rcParams.update({"font.size": 11, "axes.titlesize": 13, "axes.titleweight": "bold",
                     "figure.dpi": 150, "savefig.bbox": "tight"})
conn = psycopg2.connect(**DB); cur = conn.cursor()

# ── 19 · Pareto del coste ──
cur.execute("SELECT n_tok_gpt4 FROM prompts ORDER BY n_tok_gpt4 DESC")
toks = np.array([r[0] for r in cur.fetchall()], dtype=float)
cum = np.cumsum(toks) / toks.sum() * 100
xp = np.arange(1, len(toks) + 1) / len(toks) * 100
y20 = np.interp(20, xp, cum)
fig, ax = plt.subplots(figsize=(8, 4.6))
ax.plot(xp, cum, color=AZUL, lw=2)
ax.fill_between(xp, cum, color=AZUL, alpha=0.12)
ax.axvline(20, color=ROJO, ls="--", lw=1.2); ax.axhline(y20, color=ROJO, ls="--", lw=1.2)
ax.plot(20, y20, "o", color=ROJO)
ax.annotate(f"El 20 % de las consultas\nmás largas concentra el {y20:.0f} % de los tokens",
            xy=(20, y20), xytext=(34, y20 - 26), fontsize=9.5, color=ROJO,
            arrowprops=dict(arrowstyle="->", color=ROJO))
ax.set_xlabel("% de consultas (ordenadas de más larga a más corta)")
ax.set_ylabel("% acumulado de tokens"); ax.set_xlim(0, 100); ax.set_ylim(0, 100)
ax.set_title("Curva de Pareto del coste: pocas consultas concentran los tokens")
ax.grid(alpha=0.25)
fig.savefig(f"{OUT}/19_pareto_coste.png"); plt.close(fig)

# ── 20 · Heatmap tarea x fuente ──
cur.execute("SELECT tarea, fuente, count(*) FROM prompts GROUP BY tarea, fuente")
rows = cur.fetchall()
tareas = sorted(set(r[0] for r in rows), key=lambda t: -sum(r[2] for r in rows if r[0] == t))
fuentes = sorted(set(r[1] for r in rows))
M = np.zeros((len(tareas), len(fuentes)))
for t, f, n in rows:
    M[tareas.index(t), fuentes.index(f)] = n
fig, ax = plt.subplots(figsize=(8, 5.2))
im = ax.imshow(M, cmap="Blues", aspect="auto")
ax.set_xticks(range(len(fuentes))); ax.set_xticklabels(fuentes)
ax.set_yticks(range(len(tareas))); ax.set_yticklabels(tareas)
for i in range(len(tareas)):
    for j in range(len(fuentes)):
        ax.text(j, i, int(M[i, j]), ha="center", va="center",
                color="white" if M[i, j] > M.max() * 0.55 else "black", fontsize=9)
ax.set_title("Distribución de consultas por tarea y fuente")
fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04, label="nº de consultas")
fig.savefig(f"{OUT}/20_heatmap_tarea_fuente.png"); plt.close(fig)
conn.close()
print(f"Generadas 19_pareto_coste (20%->{y20:.1f}%) y 20_heatmap_tarea_fuente")
