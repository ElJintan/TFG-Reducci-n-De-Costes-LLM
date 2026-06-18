"""
Tokeniza el corpus con el tokenizador REAL de qwen2.5 (el modelo usado vía Ollama
en el experimento) para poder añadirlo a la comparativa de tokenizadores de la EDA.

IMPORTANTE: usa el tokenizador limpio (sin la plantilla de chat). NO confundir con
resultados_llm.tok_in, que incluye el overhead de la plantilla de Ollama y exagera
la fertilidad (~2,66). Aquí se mide la tokenización pura del prompt.

Guarda los conteos en una TABLA APARTE (`tok_qwen`) para no modificar el corpus
congelado (`prompts`). Requiere internet la primera vez (descarga el tokenizador,
unos pocos MB). Proceso de segundos. Lánzalo tú:
    python src/03_analisis/bench_tokenizer_qwen.py
"""
import sys
import psycopg2
from transformers import AutoTokenizer

sys.stdout.reconfigure(encoding="utf-8")
DB = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
MODEL = "Qwen/Qwen2.5-3B"

print(f"Cargando tokenizador {MODEL} …")
tok = AutoTokenizer.from_pretrained(MODEL)

conn = psycopg2.connect(**DB); cur = conn.cursor()
cur.execute("""
    CREATE TABLE IF NOT EXISTS tok_qwen (
        id UUID PRIMARY KEY,
        n_tok_qwen INTEGER
    )
""")
conn.commit()

cur.execute("SELECT id, texto, n_palabras FROM prompts")
filas = cur.fetchall()
print(f"Tokenizando {len(filas):,} prompts (sin plantilla de chat)…")

buf, tot_tok, tot_pal = [], 0, 0
for id_, texto, npal in filas:
    n = len(tok.encode(texto, add_special_tokens=False))
    buf.append((id_, n)); tot_tok += n; tot_pal += (npal or 0)

cur.executemany(
    "INSERT INTO tok_qwen (id, n_tok_qwen) VALUES (%s,%s) "
    "ON CONFLICT (id) DO UPDATE SET n_tok_qwen=EXCLUDED.n_tok_qwen", buf)
conn.commit(); conn.close()

print(f"Listo. Guardado en tabla tok_qwen ({len(buf):,} filas).")
print(f"  tokens qwen totales: {tot_tok:,}  ·  media: {tot_tok/len(buf):.1f}")
print(f"  fertilidad qwen (limpia): {tot_tok/tot_pal:.2f} tok/palabra")
print("  -> avísame y añado qwen a la figura 03 de la EDA.")
