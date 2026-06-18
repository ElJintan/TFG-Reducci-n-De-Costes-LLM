"""
Análisis de sensibilidad del router al umbral de fidelidad.

Recalcula el router en cascada para varios umbrales y mide cómo cambian el
ahorro, la composición de estados y la calidad. Responde: ¿cuán arriesgado es
mover el umbral arriba (más prudente, menos ahorro) o abajo (más ahorro, más
riesgo de degradar)?

Guarda la curva en la tabla `router_sensibilidad` y un CSV en
`data/router_sensibilidad.csv`. Lógica pura sobre BD (segundos, sin GPU).

Ejecutar:  python src/02_pipeline/router_sensibilidad.py
"""

import sys
import csv
import collections
from pathlib import Path
import psycopg2
from psycopg2.extras import execute_values

sys.stdout.reconfigure(encoding="utf-8")

DB       = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
UMBRALES = [0.65, 0.70, 0.75, 0.80, 0.85, 0.90]

print("=" * 70)
print("SENSIBILIDAD DEL ROUTER AL UMBRAL DE FIDELIDAD")
print("=" * 70)

conn = psycopg2.connect(**DB)
cur  = conn.cursor()

# Cargar una sola vez todos los datos necesarios
cur.execute("""
    SELECT
        p.n_tok_gpt4        AS tok_es,
        e.n_tok_en_gpt4     AS tok_en,
        e.similitud_es_en   AS fid_tr,
        ce.comprimido       AS comp_es,
        ce.n_tok_comp_gpt4  AS tok_es_comp,
        ce.similitud        AS fid_es_comp,
        cn.comprimido       AS comp_en,
        cn.n_tok_comp_gpt4  AS tok_en_comp,
        cn.similitud_vs_es  AS fid_en_comp
    FROM prompts p
    JOIN prompts_en e       ON p.id = e.id
    JOIN prompts_es_comp ce ON p.id = ce.id
    JOIN prompts_en_comp cn ON p.id = cn.id
    WHERE p.idioma_origen = 'es_nativo'
""")
datos = cur.fetchall()
n = len(datos)
tot_es = sum(r[0] for r in datos)


def enrutar(fila, U):
    (tok_es, tok_en, fid_tr, comp_es, tok_es_comp, fid_es_comp,
     comp_en, tok_en_comp, fid_en_comp) = fila
    if fid_tr is not None and fid_tr >= U:                       # CAPA 1
        if comp_en and fid_en_comp is not None and fid_en_comp >= U:   # CAPA 2 EN
            return "EN_comprimido", tok_en_comp, fid_en_comp
        return "EN", tok_en, fid_tr
    else:                                                         # rama ES
        if comp_es and fid_es_comp is not None and fid_es_comp >= U:   # CAPA 2 ES
            return "ES_comprimido", tok_es_comp, fid_es_comp
        return "ES_original", tok_es, 1.0


# ── Barrido ───────────────────────────────────────────────────────────
resultados = []
print(f"\n{'umbral':>7}{'ahorro':>8}{'EN_cmp':>8}{'EN':>7}{'ES_cmp':>8}{'ES_org':>8}{'fid.med':>9}{'transf':>8}")
prev_ahorro = None
for U in UMBRALES:
    dist = collections.Counter()
    tot_fin = 0
    suma_fid = 0.0
    for fila in datos:
        estado, tok_fin, fid_fin = enrutar(fila, U)
        dist[estado] += 1
        tot_fin += tok_fin
        suma_fid += fid_fin
    ahorro = (1 - tot_fin / tot_es) * 100
    fid_media = suma_fid / n
    transformado = (n - dist["ES_original"]) / n * 100
    pe = lambda k: dist[k] / n * 100
    resultados.append((U, round(ahorro, 2), pe("EN_comprimido"), pe("EN"),
                       pe("ES_comprimido"), pe("ES_original"), round(fid_media, 3), round(transformado, 1)))
    print(f"{U:>7.2f}{ahorro:>7.1f}%{pe('EN_comprimido'):>7.1f}%{pe('EN'):>6.1f}%"
          f"{pe('ES_comprimido'):>7.1f}%{pe('ES_original'):>7.1f}%{fid_media:>9.3f}{transformado:>7.1f}%")

# ── Guardar tabla + CSV ─────────────────────────────────────────────────
cur.execute("""
    DROP TABLE IF EXISTS router_sensibilidad;
    CREATE TABLE router_sensibilidad (
        umbral REAL PRIMARY KEY, ahorro_pct REAL,
        pct_en_comp REAL, pct_en REAL, pct_es_comp REAL, pct_es_orig REAL,
        fidelidad_media REAL, pct_transformado REAL
    );
""")
execute_values(cur, """INSERT INTO router_sensibilidad
    (umbral, ahorro_pct, pct_en_comp, pct_en, pct_es_comp, pct_es_orig, fidelidad_media, pct_transformado)
    VALUES %s""", resultados)
conn.commit()

Path("data").mkdir(exist_ok=True)
with open("data/router_sensibilidad.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["umbral","ahorro_pct","pct_en_comp","pct_en","pct_es_comp","pct_es_orig","fidelidad_media","pct_transformado"])
    w.writerows(resultados)

# ── Análisis de riesgo (elasticidad) ────────────────────────────────────
print("\n" + "=" * 70)
print("RIESGO DE MOVER EL UMBRAL (cambio marginal por cada +0,05)")
print("=" * 70)
print(f"{'tramo':>14}{'Δ ahorro':>11}{'Δ fallback':>13}{'lectura':>10}")
for i in range(1, len(resultados)):
    u0, a0, _, _, _, f0, _, _ = resultados[i-1]
    u1, a1, _, _, _, f1, _, _ = resultados[i]
    d_ahorro = a1 - a0
    d_fb = f1 - f0
    print(f"  {u0:.2f}→{u1:.2f}{d_ahorro:>+9.1f}pp{d_fb:>+11.1f}pp")

# Distribución de la fidelidad de traducción (dónde está el "acantilado")
print("\n--- ¿Dónde se concentran las traducciones? (sensibilidad de la Capa 1) ---")
cur.execute("""
    SELECT
      SUM(CASE WHEN similitud_es_en < 0.65 THEN 1 ELSE 0 END),
      SUM(CASE WHEN similitud_es_en >= 0.65 AND similitud_es_en < 0.75 THEN 1 ELSE 0 END),
      SUM(CASE WHEN similitud_es_en >= 0.75 AND similitud_es_en < 0.85 THEN 1 ELSE 0 END),
      SUM(CASE WHEN similitud_es_en >= 0.85 THEN 1 ELSE 0 END)
    FROM prompts_en
""")
b1, b2, b3, b4 = cur.fetchone()
tot = b1+b2+b3+b4
print(f"  <0.65 (nunca traducir) : {b1:,} ({b1/tot*100:.1f}%)")
print(f"  0.65-0.75 (zona gris)  : {b2:,} ({b2/tot*100:.1f}%)")
print(f"  0.75-0.85 (zona gris)  : {b3:,} ({b3/tot*100:.1f}%)  <- aquí muerde el umbral")
print(f"  >=0.85 (traducir seguro): {b4:,} ({b4/tot*100:.1f}%)")

cur.close()
conn.close()
print("\nGuardado: tabla router_sensibilidad + data/router_sensibilidad.csv")
