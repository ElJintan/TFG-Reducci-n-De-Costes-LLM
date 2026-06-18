"""
Pilar 3 — Calculadora de coste en €/$ por estrategia × modelo × volumen.

Usa los tokens reales (entrada+salida) de las respuestas del experimento,
re-tokenizados con o200k (proxy de modelos modernos), y aplica los precios
comerciales de junio 2026. Calcula coste por 1M prompts y por 3 perfiles de
empresa, para cada estrategia (A/B/C/D/router).

Solo lectura + tiktoken (instantáneo).
Ejecutar:  python src/03_analisis/cost_negocio.py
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
    "GPT-5.5":              (5.00, 30.00),
    "GPT-5.4":              (2.50, 15.00),
    "GPT-5.4-mini":         (0.75, 4.50),
    "Gemini-3.5-Flash":     (1.50, 9.00),
    "Gemini-3.1-Flash-Lite":(0.25, 1.50),
    "Claude-Haiku-4.5":     (1.00, 5.00),
    "Claude-Sonnet-4.6":    (3.00, 15.00),
}
# PREMISA del TFG: traducción (NLLB) y compresión (LLMLingua-2) corren en LOCAL, GRATIS.
# El único coste facturado es la llamada al LLM comercial. → coste de módulos = 0.
MODULO_USD = 0.0

# Perfiles de empresa (prompts/mes) — anclados al anteproyecto §5.3:
# "decenas de miles" / "cientos de miles" / "millones" de consultas al mes.
PERFILES = {"Pequeña (30k/mes)": 30_000, "Mediana (300k/mes)": 300_000, "Grande (5M/mes)": 5_000_000}

# ── Tokens por brazo (medias sobre los 1.000) ───────────────────────────
conn = psycopg2.connect(**DB)
cur = conn.cursor()
cur.execute("""
    SELECT r.id, r.brazo, r.texto_enviado, r.respuesta, d.estado_final
    FROM resultados_llm r JOIN decision_pipeline d ON r.id=d.id
    WHERE r.brazo IN ('A','B','C','D') AND r.respuesta IS NOT NULL AND r.respuesta<>''
""")
tok = defaultdict(dict); router = {}
for id_, b, env, resp, est in cur.fetchall():
    tok[id_][b] = (len(enc.encode(env)), len(enc.encode(resp)))
    router[id_] = ARM[est]
conn.close()
ids = [i for i in tok if len(tok[i]) == 4]
n = len(ids)

def tokens_estrategia(sel, transforma):
    """Devuelve (in_medio, out_medio, frac_transformada)."""
    si = so = tr = 0
    for i in ids:
        b = sel(i); si += tok[i][b][0]; so += tok[i][b][1]
        if transforma(i, b): tr += 1
    return si/n, so/n, tr/n

ESTRAT = {
    "A baseline (ES)":     (lambda i: "A", lambda i, b: False),
    "B traducir":          (lambda i: "B", lambda i, b: True),
    "C comprimir ES":      (lambda i: "C", lambda i, b: True),
    "D pipeline":          (lambda i: "D", lambda i, b: True),
    "ROUTER":              (lambda i: router[i], lambda i, b: b != "A"),
}

def coste_por_prompt(modelo, in_m, out_m, frac_tr):
    pin, pout = PRECIOS[modelo]
    return (in_m*pin + out_m*pout)/1e6 + frac_tr*MODULO_USD

print("=" * 78)
print("COSTE POR 1.000.000 DE PROMPTS (USD)  ·  tokens o200k (modelos modernos)")
print("=" * 78)
toks = {nom: tokens_estrategia(*fns) for nom, fns in ESTRAT.items()}
print(f"  Tokens medios baseline: entrada={toks['A baseline (ES)'][0]:.0f}  salida={toks['A baseline (ES)'][1]:.0f}\n")
print(f"  {'modelo':<22}" + "".join(f"{e.split()[0]:>12}" for e in ESTRAT))
for modelo in PRECIOS:
    fila = []
    base = coste_por_prompt(modelo, *toks["A baseline (ES)"]) * 1e6
    for nom in ESTRAT:
        c = coste_por_prompt(modelo, *toks[nom]) * 1e6
        fila.append(c)
    print(f"  {modelo:<22}" + "".join(f"{c:>12,.0f}" for c in fila))

# Ahorro del router vs baseline por modelo
print("\n  Ahorro ROUTER vs baseline (%):")
for modelo in PRECIOS:
    base = coste_por_prompt(modelo, *toks["A baseline (ES)"])
    rout = coste_por_prompt(modelo, *toks["ROUTER"])
    print(f"    {modelo:<22} {(1-rout/base)*100:+6.1f}%")

# ── EL INSIGHT: elección de modelo vs pipeline ──────────────────────────
print("\n" + "=" * 78)
print("INSIGHT: ELECCIÓN DE MODELO vs PIPELINE (coste por 1M prompts, baseline)")
print("=" * 78)
costes_base = {m: coste_por_prompt(m, *toks["A baseline (ES)"])*1e6 for m in PRECIOS}
caro = max(costes_base, key=costes_base.get); barato = min(costes_base, key=costes_base.get)
print(f"  Modelo más caro  ({caro}): ${costes_base[caro]:,.0f}")
print(f"  Modelo más barato({barato}): ${costes_base[barato]:,.0f}")
print(f"  → Cambiar de modelo ahorra {(1-costes_base[barato]/costes_base[caro])*100:.0f}% "
      f"vs ~0-12% del pipeline. La elección de modelo es la palanca dominante.")

# ── 3 perfiles de empresa (coste anual baseline vs router, modelo medio) ──
print("\n" + "=" * 78)
print("3 PERFILES DE EMPRESA — coste ANUAL (USD), modelo GPT-5.4")
print("=" * 78)
m = "GPT-5.4"
cb = coste_por_prompt(m, *toks["A baseline (ES)"]); cr = coste_por_prompt(m, *toks["ROUTER"])
print(f"  {'perfil':<22}{'baseline':>14}{'router':>14}{'ahorro':>12}")
for nom, vol in PERFILES.items():
    anual_b = cb*vol*12; anual_r = cr*vol*12
    print(f"  {nom:<22}{anual_b:>14,.0f}{anual_r:>14,.0f}{anual_b-anual_r:>12,.0f}")
