"""
Fidelidad del brazo D contra el ESPAÑOL ORIGINAL.

La cascada decide la Capa 2 (compresión) en la rama inglesa comparando la forma
final (ES → EN → EN_comprimido) con la INTENCIÓN ORIGINAL del usuario (el ES).
Por eso medimos sim(prompts.texto, prompts_en_comp.texto_comp), no sim vs EN.

Guarda el resultado en prompts_en_comp.similitud_vs_es.
Solo evalúa los que se comprimieron (comprimido = TRUE); los intactos heredan
la fidelidad de su traducción (sim_es_en), que ya está en prompts_en.

Ejecutar:  python src/02_pipeline/fidelidad_en_comp_vs_es.py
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
print("FIDELIDAD BRAZO D (EN comprimido) vs ESPAÑOL ORIGINAL")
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

# Solo los EN que se comprimieron de verdad: comparamos su forma comprimida
# contra el español original (intención del usuario)
cur.execute("""
    SELECT c.id, p.texto, c.texto_comp
    FROM prompts_en_comp c
    JOIN prompts p ON c.id = p.id
    WHERE c.comprimido = TRUE
""")
filas = cur.fetchall()
ids   = [r[0] for r in filas]
es    = [r[1] for r in filas]
comp  = [r[2] for r in filas]
print(f"\nEN comprimidos a evaluar vs ES: {len(filas):,}")

print(f"Cargando modelo {MODEL}...")
tok   = AutoTokenizer.from_pretrained(MODEL)
model = AutoModel.from_pretrained(MODEL).to(DEVICE)
model.eval()

print("Calculando embeddings...")
emb_es = embed(es, tok, model)
emb_cp = embed(comp, tok, model)
sim = np.sum(emb_es * emb_cp, axis=1)

# Guardar
cur.execute("ALTER TABLE prompts_en_comp ADD COLUMN IF NOT EXISTS similitud_vs_es REAL")
conn.commit()
execute_values(cur,
    "UPDATE prompts_en_comp SET similitud_vs_es = d.s FROM (VALUES %s) AS d(id, s) WHERE prompts_en_comp.id = d.id::uuid",
    [(i, float(s)) for i, s in zip(ids, sim)])
conn.commit()

print("\n" + "=" * 60)
print("RESULTADO — fidelidad del pipeline completo (ES → EN → EN_comp) vs ES")
print("=" * 60)
print(f"  Media   : {sim.mean():.3f}   Mediana: {np.median(sim):.3f}   Mín: {sim.min():.3f}")
bandas = [
    ("Excelente (≥0.85)", (sim >= 0.85).sum()),
    ("Buena     (0.75-0.85)", ((sim >= 0.75) & (sim < 0.85)).sum()),
    ("Aceptable (0.65-0.75)", ((sim >= 0.65) & (sim < 0.75)).sum()),
    ("Dudosa    (0.50-0.65)", ((sim >= 0.50) & (sim < 0.65)).sum()),
    ("Mala      (<0.50)", (sim < 0.50).sum()),
]
for et, nb in bandas:
    print(f"    {et:<24}: {nb:>5,} ({nb/len(sim)*100:5.1f}%)")
fiel = (sim >= 0.80).sum()
print(f"\n  Pasan umbral 0.80 (cascada): {fiel:,} ({fiel/len(sim)*100:.1f}%)")
print("\n  Nota: la doble transformación (traducir+comprimir) pierde más que")
print("  cada paso por separado. Por eso medimos vs ES original, no vs EN.")

cur.close()
conn.close()
print("\nGuardado en prompts_en_comp.similitud_vs_es")
