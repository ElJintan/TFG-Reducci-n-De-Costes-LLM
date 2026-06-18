"""
Fase 2.3 (parte 2b) — Análisis de COSTE sobre las respuestas reales del LLM.

Re-tokeniza prompts y respuestas con tokenizadores comerciales (GPT-4 cl100k y
GPT-4o o200k) para medir el coste real ENTRADA + SALIDA, por brazo y por tarea,
en DOS lentes: ingenua (cada brazo sobre los 1.000) y router (cada prompt usa su
brazo elegido en decision_pipeline).

Solo lectura + tiktoken (instantáneo, sin GPU).
Ejecutar:  python src/02_pipeline/analizar_llm.py
"""

import sys
import tiktoken
import psycopg2
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")

DB = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
ARM = {"ES_original": "A", "EN": "B", "ES_comprimido": "C", "EN_comprimido": "D"}

enc4  = tiktoken.get_encoding("cl100k_base")   # GPT-4 / GPT-3.5
enc4o = tiktoken.get_encoding("o200k_base")    # GPT-4o

conn = psycopg2.connect(**DB)
cur  = conn.cursor()
cur.execute("""
    SELECT r.id, r.brazo, r.texto_enviado, r.respuesta, p.tarea, d.estado_final
    FROM resultados_llm r
    JOIN prompts p ON r.id = p.id
    JOIN decision_pipeline d ON r.id = d.id
    WHERE r.respuesta IS NOT NULL AND r.respuesta <> ''
""")
data = defaultdict(dict)   # data[id][brazo] = (tin4,tout4,tin4o,tout4o); + tarea, router
tarea = {}; router = {}
for id_, b, env, resp, tk, est in cur.fetchall():
    data[id_][b] = (len(enc4.encode(env)), len(enc4.encode(resp)),
                    len(enc4o.encode(env)), len(enc4o.encode(resp)))
    tarea[id_] = tk; router[id_] = ARM[est]

ids = [i for i in data if len(data[i]) == 4]
print(f"Prompts completos (4 brazos): {len(ids)}\n")


def totales(sel):
    """sel(id)->brazo. Devuelve (in4,out4,in4o,out4o) sumados."""
    s = [0, 0, 0, 0]
    for i in ids:
        t = data[i][sel(i)]
        for k in range(4): s[k] += t[k]
    return s

A = totales(lambda i: "A")
print("=" * 64)
print("COSTE TOTAL POR ESTRATEGIA (tokens, 1.000 prompts)")
print("=" * 64)
def linea(nombre, s):
    tot4, tot4o = s[0]+s[1], s[2]+s[3]
    a4, a4o = (1-tot4/(A[0]+A[1]))*100, (1-tot4o/(A[2]+A[3]))*100
    print(f"  {nombre:<22} | GPT-4: {tot4:>7,} ({a4:+5.1f}%) | GPT-4o: {tot4o:>7,} ({a4o:+5.1f}%)")

print(f"  {'estrategia':<22} | {'GPT-4 (cl100k)':>22} | {'GPT-4o (o200k)':>22}")
print("  " + "-"*62)
linea("A baseline (ES)", A)
linea("B traducir todo", totales(lambda i: "B"))
linea("C comprimir ES todo", totales(lambda i: "C"))
linea("D pipeline todo (ingenuo)", totales(lambda i: "D"))
linea("ROUTER (brazo elegido)", totales(lambda i: router[i]))

# Desglose entrada vs salida para el pipeline ingenuo y el router
print("\n" + "=" * 64)
print("ENTRADA vs SALIDA (GPT-4o, % de reducción vs baseline)")
print("=" * 64)
for nombre, sel in [("D pipeline (ingenuo)", lambda i: "D"), ("ROUTER", lambda i: router[i])]:
    s = totales(sel)
    din = (1-s[2]/A[2])*100; dout = (1-s[3]/A[3])*100
    print(f"  {nombre:<22}: entrada {din:+5.1f}%  |  salida {dout:+5.1f}%  "
          f"(entrada={s[2]:,} salida={s[3]:,})")
print(f"\n  Recordatorio: salida={A[3]:,} vs entrada={A[2]:,} tokens "
      f"→ la salida es el {A[3]/(A[2]+A[3])*100:.0f}% de la factura.")

# Ahorro del router por tarea (GPT-4o total)
print("\n" + "=" * 64)
print("AHORRO DEL ROUTER POR TAREA (GPT-4o, total entrada+salida)")
print("=" * 64)
por_tarea = defaultdict(lambda: [0, 0])  # tarea -> [router_tot, base_tot]
for i in ids:
    r = data[i][router[i]]; a = data[i]["A"]
    por_tarea[tarea[i]][0] += r[2]+r[3]
    por_tarea[tarea[i]][1] += a[2]+a[3]
print(f"  {'tarea':<16}{'ahorro':>9}")
for tk in sorted(por_tarea, key=lambda x: -(1-por_tarea[x][0]/por_tarea[x][1])):
    rt, bt = por_tarea[tk]
    print(f"  {tk:<16}{(1-rt/bt)*100:>8.1f}%")

cur.close()
conn.close()
