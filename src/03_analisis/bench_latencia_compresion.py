"""
Benchmark de LATENCIA del módulo de compresión (LLMLingua-2).

La latencia de compresión no se persistió en la BD (a diferencia de la
traducción). Este script la mide sobre una muestra real para firmar el coste
de cómputo del objetivo 6 (ver src/03_analisis/cost_neto.py, parámetro LAT_COMP).

Mide solo la llamada compress_prompt() (no E/S de BD ni tokenización), sobre
prompts que SÍ se comprimen (>= UMBRAL_TOK) y, por separado, el coste de los
cortos (pass-through). Mismo modelo/ajustes que src/02_pipeline/comprimir.py.

Proceso con GPU (~1-2 min con carga de modelo). Lánzalo tú:
    python src/03_analisis/bench_latencia_compresion.py
"""

import sys, time, statistics
import psycopg2
from llmlingua import PromptCompressor

sys.stdout.reconfigure(encoding="utf-8")

DB           = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
MODEL_ID     = "microsoft/llmlingua-2-xlm-roberta-large-meetingbank"
RATE         = 0.67
UMBRAL_TOK   = 30
FORCE_TOKENS = ["\n", "?", ".", "!", ","]
N_MUESTRA    = 300     # nº de prompts compresibles a cronometrar

# ── Muestra: prompts ES nativos con >= UMBRAL tokens (los que de verdad comprimen)
conn = psycopg2.connect(**DB); cur = conn.cursor()
cur.execute("""
    SELECT texto, n_tok_gpt4 FROM prompts
    WHERE idioma_origen='es_nativo' AND n_tok_gpt4 >= %s
    ORDER BY random() LIMIT %s
""", (UMBRAL_TOK, N_MUESTRA))
muestra = cur.fetchall()
conn.close()
print(f"Muestra compresible: {len(muestra)} prompts (>= {UMBRAL_TOK} tok)")

print(f"Cargando {MODEL_ID} …")
t0 = time.time()
compressor = PromptCompressor(model_name=MODEL_ID, use_llmlingua2=True, device_map="cuda")
print(f"Modelo listo en {time.time()-t0:.1f}s\n")

# Calentamiento (la 1ª inferencia incluye compilación/caché)
compressor.compress_prompt(muestra[0][0], rate=RATE, force_tokens=FORCE_TOKENS)

lats = []
for texto, _ in muestra:
    t = time.time()
    compressor.compress_prompt(texto, rate=RATE, force_tokens=FORCE_TOKENS)
    lats.append(time.time() - t)

lats.sort()
print("=" * 60)
print("LATENCIA DE COMPRESIÓN (s/prompt, solo compress_prompt)")
print("=" * 60)
print(f"  media   : {statistics.mean(lats):.3f}s")
print(f"  mediana : {statistics.median(lats):.3f}s")
print(f"  p90     : {lats[int(0.9*len(lats))-1]:.3f}s")
print(f"  máx     : {max(lats):.3f}s")
print(f"\n  -> pon este valor (media) en LAT_COMP_DEFAULT de cost_neto.py")
print(f"     (prompts < {UMBRAL_TOK} tok son pass-through, latencia ~0)")
