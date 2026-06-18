"""
Fase 2.3 (parte 2a) — Back-translation de respuestas EN→ES (completa, rápida, resumible).

- B y D (inglés) → NLLB eng_Latn→spa_Latn. A y C ya están en español.
- Respuestas largas troceadas por frases (≤400 tok/trozo) → 0% truncado.
- Generación GREEDY (num_beams=1): ~2× más rápida; calidad suficiente para back-translation.
- GUARDA POR GRUPOS (cada 12 respuestas) → resumible: si paras, retomas donde ibas.

Ejecutar:  python src/02_pipeline/traducir_respuestas.py
"""

import sys
import re
import time
import torch
import psycopg2
from psycopg2.extras import execute_values
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

sys.stdout.reconfigure(encoding="utf-8")

DB        = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
MODEL_ID  = "facebook/nllb-200-distilled-600M"
DEVICE    = "cuda" if torch.cuda.is_available() else "cpu"
SUB_BATCH = 8      # trozos por pasada al modelo
GRUPO     = 12     # respuestas por commit (resumible)
CHUNK_TOK = 400
MAX_LEN   = 512
SRC, TGT  = "eng_Latn", "spa_Latn"

print("=" * 60)
print("BACK-TRANSLATION EN→ES (greedy, resumible) — Fase 2.3")
print("=" * 60)
print(f"Dispositivo: {DEVICE.upper()}")

conn = psycopg2.connect(**DB)
cur  = conn.cursor()
cur.execute("ALTER TABLE resultados_llm ADD COLUMN IF NOT EXISTS respuesta_es TEXT")
conn.commit()
cur.execute("UPDATE resultados_llm SET respuesta_es = respuesta WHERE brazo IN ('A','C') AND respuesta_es IS NULL")
conn.commit()
print(f"Brazos A/C copiados (ya en ES): {cur.rowcount}")

cur.execute("""
    SELECT id, brazo, respuesta FROM resultados_llm
    WHERE brazo IN ('B','D') AND respuesta_es IS NULL
      AND respuesta IS NOT NULL AND respuesta <> ''
    ORDER BY LENGTH(respuesta) ASC
""")
pend = cur.fetchall()
print(f"Respuestas EN pendientes: {len(pend):,}")
if not pend:
    print("Nada que traducir."); cur.close(); conn.close(); sys.exit(0)

print(f"\nCargando {MODEL_ID}…")
t0 = time.time()
tok   = AutoTokenizer.from_pretrained(MODEL_ID)
model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_ID, use_safetensors=True).to(DEVICE)
model.eval()
forced_bos = tok.convert_tokens_to_ids(TGT)
print(f"Modelo listo en {time.time()-t0:.1f}s\n")


def trocear(texto):
    frases = [s for s in re.split(r'(?<=[.!?])\s+|\n+', texto) if s.strip()]
    trozos, actual, n_act = [], "", 0
    for f in frases:
        nf = len(tok.encode(f))
        if nf > CHUNK_TOK:
            if actual: trozos.append(actual); actual, n_act = "", 0
            trozos.append(f)
        elif n_act + nf > CHUNK_TOK:
            trozos.append(actual); actual, n_act = f, nf
        else:
            actual = (actual + " " + f).strip(); n_act += nf
    if actual: trozos.append(actual)
    return trozos or [texto]


@torch.no_grad()
def traducir(textos):
    res = []
    for i in range(0, len(textos), SUB_BATCH):
        sub = textos[i:i+SUB_BATCH]
        inputs = tok(sub, return_tensors="pt", padding=True, truncation=True,
                     max_length=MAX_LEN, src_lang=SRC)
        inputs = {k: v.to(DEVICE) for k, v in inputs.items()}
        out = model.generate(**inputs, forced_bos_token_id=forced_bos,
                             max_new_tokens=MAX_LEN, num_beams=1, no_repeat_ngram_size=3)
        res += tok.batch_decode(out, skip_special_tokens=True)
    return res


t_ini = time.time()
hechas = 0
for g in range(0, len(pend), GRUPO):
    grupo = pend[g:g+GRUPO]
    # aplanar trozos del grupo
    flat, owner = [], []
    for r_idx, (_, _, resp) in enumerate(grupo):
        for ch in trocear(resp):
            flat.append(ch); owner.append(r_idx)
    trads = traducir(flat)
    ens = ["" for _ in grupo]
    for ci, ri in enumerate(owner):
        ens[ri] = (ens[ri] + " " + trads[ci]).strip()
    filas = [(grupo[r][0], grupo[r][1], ens[r]) for r in range(len(grupo))]
    execute_values(cur, """
        UPDATE resultados_llm SET respuesta_es = d.t
        FROM (VALUES %s) AS d(id, brazo, t)
        WHERE resultados_llm.id = d.id::uuid AND resultados_llm.brazo = d.brazo
    """, filas)
    conn.commit()                       # ← guarda CADA grupo (resumible)
    hechas += len(grupo)
    eta = (time.time()-t_ini)/hechas*(len(pend)-hechas)
    print(f"  {hechas:>5}/{len(pend)} respuestas  ETA={eta/60:.0f}min")

cur.execute("SELECT brazo, COUNT(*), COUNT(respuesta_es) FROM resultados_llm GROUP BY brazo ORDER BY brazo")
print("\n" + "=" * 60)
print("BACK-TRANSLATION COMPLETADA")
print("=" * 60)
print(f"  {'brazo':<6}{'filas':>7}{'con_resp_es':>13}")
for b, n, ne in cur.fetchall():
    print(f"  {b:<6}{n:>7}{ne:>13}")

cur.close()
conn.close()
