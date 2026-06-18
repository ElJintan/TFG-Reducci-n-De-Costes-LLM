import os
import psycopg2
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style="whitegrid")
AZUL, NARANJA = "#2c6fbb", "#bb4d2c"
OUT = "D:/TFG/figuras"
os.makedirs(OUT, exist_ok=True)

conn = psycopg2.connect(host="localhost", dbname="tfg", user="postgres", password="postgres")
df = pd.read_sql_query("SELECT * FROM prompts", conn)
conn.close()

print(f"Prompts analizados: {len(df):,}\n")

# ── Estadisticos descriptivos ─────────────────────────────────────────────
cols = ["n_palabras", "n_tok_gpt4", "n_tok_gpt4o", "fertilidad_gpt4", "complejidad_frase", "guiraud"]
print("ESTADISTICOS DESCRIPTIVOS")
print(df[cols].describe().round(2).to_string())

# ── Hallazgos clave ───────────────────────────────────────────────────────
tot4, tot4o = df["n_tok_gpt4"].sum(), df["n_tok_gpt4o"].sum()
print("\nHALLAZGOS CLAVE")
print(f"  Tokens GPT-4 totales:   {tot4:,}")
print(f"  Tokens GPT-4o totales:  {tot4o:,}")
print(f"  Ahorro GPT-4o vs GPT-4: {(1-tot4o/tot4)*100:.1f}%")
print(f"  Fertilidad media:       {df['fertilidad_gpt4'].mean():.2f} tokens/palabra")
print("\n  Tokens medios por origen:")
print(df.groupby("idioma_origen")["n_tok_gpt4"].mean().round(1).to_string())

# ── Graficos ──────────────────────────────────────────────────────────────
# 1. Distribucion de longitud
plt.figure(figsize=(8, 5))
sns.histplot(df["n_tok_gpt4"].clip(upper=200), bins=50, color=AZUL)
plt.title("Distribución de longitud de prompts (tokens GPT-4)")
plt.xlabel("Tokens (recortado a 200)"); plt.ylabel("Nº de prompts")
plt.tight_layout(); plt.savefig(f"{OUT}/01_dist_tokens.png", dpi=150); plt.close()

# 2. Fertilidad por tarea (tesis)
fert = df.groupby("tarea")["fertilidad_gpt4"].mean().sort_values(ascending=False)
plt.figure(figsize=(9, 5))
sns.barplot(x=fert.values, y=fert.index, color=AZUL)
plt.title("Fertilidad media por tipo de tarea (tokens por palabra)")
plt.xlabel("Tokens / palabra"); plt.ylabel("")
plt.tight_layout(); plt.savefig(f"{OUT}/02_fertilidad_tarea.png", dpi=150); plt.close()

# 3. GPT-4 vs GPT-4o
plt.figure(figsize=(6, 5))
tot = pd.Series({"GPT-4\n(cl100k)": tot4, "GPT-4o\n(o200k)": tot4o})
ax = sns.barplot(x=tot.index, y=tot.values, palette=[NARANJA, AZUL])
plt.title("Tokens totales del corpus según tokenizador")
plt.ylabel("Tokens totales"); plt.xlabel("")
for i, v in enumerate(tot.values):
    ax.text(i, v, f"{v:,.0f}", ha="center", va="bottom")
plt.tight_layout(); plt.savefig(f"{OUT}/03_gpt4_vs_gpt4o.png", dpi=150); plt.close()

# 4. Distribucion de tareas
tareas = df["tarea"].value_counts()
plt.figure(figsize=(9, 5))
sns.barplot(x=tareas.values, y=tareas.index, color=AZUL)
plt.title("Distribución de prompts por tipo de tarea")
plt.xlabel("Nº de prompts"); plt.ylabel("")
plt.tight_layout(); plt.savefig(f"{OUT}/04_dist_tareas.png", dpi=150); plt.close()

# 5. Nativo vs traducido
g = df.groupby("idioma_origen")["n_tok_gpt4"].mean()
plt.figure(figsize=(6, 5))
sns.barplot(x=g.index, y=g.values, color=AZUL)
plt.title("Tokens medios: español nativo vs traducido")
plt.ylabel("Tokens medios GPT-4"); plt.xlabel("")
plt.tight_layout(); plt.savefig(f"{OUT}/05_nativo_vs_traducido.png", dpi=150); plt.close()

print(f"\n5 figuras guardadas en {OUT}")
