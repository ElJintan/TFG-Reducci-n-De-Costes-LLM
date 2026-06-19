"""
Paso 2 — Limpieza básica del corpus.

Aplica un embudo de filtros sobre raw/corpus_bruto.jsonl:
  1. Reparación de codificación rota (ftfy)
  2. Filtro de longitud (5-1000 palabras)
  3. Detección de idioma (solo español)
  4. Deduplicación exacta por hash MD5
  5. Anonimización básica (emails, teléfonos)

Salida: raw/corpus_limpio.jsonl

Ejecutar:  python src/01_ingenieria_datos/limpiar.py
"""

import json
import re
import ftfy
from langdetect import detect, LangDetectException
from collections import defaultdict
import hashlib

entrada = "raw/corpus_bruto.jsonl"
salida  = "raw/corpus_limpio.jsonl"

registros = []
with open(entrada, encoding="utf-8") as f:
    for linea in f:
        registros.append(json.loads(linea))

total_inicio = len(registros)
eliminados   = defaultdict(int)

# ── 1. Arreglar codificación rota (mojibake) ──────────────────────────────
for r in registros:
    r["texto"] = ftfy.fix_text(r["texto"])

# ── 2. Filtro de longitud (demasiado cortos o absurdamente largos) ─────────
filtrados = []
for r in registros:
    n = len(r["texto"].split())
    if n < 5:
        eliminados["muy_corto"] += 1
    elif n > 1000:
        eliminados["muy_largo"] += 1
    else:
        filtrados.append(r)
registros = filtrados

# ── 3. Detección de idioma (descartar lo que no sea español) ──────────────
filtrados = []
for r in registros:
    try:
        idioma = detect(r["texto"])
        if idioma == "es":
            filtrados.append(r)
        else:
            eliminados["idioma_incorrecto"] += 1
    except LangDetectException:
        eliminados["idioma_incorrecto"] += 1
registros = filtrados

# ── 4. Deduplicación exacta (por hash del texto) ──────────────────────────
vistos   = set()
filtrados = []
for r in registros:
    h = hashlib.md5(r["texto"].strip().lower().encode()).hexdigest()
    if h not in vistos:
        vistos.add(h)
        filtrados.append(r)
    else:
        eliminados["duplicado_exacto"] += 1
registros = filtrados

# ── 5. Anonimización básica (emails, teléfonos) ───────────────────────────
def anonimizar(texto):
    texto = re.sub(r'[\w.-]+@[\w.-]+\.\w+', '[EMAIL]', texto)
    texto = re.sub(r'\b\d{9}\b', '[TELEFONO]', texto)
    return texto

for r in registros:
    r["texto"] = anonimizar(r["texto"])

# ── Guardar ───────────────────────────────────────────────────────────────
with open(salida, "w", encoding="utf-8") as f:
    for r in registros:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

# ── Reporte ───────────────────────────────────────────────────────────────
print(f"\n{'='*45}")
print(f"  EMBUDO DE LIMPIEZA")
print(f"{'='*45}")
print(f"  Inicio:                  {total_inicio:>7,}")
for motivo, n in eliminados.items():
    print(f"  Eliminados ({motivo}): {n:>7,}")
print(f"{'─'*45}")
print(f"  Final:                   {len(registros):>7,}")
print(f"  Tasa de retención:       {len(registros)/total_inicio*100:.1f}%")
print(f"\n  Guardado en: {salida}")