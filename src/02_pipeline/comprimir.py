"""
Fase 2.2 — Compresión semántica con LLMLingua-2 (multilingüe).

Genera los brazos C y D del diseño factorial 2×2, en TABLAS SEPARADAS:
  - Brazo C → tabla `prompts_es_comp`: comprime el prompt ES original (`prompts`)
  - Brazo D → tabla `prompts_en_comp`: comprime la traducción EN       (`prompts_en`)

Estructura del corpus (una BD `tfg`, una tabla por brazo, unidas por `id`):
  prompts (A: ES) · prompts_en (B: EN) · prompts_es_comp (C) · prompts_en_comp (D)

Decisiones de diseño (ver vault):
  - Tasa objetivo: conservar 0.67 de los tokens (-33%)
  - Umbral: prompts < 30 tokens GPT-4 NO se comprimen (no hay margen sin romperlos);
    se copian intactos con su flag a False.

Lee y escribe SIEMPRE sobre PostgreSQL.
Soporta checkpoint: si se interrumpe, retoma por los IDs pendientes.

Ejecutar (proceso largo, ~30-90 min en GPU):
    python src/02_pipeline/comprimir.py
"""

import sys
import time
import tiktoken
import psycopg2
from psycopg2.extras import execute_values
from llmlingua import PromptCompressor

sys.stdout.reconfigure(encoding="utf-8")

DB           = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
MODEL_ID     = "microsoft/llmlingua-2-xlm-roberta-large-meetingbank"
RATE         = 0.67                     # conservar ~2/3 de los tokens
UMBRAL_TOK   = 30                       # no comprimir por debajo de esto
FORCE_TOKENS = ["\n", "?", ".", "!", ","]
COMMIT_CADA  = 100                      # checkpoint en BD

enc_gpt4  = tiktoken.get_encoding("cl100k_base")
enc_gpt4o = tiktoken.get_encoding("o200k_base")

print("=" * 60)
print("MÓDULO DE COMPRESIÓN — Fase 2.2 (LLMLingua-2)")
print("=" * 60)

# ── Tabla destino + checkpoint ─────────────────────────────────────────
conn = psycopg2.connect(**DB)
cur  = conn.cursor()
cur.execute("""
    CREATE TABLE IF NOT EXISTS prompts_es_comp (
        id              UUID PRIMARY KEY REFERENCES prompts(id),
        texto_comp      TEXT,
        n_tok_comp_gpt4  INTEGER,
        n_tok_comp_gpt4o INTEGER,
        comprimido      BOOLEAN
    );
    CREATE TABLE IF NOT EXISTS prompts_en_comp (
        id              UUID PRIMARY KEY REFERENCES prompts(id),
        texto_comp      TEXT,
        n_tok_comp_gpt4  INTEGER,
        n_tok_comp_gpt4o INTEGER,
        comprimido      BOOLEAN
    );
""")
conn.commit()

# Pendientes: nativos con traducción que aún no están en AMBAS tablas comprimidas
cur.execute("""
    SELECT p.id, p.texto, p.n_tok_gpt4, e.texto_en, e.n_tok_en_gpt4
    FROM prompts p
    JOIN prompts_en e ON p.id = e.id
    LEFT JOIN prompts_es_comp c ON p.id = c.id
    WHERE p.idioma_origen = 'es_nativo' AND c.id IS NULL
    ORDER BY p.n_tok_gpt4 ASC
""")
pendientes = cur.fetchall()

cur.execute("SELECT COUNT(*) FROM prompts_es_comp")
ya = cur.fetchone()[0]
print(f"Ya comprimidos (BD): {ya:,}")
print(f"Pendientes         : {len(pendientes):,}")

if not pendientes:
    print("Nada que comprimir."); cur.close(); conn.close(); exit(0)

# ── Cargar LLMLingua-2 ─────────────────────────────────────────────────
print(f"\nCargando {MODEL_ID} …")
t0 = time.time()
compressor = PromptCompressor(model_name=MODEL_ID, use_llmlingua2=True, device_map="cuda")
print(f"Modelo listo en {time.time()-t0:.1f}s\n")


