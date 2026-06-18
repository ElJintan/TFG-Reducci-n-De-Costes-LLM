"""
Pilar 2.5 — Modelo NO supervisado: familias de prompts y a cuáles les sirve el pipeline.

- Clustering (k-means + HDBSCAN) sobre los embeddings de 384 dims.
- Visualización UMAP 2D del corpus, coloreada por tarea → figura para la memoria.
- Caracteriza cada cluster: tarea dominante, fertilidad media y —para los prompts
  de la muestra LLM— fidelidad de compresión y ahorro de entrada.
  → "¿qué familias de prompts son pipeline-friendly?" (recomendación Pilar 3).

Métrica: silhouette. Figura: figuras/06_umap_clusters.png

Ejecutar:  python src/03_analisis/ml_clustering.py
"""

import sys
import json
import warnings
import numpy as np
import psycopg2
from sklearn.cluster import KMeans, HDBSCAN
from sklearn.metrics import silhouette_score
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding="utf-8")

DB = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
K  = 8

print("=" * 60)
print("CLUSTERING DE PROMPTS (k-means + HDBSCAN + UMAP)")
print("=" * 60)

emb = np.load("raw/embeddings.npy")
recs = [json.loads(l) for l in open("raw/corpus_final.jsonl", encoding="utf-8")]
ids   = [r["id"] for r in recs]
tarea = [r.get("tarea", "?") for r in recs]
print(f"Embeddings: {emb.shape}")

# ── k-means ──────────────────────────────────────────────────────────
km = KMeans(n_clusters=K, random_state=42, n_init=10).fit(emb)
sil = silhouette_score(emb, km.labels_, sample_size=3000, random_state=42)
print(f"\nk-means k={K}: silhouette={sil:.3f}")

# ── HDBSCAN (densidad, nº de clusters automático) ───────────────────
hdb = HDBSCAN(min_cluster_size=200).fit(emb)
n_hdb = len(set(hdb.labels_)) - (1 if -1 in hdb.labels_ else 0)
ruido = (hdb.labels_ == -1).mean() * 100
print(f"HDBSCAN: {n_hdb} clusters · {ruido:.0f}% ruido")

# ── Caracterización de clusters k-means con outcomes de la muestra ──
conn = psycopg2.connect(**DB)
cur = conn.cursor()
cur.execute("""
    SELECT r.id,
           MAX(CASE WHEN r.brazo='C' THEN r.sim_circuito_es END) AS fid_c
    FROM resultados_llm r GROUP BY r.id
""")
fid = {str(i): c for i, c in cur.fetchall() if c is not None}
conn.close()

from collections import Counter, defaultdict
cl_tarea = defaultdict(Counter); cl_fid = defaultdict(list)
for k in range(len(ids)):
    c = km.labels_[k]
    cl_tarea[c][tarea[k]] += 1
    if ids[k] in fid:
        cl_fid[c].append(fid[ids[k]])

print("\n=== PERFIL DE CADA CLUSTER ===")
print(f"  {'cluster':<8}{'n':>6}{'tarea dom.':>16}{'fid.compresión':>16}")
for c in range(K):
    n = int((km.labels_ == c).sum())
    dom = cl_tarea[c].most_common(1)[0][0]
    fc = np.mean(cl_fid[c]) if cl_fid[c] else float("nan")
    print(f"  {c:<8}{n:>6}{dom:>16}{fc:>15.3f}")

# ── UMAP 2D (fallback a t-SNE) ───────────────────────────────────────
print("\nProyectando a 2D para la figura…")
try:
    import umap
    xy = umap.UMAP(n_neighbors=15, min_dist=0.1, random_state=42).fit_transform(emb)
    metodo = "UMAP"
except ImportError:
    from sklearn.manifold import TSNE
    sub = np.random.RandomState(42).choice(len(emb), min(4000, len(emb)), replace=False)
    xy = np.full((len(emb), 2), np.nan); xy[sub] = TSNE(n_components=2, random_state=42).fit_transform(emb[sub])
    metodo = "t-SNE (submuestra)"

tareas_u = sorted(set(tarea))
colores = {t: plt.cm.tab10(i % 10) for i, t in enumerate(tareas_u)}
plt.figure(figsize=(11, 8))
for t in tareas_u:
    m = [k for k in range(len(tarea)) if tarea[k] == t and not np.isnan(xy[k, 0])]
    plt.scatter(xy[m, 0], xy[m, 1], s=4, c=[colores[t]], label=t, alpha=0.5)
plt.legend(markerscale=3, fontsize=8, loc="best")
plt.title(f"Mapa semántico del corpus ({metodo}) coloreado por tarea")
plt.tight_layout()
plt.savefig("figuras/06_umap_clusters.png", dpi=150)
print(f"Figura guardada: figuras/06_umap_clusters.png ({metodo})")
print("\nLectura: clusters con fid.compresión alta = familias pipeline-friendly (Pilar 3).")
