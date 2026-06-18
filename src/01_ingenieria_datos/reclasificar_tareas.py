import json
import numpy as np
from collections import defaultdict
from sentence_transformers import SentenceTransformer

RUTA = "D:/TFG/raw/corpus_final.jsonl"
EMB  = "D:/TFG/raw/embeddings.npy"

regs = [json.loads(l) for l in open(RUTA, encoding="utf-8")]
emb  = np.load(EMB)   # reutilizamos los embeddings ya calculados

modelo = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")

prototipos = {
  "summarization": ["Resume el siguiente texto.", "Haz un resumen breve.",
                    "Sintetiza las ideas principales.", "Condensa este documento en pocas frases."],
  "translation":   ["Traduce esta frase al inglés.", "¿Cómo se dice esto en inglés?",
                    "Traduce el siguiente párrafo al español."],
  "extraction":    ["Extrae los nombres del texto.", "Identifica las fechas mencionadas.",
                    "Lista los datos clave.", "Indica cuáles de estos elementos cumplen la condición.",
                    "Identifica las entidades nombradas en el texto."],
  "classification":["Clasifica este comentario como positivo o negativo.",
                    "¿A qué categoría pertenece esto?", "Determina el sentimiento.",
                    "¿A qué categoría corresponde la siguiente pregunta?"],
  "generation":    ["Escribe un correo profesional.", "Redacta un texto sobre este tema.",
                    "Genera una historia corta.", "Completa la siguiente frase.",
                    "Escribe un poema sobre la naturaleza."],
  "open_qa":       ["¿Por qué el cielo es azul?", "¿Cómo funciona un motor?",
                    "Explícame la teoría de la relatividad.", "¿Quién fue el creador de SpaceX?",
                    "¿Cuál es la capital de un país?", "¿Qué sistema político rige en este lugar?",
                    "¿Cuántas veces al día conviene hacer esto?", "¿Qué es más potente, A o B?"],
  "closed_qa":     ["Según el texto, responde la pregunta.",
                    "Basándote en el documento, ¿cuál es la respuesta?",
                    "Consulta el pasaje siguiente y responde a la pregunta.",
                    "Usando solo la información dada, responde."],
  "coding":        ["Escribe una función en Python.", "Crea una interfaz en TypeScript.",
                    "¿Cómo configuro webpack para este proyecto?", "Corrige este código.",
                    "Escribe una consulta SQL.", "¿Qué alternativas hay a este framework de JavaScript?"],
  "brainstorming": ["Dame ideas para un proyecto.", "Sugiéreme formas de mejorar esto.",
                    "Diseña un logo para una empresa.", "Propón alternativas a esta opción.",
                    "Dame consejos para resolver este problema.", "Ayúdame a decidir entre dos opciones."],
}

tareas = list(prototipos)
proto = np.vstack([modelo.encode(ej, normalize_embeddings=True).mean(0) for ej in prototipos.values()])
proto = proto / np.linalg.norm(proto, axis=1, keepdims=True)

UMBRAL = 0.28
sims  = emb @ proto.T
mejor = sims.argmax(1)
conf  = sims.max(1)

dist = defaultdict(int)
for r, i, c in zip(regs, mejor, conf):
    r["tarea"] = "other" if c < UMBRAL else tareas[i]
    r["tarea_metodo"] = "embedding_v2"
    r["tarea_confianza"] = round(float(c), 3)
    dist[r["tarea"]] += 1

with open(RUTA, "w", encoding="utf-8") as f:
    for r in regs:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

print(f"Umbral: {UMBRAL}   Total: {len(regs):,}\n")
for t, n in sorted(dist.items(), key=lambda x: -x[1]):
    print(f"  {t:<16}{n:>6,}  ({n/len(regs)*100:.0f}%)")
