"""
Router adaptativo en cascada con fallback — arquitectura central del pipeline.

Para cada prompt nativo decide su FORMA FINAL aplicando solo lo que preserva el
significado (fidelidad >= UMBRAL), con fallback seguro al español original:

  CAPA 1 (traducir):  sim(ES, EN) >= UMBRAL ?  -> rama inglés   : rama español
  CAPA 2 (comprimir): en la rama elegida, ¿la versión comprimida conserva
                       el significado respecto al ES original? -> comprimir : dejar

Estados finales: EN_comprimido / EN / ES_comprimido / ES_original

Escribe la decisión en la tabla `decision_pipeline` y reporta el ahorro realista
del router (con garantía de cero prompts rotos) frente al baseline y al pipeline
ingenuo (comprimir-traducir todo a ciegas).

Ejecutar:  python src/02_pipeline/router_cascada.py
"""

import sys
import psycopg2
from psycopg2.extras import execute_values

sys.stdout.reconfigure(encoding="utf-8")

DB     = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
UMBRAL = 0.80   # conservador: prioriza no romper prompts

print("=" * 60)
print(f"ROUTER ADAPTATIVO EN CASCADA  (umbral fidelidad = {UMBRAL})")
print("=" * 60)

conn = psycopg2.connect(**DB)
cur  = conn.cursor()

# Traer todo lo necesario para los 9.700 nativos, unido por id
cur.execute("""
    SELECT
        p.id,
        p.n_tok_gpt4                         AS tok_es,
        e.n_tok_en_gpt4                      AS tok_en,
        e.similitud_es_en                    AS fid_tr,
        ce.texto_comp IS NOT NULL            AS hay_es_comp,
        ce.comprimido                        AS comp_es,
        ce.n_tok_comp_gpt4                   AS tok_es_comp,
        ce.similitud                         AS fid_es_comp,
        cn.comprimido                        AS comp_en,
        cn.n_tok_comp_gpt4                   AS tok_en_comp,
        cn.similitud_vs_es                   AS fid_en_comp
    FROM prompts p
    JOIN prompts_en e       ON p.id = e.id
    JOIN prompts_es_comp ce ON p.id = ce.id
    JOIN prompts_en_comp cn ON p.id = cn.id
    WHERE p.idioma_origen = 'es_nativo'
""")
filas = cur.fetchall()
print(f"Prompts a enrutar: {len(filas):,}\n")

decisiones = []
for (id_, tok_es, tok_en, fid_tr,
     hay_es_comp, comp_es, tok_es_comp, fid_es_comp,
     comp_en, tok_en_comp, fid_en_comp) in filas:

    # ── CAPA 1: ¿la traducción conserva el significado? ──────────────
    if fid_tr is not None and fid_tr >= UMBRAL:
        # Rama inglés. ── CAPA 2: ¿comprimir el inglés? ──
        if comp_en and fid_en_comp is not None and fid_en_comp >= UMBRAL:
            estado, tok_fin, fid_fin = "EN_comprimido", tok_en_comp, fid_en_comp
        else:
            estado, tok_fin, fid_fin = "EN", tok_en, fid_tr
    else:
        # Rama español (la traducción rompía). ── CAPA 2: ¿comprimir el español? ──
        if comp_es and fid_es_comp is not None and fid_es_comp >= UMBRAL:
            estado, tok_fin, fid_fin = "ES_comprimido", tok_es_comp, fid_es_comp
        else:
            estado, tok_fin, fid_fin = "ES_original", tok_es, 1.0

    decisiones.append((id_, estado, tok_fin, fid_fin, tok_es))

# ── Guardar en tabla decision_pipeline ───────────────────────────────
cur.execute("""
    DROP TABLE IF EXISTS decision_pipeline;
    CREATE TABLE decision_pipeline (
        id              UUID PRIMARY KEY REFERENCES prompts(id),
        estado_final    TEXT,
        n_tok_final     INTEGER,
        fidelidad_final REAL,
        n_tok_es        INTEGER
    );
""")
execute_values(cur,
    "INSERT INTO decision_pipeline (id, estado_final, n_tok_final, fidelidad_final, n_tok_es) VALUES %s",
    decisiones)
conn.commit()

# ── Informe ──────────────────────────────────────────────────────────
import collections
dist = collections.Counter(d[1] for d in decisiones)
tot_es  = sum(d[4] for d in decisiones)
tot_fin = sum(d[2] for d in decisiones)

print("=== DISTRIBUCIÓN DE ESTADOS FINALES ===")
orden = ["EN_comprimido", "EN", "ES_comprimido", "ES_original"]
etiq = {
    "EN_comprimido": "pipeline completo (traducido+comprimido)",
    "EN":            "solo traducido (compresión no aportaba/rompía)",
    "ES_comprimido": "español comprimido (traducción rompía)",
    "ES_original":   "fallback español (nada aplicable)",
}
for est in orden:
    n = dist.get(est, 0)
    print(f"  {est:<15}: {n:>5,} ({n/len(decisiones)*100:5.1f}%)  {etiq[est]}")

# Ahorro del router
print("\n=== AHORRO DEL ROUTER (garantía: 0 prompts rotos) ===")
print(f"  Tokens baseline (ES): {tot_es:,}")
print(f"  Tokens con router   : {tot_fin:,}")
print(f"  AHORRO REALISTA     : {(1-tot_fin/tot_es)*100:.1f}%")

# Comparación con el pipeline ingenuo (todo a EN_comp) y solo traducción
cur.execute("""
    SELECT SUM(cn.n_tok_comp_gpt4), SUM(e.n_tok_en_gpt4)
    FROM prompts p
    JOIN prompts_en e ON p.id=e.id
    JOIN prompts_en_comp cn ON p.id=cn.id
    WHERE p.idioma_origen='es_nativo'
""")
naive_d, naive_b = cur.fetchone()
print("\n=== COMPARATIVA ===")
print(f"  Pipeline INGENUO (todo→EN_comp): {(1-naive_d/tot_es)*100:.1f}%  pero rompe prompts")
print(f"  Solo traducir todo (→EN)       : {(1-naive_b/tot_es)*100:.1f}%")
print(f"  ROUTER (calidad garantizada)   : {(1-tot_fin/tot_es)*100:.1f}%  con 0 prompts rotos")

# Fidelidad media del resultado final del router
fid_media = sum(d[3] for d in decisiones) / len(decisiones)
print(f"\n  Fidelidad media del resultado final: {fid_media:.3f}")

cur.close()
conn.close()
print("\nDecisiones guardadas en tabla decision_pipeline")
