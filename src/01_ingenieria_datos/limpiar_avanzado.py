"""
Paso 3 — Limpieza avanzada del corpus.

Aplica dos filtros adicionales sobre raw/corpus_limpio.jsonl:
  1. Filtro de calidad: ratio de letras, dígitos, texto repetitivo y URLs
  2. Near-deduplicación por similitud de n-gramas (Jaccard > 0.7 dentro
     de ventanas de longitud similar)

Salida: raw/corpus_limpio_v2.jsonl

Ejecutar:  python src/01_ingenieria_datos/limpiar_avanzado.py
"""

import json
import re
from collections import defaultdict

entrada = "raw/corpus_limpio.jsonl"
salida  = "raw/corpus_limpio_v2.jsonl"

registros = []
with open(entrada, encoding="utf-8") as f:
    for linea in f:
        registros.append(json.loads(linea))

total_inicio = len(registros)
eliminados   = defaultdict(int)

# ── 1. Filtro de calidad ──────────────────────────────────────────────────

def es_calidad_suficiente(texto):
    palabras = texto.split()
    
    # Ratio de letras reales sobre total de caracteres
    letras = sum(c.isalpha() for c in texto)
    if len(texto) > 0 and letras / len(texto) < 0.5:
        return False, "poco_texto_real"
    
    # Demasiados números
    digitos = sum(c.isdigit() for c in texto)
    if len(texto) > 0 and digitos / len(texto) > 0.3:
        return False, "demasiados_numeros"
    
    # Texto repetitivo (misma palabra >40% de las veces)
    if palabras:
        mas_comun = max(set(palabras), key=palabras.count)
        if palabras.count(mas_comun) / len(palabras) > 0.4:
            return False, "texto_repetitivo"
    
    # Principalmente URL
    if texto.strip().startswith("http") and len(palabras) < 5:
        return False, "solo_url"

    return True, None

filtrados = []
for r in registros:
    ok, motivo = es_calidad_suficiente(r["texto"])
    if ok:
        filtrados.append(r)
    else:
        eliminados[motivo] += 1
registros = filtrados

# ── 2. Near-duplicates por fingerprint de n-gramas ───────────────────────
# Genera un "huella" del contenido semántico básico del prompt

def fingerprint(texto):
    # Normaliza y extrae trigramas de palabras
    palabras = re.sub(r'[^\w\s]', '', texto.lower()).split()
    if len(palabras) < 3:
        return frozenset(palabras)
    trigramas = [" ".join(palabras[i:i+3]) for i in range(len(palabras)-2)]
    # Toma los 20 más frecuentes como huella
    return frozenset(trigramas[:20])

def similitud(fp1, fp2):
    if not fp1 or not fp2:
        return 0
    return len(fp1 & fp2) / len(fp1 | fp2)

# Agrupa por longitud aproximada para no comparar todo con todo
from collections import defaultdict
grupos = defaultdict(list)
for r in registros:
    bucket = len(r["texto"].split()) // 10  # grupos de 10 palabras
    grupos[bucket].append(r)

filtrados = []
for bucket, grupo in grupos.items():
    # Compara dentro de cada grupo
    huellas_vistas = []
    for r in grupo:
        fp = fingerprint(r["texto"])
        es_duplicado = False
        for fp_anterior in huellas_vistas:
            if similitud(fp, fp_anterior) > 0.7:
                es_duplicado = True
                eliminados["near_duplicate"] += 1
                break
        if not es_duplicado:
            huellas_vistas.append(fp)
            filtrados.append(r)

registros = filtrados

# ── Guardar ───────────────────────────────────────────────────────────────
with open(salida, "w", encoding="utf-8") as f:
    for r in registros:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

# ── Reporte ───────────────────────────────────────────────────────────────
print(f"\n{'='*45}")
print(f"  LIMPIEZA AVANZADA")
print(f"{'='*45}")
print(f"  Inicio:                  {total_inicio:>7,}")
for motivo, n in eliminados.items():
    print(f"  Eliminados ({motivo}): {n:>7,}")
print(f"{'─'*45}")
print(f"  Final:                   {len(registros):>7,}")
print(f"  Tasa de retención:       {len(registros)/total_inicio*100:.1f}%")
print(f"\n  Guardado en: {salida}")