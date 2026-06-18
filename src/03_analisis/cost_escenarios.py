"""
Pilar 3 — Sensibilidad por TIPO DE CARGA (ratio entrada/salida).

Aplica las tasas de reducción MEDIDAS (pipeline D vs baseline A, o200k) a
distintos perfiles de carga, para mostrar DÓNDE el pipeline ahorra y dónde no.
Reconcilia la hipótesis del anteproyecto: chatbot=desfavorable, input-heavy=favorable.

Solo lectura + tiktoken.
Ejecutar:  python src/03_analisis/cost_escenarios.py
"""

import sys
import tiktoken
import psycopg2
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")
DB = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
enc = tiktoken.get_encoding("o200k_base")
MODULO_USD = 0.0   # PREMISA: preproceso (NLLB+LLMLingua) en local, gratis

# Precio de referencia para € (GPT-5.4)
PIN, POUT = 2.50, 15.00

# ── Medir las tasas de reducción reales del pipeline (D vs A) ───────────
conn = psycopg2.connect(**DB); cur = conn.cursor()
cur.execute("SELECT id, brazo, texto_enviado, respuesta FROM resultados_llm WHERE brazo IN ('A','D') AND respuesta IS NOT NULL AND respuesta<>''")
t = defaultdict(dict)
for i, b, env, resp in cur.fetchall():
    t[i][b] = (len(enc.encode(env)), len(enc.encode(resp)))
conn.close()
ids = [i for i in t if len(t[i]) == 2]
Ain = sum(t[i]["A"][0] for i in ids); Aout = sum(t[i]["A"][1] for i in ids)
Din = sum(t[i]["D"][0] for i in ids); Dout = sum(t[i]["D"][1] for i in ids)
f_in  = Din/Ain     # fracción de tokens de ENTRADA que quedan tras el pipeline
f_out = Dout/Aout   # fracción de SALIDA que queda
print("=" * 72)
print("SENSIBILIDAD POR TIPO DE CARGA (tasas reales del pipeline)")
print("=" * 72)
print(f"  Factor entrada (queda): {f_in:.2f}  ({(1-f_in)*100:.0f}% reducción)")
print(f"  Factor salida  (queda): {f_out:.2f}  ({(1-f_out)*100:+.0f}% cambio)\n")

def ahorro(I, O):
    base = I*PIN + O*POUT
    pipe = I*f_in*PIN + O*f_out*POUT + MODULO_USD*1e6
    return (1 - pipe/base) * 100

# Perfiles de carga (tokens entrada, salida)
CARGAS = {
    "Chatbot (38/276) [medido]":      (38, 276),
    "Conversación equilibrada (200/200)": (200, 200),
    "Q&A sobre texto (800/150)":      (800, 150),
    "RAG / contexto (2000/200)":      (2000, 200),
    "Resumen documento (4000/150)":   (4000, 150),
}
print(f"  {'tipo de carga':<34}{'ratio E/S':>10}{'ahorro neto':>14}")
for nom, (I, O) in CARGAS.items():
    print(f"  {nom:<34}{I/O:>9.1f}x{ahorro(I,O):>13.1f}%")

# Punto de cruce: ¿a partir de qué ratio entrada/salida el pipeline ahorra?
print("\n  Punto de cruce (ahorro = 0):")
O = 200
for I in range(O, 20*O, 50):
    if ahorro(I, O) > 0:
        print(f"    Con salida={O}, el pipeline empieza a ahorrar a partir de entrada≈{I} (ratio {I/O:.1f}x)")
        break
print("\n  Lectura: el pipeline solo compensa cuando la ENTRADA domina la factura")
print("  (RAG, documentos largos). En chatbot (salida domina) encarece.")
