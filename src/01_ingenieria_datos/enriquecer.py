"""
Paso 4 — Enriquecimiento del corpus.

Añade métricas lingüísticas y de tokenización a raw/corpus_limpio_v2.jsonl:
  - Tokens reales según tiktoken (cl100k/o200k) y el tokenizador de NLLB-200
  - Fertilidad (tokens/palabra) — variable central del coste
  - Complejidad sintáctica (longitud media de frase) y riqueza léxica (Guiraud)
  - Clasificación de tarea (heurística por palabras clave + embeddings)

Salida: raw/corpus_enriquecido.jsonl

Ejecutar:  python src/01_ingenieria_datos/enriquecer.py
"""

import json
import math
import tiktoken
import spacy
from collections import defaultdict

# Tokenizadores comerciales REALES (lo que de verdad te facturan)
enc_gpt4  = tiktoken.get_encoding("cl100k_base")   # GPT-4 / GPT-3.5
enc_gpt4o = tiktoken.get_encoding("o200k_base")    # GPT-4o

# Tokenizador real de NLLB (solo como tamaño de entrada al traductor)
try:
    from transformers import AutoTokenizer
    tok_nllb = AutoTokenizer.from_pretrained("facebook/nllb-200-distilled-600M")
    HAY_NLLB = True
    print("Tokenizador NLLB cargado (real).")
except Exception as e:
    HAY_NLLB = False
    print(f"NLLB no disponible, se omite ese campo ({e})")

# spaCy sin los componentes que no usamos (mucho más rápido)
nlp = spacy.load("es_core_news_sm", disable=["ner", "lemmatizer", "attribute_ruler"])

entrada = "raw/corpus_limpio_v2.jsonl"
salida  = "raw/corpus_enriquecido.jsonl"

PALABRAS_CLAVE = {
    "summarization": ["resume", "resumen", "sintetiza", "en pocas palabras"],
    "translation":   ["traduce", "traducción", "al inglés", "al español"],
    "extraction":    ["extrae", "identifica", "lista todos", "enumera"],
    "classification":["clasifica", "categoriza", "determina si", "es positivo o negativo"],
    "generation":    ["escribe", "redacta", "genera", "crea un", "compón"],
    "open_qa":       ["explica", "qué es", "cómo funciona", "por qué", "cuál es"],
    "closed_qa":     ["responde", "según el texto", "basándote en", "del siguiente"],
}

def inferir_tarea(texto):
    t = texto.lower()
    for tarea, claves in PALABRAS_CLAVE.items():
        if any(c in t for c in claves):
            return tarea
    return "other"

with open(entrada, encoding="utf-8") as f:
    registros = [json.loads(l) for l in f]

textos = [r["texto"] for r in registros]
print(f"Enriqueciendo {len(registros):,} prompts...")

docs = nlp.pipe(textos, batch_size=64)

for r, doc in zip(registros, docs):
    texto = r["texto"]
    n_palabras = len(texto.split())

    r["n_tok_gpt4"]  = len(enc_gpt4.encode(texto))
    r["n_tok_gpt4o"] = len(enc_gpt4o.encode(texto))
    if HAY_NLLB:
        r["n_tok_nllb_entrada"] = len(tok_nllb.encode(texto))

    r["n_palabras"]   = n_palabras
    r["n_caracteres"] = len(texto)
    r["fertilidad_gpt4"] = round(r["n_tok_gpt4"] / n_palabras, 3) if n_palabras else 0

    if r.get("tarea_origen"):
        r["tarea"] = r["tarea_origen"]
        r["tarea_metodo"] = "etiqueta_fuente"
    else:
        r["tarea"] = inferir_tarea(texto)
        r["tarea_metodo"] = "heuristica"

    oraciones = list(doc.sents)
    r["complejidad_frase"] = round(sum(len(s) for s in oraciones) / len(oraciones), 1) if oraciones else 0

    palabras = [t.text.lower() for t in doc if t.is_alpha]
    r["guiraud"] = round(len(set(palabras)) / math.sqrt(len(palabras)), 3) if palabras else 0

with open(salida, "w", encoding="utf-8") as f:
    for r in registros:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

tot_gpt4  = sum(r["n_tok_gpt4"]  for r in registros)
tot_gpt4o = sum(r["n_tok_gpt4o"] for r in registros)
fert_media = sum(r["fertilidad_gpt4"] for r in registros) / len(registros)
tareas = defaultdict(int)
for r in registros:
    tareas[r["tarea"]] += 1

print(f"\n{'='*48}")
print(f"  ENRIQUECIMIENTO COMPLETADO")
print(f"{'='*48}")
print(f"  Prompts:                 {len(registros):>8,}")
print(f"  Tokens GPT-4 (total):    {tot_gpt4:>8,}")
print(f"  Tokens GPT-4o (total):   {tot_gpt4o:>8,}")
print(f"  Fertilidad media:        {fert_media:>8.2f} tokens/palabra")
print(f"\n  Tareas:")
for t, n in sorted(tareas.items(), key=lambda x: -x[1]):
    print(f"    {t:<18} {n:>6,}")
print(f"\n  Guardado en: {salida}")