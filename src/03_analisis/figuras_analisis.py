# -*- coding: utf-8 -*-
"""
Figuras del Pilar 2 (Análisis del Dato) para la memoria.

  12_ahorro_2x2        Ahorro de entrada por brazo (B/C/D) y tokenizador
  13_calidad_ruido     Calidad de respuesta vs suelo de ruido y control round-trip
  14_router_distrib    Distribución de estados finales del router (0 rotos)
  15_router_sensib     Ahorro y fidelidad según el umbral del router
  16_ml_auc            AUC de los modelos supervisados (no predecible a priori)
  17_coste_neto        Ahorro neto de tokens (entrada+salida) por estrategia/tokenizador

Solo lectura de BD + tiktoken + matplotlib. (06_umap_clusters ya existe.)
Ejecutar: python src/03_analisis/figuras_analisis.py
"""
import sys
import psycopg2, tiktoken
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.stdout.reconfigure(encoding="utf-8")
DB = dict(host="localhost", dbname="tfg", user="postgres", password="postgres")
OUT = "figuras"
AZUL, VERDE, AMBAR, ROJO, GRIS = "#1f4e79", "#2e7d32", "#f0a500", "#c0392b", "#888888"
plt.rcParams.update({"font.size": 11, "axes.titlesize": 13, "axes.titleweight": "bold",
                     "figure.dpi": 150, "savefig.bbox": "tight", "axes.grid": True, "grid.alpha": 0.25})
cl100k = tiktoken.get_encoding("cl100k_base")
o200k = tiktoken.get_encoding("o200k_base")
conn = psycopg2.connect(**DB); cur = conn.cursor()

# ═══════════ 12 · Ahorro de entrada 2×2 ═══════════
cur.execute("""
WITH b AS (SELECT p.n_tok_gpt4 a4,p.n_tok_gpt4o ao,e.n_tok_en_gpt4 b4,e.n_tok_en_gpt4o bo,
  c.n_tok_comp_gpt4 c4,c.n_tok_comp_gpt4o co,d.n_tok_comp_gpt4 d4,d.n_tok_comp_gpt4o dd
  FROM prompts p JOIN prompts_en e ON p.id=e.id JOIN prompts_es_comp c ON p.id=c.id
  JOIN prompts_en_comp d ON p.id=d.id WHERE p.idioma_origen='es_nativo')
SELECT sum(a4),sum(b4),sum(c4),sum(d4),sum(ao),sum(bo),sum(co),sum(dd) FROM b""")
a4,b4,c4,d4,ao,bo,co,do = cur.fetchone()
pc = lambda x,base:(1-x/base)*100
braz = ["B traducir","C comprimir","D pipeline"]
v_cl = [pc(b4,a4),pc(c4,a4),pc(d4,a4)]
v_o = [pc(bo,ao),pc(co,ao),pc(do,ao)]
fig,ax=plt.subplots(figsize=(8,4.6)); x=range(len(braz)); w=0.38
ax.bar([i-w/2 for i in x],v_cl,w,label="cl100k (GPT-4)",color=AZUL)
ax.bar([i+w/2 for i in x],v_o,w,label="o200k (GPT-4o)",color=VERDE)
for i,(c,o) in enumerate(zip(v_cl,v_o)):
    ax.text(i-w/2,c+0.4,f"{c:.0f}%",ha="center",fontsize=9,fontweight="bold")
    ax.text(i+w/2,o+0.4,f"{o:.0f}%",ha="center",fontsize=9,fontweight="bold")
ax.set_xticks(list(x)); ax.set_xticklabels(braz); ax.set_ylabel("Ahorro de tokens de entrada (%)")
ax.set_title("Ahorro de entrada por estrategia y tokenizador (diseño 2×2)"); ax.legend()
fig.savefig(f"{OUT}/12_ahorro_2x2.png"); plt.close(fig)

# ═══════════ 13 · Calidad vs suelo de ruido ═══════════
cur.execute("""SELECT brazo, avg(sim_circuito_es) FROM resultados_llm
  WHERE sim_circuito_es IS NOT NULL GROUP BY brazo""")
fid = dict(cur.fetchall())
SUELO, CONTROL = 0.825, 0.872   # suelo de ruido (A vs A2) y control round-trip NLLB (vault)
arms=["B traducir","C comprimir","D pipeline"]; vals=[float(fid["B"]),float(fid["C"]),float(fid["D"])]
cols=[ROJO if v<SUELO-0.02 else VERDE for v in vals]
fig,ax=plt.subplots(figsize=(8,4.8))
bars=ax.bar(arms,vals,color=cols,width=0.55)
for b,v in zip(bars,vals): ax.text(b.get_x()+b.get_width()/2,v+0.008,f"{v:.3f}".replace(".",","),ha="center",fontweight="bold")
ax.axhline(SUELO,color=GRIS,ls="--",lw=1.3); ax.text(2.4,SUELO+0.004,"suelo de ruido 0,825",color=GRIS,fontsize=8.5,ha="right")
ax.axhline(CONTROL,color=AZUL,ls=":",lw=1.3); ax.text(2.4,CONTROL+0.004,"control round-trip NLLB 0,872",color=AZUL,fontsize=8.5,ha="right")
ax.set_ylim(0.6,0.92); ax.set_ylabel("Fidelidad de la respuesta (vs brazo A)")
ax.set_title("Calidad de respuesta: compresión preserva, traducción degrada")
fig.savefig(f"{OUT}/13_calidad_ruido.png"); plt.close(fig)

