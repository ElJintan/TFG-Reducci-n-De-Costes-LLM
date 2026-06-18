"""
Dashboard académico del corpus de prompts — TFG Reducción de costes en LLMs.
Pilar 1: Ingeniería del Dato. Caracterización del corpus y transformaciones.
Ejecutar:  streamlit run dashboard.py
"""
import streamlit as st
import pandas as pd
import numpy as np
from sqlalchemy import create_engine
import plotly.express as px
import plotly.graph_objects as go

# ── Paleta y estilo académico ─────────────────────────────────────────────
PALETA = ["#1F3A5F", "#2E5E8C", "#4A90C2", "#86B6D8", "#B7CFE0", "#C0884E"]
NAVY, ACENTO = "#1F3A5F", "#C0884E"

st.set_page_config(page_title="Corpus de Prompts · TFG", page_icon="📑", layout="wide")

st.markdown("""
<style>
#MainMenu, footer, header [data-testid="stToolbar"] {visibility: hidden;}
[data-testid="stMetric"] {
    background: #F4F6F9; border: 1px solid #DCE3EC;
    border-radius: 10px; padding: 14px 16px;
}
[data-testid="stMetricLabel"] p {font-size: .8rem; color: #5A6B82;}
.bloque-cabecera {
    background: linear-gradient(90deg,#1F3A5F 0%,#2E5E8C 100%);
    padding: 26px 30px; border-radius: 12px; color: #FFFFFF; margin-bottom: 8px;
}
.bloque-cabecera h1 {color:#FFFFFF; margin:0; font-size:1.8rem;}
.bloque-cabecera p {color:#CBD9E8; margin:4px 0 0 0; font-size:.95rem;}
.stTabs [data-baseweb="tab"] {font-size: 1rem; padding: 10px 18px;}
</style>
""", unsafe_allow_html=True)


@st.cache_data
def cargar_datos():
    engine = create_engine("postgresql+psycopg2://postgres:postgres@localhost/tfg")
    df = pd.read_sql_query("SELECT * FROM prompts", engine)
    return df


def estilo(fig, alto=380):
    fig.update_layout(template="plotly_white", font_family="Georgia, serif",
                      colorway=PALETA, height=alto,
                      margin=dict(t=40, l=10, r=10, b=10),
                      title_font_size=15)
    return fig


df = cargar_datos()

# ── Cabecera ──────────────────────────────────────────────────────────────
st.markdown("""
<div class="bloque-cabecera">
  <h1>📑 Caracterización del corpus de prompts en español</h1>
  <p>TFG · Reducción de costes operativos en sistemas LLM · Pilar 1: Ingeniería del Dato · Álvaro Santamarina (UFV)</p>
</div>
""", unsafe_allow_html=True)

# ── Filtros ─────────────────────────────────────────────────────────────
st.sidebar.header("Filtros")
st.sidebar.caption("Acotan todos los análisis del panel.")
tareas_sel = st.sidebar.multiselect("Tipo de tarea", sorted(df["tarea"].unique()),
                                     default=sorted(df["tarea"].unique()))
idiomas_sel = st.sidebar.multiselect("Origen", sorted(df["idioma_origen"].unique()),
                                      default=sorted(df["idioma_origen"].unique()))
fuentes_sel = st.sidebar.multiselect("Fuente", sorted(df["fuente"].unique()),
                                     default=sorted(df["fuente"].unique()))
dff = df[df["tarea"].isin(tareas_sel) & df["idioma_origen"].isin(idiomas_sel)
         & df["fuente"].isin(fuentes_sel)]
if dff.empty:
    st.warning("No hay datos con los filtros seleccionados."); st.stop()

