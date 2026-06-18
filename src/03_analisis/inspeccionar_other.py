import json, random
random.seed(0)

RUTA = "D:/TFG/raw/corpus_final.jsonl"

with open(RUTA, encoding="utf-8") as f:
    regs = [json.loads(l) for l in f]

others = [r for r in regs if r["tarea"] == "other"]
print(f"Total 'other': {len(others):,} de {len(regs):,} ({len(others)/len(regs)*100:.0f}%)\n")

# Cuanto se recupera segun el umbral
casi  = [r for r in others if 0.25 <= r["tarea_confianza"] < 0.30]
medio = [r for r in others if 0.20 <= r["tarea_confianza"] < 0.25]
lejos = [r for r in others if r["tarea_confianza"] < 0.20]
print(f"Casi entran (conf 0.25-0.30): {len(casi):,}  <- se recuperan si bajas umbral a 0.25")
print(f"Intermedios (0.20-0.25):      {len(medio):,}")
print(f"Lejos de todo (<0.20):        {len(lejos):,}  <- NO encajan en ninguna categoria\n")

print("="*70)
print("MUESTRA ALEATORIA DE 30 PROMPTS 'other' (con su confianza):")
print("="*70)
for r in random.sample(others, min(30, len(others))):
    t = " ".join(r["texto"].split())[:100]
    print(f"[{r['tarea_confianza']:.2f}] {t}")
