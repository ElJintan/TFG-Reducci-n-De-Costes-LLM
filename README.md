# TFG — Reducción de costes operativos en sistemas LLM

**Álvaro Santamarina · Business Analytics · UFV · 2025-26**

Pipeline de **traducción automática ES→EN** (NLLB-200) y **compresión semántica de prompts** (LLMLingua-2) para reducir el coste por token en LLMs comerciales, con un router adaptativo en cascada que garantiza cero prompts rotos.

---

## Resultados principales

| Métrica | Valor |
|---|---|
| Corpus final | 13.511 prompts en español (9.700 nativos) |
| Ahorro en tokens de entrada (cl100k) | **−52 %** vs. baseline ES |
| Fidelidad semántica media (router) | 0.87 coseno Sentence-BERT |
| Pipeline end-to-end con Qwen2.5:3b | +10 % ahorro total (entrada+salida) |

---

## Arquitectura del pipeline

```
Prompt ES
    │
    ├─ NLLB-200-distilled-600M ──► traducción EN
    │       │ fidelidad ≥ 0.80?
    │       ├─ SÍ ─► LLMLingua-2 ──► EN comprimido  (estado: EN_comprimido)
    │       │                └─ fidelidad < 0.80 ──► EN sin comprimir (estado: EN)
    │       └─ NO ─► LLMLingua-2 ──► ES comprimido  (estado: ES_comprimido)
    │                       └─ fidelidad < 0.80 ──► ES original (estado: ES_original)
    │
    └─ Router guarda decisión en tabla `decision_pipeline`
```

---

## Estructura del repositorio

```
src/
├── 01_ingenieria_datos/       # Pilar 1 — construcción del corpus
│   ├── extraer.py             # descarga 3 datasets HuggingFace → corpus_bruto.jsonl
│   ├── limpiar.py             # embudo de limpieza básica (idioma, longitud, dedup)
│   ├── limpiar_avanzado.py    # filtro de calidad + near-dedup por n-gramas
│   ├── enriquecer.py          # tokens tiktoken, fertilidad, spaCy, Guiraud
│   ├── embeddings.py          # embeddings multilingües + clasificación de tarea
│   ├── reclasificar_tareas.py # corrección del cluster "other" (66% → 28%)
│   ├── corregir_nllb.py       # recálculo de n_tok_nllb en BD
│   └── cargar_db.py           # carga corpus_final.jsonl → PostgreSQL
│
├── 02_pipeline/               # Pilar 2 — módulos del pipeline
│   ├── traducir.py            # NLLB-200 ES→EN con checkpoint → tabla prompts_en
│   ├── verificar_traduccion.py
│   ├── fidelidad_traduccion.py
│   ├── comprimir.py           # LLMLingua-2 → tablas prompts_es_comp / prompts_en_comp
│   ├── fidelidad_compresion.py
│   ├── fidelidad_circuito_es.py
│   ├── fidelidad_en_comp_vs_es.py
│   ├── fidelidad_respuestas.py
│   ├── router_cascada.py      # router adaptativo con fallback → tabla decision_pipeline
│   ├── router_sensibilidad.py
│   ├── analizar_llm.py
│   ├── experimento_llm.py
│   ├── control_nllb_roundtrip.py
│   ├── ruido_base.py
│   ├── traducir_respuestas.py
│   └── verificar_traduccion.py
│
├── 03_analisis/               # Pilar 3 — análisis del dato y de negocio
│   ├── eda.py                 # estadísticos descriptivos + figuras EDA
│   ├── ml_clasificacion.py    # Random Forest / XGBoost predicción de ahorro
│   ├── ml_clasificacion_embeddings.py
│   ├── ml_clustering.py       # UMAP + HDBSCAN / k-means
│   ├── cost_escenarios.py     # proyecciones de coste por escenario
│   ├── cost_negocio.py
│   ├── cost_neto.py
│   ├── figuras_analisis.py
│   ├── figuras_negocio.py
│   ├── figuras_pareto_heatmap.py
│   ├── figuras_pilar1_extra.py
│   ├── bench_latencia_compresion.py
│   ├── bench_tokenizer_qwen.py
│   ├── resumen_pilar3.py
│   └── inspeccionar_other.py
│
└── dashboard/
    └── dashboard.py           # panel Streamlit (5 pestañas)
```

---

## Base de datos (PostgreSQL `tfg`)

| Tabla | Filas | Contenido |
|---|---|---|
| `fuentes` | 3 | catálogo de fuentes (licencia, URL) |
| `prompts` | 13.511 | corpus completo enriquecido (ES) |
| `prompts_en` | 9.700 | traducciones EN + tokens + fidelidad |
| `prompts_es_comp` | 9.700 | brazo C: ES comprimido |
| `prompts_en_comp` | 9.700 | brazo D: EN comprimido |
| `decision_pipeline` | 9.700 | estado final del router por prompt |

Diseño factorial **2×2**: `prompts (A)` · `prompts_en (B)` · `prompts_es_comp (C)` · `prompts_en_comp (D)`, unidas por `id` (UUID).

Conexión local: `host=localhost dbname=tfg user=postgres password=postgres`

---

## Requisitos

```bash
pip install psycopg2-binary tiktoken transformers torch \
            sentence-transformers llmlingua spacy ftfy \
            langdetect datasets streamlit plotly sqlalchemy
python -m spacy download es_core_news_sm
```

- PostgreSQL 16 corriendo en localhost con la base de datos `tfg` creada
- (Opcional) GPU CUDA para acelerar NLLB-200 y LLMLingua-2

---

## Cómo ejecutar

Todos los scripts se lanzan **desde la raíz del repositorio**:

```bash
# Pilar 1 — construir el corpus (ejecutar en orden)
python src/01_ingenieria_datos/extraer.py
python src/01_ingenieria_datos/limpiar.py
python src/01_ingenieria_datos/limpiar_avanzado.py
python src/01_ingenieria_datos/enriquecer.py
python src/01_ingenieria_datos/embeddings.py
python src/01_ingenieria_datos/cargar_db.py

# Pilar 2 — pipeline de traducción y compresión
python src/02_pipeline/traducir.py          # ~2-5 h en CPU
python src/02_pipeline/comprimir.py         # ~30-90 min en GPU
python src/02_pipeline/router_cascada.py

# Dashboard
streamlit run src/dashboard/dashboard.py
```

> Los scripts de traducción y compresión incluyen **checkpoint automático**: si se interrumpen, reanudan desde el último ID procesado.

---

## Estado del proyecto

- ✅ Pilar 1 — Ingeniería del dato: corpus de 13.511 prompts, dashboard, EDA completo
- ✅ Pilar 2 — Pipeline: traducción NLLB-200, compresión LLMLingua-2, router adaptativo
- ✅ Pilar 3 — Análisis: ML supervisado y no supervisado, análisis económico
- ✅ Memoria TFG entregada (junio 2026)
