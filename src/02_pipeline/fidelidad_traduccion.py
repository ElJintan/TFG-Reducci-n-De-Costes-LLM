"""
Fidelidad semántica de la traducción ES→EN.

Mide si la traducción CONSERVA EL SIGNIFICADO (no solo si está en inglés).
Usa embeddings multilingües (paraphrase-multilingual-MiniLM-L12-v2): español
e inglés caen en el mismo espacio vectorial, así que la similitud coseno entre
el prompt ES y su traducción EN cuantifica cuánto significado se preservó.

Implementado con `transformers` directamente (AutoModel + mean pooling) para
evitar el conflicto binario de sentence-transformers con transformers 5.x.

Guarda la similitud en la columna prompts_en.similitud_es_en (para la Fase 2.3).

Ejecutar:  python src/fidelidad_traduccion.py
"""

import sys
import collections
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
print("FIDELIDAD SEMÁNTICA DE LA TRADUCCIÓN ES→EN")
print("=" * 60)
print(f"Dispositivo: {DEVICE.upper()}")


def mean_pooling(model_output, attention_mask):
    """Promedia los embeddings de tokens ponderando por la máscara (lo que
    hace sentence-transformers internamente para este modelo)."""
    token_emb = model_output[0]
    mask = attention_mask.unsqueeze(-1).expand(token_emb.size()).float()
    return torch.sum(token_emb * mask, 1) / torch.clamp(mask.sum(1), min=1e-9)


@torch.no_grad()
def embed(textos, tok, model):
    """Devuelve embeddings normalizados (np.array) para una lista de textos."""
    salida = []
    for i in range(0, len(textos), BATCH):
        lote = textos[i : i + BATCH]
        enc = tok(lote, padding=True, truncation=True, max_length=256,
                  return_tensors="pt").to(DEVICE)
        out = model(**enc)
        emb = mean_pooling(out, enc["attention_mask"])
        emb = torch.nn.functional.normalize(emb, p=2, dim=1)
        salida.append(emb.cpu().numpy())
        if (i // BATCH) % 20 == 0:
            print(f"    {min(i+BATCH, len(textos)):>6,}/{len(textos):,}")
    return np.vstack(salida)


# ── Cargar pares (ES original, EN traducido) ───────────────────────────
conn = psycopg2.connect(**DB)
cur  = conn.cursor()
cur.execute("""
    SELECT e.id, p.texto, e.texto_en, p.tarea
    FROM prompts_en e JOIN prompts p ON e.id = p.id
    ORDER BY e.id
""")
filas = cur.fetchall()
ids    = [r[0] for r in filas]
es     = [r[1] for r in filas]
en     = [r[2] for r in filas]
tareas = [r[3] for r in filas]
print(f"Pares a comparar: {len(filas):,}\n")

# ── Embeddings ─────────────────────────────────────────────────────────
print(f"Cargando modelo {MODEL}...")
tok   = AutoTokenizer.from_pretrained(MODEL)
model = AutoModel.from_pretrained(MODEL).to(DEVICE)
model.eval()

print("Embeddings del español...")
emb_es = embed(es, tok, model)
print("Embeddings del inglés...")
emb_en = embed(en, tok, model)

# Similitud coseno = producto escalar (vectores normalizados)
sim = np.sum(emb_es * emb_en, axis=1)

# ── Guardar en BD ──────────────────────────────────────────────────────
cur.execute("ALTER TABLE prompts_en ADD COLUMN IF NOT EXISTS similitud_es_en REAL")
conn.commit()
execute_values(cur,
    "UPDATE prompts_en SET similitud_es_en = data.s FROM (VALUES %s) AS data(id, s) WHERE prompts_en.id = data.id::uuid",
    [(i, float(s)) for i, s in zip(ids, sim)])
conn.commit()

# ── Distribución de calidad ────────────────────────────────────────────
print("\n" + "=" * 60)
print("DISTRIBUCIÓN DE FIDELIDAD (similitud coseno ES↔EN)")
print("=" * 60)
print(f"  Media   : {sim.mean():.3f}")
print(f"  Mediana : {np.median(sim):.3f}")
print(f"  Mínimo  : {sim.min():.3f}")
print(f"  Máximo  : {sim.max():.3f}")

bandas = [
    ("Excelente  (≥0.85)", (sim >= 0.85).sum()),
    ("Buena      (0.75-0.85)", ((sim >= 0.75) & (sim < 0.85)).sum()),
    ("Aceptable  (0.65-0.75)", ((sim >= 0.65) & (sim < 0.75)).sum()),
    ("Dudosa     (0.50-0.65)", ((sim >= 0.50) & (sim < 0.65)).sum()),
    ("Mala       (<0.50)", (sim < 0.50).sum()),
]
print()
for etiqueta, n in bandas:
    print(f"  {etiqueta:<24}: {n:>5,}  ({n/len(sim)*100:5.1f}%)")

fiables = (sim >= 0.65).sum()
print(f"\n  TRADUCCIONES FIABLES (≥0.65): {fiables:,} ({fiables/len(sim)*100:.1f}%)")

# ── Fidelidad media por tarea ──────────────────────────────────────────
print("\n--- Fidelidad media por tarea ---")
por_tarea = collections.defaultdict(list)
for t, s in zip(tareas, sim):
    por_tarea[t].append(s)
for t in sorted(por_tarea, key=lambda x: -np.mean(por_tarea[x])):
    vals = por_tarea[t]
    print(f"  {t:<16}: {np.mean(vals):.3f}  (n={len(vals)})")

# ── Muestras por banda ─────────────────────────────────────────────────
print("\n--- MUESTRAS POR NIVEL DE FIDELIDAD ---")
orden = np.argsort(sim)

def muestra(indices, titulo):
    print(f"\n[{titulo}]")
    for idx in indices:
        print(f"  sim={sim[idx]:.3f}")
        print(f"    ES: {es[idx][:80]}")
        print(f"    EN: {en[idx][:80]}")

muestra(orden[:4], "PEORES")
mid = len(orden) // 2
muestra(orden[mid:mid+3], "INTERMEDIAS")
muestra(orden[-3:], "MEJORES")

cur.close()
conn.close()
print("\nSimilitud guardada en prompts_en.similitud_es_en")