def comprimir(texto, n_tok):
    """Devuelve (texto_comprimido, comprimido_bool). No comprime si es corto."""
    if n_tok < UMBRAL_TOK:
        return texto, False
    try:
        r = compressor.compress_prompt(texto, rate=RATE, force_tokens=FORCE_TOKENS)
        comp = r["compressed_prompt"].strip()
        # Salvaguarda: si la compresión vacía o agranda el texto, conservar original
        if not comp or len(comp) > len(texto):
            return texto, False
        return comp, True
    except Exception as e:
        print(f"  [aviso] fallo al comprimir, se conserva original: {e}")
        return texto, False


# ── Bucle principal ────────────────────────────────────────────────────
buf_es, buf_en = [], []
t_inicio = time.time()

for idx, (id_, texto_es, ntok_es, texto_en, ntok_en) in enumerate(pendientes, 1):
    comp_es, flag_es = comprimir(texto_es, ntok_es)
    comp_en, flag_en = comprimir(texto_en, ntok_en)

    buf_es.append((id_, comp_es, len(enc_gpt4.encode(comp_es)),
                   len(enc_gpt4o.encode(comp_es)), flag_es))
    buf_en.append((id_, comp_en, len(enc_gpt4.encode(comp_en)),
                   len(enc_gpt4o.encode(comp_en)), flag_en))

    if idx % COMMIT_CADA == 0 or idx == len(pendientes):
        execute_values(cur, """
            INSERT INTO prompts_es_comp (id, texto_comp, n_tok_comp_gpt4, n_tok_comp_gpt4o, comprimido)
            VALUES %s ON CONFLICT (id) DO NOTHING
        """, buf_es)
        execute_values(cur, """
            INSERT INTO prompts_en_comp (id, texto_comp, n_tok_comp_gpt4, n_tok_comp_gpt4o, comprimido)
            VALUES %s ON CONFLICT (id) DO NOTHING
        """, buf_en)
        conn.commit()
        buf_es.clear(); buf_en.clear()
        pct = idx / len(pendientes) * 100
        eta = (time.time() - t_inicio) / idx * (len(pendientes) - idx)
        print(f"  {idx:>5,}/{len(pendientes):,} ({pct:5.1f}%)  ETA={eta/60:.0f}min")

# ── Estadísticas finales ───────────────────────────────────────────────
cur.execute("""
    SELECT
        COUNT(*),
        SUM(p.n_tok_gpt4)         AS es_orig,
        SUM(c.n_tok_comp_gpt4)    AS es_comp,
        SUM(CASE WHEN c.comprimido THEN 1 ELSE 0 END) AS n_comp_es
    FROM prompts_es_comp c JOIN prompts p ON c.id = p.id
""")
n, es_o, es_c, n_comp = cur.fetchone()
cur.execute("""
    SELECT SUM(e.n_tok_en_gpt4), SUM(c.n_tok_comp_gpt4)
    FROM prompts_en_comp c JOIN prompts_en e ON c.id = e.id
""")
en_o, en_c = cur.fetchone()

print("\n" + "=" * 60)
print("COMPRESIÓN COMPLETADA")
print("=" * 60)
print(f"Prompts procesados        : {n:,}")
print(f"Realmente comprimidos (ES): {n_comp:,}  (resto < {UMBRAL_TOK} tok, intactos)")
print(f"\nBrazo C (ES → ES comprimido) → tabla prompts_es_comp:")
print(f"  Tokens {es_o:,} → {es_c:,}   (ahorro {(1-es_c/es_o)*100:.1f}%)")
print(f"Brazo D (EN → EN comprimido) → tabla prompts_en_comp:")
print(f"  Tokens {en_o:,} → {en_c:,}   (ahorro {(1-en_c/en_o)*100:.1f}%)")

cur.close()
conn.close()
