"""
Pilar 3 — Consolidación de las cifras CANÓNICAS para el entregable de negocio.

Reúne en una sola corrida los KPI que responden a cada objetivo del anteproyecto,
leídos directamente de la BD (fuente de verdad). Solo lectura.
Ejecutar: python src/03_analisis/resumen_pilar3.py
"""
import sys, psycopg2
sys.stdout.reconfigure(encoding="utf-8")
DB = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
c = psycopg2.connect(**DB); cur = c.cursor()

def one(q, p=()):
    cur.execute(q, p); return cur.fetchone()

def pct(x, base):
    return (1 - x / base) * 100

print("=" * 70)
print("OE1 — CORPUS")
print("=" * 70)
tot = one("SELECT count(*) FROM prompts")[0]
nat = one("SELECT count(*) FROM prompts WHERE idioma_origen='es_nativo'")[0]
print(f"  total prompts: {tot:,}  | es_nativo: {nat:,}  | mínimo anteproyecto: 5.000  (x{tot/5000:.1f})")
cur.execute("SELECT tarea, count(*) FROM prompts WHERE idioma_origen='es_nativo' GROUP BY tarea ORDER BY 2 DESC")
print("  reparto por tarea:", ", ".join(f"{t}={k}" for t, k in cur.fetchall()))

print("\n" + "=" * 70)
print("OE2/OE3/OE6 — AHORRO DE ENTRADA POR BRAZO (tokens reales)")
print("=" * 70)
row = one("""
WITH base AS (
  SELECT p.n_tok_gpt4 a4, p.n_tok_gpt4o ao,
         e.n_tok_en_gpt4 b4, e.n_tok_en_gpt4o bo,
         c.n_tok_comp_gpt4 c4, c.n_tok_comp_gpt4o co,
         d.n_tok_comp_gpt4 d4, d.n_tok_comp_gpt4o dd
  FROM prompts p
  JOIN prompts_en e ON p.id=e.id
  JOIN prompts_es_comp c ON p.id=c.id
  JOIN prompts_en_comp d ON p.id=d.id
  WHERE p.idioma_origen='es_nativo'
)
SELECT sum(a4),sum(b4),sum(c4),sum(d4),sum(ao),sum(bo),sum(co),sum(dd),count(*) FROM base
""")
a4, b4, c4, d4, ao, bo, co, do, n = row
print(f"  n={n}")
print(f"  cl100k (GPT-4):   B traducir {pct(b4,a4):+.1f}%  | C comprimir {pct(c4,a4):+.1f}%  | D pipeline {pct(d4,a4):+.1f}%")
print(f"  o200k (GPT-4o/5): B traducir {pct(bo,ao):+.1f}%  | C comprimir {pct(co,ao):+.1f}%  | D pipeline {pct(do,ao):+.1f}%")

print("\n" + "=" * 70)
print("OE2 — TRADUCCIÓN: fidelidad y latencia")
print("=" * 70)
r = one("SELECT avg(similitud_es_en), percentile_cont(0.5) WITHIN GROUP (ORDER BY similitud_es_en), "
        "avg(latencia_traduccion_s) FROM prompts_en")
print(f"  fidelidad ES↔EN: media {r[0]:.3f}  mediana {r[1]:.3f}  | latencia media {r[2]:.3f} s/prompt")

print("\n" + "=" * 70)
print("OE3 — COMPRESIÓN: cuántos comprimen y fidelidad")
print("=" * 70)
ce = one("SELECT count(*) FILTER (WHERE comprimido), count(*), avg(similitud) FILTER (WHERE comprimido) FROM prompts_es_comp")
print(f"  ES comprimidos: {ce[0]:,}/{ce[1]:,} ({ce[0]/ce[1]*100:.1f}%)  | fidelidad media {ce[2]:.3f}")
cn = one("SELECT count(*) FILTER (WHERE comprimido), count(*), avg(similitud) FILTER (WHERE comprimido) FROM prompts_en_comp")
print(f"  EN comprimidos: {cn[0]:,}/{cn[1]:,} ({cn[0]/cn[1]*100:.1f}%)  | fidelidad media {cn[2]:.3f}")

print("\n" + "=" * 70)
print("OE4 — ROUTER EN CASCADA (estado final, 0 prompts rotos)")
print("=" * 70)
cur.execute("SELECT estado_final, count(*) FROM decision_pipeline GROUP BY estado_final ORDER BY 2 DESC")
for est, k in cur.fetchall():
    print(f"  {est:<16} {k:>5} ({k/n*100:.1f}%)")
r = one("SELECT sum(n_tok_es), sum(n_tok_final), avg(fidelidad_final) FROM decision_pipeline")
print(f"  ahorro entrada router: {pct(r[1],r[0]):+.1f}%  | fidelidad media final {r[2]:.3f}")

print("\n" + "=" * 70)
print("OE2/3/6 — SALIDA y CALIDAD (experimento qwen, 1.000×4)")
print("=" * 70)
cur.execute("""SELECT brazo, avg(tok_in), avg(tok_out), avg(sim_resp_vs_a), avg(sim_circuito_es)
               FROM resultados_llm WHERE respuesta IS NOT NULL AND respuesta<>''
               GROUP BY brazo ORDER BY brazo""")
print(f"  {'brazo':<6}{'tok_in':>9}{'tok_out':>9}{'sim_vs_A':>10}{'sim_ES':>9}")
for b, ti, to, s, se in cur.fetchall():
    s  = f"{s:.3f}" if s is not None else "—"
    se = f"{se:.3f}" if se is not None else "—"
    print(f"  {b:<6}{ti:>9.1f}{to:>9.1f}{s:>10}{se:>9}")
print("  NOTA: para brazos traducidos (B,D) la calidad JUSTA es sim_ES (sim_circuito_es,")
print("  respuesta retro-traducida a ES); sim_vs_A mezcla idioma. A2=suelo de ruido 0,825.")

c.close()
print("\n(coste/€ y bruto vs neto: ver cost_negocio.py, cost_escenarios.py, cost_neto.py)")
