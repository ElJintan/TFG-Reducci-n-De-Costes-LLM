"""
Pilar 2.4 — Modelo supervisado: ¿es un prompt SEGURO para el pipeline?

Predice, a partir de las features lingüísticas del prompt (sin tocar el LLM),
si una transformación preserva la respuesta (fidelidad >= umbral). Valor real:
enrutar en producción sin probar los 4 brazos.

Dos objetivos:
  - safe_C: ¿comprimir en español conserva la respuesta?
  - safe_B: ¿traducir conserva la respuesta?

Dos modelos por objetivo: Regresión Logística + LightGBM (o HistGradientBoosting
si lightgbm no está). Validación cruzada estratificada k=5.
Métricas: AUC, F1, precisión, recall, accuracy. Importancia de variables.

Ejecutar:  python src/03_analisis/ml_clasificacion.py
"""

import sys
import warnings
import numpy as np
import pandas as pd
import psycopg2
from sklearn.model_selection import cross_validate, StratifiedKFold
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding="utf-8")

DB      = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
UMBRAL  = 0.80     # fidelidad >= 0.80 = "seguro"

try:
    from lightgbm import LGBMClassifier
    def arbol(): return LGBMClassifier(n_estimators=300, learning_rate=0.05,
                                       max_depth=-1, num_leaves=31, verbose=-1)
    NOMBRE_ARBOL = "LightGBM"
except ImportError:
    from sklearn.ensemble import HistGradientBoostingClassifier
    def arbol(): return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05)
    NOMBRE_ARBOL = "HistGradientBoosting (sklearn)"

print("=" * 64)
print(f"CLASIFICACIÓN: ¿prompt seguro para el pipeline?  (árbol = {NOMBRE_ARBOL})")
print("=" * 64)

# ── Datos: features del prompt + fidelidad por brazo (de la muestra LLM) ──
conn = psycopg2.connect(**DB)
df = pd.read_sql_query("""
    SELECT p.fertilidad_gpt4, p.complejidad_frase, p.guiraud,
           p.n_palabras, p.n_tok_gpt4, p.tarea,
           MAX(CASE WHEN r.brazo='C' THEN r.sim_circuito_es END) AS fid_c,
           MAX(CASE WHEN r.brazo='B' THEN r.sim_circuito_es END) AS fid_b
    FROM resultados_llm r
    JOIN prompts p ON r.id = p.id
    GROUP BY p.id, p.fertilidad_gpt4, p.complejidad_frase, p.guiraud,
             p.n_palabras, p.n_tok_gpt4, p.tarea
""", conn)
conn.close()
df = df.dropna(subset=["fid_c", "fid_b"])
print(f"Prompts con etiqueta: {len(df)}\n")

NUM = ["fertilidad_gpt4", "complejidad_frase", "guiraud", "n_palabras", "n_tok_gpt4"]
CAT = ["tarea"]

pre = ColumnTransformer([
    ("num", StandardScaler(), NUM),
    ("cat", OneHotEncoder(handle_unknown="ignore"), CAT),
])

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
scoring = ["roc_auc", "f1", "precision", "recall", "accuracy"]


def evaluar(objetivo, etiqueta):
    y = (df[objetivo] >= UMBRAL).astype(int)
    X = df[NUM + CAT]
    print(f"--- Objetivo: {etiqueta}  (seguros={y.mean()*100:.0f}% / inseguros={(1-y.mean())*100:.0f}%) ---")
    modelos = {
        "Regresión Logística": Pipeline([("pre", pre), ("clf", LogisticRegression(max_iter=1000, class_weight="balanced"))]),
        NOMBRE_ARBOL:          Pipeline([("pre", pre), ("clf", arbol())]),
    }
    for nombre, pipe in modelos.items():
        sc = cross_validate(pipe, X, y, cv=cv, scoring=scoring)
        print(f"  {nombre:<22} AUC={sc['test_roc_auc'].mean():.3f}  F1={sc['test_f1'].mean():.3f}  "
              f"Prec={sc['test_precision'].mean():.3f}  Rec={sc['test_recall'].mean():.3f}  "
              f"Acc={sc['test_accuracy'].mean():.3f}")
    # Importancia de variables (modelo de árbol entrenado en todo)
    pipe = Pipeline([("pre", pre), ("clf", arbol())]).fit(X, y)
    nombres = NUM + list(pipe.named_steps["pre"].named_transformers_["cat"].get_feature_names_out(CAT))
    imp = getattr(pipe.named_steps["clf"], "feature_importances_", None)
    if imp is not None:
        top = sorted(zip(nombres, imp), key=lambda x: -x[1])[:6]
        print("  Variables más predictivas:", ", ".join(f"{n}({v})" for n, v in top))
    print()


evaluar("fid_c", "¿COMPRIMIR es seguro? (compresión preserva respuesta)")
evaluar("fid_b", "¿TRADUCIR es seguro? (traducción preserva respuesta)")

print("Lectura: AUC>0.7 = las features predicen razonablemente la seguridad")
print("del pipeline → se puede enrutar sin ejecutar el LLM. AUC≈0.5 = no predecible.")
