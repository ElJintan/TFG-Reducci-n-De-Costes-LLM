"""
Fase 2.3 (parte 1/2) — Generación de respuestas con LLM local (Ollama).

Diseño factorial 2×2: por cada prompt de una muestra estratificada se envían
los 4 brazos a un LLM local (sin cuotas, sin coste) y se guardan las respuestas
+ los tokens reales (prompt_eval_count / eval_count de Ollama). Mide el coste
completo: entrada Y salida.

  A  prompts.texto            (ES original)   ← referencia
  B  prompts_en.texto_en      (EN traducido)
  C  prompts_es_comp.texto_comp(ES comprimido)
  D  prompts_en_comp.texto_comp(EN comprimido)

Lee/escribe en PostgreSQL. Tabla destino: resultados_llm. Soporta checkpoint
(PK id+brazo): si se corta, relanza y retoma.

Requisitos previos (una sola vez):
    1) Instalar Ollama desde https://ollama.com/download  (app de Windows)
    2) En PowerShell:   ollama pull qwen2.5:3b
    3) pip install ollama

Ejecutar:  python src/02_pipeline/experimento_llm.py
"""

import sys
import time
import random
import psycopg2
from psycopg2.extras import execute_values
import ollama

sys.stdout.reconfigure(encoding="utf-8")

DB          = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
MODELO      = "qwen2.5:3b"   # multilingüe (maneja ES y EN). Alternativa: "llama3.2:3b"
TAM_MUESTRA = 1000           # prompts; ×4 brazos. Amplía la muestra existente (top-up)
SEED        = 42
MAX_OUT     = 1024           # tope generoso para no truncar respuestas
TEMP        = 0.3

print("=" * 60)
print("EXPERIMENTO LLM LOCAL — Fase 2.3 (generación, 4 brazos)")
print("=" * 60)

# ── Preflight: validar que Ollama responde y el modelo está descargado ──
try:
    r = ollama.generate(model=MODELO, prompt="ping",
                        options={"num_predict": 5})
    print(f"Modelo {MODELO}: OK")
except Exception as e:
    print(f"ERROR con Ollama / modelo {MODELO}: {e}\n")
    print("Comprueba que:")
    print("  1) La app de Ollama está abierta (icono en la bandeja)")
    print(f"  2) Has descargado el modelo:  ollama pull {MODELO}")
    sys.exit(1)

conn = psycopg2.connect(**DB)
cur  = conn.cursor()

# ── Muestra estratificada (determinista) ────────────────────────────────
cur.execute("CREATE TABLE IF NOT EXISTS muestra_llm (id UUID PRIMARY KEY REFERENCES prompts(id), tarea TEXT)")
conn.commit()
from collections import Counter
cur.execute("SELECT id, tarea FROM muestra_llm")
existentes = cur.fetchall()
ya_ids = set(i for i, _ in existentes)
actuales = Counter(t for _, t in existentes)

if len(ya_ids) < TAM_MUESTRA:
    cur.execute("SELECT id, tarea FROM prompts WHERE idioma_origen='es_nativo'")
    por_tarea = {}
    for id_, tarea in cur.fetchall():
        por_tarea.setdefault(tarea, []).append(id_)
    total = sum(len(v) for v in por_tarea.values())
    random.seed(SEED)
    nuevos = []
    for tarea, ids in por_tarea.items():
        objetivo = max(1, round(TAM_MUESTRA * len(ids) / total))
        faltan = objetivo - actuales.get(tarea, 0)
        if faltan > 0:
            disp = [i for i in ids if i not in ya_ids]
            nuevos += [(i, tarea) for i in random.sample(disp, min(faltan, len(disp)))]
    if nuevos:
        execute_values(cur, "INSERT INTO muestra_llm (id, tarea) VALUES %s ON CONFLICT DO NOTHING", nuevos)
        conn.commit()
    print(f"Muestra: {len(ya_ids)} existentes + {len(nuevos)} nuevos = {len(ya_ids)+len(nuevos)} (seed={SEED})")
