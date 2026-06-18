"""
Fidelidad semántica de la COMPRESIÓN (Fase 2.2).

¿Comprimir al 67% conserva el significado? Mide la similitud coseno entre el
texto original y el comprimido, DENTRO DEL MISMO IDIOMA:
  - Brazo C: prompts.texto        vs  prompts_es_comp.texto_comp   (ES vs ES)
  - Brazo D: prompts_en.texto_en  vs  prompts_en_comp.texto_comp   (EN vs EN)

Solo se evalúan los que SÍ se comprimieron (comprimido = TRUE); los cortos
intactos tienen similitud 1.0 por definición y se cuentan aparte.

Guarda la similitud en prompts_es_comp.similitud y prompts_en_comp.similitud.
Implementado con transformers (AutoModel + mean pooling).

Ejecutar:  python src/02_pipeline/fidelidad_compresion.py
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
print("FIDELIDAD SEMÁNTICA DE LA COMPRESIÓN")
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


def analizar(nombre, tabla_comp, tabla_orig, col_orig, tok, model, cur, conn):
    print(f"\n{'='*60}\n{nombre}\n{'='*60}")
    cur.execute(f"""
        SELECT c.id, o.{col_orig}, c.texto_comp
        FROM {tabla_comp} c JOIN {tabla_orig} o ON c.id = o.id
        WHERE c.comprimido = TRUE
    """)
    filas = cur.fetchall()
    if not filas:
        print("  (ninguno comprimido)"); return
    ids   = [r[0] for r in filas]
    orig  = [r[1] for r in filas]
    comp  = [r[2] for r in filas]
    print(f"  Comprimidos a evaluar: {len(filas):,}")

    emb_o = embed(orig, tok, model)
    emb_c = embed(comp, tok, model)
    sim   = np.sum(emb_o * emb_c, axis=1)

    cur.execute(f"ALTER TABLE {tabla_comp} ADD COLUMN IF NOT EXISTS similitud REAL")
    conn.commit()
    execute_values(cur,
        f"UPDATE {tabla_comp} SET similitud = d.s FROM (VALUES %s) AS d(id, s) WHERE {tabla_comp}.id = d.id::uuid",
        [(i, float(s)) for i, s in zip(ids, sim)])
    conn.commit()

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
    fiel = (sim >= 0.65).sum()
    print(f"  FIABLES (≥0.65): {fiel:,} ({fiel/len(sim)*100:.1f}%)")

    orden = np.argsort(sim)
    print("\n  --- PEORES (más significado perdido) ---")
    for idx in orden[:3]:
        print(f"    sim={sim[idx]:.3f}")
        print(f"      ORIG: {orig[idx][:75]}")
        print(f"      COMP: {comp[idx][:75]}")


conn = psycopg2.connect(**DB)
cur  = conn.cursor()
print(f"\nCargando modelo {MODEL}...")
tok   = AutoTokenizer.from_pretrained(MODEL)
model = AutoModel.from_pretrained(MODEL).to(DEVICE)
model.eval()

analizar("BRAZO C — Compresión del español", "prompts_es_comp", "prompts", "texto", tok, model, cur, conn)
analizar("BRAZO D — Compresión del inglés", "prompts_en_comp", "prompts_en", "texto_en", tok, model, cur, conn)

cur.close()
conn.close()
print("\nSimilitud guardada en prompts_es_comp.similitud y prompts_en_comp.similitud")
