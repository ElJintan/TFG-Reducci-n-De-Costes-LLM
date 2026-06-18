"""
Pilar 2.4 — Clasificación con EMBEDDINGS semánticos (iteración 2).

Las features de superficie dieron AUC≈0.60. Aquí usamos los embeddings de 384
dimensiones (significado del prompt) como entrada, que deberían capturar mejor
lo que determina si el pipeline preserva la respuesta.

Compara contra la iteración 1 (features de superficie).
Modelos: Regresión Logística + LightGBM. CV k=5. Métricas AUC/F1/Prec/Rec/Acc.

Ejecutar:  python src/03_analisis/ml_clasificacion_embeddings.py
"""

import sys
import warnings
import json
import numpy as np
import psycopg2
from sklearn.model_selection import cross_validate, StratifiedKFold
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline

warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding="utf-8")

DB     = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
UMBRAL = 0.80

try:
    from lightgbm import LGBMClassifier
    def arbol(): return LGBMClassifier(n_estimators=300, learning_rate=0.05, num_leaves=31, verbose=-1)
    NOMBRE = "LightGBM"
except ImportError:
    from sklearn.ensemble import HistGradientBoostingClassifier
    def arbol(): return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05)
    NOMBRE = "HistGradientBoosting"

print("=" * 64)
print(f"CLASIFICACIÓN CON EMBEDDINGS (384-dim)  ·  árbol = {NOMBRE}")
print("=" * 64)

# Embeddings alineados con corpus_final
emb = np.load("raw/embeddings.npy")
ids = [json.loads(l)["id"] for l in open("raw/corpus_final.jsonl", encoding="utf-8")]
fila = {i: k for k, i in enumerate(ids)}

# Etiquetas de fidelidad por prompt
conn = psycopg2.connect(**DB)
cur = conn.cursor()
cur.execute("""
    SELECT r.id,
           MAX(CASE WHEN r.brazo='C' THEN r.sim_circuito_es END) AS fid_c,
           MAX(CASE WHEN r.brazo='B' THEN r.sim_circuito_es END) AS fid_b
    FROM resultados_llm r GROUP BY r.id
""")
rows = [(str(i), c, b) for i, c, b in cur.fetchall() if c is not None and b is not None]
conn.close()

X   = np.array([emb[fila[i]] for i, _, _ in rows])
fc  = np.array([c for _, c, _ in rows])
fb  = np.array([b for _, _, b in rows])
print(f"Prompts: {len(rows)}  ·  features: {X.shape[1]} (embeddings)\n")

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
scoring = ["roc_auc", "f1", "precision", "recall", "accuracy"]


def evaluar(fid, etiqueta):
    y = (fid >= UMBRAL).astype(int)
    print(f"--- {etiqueta}  (seguros={y.mean()*100:.0f}%) ---")
    modelos = {
        "Regresión Logística": Pipeline([("sc", StandardScaler()), ("clf", LogisticRegression(max_iter=2000, class_weight="balanced"))]),
        NOMBRE:                arbol(),
    }
    for nombre, m in modelos.items():
        sc = cross_validate(m, X, y, cv=cv, scoring=scoring)
        print(f"  {nombre:<22} AUC={sc['test_roc_auc'].mean():.3f}  F1={sc['test_f1'].mean():.3f}  "
              f"Prec={sc['test_precision'].mean():.3f}  Rec={sc['test_recall'].mean():.3f}  "
              f"Acc={sc['test_accuracy'].mean():.3f}")
    print()


evaluar(fc, "¿COMPRIMIR es seguro?")
evaluar(fb, "¿TRADUCIR es seguro?")

print("Comparar con iteración 1 (features de superficie, AUC≈0.60):")
print("  - Si AUC sube claramente → el significado predice la seguridad → router viable.")
print("  - Si sigue ≈0.60 → la fidelidad es intrínsecamente difícil de predecir a priori")
print("    (depende del no-determinismo del LLM) → hallazgo honesto y relevante.")