# ═══════════ 14 · Distribución del router ═══════════
cur.execute("SELECT estado_final,count(*) FROM decision_pipeline GROUP BY estado_final")
dist=dict(cur.fetchall()); n=sum(dist.values())
orden=["EN","EN_comprimido","ES_comprimido","ES_original"]
labs={"EN":"EN (traducido)","EN_comprimido":"EN comprimido","ES_comprimido":"ES comprimido","ES_original":"ES original (fallback)"}
vals=[dist[k]/n*100 for k in orden]; cols=[AZUL,VERDE,AMBAR,GRIS]
fig,ax=plt.subplots(figsize=(8,3.8))
bars=ax.barh([labs[k] for k in orden],vals,color=cols)
for b,v in zip(bars,vals): ax.text(v+0.5,b.get_y()+b.get_height()/2,f"{v:.1f}%",va="center",fontweight="bold")
ax.invert_yaxis(); ax.set_xlabel("% de prompts"); ax.set_xlim(0,70)
ax.set_title("Decisión del router en cascada (0 prompts rotos)")
fig.savefig(f"{OUT}/14_router_distribucion.png"); plt.close(fig)

# ═══════════ 15 · Sensibilidad del umbral ═══════════
cur.execute("SELECT umbral,ahorro_pct,fidelidad_media FROM router_sensibilidad ORDER BY umbral")
rows=cur.fetchall(); u=[r[0] for r in rows]; ah=[r[1] for r in rows]; fi=[float(r[2]) for r in rows]
fig,ax=plt.subplots(figsize=(8,4.6))
ax.plot(u,ah,"o-",color=AZUL,label="Ahorro de entrada (%)")
ax.set_xlabel("Umbral de fidelidad del router"); ax.set_ylabel("Ahorro de entrada (%)",color=AZUL)
ax.tick_params(axis="y",labelcolor=AZUL)
ax.axvline(0.80,color=ROJO,ls="--",lw=1); ax.text(0.80,24,"  umbral elegido 0,80",color=ROJO,fontsize=8.5)
ax2=ax.twinx(); ax2.plot(u,fi,"s--",color=VERDE,label="Fidelidad media"); ax2.set_ylabel("Fidelidad media",color=VERDE)
ax2.tick_params(axis="y",labelcolor=VERDE); ax2.grid(False)
ax.set_title("Sensibilidad del router al umbral (compromiso ahorro–fidelidad)")
fig.savefig(f"{OUT}/15_router_sensibilidad.png"); plt.close(fig)

# ═══════════ 16 · AUC ML supervisado (verificado en este proyecto) ═══════════
# AUC (mejor de Reg.Logística/LightGBM, CV k=5) — de ml_clasificacion[_embeddings].py
grp=["Comprimir\nsuperficie","Comprimir\nembeddings","Traducir\nsuperficie","Traducir\nembeddings"]
auc=[0.602,0.613,0.591,0.636]
fig,ax=plt.subplots(figsize=(8,4.6))
bars=ax.bar(grp,auc,color=GRIS,width=0.6)
for b,v in zip(bars,auc): ax.text(b.get_x()+b.get_width()/2,v+0.005,f"{v:.2f}".replace(".",","),ha="center",fontweight="bold")
ax.axhline(0.5,color=ROJO,ls="--",lw=1.2); ax.text(3.4,0.51,"azar (0,5)",color=ROJO,fontsize=8.5,ha="right")
ax.axhline(0.7,color=VERDE,ls=":",lw=1.2); ax.text(3.4,0.71,"útil (0,7)",color=VERDE,fontsize=8.5,ha="right")
ax.set_ylim(0,0.8); ax.set_ylabel("AUC (validación cruzada k=5)")
ax.set_title("¿Se puede predecir la seguridad del pipeline? (apenas, AUC≈0,6)")
fig.savefig(f"{OUT}/16_ml_auc.png"); plt.close(fig)

