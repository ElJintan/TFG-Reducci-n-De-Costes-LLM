"""
Fase 2.3 (parte 2c) — Fidelidad de la RESPUESTA (cross-lingual, limpia).

¿La respuesta obtenida con cada brazo conserva el contenido de la respuesta
del baseline (brazo A, español)? Se compara con embeddings multilingües, usando
la respuesta en SU idioma original (A/C español, B/D inglés) → así se mide el
efecto real del pipeline SIN el ruido de la back-translation de NLLB.

Para cada prompt: sim(respuesta_brazo, respuesta_A). Guarda en
resultados_llm.sim_resp_vs_a. Implementado con transformers (AutoModel + mean
pooling) para evitar el segfault de sentence-transformers.

Ejecutar:  python src/02_pipeline/fidelidad_respuestas.py
"""

import sys
import numpy as np
import torch
import psycopg2
from psycopg2.extras import execute_values
from transformers import AutoTokenizer, AutoModel

sys.stdout.reconfigure(encoding="utf-8")

DB     = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
MODEL  = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
BATCH  = 64

print("=" * 60)
print("FIDELIDAD DE LA RESPUESTA (cross-lingual) — Fase 2.3")
print("=" * 60)
print(f"Dispositivo: {DEVICE.upper()}")


def mean_pooling(out, mask):
    tok = out[0]
    m = mask.unsqueeze(-1).expand(tok.size()).float()
    return torch.sum(tok * m, 1) / torch.clamp(m.sum(1), min=1e-9)


@torch.no_grad()
def embed(textos, tok, model):
    out = []
    for i in range(0, len(textos), BATCH):
        enc = tok(textos[i:i+BATCH], padding=True, truncation=True,
                  max_length=256, return_tensors="pt").to(DEVICE)
        e = mean_pooling(model(**enc), enc["attention_mask"])
        e = torch.nn.functional.normalize(e, p=2, dim=1)
        out.append(e.cpu().numpy())
    return np.vstack(out)


conn = psycopg2.connect(**DB)
cur  = conn.cursor()
cur.execute("ALTER TABLE resultados_llm ADD COLUMN IF NOT EXISTS sim_resp_vs_a REAL")
conn.commit()

# Respuesta del baseline A por prompt (en español)
cur.execute("SELECT id, respuesta FROM resultados_llm WHERE brazo='A' AND respuesta IS NOT NULL AND respuesta<>''")
resp_a = dict(cur.fetchall())
print(f"Baseline A: {len(resp_a)} respuestas")

# Todas las respuestas (en su idioma original) para comparar con A
cur.execute("SELECT id, brazo, respuesta FROM resultados_llm WHERE respuesta IS NOT NULL AND respuesta<>''")
filas = [(i, b, r) for i, b, r in cur.fetchall() if i in resp_a]
print(f"Respuestas a evaluar: {len(filas)}")

print(f"\nCargando {MODEL}…")
tok   = AutoTokenizer.from_pretrained(MODEL)
model = AutoModel.from_pretrained(MODEL).to(DEVICE)
model.eval()

# Embeddings de las respuestas de cada brazo y de las de A (alineadas por orden)
print("Calculando embeddings…")
emb_resp = embed([f[2] for f in filas], tok, model)
emb_a    = embed([resp_a[f[0]] for f in filas], tok, model)
sim = np.sum(emb_resp * emb_a, axis=1)

# Guardar
execute_values(cur,
    "UPDATE resultados_llm SET sim_resp_vs_a = d.s FROM (VALUES %s) AS d(id,brazo,s) "
    "WHERE resultados_llm.id=d.id::uuid AND resultados_llm.brazo=d.brazo",
    [(filas[k][0], filas[k][1], float(sim[k])) for k in range(len(filas))])
conn.commit()

# Informe por brazo (A consigo mismo = 1.0, control)
print("\n" + "=" * 60)
print("FIDELIDAD DE RESPUESTA vs BASELINE A (por brazo)")
print("=" * 60)
from collections import defaultdict
porb = defaultdict(list)
for k in range(len(filas)):
    porb[filas[k][1]].append(sim[k])
etiqueta = {"A": "A (mismo texto=1)", "A2": "A2 SUELO RUIDO", "B": "B traducido",
            "C": "C ES-comp", "D": "D pipeline"}
print(f"  {'brazo':<20}{'media':>8}{'mediana':>9}{'>=0.80':>9}{'>=0.65':>9}{'n':>6}")
for b in ["A", "A2", "B", "C", "D"]:
    if not porb[b]:
        continue
    v = np.array(porb[b])
    print(f"  {etiqueta.get(b,b):<20}{v.mean():>8.3f}{np.median(v):>9.3f}"
          f"{(v>=0.80).mean()*100:>8.0f}%{(v>=0.65).mean()*100:>8.0f}%{len(v):>6}")

if porb["A2"]:
    suelo = np.mean(porb["A2"])
    print(f"\n  >>> SUELO DE RUIDO (A vs A2) = {suelo:.3f} <<<")
    print("  Interpretación: si B/C/D ≈ suelo → no degradan más que la variación")
    print("  natural del LLM. Si están muy por debajo → degradación real del pipeline.")
else:
    print("\n  (Sin A2: ejecuta ruido_base.py para tener el suelo de ruido interpretable.)")

cur.close()
conn.close()
