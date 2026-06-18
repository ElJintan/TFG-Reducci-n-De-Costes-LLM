# TFG — Reducción de costes operativos en sistemas LLM

Pipeline de traducción automática (ES→EN) + compresión semántica de prompts para reducir el coste por token en LLMs comerciales.
**Álvaro Santamarina · Business Analytics · UFV · Curso 2025-26**

---

## Regla de oro del proyecto

**Todo se trabaja sobre la base de datos PostgreSQL (`tfg`)**, no sobre los JSONL.
Los archivos en `raw/` son el rastro histórico de la construcción del corpus (Pilar 1);
la fuente de verdad operativa son las **tablas de la BD**.

## Estructura

```
D:\TFG\
├── src\
│   ├── 01_ingenieria_datos\   # PILAR 1 — construcción del corpus
│   │   ├── extraer.py            # descarga 3 datasets HF → corpus_bruto
│   │   ├── limpiar.py            # embudo de limpieza básica
│   │   ├── limpiar_avanzado.py   # filtro de calidad + near-dedup
│   │   ├── enriquecer.py         # tokens reales, fertilidad, spaCy, Guiraud
│   │   ├── embeddings.py         # embeddings multilingües + clasificación tarea
│   │   ├── reclasificar_tareas.py# reclasificación (other 66%→28%)
│   │   ├── corregir_nllb.py      # recálculo de n_tok_nllb en BD
│   │   └── cargar_db.py          # carga corpus_final → PostgreSQL
│   │
│   ├── 02_pipeline\            # PILAR 2 — módulos del pipeline
│   │   ├── traducir.py           # 2.1 NLLB-200 con checkpoint → tabla prompts_en
│   │   ├── verificar_traduccion.py # 2.1 QA: idioma + ahorro de tokens
│   │   ├── fidelidad_traduccion.py # 2.1 similitud semántica ES↔EN (comparador)
│   │   └── comprimir.py          # 2.2 LLMLingua-2 → tabla prompts_comprimido
│   │
│   ├── 03_analisis\            # EDA y diagnósticos
│   │   ├── eda.py                # estadísticos + figuras
│   │   ├── inspeccionar_other.py
│   │   └── verificar_encoding.py
│   │
│   └── dashboard\
│       └── dashboard.py          # panel Streamlit (5 pestañas)
│
├── raw\                        # JSONL intermedios (histórico Pilar 1)
│   ├── corpus_bruto.jsonl       # extracción
│   ├── corpus_limpio.jsonl      # tras limpieza básica
│   ├── corpus_limpio_v2.jsonl   # tras limpieza avanzada
│   ├── corpus_enriquecido.jsonl # con metadatos
│   ├── corpus_final.jsonl       # con tareas clasificadas → BD
│   └── embeddings.npy           # embeddings 384-dim (reutilizable)
│
├── figuras\                    # PNG generados por eda.py
└── .streamlit\                 # config del dashboard
```

## Base de datos (PostgreSQL `tfg`)

| Tabla | Filas | Contenido |
|---|---|---|
| `fuentes` | 3 | catálogo de fuentes (licencia, url) |
| `prompts` | 13.511 | corpus completo enriquecido (ES) |
| `prompts_en` | 9.700 | traducciones EN + tokens + `similitud_es_en` |
| `prompts_es_comp` | — | brazo C: español comprimido + tokens |
| `prompts_en_comp` | — | brazo D: inglés comprimido + tokens |

**Diseño factorial 2×2 — una tabla por brazo, unidas por `id`:**
`prompts` (A: ES) · `prompts_en` (B: EN) · `prompts_es_comp` (C) · `prompts_en_comp` (D)

Conexión: `host=localhost dbname=tfg user=postgres password=postgres`

## Cómo ejecutar

Todos los scripts se lanzan **desde la raíz** `D:\TFG`:

```powershell
python src\02_pipeline\traducir.py
python src\02_pipeline\comprimir.py
streamlit run src\dashboard\dashboard.py
```

## Estado

- ✅ **Pilar 1** (Ingeniería del dato): corpus de 13.511 prompts en PostgreSQL, dashboard, EDA
- 🟢 **Pilar 2.1** (Traducción): 9.700 prompts ES→EN, ahorro bruto 41,6%, fidelidad validada (9.058 usables ≥0,65)
- ⬜ **Pilar 2.2** (Compresión LLMLingua-2)
- ⬜ **Pilar 2.3** (Calidad con LLM real)
- ⬜ **Pilar 2.4-2.5** (Modelos ML supervisados y no supervisados)
