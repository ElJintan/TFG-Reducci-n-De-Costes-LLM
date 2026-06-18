"""
Corrección post-carga: calcula n_tok_nllb para todos los prompts
y actualiza la tabla prompts en PostgreSQL.

El campo estaba a NULL porque NLLB no estaba descargado cuando se
ejecutó enriquecer.py (HAY_NLLB=False → campo omitido en el JSONL).

Solo tokeniza (no traduce) → muy rápido, no necesita GPU.
Ejecutar:  python src/corregir_nllb.py
"""

import time
import psycopg2
from psycopg2.extras import execute_values
from transformers import AutoTokenizer

DB       = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
MODEL_ID = "facebook/nllb-200-distilled-600M"
BATCH    = 512   # solo tokenización → lotes grandes sin problema

print("=" * 55)
print("CORRECCIÓN n_tok_nllb — tokenización NLLB real")
print("=" * 55)

# ── Cargar solo el tokenizador (sin el modelo completo) ────────────────
print("Cargando tokenizador NLLB...")
t0  = time.time()
tok = AutoTokenizer.from_pretrained(MODEL_ID)
print(f"Listo en {time.time()-t0:.1f}s\n")

# ── Leer todos los prompts de la BD ────────────────────────────────────
conn = psycopg2.connect(**DB)
cur  = conn.cursor()

cur.execute("SELECT id, texto FROM prompts ORDER BY id")
prompts = cur.fetchall()   # [(uuid, texto), ...]
print(f"Prompts a procesar: {len(prompts):,}")

# ── Tokenizar en lotes y actualizar ────────────────────────────────────
t_inicio = time.time()
actualizados = 0

for i in range(0, len(prompts), BATCH):
    lote   = prompts[i : i + BATCH]
    ids    = [r[0] for r in lote]
    textos = [r[1] for r in lote]

    # Tokenizar con src_lang=spa_Latn (igual que en la traducción)
    tokens = tok(
        textos,
        padding=False,
        truncation=False,   # sin truncar: queremos el recuento real
        src_lang="spa_Latn",
    )
    n_toks = [len(ids_tok) for ids_tok in tokens["input_ids"]]

    execute_values(cur,
        "UPDATE prompts SET n_tok_nllb = data.n FROM (VALUES %s) AS data(id, n) WHERE prompts.id = data.id::uuid",
        list(zip(ids, n_toks))
    )
    conn.commit()
    actualizados += len(lote)

    pct = actualizados / len(prompts) * 100
    elapsed = time.time() - t_inicio
    print(f"  {actualizados:>6,}/{len(prompts):,} ({pct:5.1f}%)  "
          f"  {elapsed:.1f}s transcurridos")

# ── Verificación final ─────────────────────────────────────────────────
cur.execute("""
    SELECT
        COUNT(*)                            AS total,
        COUNT(n_tok_nllb)                   AS con_valor,
        SUM(CASE WHEN n_tok_nllb IS NULL
                 THEN 1 ELSE 0 END)         AS nulos,
        ROUND(AVG(n_tok_nllb), 1)           AS media,
        MAX(n_tok_nllb)                     AS maximo,
        PERCENTILE_CONT(0.99) WITHIN GROUP
            (ORDER BY n_tok_nllb)           AS p99
    FROM prompts
""")
row = cur.fetchone()

print("\n" + "=" * 55)
print("CORRECCIÓN COMPLETADA")
print("=" * 55)
print(f"Prompts totales    : {row[0]:,}")
print(f"Con valor          : {row[1]:,}  (NULLs restantes: {row[2]})")
print(f"Media n_tok_nllb   : {row[3]}")
print(f"Máximo             : {row[4]}")
print(f"p99                : {row[5]}")

cur.close()
conn.close()
