"""
Fase 2.3 (parte 2d) — Fidelidad del CIRCUITO COMPLETO, todo en español.

Confirma el resultado de fidelidad sin el caveat cross-lingual: compara la
respuesta de cada brazo YA EN ESPAÑOL (respuesta_es; para B/D es la back-trans-
lation, lo que de verdad leería el usuario) contra la respuesta del baseline A
(español). Mismo idioma en ambos lados → directamente comparable al suelo de
ruido (A vs A2, también español).

Guarda en resultados_llm.sim_circuito_es.
Ejecutar:  python src/02_pipeline/fidelidad_circuito_es.py
"""

import sys
import numpy as np
import torch
import psycopg2
from psycopg2.extras import execute_values
from transformers import AutoTokenizer, AutoModel
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")

DB     = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
MODEL  = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
BATCH  = 64

print("=" * 60)
print("FIDELIDAD DEL CIRCUITO (todo en español) — Fase 2.3")
print("=" * 60)
print(f"Dispositivo: {DEVICE.upper()}")


def mean_pooling(out, mask):
    t = out[0]; m = mask.unsqueeze(-1).expand(t.size()).float()
    return torch.sum(t * m, 1) / torch.clamp(m.sum(1), min=1e-9)


@torch.no_grad()
def embed(textos, tok, model):
    out = []
    for i in range(0, len(textos), BATCH):
        enc = tok(textos[i:i+BATCH], padding=True, truncation=True,
                  max_length=256, return_tensors="pt").to(DEVICE)
        e = mean_pooling(model(**enc), enc["attention_mask"])
        out.append(torch.nn.functional.normalize(e, p=2, dim=1).cpu().numpy())
    return np.vstack(out)


conn = psycopg2.connect(**DB)
cur  = conn.cursor()
cur.execute("ALTER TABLE resultados_llm ADD COLUMN IF NOT EXISTS sim_circuito_es REAL")
conn.commit()

# Texto español de cada fila = respuesta_es si existe, si no respuesta (A2 es ES original)
cur.execute("""
    SELECT id, brazo, COALESCE(respuesta_es, respuesta)
    FROM resultados_llm
    WHERE COALESCE(respuesta_es, respuesta) IS NOT NULL AND COALESCE(respuesta_es, respuesta) <> ''
""")
todo = cur.fetchall()
base = {i: t for i, b, t in todo if b == "A"}        # respuesta A (español)
filas = [(i, b, t) for i, b, t in todo if i in base]  # solo con baseline disponible
print(f"Baseline A: {len(base)}  ·  filas a comparar: {len(filas)}")

print(f"\nCargando {MODEL}…")
tok   = AutoTokenizer.from_pretrained(MODEL)
model = AutoModel.from_pretrained(MODEL).to(DEVICE)
model.eval()

print("Embeddings…")
emb_r = embed([f[2] for f in filas], tok, model)
emb_a = embed([base[f[0]] for f in filas], tok, model)
sim = np.sum(emb_r * emb_a, axis=1)

execute_values(cur,
    "UPDATE resultados_llm SET sim_circuito_es = d.s FROM (VALUES %s) AS d(id,brazo,s) "
    "WHERE resultados_llm.id=d.id::uuid AND resultados_llm.brazo=d.brazo",
    [(filas[k][0], filas[k][1], float(sim[k])) for k in range(len(filas))])
conn.commit()

porb = defaultdict(list)
for k in range(len(filas)):
    porb[filas[k][1]].append(sim[k])

etq = {"A": "A (=1 control)", "A2": "A2 SUELO RUIDO", "B": "B back-trad ES",
       "C": "C ES-comp", "D": "D pipeline ES"}
print("\n" + "=" * 60)
print("FIDELIDAD CIRCUITO (todo ES) vs BASELINE A")
print("=" * 60)
print(f"  {'brazo':<18}{'media':>8}{'mediana':>9}{'>=0.80':>9}{'n':>6}")
for b in ["A", "A2", "B", "C", "D"]:
    if not porb[b]: continue
    v = np.array(porb[b])
    print(f"  {etq.get(b,b):<18}{v.mean():>8.3f}{np.median(v):>9.3f}{(v>=0.80).mean()*100:>8.0f}%{len(v):>6}")

if porb["A2"]:
    suelo = np.mean(porb["A2"])
    print(f"\n  >>> SUELO (A vs A2, mismo idioma) = {suelo:.3f} <<<")
    print("  Ahora B/D están en ES → comparación limpia con el suelo (sin penalización cross-lingual).")

cur.close()
conn.close()
