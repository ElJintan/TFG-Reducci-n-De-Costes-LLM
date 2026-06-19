"""
Paso 1 — Extracción del corpus bruto.

Descarga tres datasets de HuggingFace con prompts en español y los
vuelca en raw/corpus_bruto.jsonl con metadatos de fuente y licencia:
  - OpenAssistant/oasst1      (español nativo, Apache-2.0)
  - CohereForAI/aya_dataset   (español nativo, Apache-2.0)
  - bertin-project/alpaca-spanish  (traducido, CC-BY-SA-3.0)

Ejecutar:  python src/01_ingenieria_datos/extraer.py
"""

import json
import uuid
import datetime
from datasets import load_dataset

hoy = datetime.date.today().isoformat()
salida = open("raw/corpus_bruto.jsonl", "w", encoding="utf-8")
total = 0

def guardar(texto, fuente, idioma, tarea, licencia, url):
    global total
    if not texto or len(texto.strip()) < 10:
        return
    registro = {
        "id": str(uuid.uuid4()),
        "fuente": fuente,
        "texto": texto.strip(),
        "idioma_origen": idioma,
        "tarea_origen": tarea,
        "licencia": licencia,
        "url_fuente": url,
        "fecha_descarga": hoy,
    }
    salida.write(json.dumps(registro, ensure_ascii=False) + "\n")
    total += 1

# ── FUENTE 1: OpenAssistant (español nativo) ──────────────────────────────
print("Descargando OpenAssistant...")
ds = load_dataset("OpenAssistant/oasst1", split="train")
for row in ds:
    if row["role"] == "prompter" and row["lang"] == "es":
        guardar(row["text"], "openassistant", "es_nativo", None,
                "Apache-2.0",
                "https://huggingface.co/datasets/OpenAssistant/oasst1")
print(f"  Total acumulado: {total}")

# ── FUENTE 2: Aya Dataset (español nativo) ────────────────────────────────
print("Descargando Aya...")
ds = load_dataset("CohereForAI/aya_dataset", split="train")
for row in ds:
    if row.get("language") == "Spanish":
        guardar(row["inputs"], "aya", "es_nativo", None,
                "Apache-2.0",
                "https://huggingface.co/datasets/CohereForAI/aya_dataset")
print(f"  Total acumulado: {total}")

# ── FUENTE 3: Alpaca-ES (traducido, con categorías) ───────────────────────
print("Descargando Alpaca-ES...")
ds = load_dataset("bertin-project/alpaca-spanish", split="train")
for row in ds:
    texto = row.get("instruction", "")
    contexto = row.get("input", "")
    if contexto:
        texto = texto + "\n" + contexto
    guardar(texto, "alpaca_es", "es_traducido", None,
            "CC-BY-SA-3.0 (solo uso academico)",
            "https://huggingface.co/datasets/bertin-project/alpaca-spanish")
print(f"  Total acumulado: {total}")

salida.close()
print(f"\n✅ Extracción completa. Total de prompts: {total}")
print(f"   Archivo guardado en: raw/corpus_bruto.jsonl")