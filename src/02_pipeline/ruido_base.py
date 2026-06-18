"""
Fase 2.3 — Suelo de ruido (control de no-determinismo del LLM).

Regenera el brazo A (prompt ES original) una SEGUNDA vez sobre una submuestra,
guardándolo como brazo 'A2'. Comparar luego sim(A, A2) da el suelo de ruido:
cuánto varían dos respuestas a EXACTAMENTE el mismo prompt solo por el
no-determinismo del modelo (temperatura 0.3).

Sin este control, los números de fidelidad de B/C/D no son interpretables.

Lee de muestra_llm (submuestra fija, seed). Escribe brazo='A2' en resultados_llm.
Mismo modelo y parámetros que la generación original. Checkpoint.

Requisitos: Ollama abierto + qwen2.5:3b descargado.
Ejecutar:  python src/02_pipeline/ruido_base.py
"""

import sys
import time
import random
import psycopg2
import ollama

sys.stdout.reconfigure(encoding="utf-8")

DB      = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
MODELO  = "qwen2.5:3b"
N_SUB   = 200          # tamaño de la submuestra para el suelo de ruido
SEED    = 7
MAX_OUT = 1024
TEMP    = 0.3          # MISMA temperatura que la generación original (mide su variación real)

print("=" * 60)
print("SUELO DE RUIDO — segunda generación del brazo A (A2)")
print("=" * 60)

try:
    ollama.generate(model=MODELO, prompt="ping", options={"num_predict": 5})
    print(f"Modelo {MODELO}: OK")
except Exception as e:
    print(f"ERROR Ollama/modelo: {e}"); sys.exit(1)

conn = psycopg2.connect(**DB)
cur  = conn.cursor()

# Submuestra fija de la muestra existente
cur.execute("SELECT id FROM muestra_llm ORDER BY id")
todos = [r[0] for r in cur.fetchall()]
random.seed(SEED)
sub = set(random.sample(todos, min(N_SUB, len(todos))))

# Pendientes: ids de la submuestra sin A2 todavía
cur.execute("SELECT id FROM resultados_llm WHERE brazo='A2'")
hechos = {r[0] for r in cur.fetchall()}
pend_ids = [i for i in sub if i not in hechos]

# Texto ES original de cada uno
cur.execute("SELECT id, texto FROM prompts WHERE id = ANY(%s::uuid[])", ([str(i) for i in pend_ids],))
textos = dict(cur.fetchall())
print(f"Submuestra: {len(sub)}  ·  pendientes A2: {len(pend_ids)}\n")

if not pend_ids:
    print("Suelo de ruido ya generado."); cur.close(); conn.close(); sys.exit(0)

t0 = time.time()
for k, id_ in enumerate(pend_ids, 1):
    txt = textos[id_]
    try:
        r = ollama.generate(model=MODELO, prompt=txt,
                            options={"temperature": TEMP, "num_predict": MAX_OUT})
        resp, tin, tout, err = r["response"], r.get("prompt_eval_count"), r.get("eval_count"), None
    except Exception as e:
        resp, tin, tout, err = "", None, None, str(e)[:200]
    cur.execute("""
        INSERT INTO resultados_llm (id, brazo, idioma_envio, texto_enviado, respuesta, tok_in, tok_out, error)
        VALUES (%s,'A2','es',%s,%s,%s,%s,%s) ON CONFLICT (id,brazo) DO NOTHING
    """, (id_, txt, resp, tin, tout, err))
    conn.commit()
    if k % 20 == 0 or k == len(pend_ids):
        eta = (time.time()-t0)/k*(len(pend_ids)-k)
        print(f"  {k}/{len(pend_ids)}  ETA={eta/60:.0f}min")

print("\nListo. Ahora corre fidelidad_respuestas.py: comparará A2 vs A = suelo de ruido.")
cur.close()
conn.close()
