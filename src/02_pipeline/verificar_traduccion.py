"""
Verificación de calidad de la traducción (Fase 2.1).

Comprueba que las traducciones de prompts_en están en inglés y mide
el ahorro de tokens. Reporta los casos que siguen sin traducirse bien
(candidatos a outliers para el análisis de pérdida semántica de la 2.3).

Ejecutar:  python src/verificar_traduccion.py
"""

import sys
from sqlalchemy import create_engine
import pandas as pd
from langdetect import detect, DetectorFactory

# Consola Windows en UTF-8 (evita UnicodeEncodeError con ñ, símbolos, etc.)
sys.stdout.reconfigure(encoding="utf-8")

DetectorFactory.seed = 42   # reproducibilidad

engine = create_engine("postgresql+psycopg2://postgres:postgres@localhost/tfg")

df = pd.read_sql_query("""
    SELECT p.texto, e.texto_en, p.tarea,
           p.n_tok_gpt4 AS tok_es, e.n_tok_en_gpt4 AS tok_en,
           e.latencia_traduccion_s AS lat
    FROM prompts_en e JOIN prompts p ON e.id = p.id
""", engine)

print("=" * 60)
print("VERIFICACIÓN DE TRADUCCIÓN — Fase 2.1")
print("=" * 60)

# ── 1. Integridad ───────────────────────────────────────────────────────
print("\n[1] INTEGRIDAD")
print(f"  Filas traducidas      : {len(df):,}")
print(f"  NULLs en texto_en     : {df['texto_en'].isna().sum()}")
print(f"  Traducciones vacías   : {(df['texto_en'].str.len() == 0).sum()}")

# ── 2. Detección de idioma ──────────────────────────────────────────────
print("\n[2] IDIOMA DE LAS TRADUCCIONES (langdetect)")

def detecta_en(t):
    try:
        return detect(t) == "en"
    except Exception:
        return False

df["es_ingles"] = df["texto_en"].apply(detecta_en)
no_en = (~df["es_ingles"]).sum()
print(f"  Detectadas como inglés: {df['es_ingles'].sum():,} ({df['es_ingles'].mean()*100:.1f}%)")
print(f"  NO inglés (outliers)  : {no_en:,} ({no_en/len(df)*100:.1f}%)")

# ── 3. Ahorro de tokens ─────────────────────────────────────────────────
print("\n[3] AHORRO DE TOKENS (solo sobre traducciones válidas en inglés)")
val = df[df["es_ingles"]]
tot_es, tot_en = val["tok_es"].sum(), val["tok_en"].sum()
print(f"  Tokens ES (GPT-4)     : {tot_es:,}")
print(f"  Tokens EN (GPT-4)     : {tot_en:,}")
print(f"  Ahorro bruto          : {(1 - tot_en/tot_es)*100:.1f}%")
print(f"  Prompts donde EN > ES : {(val['tok_en'] > val['tok_es']).sum()} "
      f"({(val['tok_en'] > val['tok_es']).mean()*100:.1f}%)")

# ── 4. Ahorro por tarea ─────────────────────────────────────────────────
print("\n[4] AHORRO POR TAREA")
g = (val.groupby("tarea")
        .apply(lambda x: pd.Series({
            "n": len(x),
            "ahorro_pct": (1 - x["tok_en"].sum() / x["tok_es"].sum()) * 100,
        }), include_groups=False)
        .sort_values("ahorro_pct", ascending=False))
print(g.round(1).to_string())

# ── 5. Muestra de outliers (no inglés) ──────────────────────────────────
print("\n[5] MUESTRA DE OUTLIERS (siguen sin traducirse bien)")
for _, r in df[~df["es_ingles"]].head(8).iterrows():
    print(f"  ES: {r['texto'][:75]}")
    print(f"  EN: {r['texto_en'][:75]}")
    print()

# ── 6. Latencia ─────────────────────────────────────────────────────────
print("[6] RENDIMIENTO")
print(f"  Latencia media        : {df['lat'].mean():.3f}s/prompt")
print(f"  Tiempo total estimado : {df['lat'].sum()/60:.1f} min")

print("\n" + "=" * 60)
print(f"RESUMEN: {df['es_ingles'].mean()*100:.1f}% en inglés · "
      f"ahorro {(1 - tot_en/tot_es)*100:.1f}% · "
      f"{no_en} outliers para la Fase 2.3")
print("=" * 60)