else:
    print(f"Muestra ya completa: {len(ya_ids)} prompts (se reutiliza)")

# ── Tabla de resultados ─────────────────────────────────────────────────
cur.execute("""
    CREATE TABLE IF NOT EXISTS resultados_llm (
        id            UUID,
        brazo         TEXT,            -- A / B / C / D
        idioma_envio  TEXT,            -- es / en
        texto_enviado TEXT,
        respuesta     TEXT,
        tok_in        INTEGER,         -- prompt_eval_count (real)
        tok_out       INTEGER,         -- eval_count (real)
        latencia_s    REAL,
        error         TEXT,
        PRIMARY KEY (id, brazo)
    )
""")
conn.commit()

# ── Lista de trabajos (id, brazo, idioma, texto) ────────────────────────
cur.execute("""
    SELECT m.id, p.texto, e.texto_en, ce.texto_comp, cn.texto_comp
    FROM muestra_llm m
    JOIN prompts p        ON m.id = p.id
    JOIN prompts_en e     ON m.id = e.id
    JOIN prompts_es_comp ce ON m.id = ce.id
    JOIN prompts_en_comp cn ON m.id = cn.id
""")
trabajos = []
for id_, t_a, t_b, t_c, t_d in cur.fetchall():
    trabajos += [(id_, "A", "es", t_a), (id_, "B", "en", t_b),
                 (id_, "C", "es", t_c), (id_, "D", "en", t_d)]

cur.execute("SELECT id, brazo FROM resultados_llm")
hechos = set(cur.fetchall())
pendientes = [t for t in trabajos if (t[0], t[1]) not in hechos]
print(f"Total: {len(trabajos)}  ·  hechas: {len(hechos)}  ·  pendientes: {len(pendientes)}\n")

if not pendientes:
    print("Nada pendiente."); cur.close(); conn.close(); sys.exit(0)

# ── Bucle de generación (local, sin límites de cuota) ───────────────────
def generar(texto):
    try:
        r = ollama.generate(model=MODELO, prompt=texto,
                            options={"temperature": TEMP, "num_predict": MAX_OUT})
        return (r["response"], r.get("prompt_eval_count"), r.get("eval_count"), None)
    except Exception as e:
        return ("", None, None, str(e)[:300])

t_inicio = time.time()
for idx, (id_, brazo, idioma, texto) in enumerate(pendientes, 1):
    t0 = time.time()
    resp, tin, tout, err = generar(texto)
    lat = time.time() - t0
    cur.execute("""
        INSERT INTO resultados_llm (id, brazo, idioma_envio, texto_enviado, respuesta, tok_in, tok_out, latencia_s, error)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (id, brazo) DO NOTHING
    """, (id_, brazo, idioma, texto, resp, tin, tout, round(lat, 2), err))
    conn.commit()
    if idx % 10 == 0 or idx == len(pendientes):
        eta = (time.time() - t_inicio) / idx * (len(pendientes) - idx)
        print(f"  {idx:>5}/{len(pendientes)}  brazo {brazo}  in={tin} out={tout}  "
              f"{lat:.1f}s  ETA={eta/60:.0f}min")

# ── Resumen ─────────────────────────────────────────────────────────────
cur.execute("""
    SELECT brazo, COUNT(*), SUM(tok_in), SUM(tok_out),
           SUM(CASE WHEN error IS NOT NULL THEN 1 ELSE 0 END)
    FROM resultados_llm GROUP BY brazo ORDER BY brazo
""")
print("\n" + "=" * 60)
print("GENERACIÓN COMPLETADA")
print("=" * 60)
print(f"  {'brazo':<6}{'n':>6}{'tok_in':>10}{'tok_out':>10}{'errores':>9}")
for brazo, n, tin, tout, errs in cur.fetchall():
    print(f"  {brazo:<6}{n:>6}{(tin or 0):>10,}{(tout or 0):>10,}{errs:>9}")
print("\nSiguiente: python src/02_pipeline/analizar_llm.py")

cur.close()
conn.close()
