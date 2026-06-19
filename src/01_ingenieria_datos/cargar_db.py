"""
Paso 6 — Carga del corpus en PostgreSQL.

Recrea el esquema relacional (tablas fuentes + prompts) y carga
raw/corpus_final.jsonl en la base de datos local `tfg`.

ATENCIÓN: hace DROP TABLE de prompts y fuentes antes de recrearlas.
Solo ejecutar una vez o cuando se quiera reinicializar la BD.

Ejecutar:  python src/01_ingenieria_datos/cargar_db.py
"""

import json
import psycopg2
from psycopg2.extras import execute_values

RUTA = "raw/corpus_final.jsonl"

conn = psycopg2.connect(host="localhost", dbname="tfg", user="postgres", password="postgres")
cur = conn.cursor()

# ── Esquema relacional ────────────────────────────────────────────────────
cur.execute("""
DROP TABLE IF EXISTS prompts;
DROP TABLE IF EXISTS fuentes;

CREATE TABLE fuentes (
    fuente   TEXT PRIMARY KEY,
    licencia TEXT,
    url      TEXT
);

CREATE TABLE prompts (
    id                UUID PRIMARY KEY,
    fuente            TEXT REFERENCES fuentes(fuente),
    texto             TEXT NOT NULL,
    idioma_origen     TEXT,
    n_palabras        INT,
    n_caracteres      INT,
    n_tok_gpt4        INT,
    n_tok_gpt4o       INT,
    n_tok_nllb        INT,
    fertilidad_gpt4   REAL,
    tarea             TEXT,
    tarea_metodo      TEXT,
    tarea_confianza   REAL,
    complejidad_frase REAL,
    guiraud           REAL,
    fecha_descarga    DATE
);
""")

# ── Leer corpus ─────────────────────────────────────────────────────────
regs = [json.loads(l) for l in open(RUTA, encoding="utf-8")]

# ── Cargar catalogo de fuentes (distintas) ─────────────────────────────
fuentes = {}
for r in regs:
    if r["fuente"] not in fuentes:
        fuentes[r["fuente"]] = (r["fuente"], r.get("licencia"), r.get("url_fuente"))

execute_values(cur,
    "INSERT INTO fuentes (fuente, licencia, url) VALUES %s",
    list(fuentes.values()))

# ── Cargar prompts ────────────────────────────────────────────────────
filas = [(
    r["id"], r["fuente"], r["texto"], r.get("idioma_origen"),
    r.get("n_palabras"), r.get("n_caracteres"),
    r.get("n_tok_gpt4"), r.get("n_tok_gpt4o"), r.get("n_tok_nllb_entrada"),
    r.get("fertilidad_gpt4"), r.get("tarea"), r.get("tarea_metodo"),
    r.get("tarea_confianza"), r.get("complejidad_frase"), r.get("guiraud"),
    r.get("fecha_descarga"),
) for r in regs]

execute_values(cur, """
    INSERT INTO prompts (id, fuente, texto, idioma_origen, n_palabras, n_caracteres,
        n_tok_gpt4, n_tok_gpt4o, n_tok_nllb, fertilidad_gpt4, tarea, tarea_metodo,
        tarea_confianza, complejidad_frase, guiraud, fecha_descarga)
    VALUES %s""", filas)

conn.commit()

# ── Verificacion ──────────────────────────────────────────────────────
cur.execute("SELECT COUNT(*) FROM prompts;")
print(f"Prompts cargados: {cur.fetchone()[0]:,}")
cur.execute("SELECT COUNT(*) FROM fuentes;")
print(f"Fuentes:          {cur.fetchone()[0]}")

print("\nComprobacion (consulta SQL de ejemplo):")
cur.execute("""
    SELECT tarea, COUNT(*) n, ROUND(AVG(n_tok_gpt4)) tokens_medios
    FROM prompts GROUP BY tarea ORDER BY n DESC LIMIT 5;
""")
print(f"  {'tarea':<16}{'n':>6}{'tok_medios':>12}")
for tarea, n, tok in cur.fetchall():
    print(f"  {tarea:<16}{n:>6,}{int(tok):>12}")

cur.close()
conn.close()
print("\nBase de datos lista.")
