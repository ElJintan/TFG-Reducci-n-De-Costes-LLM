"""
Fase 2.1 — Traducción ES→EN con NLLB-200-distilled-600M.

Lee los prompts es_nativo de la tabla PostgreSQL `prompts`,
traduce cada texto al inglés y guarda los resultados en la
tabla nueva `prompts_en` con las métricas de token.

Soporta checkpoint: si `prompts_en` ya tiene filas, retoma
desde los IDs aún no procesados.

Ejecutar:  python src/traducir.py
Tiempo estimado CPU: 2-5 horas.
"""

import time
import torch

import tiktoken
import psycopg2
from psycopg2.extras import execute_values
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

# ── Configuración ──────────────────────────────────────────────────────────
DB = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
MODEL_ID   = "facebook/nllb-200-distilled-600M"
BATCH_SIZE = 1
MAX_LEN    = 512
SRC_LANG   = "spa_Latn"
TGT_LANG   = "eng_Latn"

enc_gpt4  = tiktoken.get_encoding("cl100k_base")
enc_gpt4o = tiktoken.get_encoding("o200k_base")

print("=" * 60)
print("MÓDULO DE TRADUCCIÓN  —  Fase 2.1")
print("=" * 60)

# ── Conexión y setup de tabla ──────────────────────────────────────────────
conn = psycopg2.connect(**DB)
cur  = conn.cursor()

cur.execute("""
    CREATE TABLE IF NOT EXISTS prompts_en (
        id                   UUID PRIMARY KEY REFERENCES prompts(id),
        texto_en             TEXT,
        n_tok_en_gpt4        INTEGER,
        n_tok_en_gpt4o       INTEGER,
        latencia_traduccion_s REAL
    )
""")
conn.commit()

# ── Prompts pendientes (checkpoint automático) ─────────────────────────────
cur.execute("""
    SELECT p.id, p.texto
    FROM prompts p
    LEFT JOIN prompts_en e ON p.id = e.id
    WHERE p.idioma_origen = 'es_nativo'
      AND e.id IS NULL
    ORDER BY p.n_tok_nllb ASC
""")
pendientes = cur.fetchall()   # [(id, texto), ...]

cur.execute("SELECT COUNT(*) FROM prompts_en")
ya_hechos = cur.fetchone()[0]

print(f"es_nativo total    : {len(pendientes) + ya_hechos:,}")
print(f"Ya traducidos (BD) : {ya_hechos:,}")
print(f"Pendientes         : {len(pendientes):,}")

if not pendientes:
    print("Todos los prompts ya están traducidos.")
    cur.close(); conn.close(); exit(0)

# ── Cargar modelo NLLB ────────────────────────────────────────────────────
print(f"\nCargando modelo {MODEL_ID} …")
print("(primera vez: descarga ~1,2 GB)")
t0 = time.time()
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Dispositivo: {DEVICE.upper()}")

tokenizer_nllb = AutoTokenizer.from_pretrained(MODEL_ID)
modelo_nllb    = AutoModelForSeq2SeqLM.from_pretrained(MODEL_ID, use_safetensors=True).to(DEVICE)
modelo_nllb.eval()
print(f"Modelo listo en {time.time()-t0:.1f}s\n")

# ── Función de traducción por lote ────────────────────────────────────────
def normalizar_es(texto):
    """Quita los signos de apertura ¿ ¡ que descolocan al tokenizador de NLLB.
    Los signos de cierre ? ! se conservan (NLLB los maneja bien).
    Solo afecta a la ENTRADA del traductor; el texto original en BD no cambia."""
    return texto.replace("¿", "").replace("¡", "").strip()


def traducir_lote(textos):
    textos = [normalizar_es(t) for t in textos]
    inputs = tokenizer_nllb(
        textos,
        return_tensors="pt",
        padding=True,
        truncation=True,
        max_length=MAX_LEN,
        src_lang=SRC_LANG,
    )
    inputs = {k: v.to(DEVICE) for k, v in inputs.items()}
    forced_bos = tokenizer_nllb.convert_tokens_to_ids(TGT_LANG)
    outputs = modelo_nllb.generate(
        **inputs,
        forced_bos_token_id=forced_bos,
        max_new_tokens=512,
        num_beams=2,
        no_repeat_ngram_size=3,   # único cambio: corta bucles de repetición
    )
    return tokenizer_nllb.batch_decode(outputs, skip_special_tokens=True)

# ── Bucle principal ───────────────────────────────────────────────────────
n_lotes  = (len(pendientes) + BATCH_SIZE - 1) // BATCH_SIZE
t_inicio = time.time()

for i in range(0, len(pendientes), BATCH_SIZE):
    lote    = pendientes[i : i + BATCH_SIZE]
    ids     = [r[0] for r in lote]
    textos  = [r[1] for r in lote]

    t_lote       = time.time()
    traducciones = traducir_lote(textos)
    lat          = (time.time() - t_lote) / len(lote)

    filas = [
        (
            id_,
            trad,
            len(enc_gpt4.encode(trad)),
            len(enc_gpt4o.encode(trad)),
            round(lat, 3),
        )
        for id_, trad in zip(ids, traducciones)
    ]
    execute_values(cur, """
        INSERT INTO prompts_en (id, texto_en, n_tok_en_gpt4, n_tok_en_gpt4o, latencia_traduccion_s)
        VALUES %s
        ON CONFLICT (id) DO NOTHING
    """, filas)
    conn.commit()

    lote_num = i // BATCH_SIZE + 1
    pct      = lote_num / n_lotes * 100
    elapsed  = time.time() - t_inicio
    eta      = (elapsed / lote_num) * (n_lotes - lote_num)
    print(f"  Lote {lote_num:>4}/{n_lotes} ({pct:5.1f}%)  "
          f"lat={lat:.2f}s/prompt  ETA={eta/60:.0f}min")

# ── Estadísticas finales ───────────────────────────────────────────────────
cur.execute("""
    SELECT
        COUNT(*)                                      AS total,
        SUM(p.n_tok_gpt4)                             AS tok_es,
        SUM(e.n_tok_en_gpt4)                          AS tok_en,
        ROUND(AVG(e.latencia_traduccion_s)::numeric, 3) AS lat_media
    FROM prompts_en e
    JOIN prompts p ON e.id = p.id
""")
row = cur.fetchone()
ahorro = (1 - row[2] / row[1]) * 100

print("\n" + "=" * 60)
print("TRADUCCIÓN COMPLETADA")
print("=" * 60)
print(f"Prompts traducidos : {row[0]:,}")
print(f"Tokens ES (GPT-4)  : {row[1]:,}")
print(f"Tokens EN (GPT-4)  : {row[2]:,}")
print(f"Ahorro bruto       : {ahorro:.1f}%")
print(f"Latencia media     : {row[3]}s/prompt")
print(f"Tabla destino      : prompts_en (PostgreSQL · tfg)")

cur.close()
conn.close()
