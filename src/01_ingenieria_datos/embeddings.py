"""
Paso 5 — Clasificación de tareas mediante embeddings.

Genera embeddings multilingües (paraphrase-multilingual-MiniLM-L12-v2) para
todos los prompts y reclasifica su tarea por similitud coseno con prototipos
de cada categoría. Los prompts con similitud < 0.30 quedan como "other".

Salida:
  - raw/corpus_final.jsonl  (campo tarea actualizado)
  - raw/embeddings.npy      (matriz float32, reutilizable)

Ejecutar:  python src/01_ingenieria_datos/embeddings.py
"""

import json
import numpy as np
from collections import defaultdict
from sentence_transformers import SentenceTransformer

entrada  = "raw/corpus_enriquecido.jsonl"
salida   = "raw/corpus_final.jsonl"
emb_file = "raw/embeddings.npy"

with open(entrada, encoding="utf-8") as f:
    registros = [json.loads(l) for l in f]
textos = [r["texto"] for r in registros]

print("Cargando modelo (descarga la primera vez, ~450 MB)...")
modelo = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")

print(f"Calculando embeddings de {len(textos):,} prompts...")
emb = modelo.encode(textos, batch_size=64, show_progress_bar=True,
                    normalize_embeddings=True)

# Prototipos: ejemplos de cada tarea
prototipos = {
  "summarization": ["Resume el siguiente texto.", "Haz un resumen breve.", "Sintetiza las ideas principales."],
  "translation":   ["Traduce esta frase al inglés.", "¿Cómo se dice esto en inglés?", "Traduce el siguiente párrafo."],
  "extraction":    ["Extrae los nombres del texto.", "Identifica las fechas mencionadas.", "Lista los datos clave."],
  "classification":["Clasifica este comentario como positivo o negativo.", "¿A qué categoría pertenece esto?", "Determina el sentimiento."],
  "generation":    ["Escribe un correo profesional.", "Redacta un texto sobre este tema.", "Genera una historia corta."],
  "open_qa":       ["Explica qué es la fotosíntesis.", "¿Por qué el cielo es azul?", "¿Cómo funciona un motor?"],
  "closed_qa":     ["Según el texto, responde la pregunta.", "Basándote en el documento, ¿cuál es la respuesta?", "Responde usando solo lo dado."],
}

tareas = list(prototipos.keys())
proto = np.vstack([
    modelo.encode(ej, normalize_embeddings=True).mean(axis=0)
    for ej in prototipos.values()
])
proto = proto / np.linalg.norm(proto, axis=1, keepdims=True)

UMBRAL = 0.30
sims  = emb @ proto.T
mejor = sims.argmax(axis=1)
conf  = sims.max(axis=1)

dist = defaultdict(int)
for r, idx, c in zip(registros, mejor, conf):
    r["tarea"] = "other" if c < UMBRAL else tareas[idx]
    r["tarea_metodo"] = "embedding"
    r["tarea_confianza"] = round(float(c), 3)
    dist[r["tarea"]] += 1

np.save(emb_file, emb.astype("float32"))
with open(salida, "w", encoding="utf-8") as f:
    for r in registros:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

print(f"\nEmbeddings guardados: {emb_file}  (forma {emb.shape})")
print(f"Umbral usado: {UMBRAL}")
print("Nueva distribución de tareas:")
for t, n in sorted(dist.items(), key=lambda x: -x[1]):
    print(f"  {t:<18} {n:>6,}")