# ═══════════ 17 · Ahorro neto de tokens (entrada+salida) ═══════════
ARM={"ES_original":"A","EN":"B","ES_comprimido":"C","EN_comprimido":"D"}
cur.execute("""SELECT r.id,r.brazo,r.texto_enviado,r.respuesta,d.estado_final
  FROM resultados_llm r JOIN decision_pipeline d ON r.id=d.id
  WHERE r.brazo IN ('A','B','C','D') AND r.respuesta IS NOT NULL AND r.respuesta<>''""")
tok=defaultdict(dict); est={}
for i,b,env,resp,e in cur.fetchall():
    tok[i][b]=(len(cl100k.encode(env)),len(cl100k.encode(resp)),len(o200k.encode(env)),len(o200k.encode(resp)))
    est[i]=e
ids=[i for i in tok if len(tok[i])==4]
def tot(sel,enc_off):  # enc_off: 0=cl100k,2=o200k -> in+out
    return sum(tok[i][sel(i)][enc_off]+tok[i][sel(i)][enc_off+1] for i in ids)
baseA_cl=tot(lambda i:"A",0); baseA_o=tot(lambda i:"A",2)
selD=lambda i:"D"; selR=lambda i:ARM[est[i]]
res={"D pipeline":[pc(tot(selD,0),baseA_cl),pc(tot(selD,2),baseA_o)],
     "Router":[pc(tot(selR,0),baseA_cl),pc(tot(selR,2),baseA_o)]}
fig,ax=plt.subplots(figsize=(8,4.6)); x=range(2); w=0.38
cl=[res["D pipeline"][0],res["Router"][0]]; oo=[res["D pipeline"][1],res["Router"][1]]
ax.bar([i-w/2 for i in x],cl,w,label="cl100k (GPT-4)",color=AZUL)
ax.bar([i+w/2 for i in x],oo,w,label="o200k (GPT-4o)",color=VERDE)
ax.axhline(0,color="black",lw=0.8)
for i,(a,b) in enumerate(zip(cl,oo)):
    ax.text(i-w/2,a+(0.3 if a>=0 else -0.3),f"{a:+.0f}%",ha="center",fontsize=9,fontweight="bold",va="bottom" if a>=0 else "top")
    ax.text(i+w/2,b+(0.3 if b>=0 else -0.3),f"{b:+.0f}%",ha="center",fontsize=9,fontweight="bold",va="bottom" if b>=0 else "top")
ax.set_xticks(list(x)); ax.set_xticklabels(["D pipeline","Router"]); ax.set_ylabel("Ahorro neto de tokens entrada+salida (%)")
ax.set_title("Ahorro NETO (entrada+salida): la salida diluye el ahorro")
ax.legend()
fig.savefig(f"{OUT}/17_coste_neto.png"); plt.close(fig)

# ═══════════ 18 · Ahorro qwen end-to-end (medido, real) ═══════════
cur.execute("""SELECT brazo, sum(tok_in), sum(tok_out) FROM resultados_llm
  WHERE brazo IN ('A','D') AND tok_out IS NOT NULL GROUP BY brazo""")
q = dict((b, (ti, to)) for b, ti, to in cur.fetchall())
Ai, Ao = q["A"]; Di, Do = q["D"]
sav_in = (1-Di/Ai)*100; sav_out = (1-Do/Ao)*100; sav_tot = (1-(Di+Do)/(Ai+Ao))*100
fig, ax = plt.subplots(figsize=(7.5, 4.6))
labs = ["Entrada", "Salida", "TOTAL"]; vals = [sav_in, sav_out, sav_tot]
cols = [VERDE, VERDE, AZUL]
bars = ax.bar(labs, vals, color=cols, width=0.55)
for b, v in zip(bars, vals):
    ax.text(b.get_x()+b.get_width()/2, v+0.4, f"{v:+.1f}%", ha="center", fontweight="bold")
ax.axhline(0, color="black", lw=0.8); ax.set_ylim(0, max(vals)+6)
ax.set_ylabel("Ahorro de tokens (%)")
ax.set_title("Ahorro REAL con el modelo ejecutado (qwen2.5): pipeline D\nmedido de extremo a extremo (entrada + salida)")
fig.savefig(f"{OUT}/18_qwen_endtoend.png"); plt.close(fig)
print(f"  qwen end-to-end: in {sav_in:+.1f}% out {sav_out:+.1f}% total {sav_tot:+.1f}%")

conn.close()
print("Generadas 12_ahorro_2x2, 13_calidad_ruido, 14_router_distribucion, 15_router_sensibilidad, 16_ml_auc, 17_coste_neto")
print(f"  2x2 o200k D={v_o[2]:.0f}% · calidad C={vals if False else ''} B={float(fid['B']):.3f} C={float(fid['C']):.3f} D={float(fid['D']):.3f}")
print(f"  neto tokens D: cl100k={res['D pipeline'][0]:+.1f}% o200k={res['D pipeline'][1]:+.1f}% · Router cl100k={res['Router'][0]:+.1f}% o200k={res['Router'][1]:+.1f}%")
