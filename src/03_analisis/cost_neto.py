"""
Pilar 3 — RECONCILIACIÓN del objetivo 6: ahorro BRUTO vs NETO.

El anteproyecto (objetivo 6) prometió cuantificar el ahorro "bruto y neto,
descontando los costes adicionales que introducen los módulos de traducción y
compresión". El proyecto adoptó la premisa "preproceso local = gratis". Este
script reconcilia ambas cosas de forma honesta: CUANTIFICA el coste de cómputo
de los módulos y muestra bruto vs neto, en lugar de asumir cero.

Hallazgo: el coste de cómputo es pequeño pero NO siempre despreciable. Depende de
  (a) el hardware: propio amortizado (~0) vs GPU cloud por horas;
  (b) el modelo de LLM: con un modelo barato pesa más en % de la factura;
  (c) el batching: en producción se procesa por lotes (mucho más barato/prompt).

Latencia de traducción: REAL, leída de prompts_en.latencia_traduccion_s.
Latencia de compresión: no se persistió en la BD -> parámetro (conservador =
  latencia de traducción). Refinar con src/03_analisis/bench_latencia_compresion.py.

Solo lectura + tiktoken (instantáneo).  Ejecutar: python src/03_analisis/cost_neto.py
"""

import sys
import tiktoken
import psycopg2
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")

DB  = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
ARM = {"ES_original": "A", "EN": "B", "ES_comprimido": "C", "EN_comprimido": "D"}
enc = tiktoken.get_encoding("o200k_base")   # proxy de tokenizador moderno

# Precios USD por 1M tokens (entrada, salida) — junio 2026
PRECIOS = {
    "GPT-5.5":               (5.00, 30.00),
    "GPT-5.4":               (2.50, 15.00),
    "GPT-5.4-mini":          (0.75,  4.50),
    "Gemini-3.5-Flash":      (1.50,  9.00),
    "Gemini-3.1-Flash-Lite": (0.25,  1.50),
    "Claude-Haiku-4.5":      (1.00,  5.00),
    "Claude-Sonnet-4.6":     (3.00, 15.00),
}

# Tarifas de GPU cloud on-demand (USD/hora), representativas mediados 2026.
GPU_RATES = {"T4 (~$0.35/h)": 0.35, "L4 (~$0.70/h)": 0.70, "A10G (~$1.00/h)": 1.00}
GPU_REF   = "L4 (~$0.70/h)"   # tarifa de referencia para las tablas de neto

# Latencia de COMPRESIÓN (s/prompt). MEDIDA con bench_latencia_compresion.py
# (2026-06-17, GTX1060, muestra 300 compresibles): media 0.152s, mediana 0.148s.
LAT_COMP_DEFAULT = 0.152

# ── Latencia de traducción REAL desde la BD ─────────────────────────────
conn = psycopg2.connect(**DB); cur = conn.cursor()
cur.execute("SELECT AVG(latencia_traduccion_s), "
            "percentile_cont(0.5) WITHIN GROUP (ORDER BY latencia_traduccion_s) "
            "FROM prompts_en WHERE latencia_traduccion_s IS NOT NULL")
LAT_TR, LAT_TR_MED = (float(x) for x in cur.fetchone())
LAT_COMP = LAT_COMP_DEFAULT if LAT_COMP_DEFAULT else LAT_TR

# ── Tokens por brazo + estado del router (medias sobre los 1.000) ────────
cur.execute("""
    SELECT r.id, r.brazo, r.texto_enviado, r.respuesta, d.estado_final
    FROM resultados_llm r JOIN decision_pipeline d ON r.id=d.id
    WHERE r.brazo IN ('A','B','C','D') AND r.respuesta IS NOT NULL AND r.respuesta<>''
""")
tok = defaultdict(dict); estado = {}
for id_, b, env, resp, est in cur.fetchall():
    tok[id_][b] = (len(enc.encode(env)), len(enc.encode(resp)))
    estado[id_] = est
conn.close()
ids = [i for i in tok if len(tok[i]) == 4]
n = len(ids)

# Módulos usados por cada estado final del router
MODULOS_ESTADO = {"ES_original": (0,0), "EN": (1,0), "ES_comprimido": (0,1), "EN_comprimido": (1,1)}

def tokens_estrategia(brazo_de):
    si = so = 0
    for i in ids:
        b = brazo_de(i); si += tok[i][b][0]; so += tok[i][b][1]
    return si/n, so/n

# (in_medio, out_medio) por estrategia
BRAZO = {"A baseline": lambda i: "A", "B traducir": lambda i: "B",
         "C comprimir": lambda i: "C", "D pipeline": lambda i: "D",
         "ROUTER": lambda i: ARM[estado[i]]}
toks = {k: tokens_estrategia(v) for k, v in BRAZO.items()}

def coste_modulo_por_prompt(estrategia, rate):
    """USD de cómputo GPU por prompt para una estrategia, a una tarifa dada."""
    c_tr, c_cp = LAT_TR/3600*rate, LAT_COMP/3600*rate
    if estrategia == "B traducir":  return c_tr
    if estrategia == "C comprimir": return c_cp
    if estrategia == "D pipeline":  return c_tr + c_cp
    if estrategia == "ROUTER":
        tot = 0.0
        for i in ids:
            usa_tr, usa_cp = MODULOS_ESTADO[estado[i]]
            tot += usa_tr*c_tr + usa_cp*c_cp
        return tot/n
    return 0.0