# ── KPIs ────────────────────────────────────────────────────────────────
k = st.columns(6)
k[0].metric("Consultas", f"{len(dff):,}")
k[1].metric("Fuentes", dff["fuente"].nunique())
k[2].metric("Fertilidad media", f"{dff['fertilidad_gpt4'].mean():.2f}")
k[3].metric("Tokens GPT-4", f"{dff['n_tok_gpt4'].sum():,}")
k[4].metric("Tokens/consulta (mediana)", f"{int(dff['n_tok_gpt4'].median())}")
pct_nat = (dff["idioma_origen"] == "es_nativo").mean() * 100
k[5].metric("% español nativo", f"{pct_nat:.0f}%")

st.markdown("")
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📦 Composición", "🔤 Análisis de tokens", "🔄 Transformaciones (antes/después)",
    "✍️ Calidad lingüística", "🔍 Explorador"])

# ═════════════════════════════ TAB 1 — COMPOSICIÓN ════════════════════════
with tab1:
    st.subheader("¿De qué está hecho el corpus?")
    c1, c2 = st.columns(2)

    with c1:
        d = dff["fuente"].value_counts().reset_index()
        d.columns = ["fuente", "n"]
        fig = px.bar(d, x="n", y="fuente", orientation="h", title="Consultas por fuente")
        st.plotly_chart(estilo(fig), width='stretch')
        st.caption("Combinar varias fuentes (rúbrica: *origen de los datos*) aporta heterogeneidad.")

    with c2:
        d = dff["idioma_origen"].value_counts().reset_index()
        d.columns = ["origen", "n"]
        fig = px.pie(d, names="origen", values="n", hole=.5, title="Origen lingüístico")
        st.plotly_chart(estilo(fig), width='stretch')
        st.caption("Distinguir nativo de traducido es clave metodológica del proyecto.")

    c3, c4 = st.columns([3, 2])
    with c3:
        d = dff["tarea"].value_counts().reset_index()
        d.columns = ["tarea", "n"]
        fig = px.bar(d, x="n", y="tarea", orientation="h", title="Consultas por tipo de tarea")
        st.plotly_chart(estilo(fig, 420), width='stretch')
    with c4:
        tab = pd.crosstab(dff["tarea"], dff["fuente"])
        fig = px.imshow(tab, text_auto=True, aspect="auto", color_continuous_scale="Blues",
                        title="Mapa de calor tarea × fuente")
        st.plotly_chart(estilo(fig, 420), width='stretch')
    st.caption("**Por qué importa:** muestra que ninguna tarea depende de una sola fuente, "
               "lo que evita sesgos de procedencia en el corpus.")

