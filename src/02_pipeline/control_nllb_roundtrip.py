"""
Control metodológico — round-trip de NLLB (aísla el ruido de medida).

Toma las respuestas del brazo A (español, contenido IDÉNTICO), las pasa por
NLLB ES→EN→ES y mide la similitud con el original. Eso da el "suelo de NLLB":
cuánto baja la similitud solo por traducir ida y vuelta, sin cambiar nada.

Sirve para interpretar la fidelidad de B/D (traducción):
  - Si B ≈ suelo_NLLB  → traducir NO degrada (la caída era artefacto de medida).
  - Si B <  suelo_NLLB  → degradación REAL de traducir el prompt.

Se ejecuta sobre el subset A2 (200) para comparar manzanas con manzanas.
Ejecutar:  python src/02_pipeline/control_nllb_roundtrip.py
"""

import sys, re, time
import numpy as np
import torch
import psycopg2
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM, AutoModel

sys.stdout.reconfigure(encoding="utf-8")
DB="postgresql"; DEVICE="cuda" if torch.cuda.is_available() else "cpu"
NLLB="facebook/nllb-200-distilled-600M"
EMB="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
CHUNK=400; MAXLEN=512

print("="*60); print("CONTROL ROUND-TRIP NLLB (ES→EN→ES)"); print("="*60)
print(f"Dispositivo: {DEVICE.upper()}")

conn=psycopg2.connect(host="localhost",dbname="tfg",user="postgres",password="postgres")
cur=conn.cursor()
# Respuestas de A para los ids del subset A2 (mismo subset que el suelo)
cur.execute("""
    SELECT a.id, a.respuesta FROM resultados_llm a
    WHERE a.brazo='A' AND a.id IN (SELECT id FROM resultados_llm WHERE brazo='A2')
""")
rows=cur.fetchall()
ids=[r[0] for r in rows]; orig=[r[1] for r in rows]
print(f"Respuestas A a procesar: {len(rows)}\n")

tok=AutoTokenizer.from_pretrained(NLLB)
nllb=AutoModelForSeq2SeqLM.from_pretrained(NLLB, use_safetensors=True).to(DEVICE).eval()

def trocear(t):
    fr=[s for s in re.split(r'(?<=[.!?])\s+|\n+', t) if s.strip()]
    tr,a,n=[],"",0
    for f in fr:
        nf=len(tok.encode(f))
        if nf>CHUNK:
            if a: tr.append(a);a,n="",0
            tr.append(f)
        elif n+nf>CHUNK: tr.append(a);a,n=f,nf
        else: a=(a+" "+f).strip();n+=nf
    if a: tr.append(a)
    return tr or [t]

@torch.no_grad()
def traducir(textos, src, tgt):
    bos=tok.convert_tokens_to_ids(tgt); out=[]
    # aplanar trozos
    flat,own=[],[]
    for k,t in enumerate(textos):
        for c in trocear(t): flat.append(c);own.append(k)
    res=[None]*len(flat)
    for i in range(0,len(flat),8):
        sub=flat[i:i+8]
        enc=tok(sub,return_tensors="pt",padding=True,truncation=True,max_length=MAXLEN,src_lang=src)
        enc={k:v.to(DEVICE) for k,v in enc.items()}
        g=nllb.generate(**enc,forced_bos_token_id=bos,max_new_tokens=MAXLEN,num_beams=1,no_repeat_ngram_size=3)
        for j,d in enumerate(tok.batch_decode(g,skip_special_tokens=True)): res[i+j]=d
    ens=["" for _ in textos]
    for ci,ri in enumerate(own): ens[ri]=(ens[ri]+" "+res[ci]).strip()
    return ens

print("ES→EN…"); t0=time.time(); en=traducir(orig,"spa_Latn","eng_Latn")
print(f"  {time.time()-t0:.0f}s")
print("EN→ES…"); t0=time.time(); rt=traducir(en,"eng_Latn","spa_Latn")
print(f"  {time.time()-t0:.0f}s")

del nllb; torch.cuda.empty_cache()

# Embeddings: similitud original vs round-trip
etok=AutoTokenizer.from_pretrained(EMB); emodel=AutoModel.from_pretrained(EMB).to(DEVICE).eval()
def mp(o,m): t=o[0];mm=m.unsqueeze(-1).expand(t.size()).float(); return torch.sum(t*mm,1)/torch.clamp(mm.sum(1),min=1e-9)
@torch.no_grad()
def embed(ts):
    o=[]
    for i in range(0,len(ts),64):
        e=etok(ts[i:i+64],padding=True,truncation=True,max_length=256,return_tensors="pt").to(DEVICE)
        v=mp(emodel(**e),e["attention_mask"]); o.append(torch.nn.functional.normalize(v,p=2,dim=1).cpu().numpy())
    return np.vstack(o)
sim=np.sum(embed(orig)*embed(rt),axis=1)
suelo_nllb=sim.mean()

# Comparativa con los valores ya conocidos en el MISMO subset
cur.execute("SELECT AVG(sim_circuito_es) FROM resultados_llm WHERE brazo='B' AND id IN (SELECT id FROM resultados_llm WHERE brazo='A2')")
B=cur.fetchone()[0]
cur.execute("SELECT AVG(sim_circuito_es) FROM resultados_llm WHERE brazo='A2'")
floor_llm=cur.fetchone()[0]

print("\n"+"="*60); print("RESULTADO DEL CONTROL"); print("="*60)
print(f"  Suelo LLM (A vs A2, mismo idioma, sin NLLB) : {floor_llm:.3f}")
print(f"  Suelo NLLB (A vs round-trip A, contenido =) : {suelo_nllb:.3f}   <-- NUEVO")
print(f"  B (traducción real, mismo subset)           : {B:.3f}")
print()
if B >= suelo_nllb - 0.02:
    print("  >>> B ≈ suelo NLLB → la caída de B es CASI TODO ruido de NLLB.")
    print("      Traducir el prompt NO degrada apenas la respuesta. Era artefacto.")
else:
    print(f"  >>> B ({B:.3f}) < suelo NLLB ({suelo_nllb:.3f}) → degradación REAL de traducir")
    print(f"      = {suelo_nllb-B:.3f} puntos más allá de lo que cuesta la medición NLLB.")
cur.close(); conn.close()