def coste_llm_por_prompt(modelo, in_m, out_m):
    pin, pout = PRECIOS[modelo]
    return (in_m*pin + out_m*pout)/1e6

# ════════════════════════════════════════════════════════════════════════
print("=" * 78)
print("RECONCILIACIÓN OBJETIVO 6 — AHORRO BRUTO vs NETO  (coste de cómputo de módulos)")
print("=" * 78)
print(f"  Latencia traducción (BD, GTX1060): media={LAT_TR:.3f}s  mediana={LAT_TR_MED:.3f}s/prompt")
lab = "medida (bench)" if LAT_COMP_DEFAULT else "asumida = traducción, conservadora"
print(f"  Latencia compresión ({lab}): {LAT_COMP:.3f}s/prompt")
print(f"  Tokens medidos baseline (corpus, chatbot): entrada={toks['A baseline'][0]:.0f}  salida={toks['A baseline'][1]:.0f}")

# 1) Coste de cómputo por prompt (céntimos USD) según tarifa GPU
print("\n" + "-" * 78)
print("1) COSTE DE CÓMPUTO POR PROMPT  (¢ USD, single-prompt = cota superior)")
print("-" * 78)
print(f"  {'tarifa GPU':<18}{'traducir':>11}{'comprimir':>11}{'pipeline D':>12}{'router':>11}")
for nom, rate in GPU_RATES.items():
    cB = coste_modulo_por_prompt("B traducir", rate)*100
    cC = coste_modulo_por_prompt("C comprimir", rate)*100
    cD = coste_modulo_por_prompt("D pipeline", rate)*100
    cR = coste_modulo_por_prompt("ROUTER", rate)*100
    print(f"  {nom:<18}{cB:>10.4f}¢{cC:>10.4f}¢{cD:>11.4f}¢{cR:>10.4f}¢")

# 2) Coste de cómputo como % de la factura del LLM (pipeline D, tarifa ref)
print("\n" + "-" * 78)
print(f"2) PESO DEL CÓMPUTO EN LA FACTURA  (pipeline D, GPU {GPU_REF}, carga chatbot medida)")
print("-" * 78)
rate = GPU_RATES[GPU_REF]
cmp_D = coste_modulo_por_prompt("D pipeline", rate)
print(f"  {'modelo LLM':<24}{'LLM $/prompt':>14}{'cómputo':>11}{'% factura':>11}")
for m in PRECIOS:
    llm = coste_llm_por_prompt(m, *toks["D pipeline"])
    pct = cmp_D / (llm + cmp_D) * 100 if (llm+cmp_D) else 0
    print(f"  {m:<24}{llm*100:>12.4f}¢{cmp_D*100:>10.4f}¢{pct:>10.1f}%")

# 3) Ahorro BRUTO vs NETO del router por modelo (tarifa ref)
print("\n" + "-" * 78)
print(f"3) AHORRO ROUTER: BRUTO vs NETO  (GPU {GPU_REF}, carga chatbot medida)")
print("-" * 78)
print(f"  {'modelo LLM':<24}{'bruto':>10}{'neto':>10}{'merma':>10}")
cmp_R = coste_modulo_por_prompt("ROUTER", rate)
for m in PRECIOS:
    base = coste_llm_por_prompt(m, *toks["A baseline"])
    rout = coste_llm_por_prompt(m, *toks["ROUTER"])
    bruto = (1 - rout/base)*100
    neto  = (1 - (rout+cmp_R)/base)*100
    print(f"  {m:<24}{bruto:>9.1f}%{neto:>9.1f}%{bruto-neto:>9.1f}pp")

# 4) Nota sobre back-translation de la respuesta
print("\n" + "-" * 78)
print("4) CAVEAT: back-translation de la respuesta")
print("-" * 78)
out_extra = LAT_TR/3600*rate  # 2ª pasada de traducción (orden de magnitud)
print(f"  Si el caso de uso exige devolver la respuesta en ES, las rutas con")
print(f"  traducción añaden una 2ª pasada NMT sobre la salida (más larga que la")
print(f"  entrada). Coste extra ~{out_extra*100:.4f}¢/prompt o más -> en chatbot puede")
print(f"  igualar o superar al cómputo de entrada. Refleja por qué el método se")
print(f"  recomienda con salida EN aceptable o en cargas input-heavy.")

# 5) Reconciliación final
print("\n" + "=" * 78)
print("5) LECTURA DE NEGOCIO")
print("=" * 78)
print("  · Hardware PROPIO amortizado: coste marginal ~ electricidad => bruto ≈ neto.")
print("  · GPU CLOUD single-prompt (cota superior, arriba): cómputo despreciable")
print("    para modelos caros; material solo con modelos MUY baratos en chatbot.")
print("  · GPU CLOUD batched (producción real): el throughput sube 1-2 órdenes de")
print("    magnitud => el coste/prompt cae muy por debajo de la cota superior.")
print("  · El cómputo solo 'muerde' en el mismo rincón (modelo barato + chatbot)")
print("    donde el pipeline YA aporta poco. Donde el pipeline rinde (input-heavy,")
print("    modelos caros), bruto ≈ neto. La premisa 'preproceso barato' se sostiene,")
print("    pero cuantificada, no asumida como cero.")