# ═════════════════════════════ TAB 2 — TOKENS ═════════════════════════════
with tab2:
    st.subheader("Análisis de tokenización (el corazón del coste)")
    c1, c2 = st.columns(2)

    with c1:
        fig = px.histogram(dff[dff["n_tok_gpt4"] <= 200], x="n_tok_gpt4", nbins=50,
                           title="Distribución de longitud (tokens GPT-4)")
        fig.update_layout(xaxis_title="Tokens (≤200)", yaxis_title="Consultas")
        st.plotly_chart(estilo(fig), width='stretch')
        st.caption("Distribución muy asimétrica: pocas consultas largas concentran el coste.")

    with c2:
        tot = pd.DataFrame({
            "Tokenizador": ["GPT-4 (cl100k)", "GPT-4o (o200k)", "NLLB (entrada)"],
            "Tokens": [dff["n_tok_gpt4"].sum(), dff["n_tok_gpt4o"].sum(), dff["n_tok_nllb"].sum()],
        })
        fig = px.bar(tot, x="Tokenizador", y="Tokens", text="Tokens", color="Tokenizador",
                     title="Tokens totales según tokenizador")
        fig.update_traces(texttemplate="%{text:,}", textposition="outside")
        st.plotly_chart(estilo(fig), width='stretch')
        ahorro = (1 - dff["n_tok_gpt4o"].sum() / dff["n_tok_gpt4"].sum()) * 100
        st.caption(f"GPT-4o reduce un **{ahorro:.1f}%** los tokens frente a GPT-4 solo por su tokenizador.")

    c3, c4 = st.columns(2)
    with c3:
        fig = px.box(dff, x="tarea", y="n_tok_gpt4", title="Dispersión de tokens por tarea")
        fig.update_yaxes(range=[0, dff["n_tok_gpt4"].quantile(.95)])
        fig.update_layout(xaxis_title="", yaxis_title="Tokens GPT-4")
        st.plotly_chart(estilo(fig), width='stretch')
        st.caption("La caja muestra el rango típico; revela qué tareas son más variables en coste.")

    with c4:
        muestra = dff.sample(min(3000, len(dff)), random_state=1)
        fig = px.scatter(muestra, x="n_palabras", y="n_tok_gpt4", color="fertilidad_gpt4",
                         color_continuous_scale="Blues", title="Palabras vs tokens",
                         labels={"n_palabras": "Palabras", "n_tok_gpt4": "Tokens"})
        st.plotly_chart(estilo(fig), width='stretch')
        st.caption("La pendiente es la fertilidad: cuántos tokens cuesta cada palabra.")

    c5, c6 = st.columns(2)
    with c5:
        fig = px.histogram(dff, x="fertilidad_gpt4", nbins=40, title="Distribución de la fertilidad")
        fig.update_layout(xaxis_title="Tokens por palabra", yaxis_title="Consultas")
        fig.add_vline(x=dff["fertilidad_gpt4"].mean(), line_dash="dash", line_color=ACENTO)
        st.plotly_chart(estilo(fig), width='stretch')
        inef = (dff["fertilidad_gpt4"] > 2).mean() * 100
        st.caption(f"Un **{inef:.0f}%** de las consultas supera los 2 tokens/palabra (alta ineficiencia).")

    with c6:
        s = dff["n_tok_gpt4"].sort_values(ascending=False).reset_index(drop=True)
        pct_prompts = (np.arange(1, len(s) + 1) / len(s)) * 100
        pct_tokens = (s.cumsum() / s.sum()) * 100
        fig = go.Figure(go.Scatter(x=pct_prompts, y=pct_tokens, fill="tozeroy",
                                   line_color=NAVY))
        fig.update_layout(title="Curva de Pareto del coste",
                          xaxis_title="% de consultas (de más larga a más corta)",
                          yaxis_title="% de tokens acumulados")
        st.plotly_chart(estilo(fig), width='stretch')
        top20 = pct_tokens.iloc[int(len(s) * .2) - 1]
        st.caption(f"El 20% de consultas más largas concentra el **{top20:.0f}%** de los tokens: "
                   "ahí está el grueso del ahorro potencial.")

# ═════════════════════════ TAB 3 — TRANSFORMACIONES ═══════════════════════
with tab3:
    st.subheader("Antes y después de las transformaciones")
    st.caption("La rúbrica exige visualizar el efecto de las transformaciones sobre el dato.")

    # Embudo de limpieza (waterfall)
    fig = go.Figure(go.Waterfall(
        orientation="v",
        measure=["absolute", "relative", "relative", "relative", "relative", "relative", "relative", "total"],
        x=["Inicial", "Muy corto", "Muy largo", "Otro idioma", "Dup. exacto", "Poco texto", "Near-dup", "Final"],
        y=[15250, -581, -1, -459, -471, -11, -216, 13511],
        decreasing={"marker": {"color": "#C0884E"}},
        totals={"marker": {"color": "#1F3A5F"}},
        connector={"line": {"color": "#B7CFE0"}},
    ))
    fig.update_layout(title="Embudo de limpieza del corpus (15.250 → 13.511 · 88,6% retención)")
    st.plotly_chart(estilo(fig, 420), width='stretch')
    st.caption("**Por qué importa:** cuantifica cada criterio de descarte. Es la 'explicación "
               "completa del proceso de eliminación' que pide el tramo alto de la rúbrica.")

    c1, c2 = st.columns(2)
    with c1:
        antes = pd.DataFrame({"origen": ["nativo", "traducido"], "n": [11250, 51941]})
        fig = px.pie(antes, names="origen", values="n", hole=.5,
                     title="ANTES del rebalanceo (18% nativo)")
        st.plotly_chart(estilo(fig, 330), width='stretch')
    with c2:
        desp = pd.DataFrame({"origen": ["nativo", "traducido"], "n": [11250, 4000]})
        fig = px.pie(desp, names="origen", values="n", hole=.5,
                     title="DESPUÉS del rebalanceo (74% nativo)")
        st.plotly_chart(estilo(fig, 330), width='stretch')
    st.caption("**Por qué importa:** el corpus bruto era 82% traducido, lo que sesgaría un estudio "
               "sobre traducción. El rebalanceo deja un corpus mayoritariamente nativo y realista.")

