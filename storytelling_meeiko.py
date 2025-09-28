import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import re
import warnings
from datetime import datetime

pd.set_option('display.max_columns', None)
warnings.filterwarnings('ignore')

st.set_page_config(layout="wide", page_title="Dashboard Storytelling - CLV", initial_sidebar_state="auto")

# ---------- Config ----------
CSV_PATH = "CLV.csv"  # Cambia si necesitas otra ruta

# Paleta de colores solicitada (hex)
COLOR_PALETTE = ["#A8FBD3", "#4FB7B3", "#637AB9", "#31326F"]

# Cambiar fondo y estilo de los filtros
st.markdown(
    """
    <style>
    /* Fondo general del dashboard */
    .stApp {
        background-color: #31326F;
        color: white; /* cambia color de texto a blanco para contraste */
    }

    /* Inputs y filtros (multiselect, selectbox, slider, etc.) */
    .stSelectbox [data-baseweb="select"] {
        background-color: white !important;
        color: black !important;
    }

    .stMultiSelect [data-baseweb="select"] {
        background-color: white !important;
        color: black !important;
    }

    /* Cuando se seleccionan opciones en multiselect */
    .stMultiSelect span[data-baseweb="tag"] {
        background-color: #31326F !important;
        color: white !important;
    }

    /* Slider */
    .stSlider [data-baseweb="slider"] > div {
        background: #31326F !important;
    }

    /* Títulos */
    h1, h2, h3, h4, h5, h6 {
        color: #A8FBD3;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# ---------- Utilities ----------
@st.cache_data
def load_and_prepare(path):
    df = pd.read_csv(path, sep=";", dtype=str)

    mapping_exact = {
    "Customer": "Cliente",
    "State": "Estado",
    "Customer Lifetime Value": "Valor Vida Cliente",
    "Response": "Respuesta",
    "Coverage": "Cobertura",
    "Education": "Educacion",
    "Effective To Date": "Fecha Efectiva",
    "EmploymentStatus": "Estado Empleo",
    "Gender": "Genero",
    "Income": "Ingreso",
    "Location Code": "Codigo Ubicacion",
    "Marital Status": "Estado Civil",
    "Monthly Premium Auto": "Prima Mensual Auto",
    "Months Since Last Claim": "Meses Desde Ultimo Reclamo",
    "Months Since Policy Inception": "Meses Desde Inicio Poliza",
    "Number of Open Complaints": "Numero Quejas Abiertas",
    "Number of Policies": "Numero Polizas",
    "Policy Type": "Tipo Poliza",
    "Policy": "Poliza",
    "Renew Offer Type": "Tipo Oferta Renovacion",
    "Sales Channel": "Canal Ventas",
    "Total Claim Amount": "Monto Total Reclamos",
    "Vehicle Class": "Clase Vehiculo",
    "Vehicle Size": "Dimension Vehiculo"
    }

    # Renombrar columnas
    existing_map = {k: v for k, v in mapping_exact.items() if k in df.columns}
    df.rename(columns=existing_map, inplace=True)

    # Columnas a convertir a numéricas (con limpieza: primero quitar ".", luego cambiar a número)
    numeric_cols = ["Valor Vida Cliente", "Monto Total Reclamos", "Prima Mensual Auto", 
                    "Meses Desde Ultimo Reclamo", "Meses Desde Inicio Poliza", "Numero Quejas Abiertas", 
                    "Numero Polizas", "Ingreso",]

    for col in numeric_cols:
        if col in df.columns:
            # Aseguramos string y rellenamos nulos para evitar errores con .str methods
            s = df[col].fillna("").astype(str)

            # 1) Quitar puntos (.) primero
            s = s.str.replace(".", "", regex=False)

            # 2) Quitar comas, signo $, espacios sobrantes
            s = s.str.replace(",", "", regex=False)
            s = s.str.replace("$", "", regex=False)
            s = s.str.strip()

            # 3) Convertir a numérico (coerce -> NaN donde no se pueda)
            df[col] = pd.to_numeric(s, errors="coerce")

    # Convertir Fecha Efectiva -> datetime (se espera dd/mm/YYYY)
        if "Fecha Efectiva" in df.columns:
            df["Fecha Efectiva"] = pd.to_datetime(
                df["Fecha Efectiva"].astype(str).str.strip(),
                dayfirst=True,
                errors="coerce"
            )

            # Crear columna Year-Month solo si es datetime válido
            if pd.api.types.is_datetime64_any_dtype(df["Fecha Efectiva"]):
                df["year_month"] = df["Fecha Efectiva"].dt.to_period("M").astype(str)
                df["year_month_display"] = df["Fecha Efectiva"].dt.strftime("%Y-%m")
            else:
                df["year_month"] = pd.NA
                df["year_month_display"] = pd.NA

    return df

# ---------- Load data ----------
with st.spinner("Cargando datos..."):
    df = load_and_prepare(CSV_PATH)

# Header / storytelling intro
st.title("Meeiko — CLV")
st.markdown(
    """
Este dashboard cuenta la historia de las primas y pólizas en tu portafolio.
- Visual 1: Promedio de *Prima Mensual Auto* por *Estado*.
- Visual 2: Distribución (pie) de registros por *Canal Ventas*.
- Visual 3: Serie temporal de *Numero Polizas* por mes-año.
"""
)

# --------- Sidebar: filtros globales para storytelling (opcionales) ----------
st.sidebar.header("Filtros Globales (opcional)")
use_global_filters = st.sidebar.checkbox("Aplicar filtros globales a todas las visualizaciones", value=False)

# Prepara listas de valores para filtros
def distinct_list(col):
    return sorted(df[col].dropna().unique().tolist()) if col in df.columns else []

estado_vals = distinct_list("Estado")
cobertura_vals = distinct_list("Cobertura")
tipo_poliza_vals = distinct_list("Tipo Poliza")
clase_veh_vals = distinct_list("Clase Vehiculo")
canal_ventas_vals = distinct_list("Canal Ventas")
year_month_vals = sorted(df["year_month"].dropna().unique().tolist(), key=lambda x: datetime.strptime(x, "%Y-%m") if pd.notna(x) else datetime.min)

# If global filters enabled, show selectors in sidebar
global_filters = {}
if use_global_filters:
    st.sidebar.subheader("Filtros globales")
    global_filters["Estado"] = st.sidebar.multiselect("Estado", options=estado_vals, default=estado_vals)
    global_filters["Cobertura"] = st.sidebar.multiselect("Cobertura", options=cobertura_vals, default=cobertura_vals)
    global_filters["Tipo Poliza"] = st.sidebar.multiselect("Tipo Poliza", options=tipo_poliza_vals, default=tipo_poliza_vals)
    global_filters["Clase Vehiculo"] = st.sidebar.multiselect("Clase Vehiculo", options=clase_veh_vals, default=clase_veh_vals)
else:
    # valores por defecto = todo
    global_filters = {"Estado": estado_vals, "Cobertura": cobertura_vals, "Tipo Poliza": tipo_poliza_vals, "Clase Vehiculo": clase_veh_vals}

# ---------- Layout with three visual sections ----------
#col1, col2 = st.columns([2, 1])

# ---------- Visual 1: Bar chart avg Prima Mensual Auto by Estado ----------
#with col1.container():
st.subheader("1) Promedio de Prima Mensual Auto por Estado")
st.markdown("Filtra por Estado, Cobertura, Tipo Poliza y Clase Vehiculo para ver cómo cambia el promedio de la prima mensual.")

# Filtros específicos para visual 1 (si no se usan globales)
if not use_global_filters:
    sel_estado = st.multiselect("Estado (Visual 1)", options=estado_vals, default=estado_vals, key="v1_estado")
    sel_cobertura = st.multiselect("Cobertura (Visual 1)", options=cobertura_vals, default=cobertura_vals, key="v1_cobertura")
    sel_tipo_poliza = st.multiselect("Tipo Poliza (Visual 1)", options=tipo_poliza_vals, default=tipo_poliza_vals, key="v1_tipo")
    sel_clase_veh = st.multiselect("Clase Vehiculo (Visual 1)", options=clase_veh_vals, default=clase_veh_vals, key="v1_clase")
else:
    sel_estado = global_filters["Estado"]
    sel_cobertura = global_filters["Cobertura"]
    sel_tipo_poliza = global_filters["Tipo Poliza"]
    sel_clase_veh = global_filters["Clase Vehiculo"]

# Filtrado
filt = pd.Series([True] * len(df))
if sel_estado:
    filt = filt & df["Estado"].isin(sel_estado)
if sel_cobertura:
    filt = filt & df["Cobertura"].isin(sel_cobertura)
if sel_tipo_poliza:
    filt = filt & df["Tipo Poliza"].isin(sel_tipo_poliza)
if sel_clase_veh:
    filt = filt & df["Clase Vehiculo"].isin(sel_clase_veh)

df_v1 = df[filt].copy()

# Agrupar por Estado y calcular promedio de Prima Mensual Auto
if "Prima Mensual Auto" in df_v1.columns:
    v1 = df_v1.groupby("Estado", dropna=False)["Prima Mensual Auto"].mean().reset_index().sort_values("Prima Mensual Auto", ascending=False)
    v1["Prima Mensual Auto"] = v1["Prima Mensual Auto"].round(2)
else:
    v1 = pd.DataFrame(columns=["Estado", "Prima Mensual Auto"])

# Gráfica de barras (Plotly)
fig_v1 = px.bar(
    v1,
    x="Estado",
    y="Prima Mensual Auto",
    title="Promedio Prima Mensual Auto por Estado",
    labels={"Prima Mensual Auto": "Promedio Prima Mensual Auto", "Estado": "Estado"},
    color="Estado",
    color_discrete_sequence=COLOR_PALETTE,
    template="plotly_white",
    text="Prima Mensual Auto"
)
fig_v1.update_layout(showlegend=False, xaxis={'categoryorder':'total descending'})
st.plotly_chart(fig_v1, use_container_width=True)

# ---------- Visual 2: Pie chart by Canal Ventas, filtered by Fecha Efectiva (year-month) ----------
#with col2.container():
st.subheader("2) Distribución por Canal de Ventas")
st.markdown("Selecciona año-mes para filtrar la torta. El orden del filtro está por orden cronológico.")

# Selector year-month ordenado cronológicamente
sel_yearmonth = st.selectbox("Fecha Efectiva (año-mes)", options=["Todos"] + year_month_vals, index=0, format_func=lambda x: x if x == "Todos" else x)

# Aplicar filtro global si está activo
df_v2 = df.copy()
if use_global_filters:
    df_v2 = df_v2[df_v2["Estado"].isin(global_filters["Estado"])]
    df_v2 = df_v2[df_v2["Cobertura"].isin(global_filters["Cobertura"])]
    df_v2 = df_v2[df_v2["Tipo Poliza"].isin(global_filters["Tipo Poliza"])]
    df_v2 = df_v2[df_v2["Clase Vehiculo"].isin(global_filters["Clase Vehiculo"])]

if sel_yearmonth != "Todos":
    df_v2 = df_v2[df_v2["year_month"] == sel_yearmonth]

# Agrupar por Canal Ventas
if "Canal Ventas" in df_v2.columns:
    v2 = df_v2.groupby("Canal Ventas").size().reset_index(name="count").sort_values("count", ascending=False)
else:
    v2 = pd.DataFrame(columns=["Canal Ventas", "count"])

fig_v2 = px.pie(
    v2,
    names="Canal Ventas",
    values="count",
    title=f"Proporción por Canal Ventas ({'Todos' if sel_yearmonth=='Todos' else sel_yearmonth})",
    color_discrete_sequence=COLOR_PALETTE
)
st.plotly_chart(fig_v2, use_container_width=True)

st.markdown("---")

# ---------- Visual 3: Line chart - Sum Numero Polizas por mes-año (hover con suma Prima Mensual Auto) ----------
st.subheader("3) Número de Pólizas por Mes-Año")
st.markdown("Ubique el cursor sobre cada punto para ver el conteo/suma detallada. Usa el filtro de Fecha Efectiva (rango) para enfocarte en periodos específicos.")

# Rango de fecha (filtro local)
if "Fecha Efectiva" in df.columns:
    min_date = df["Fecha Efectiva"].min().date()
    max_date = df["Fecha Efectiva"].max().date()
    start_date, end_date = st.slider("Rango Fecha Efectiva", min_value=min_date, max_value=max_date, value=(min_date, max_date), format="DD/MM/YYYY")
else:
    start_date, end_date = None, None

# Filtro global
df_v3 = df.copy()
if use_global_filters:
    df_v3 = df_v3[df_v3["Estado"].isin(global_filters["Estado"])]
    df_v3 = df_v3[df_v3["Cobertura"].isin(global_filters["Cobertura"])]
    df_v3 = df_v3[df_v3["Tipo Poliza"].isin(global_filters["Tipo Poliza"])]
    df_v3 = df_v3[df_v3["Clase Vehiculo"].isin(global_filters["Clase Vehiculo"])]

# Aplicar rango fechas si hay columna Fecha Efectiva
if "Fecha Efectiva" in df_v3.columns and pd.notna(start_date) and pd.notna(end_date):
    df_v3 = df_v3[(df_v3["Fecha Efectiva"] >= pd.to_datetime(start_date)) & (df_v3["Fecha Efectiva"] <= pd.to_datetime(end_date))]

# Preparar serie por month-year
if "year_month" in df_v3.columns and "Fecha Efectiva" in df_v3.columns:
    # Aseguramos ordenar cronológicamente
    grouped = df_v3.groupby("year_month").agg(
        suma_numero_polizas = pd.NamedAgg(column="Numero Polizas", aggfunc=lambda s: pd.to_numeric(s, errors="coerce").sum()),
        suma_prima_mensual = pd.NamedAgg(column="Prima Mensual Auto", aggfunc="sum"),
        conteo_registros = pd.NamedAgg(column="Cliente", aggfunc="count")
    ).reset_index()

    # Orden cronológico
    grouped["year_month_dt"] = pd.to_datetime(grouped["year_month"], format="%Y-%m")
    grouped = grouped.sort_values("year_month_dt")

    #Línea de suma_numero_polizas
    fig_v3 = px.line(
        grouped,
        x="year_month_dt",
        y="suma_numero_polizas",
        title="Suma de Numero Polizas por Mes-Año",
        labels={"year_month_dt": "Mes-Año", "suma_numero_polizas": "Suma Numero Polizas"},
        hover_data={"suma_numero_polizas": True, "suma_prima_mensual": True, "conteo_registros": True},
        markers=True
    )
    fig_v3.update_traces(line=dict(color=COLOR_PALETTE[-1]), marker=dict(size=8))
    fig_v3.update_layout(xaxis=dict(dtick="M1", tickformat="%b\n%Y"))
    st.plotly_chart(fig_v3, use_container_width=True)
else:
    st.info("No hay columna 'Fecha Efectiva' o 'year_month' para generar la serie temporal.")

# ---------- Footer / storytelling notes ----------
st.markdown("---")
st.markdown(
    """
**Notas de interpretación / storytelling**:
- Revisa la ***Promedio de Prima Mensual Auto por Estado* para identificar estados con primas mensuales promedio más altas; usa los filtros para aislar cobertura, tipo de póliza y clase de vehículo.
- Usa la **Distribución por Canal de Ventas** para comparar canales de venta en meses concretos (elige año-mes).
- En la **Número de Pólizas por Mes-Año** puedes ver la evolución temporal de la suma de pólizas y, en hover, la suma de la prima mensual del mismo periodo para relacionar volumen con valor.
"""
)