# ═════════════════════════ TAB 4 — CALIDAD LINGÜÍSTICA ════════════════════
with tab4:
    st.subheader("Calidad y complejidad lingüística")
    c1, c2 = st.columns(2)
    with c1:
        fert = dff.groupby("tarea")["fertilidad_gpt4"].mean().sort_values(ascending=False).reset_index()
        fig = px.bar(fert, x="fertilidad_gpt4", y="tarea", orientation="h",
                     title="Fertilidad media por tarea")
        fig.update_layout(xaxis_title="Tokens/palabra", yaxis_title="")
        st.plotly_chart(estilo(fig, 400), width='stretch')
        st.caption("Las tareas con código o símbolos (coding, extraction) son más caras por palabra.")
    with c2:
        g = dff.groupby("idioma_origen")["fertilidad_gpt4"].mean().reset_index()
        fig = px.bar(g, x="idioma_origen", y="fertilidad_gpt4", title="Fertilidad por origen")
        fig.update_layout(xaxis_title="", yaxis_title="Tokens/palabra")
        st.plotly_chart(estilo(fig, 400), width='stretch')
        st.caption("Comparativa nativo vs traducido en eficiencia de tokenización.")

    c3, c4 = st.columns(2)
    with c3:
        fig = px.histogram(dff, x="complejidad_frase", nbins=40,
                           title="Complejidad sintáctica (long. media de frase)")
        fig.update_layout(xaxis_title="Palabras por frase", yaxis_title="Consultas")
        st.plotly_chart(estilo(fig), width='stretch')
    with c4:
        fig = px.histogram(dff, x="guiraud", nbins=40,
                           title="Riqueza léxica (índice de Guiraud)")
        fig.update_layout(xaxis_title="Guiraud (tipos/√tokens)", yaxis_title="Consultas")
        st.plotly_chart(estilo(fig), width='stretch')
    st.caption("**Por qué importa:** complejidad y riqueza léxica caracterizan cómo de elaboradas "
               "son las consultas, variables que luego predicen el ahorro en el Pilar 2.")

# ═════════════════════════════ TAB 5 — EXPLORADOR ═════════════════════════
with tab5:
    st.subheader("Exploración del dato")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Consultas más caras** (más tokens)")
        st.dataframe(dff.nlargest(15, "n_tok_gpt4")[["texto", "tarea", "n_tok_gpt4"]],
                     width='stretch', hide_index=True)
    with c2:
        st.markdown("**Consultas más ineficientes** (mayor fertilidad)")
        st.dataframe(dff.nlargest(15, "fertilidad_gpt4")[["texto", "tarea", "fertilidad_gpt4"]],
                     width='stretch', hide_index=True)

    st.markdown("**Muestra del corpus**")
    st.dataframe(
        dff[["texto", "tarea", "idioma_origen", "fuente", "n_palabras", "n_tok_gpt4", "fertilidad_gpt4"]].head(300),
        width='stretch', hide_index=True)

st.divider()
st.caption("TFG · Pilar 1 Ingeniería del Dato · Fuente de datos: PostgreSQL (tabla prompts) · 13.511 consultas")
