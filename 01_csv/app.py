"""
EJEMPLO 1 · Tablero sencillo a partir de un CSV
================================================

Lanzar (desde la raíz del repositorio):

    streamlit run 01_csv/app.py

La idea clave de Streamlit: cada vez que el usuario toca un widget,
el script COMPLETO se vuelve a ejecutar de arriba abajo. No hay rutas,
ni plantillas, ni callbacks obligatorios: el código se lee como se ve la página.

Lo que se aprende aquí:
    · pintar texto, métricas, gráficos y tablas
    · widgets en la barra lateral para filtrar
    · cachear la lectura de datos
    · descargar el resultado filtrado

Los datos son inventados (ventas de 2026 de cuatro tiendas ficticias).
"""

from pathlib import Path

import pandas as pd
import streamlit as st

# PASO 1 · Ruta del CSV relativa a ESTE fichero, para que funcione
# lances la aplicación desde donde la lances.
RUTA_CSV = Path(__file__).parent / "datos" / "ventas.csv"


# PASO 2 · Cargar los datos.
# Como el script se re-ejecuta en cada interacción, sin caché leeríamos el
# fichero una y otra vez. @st.cache_data guarda el resultado de la función y
# lo reutiliza mientras no cambien sus argumentos (ni su código).
@st.cache_data
def cargar_ventas(ruta: Path) -> pd.DataFrame:
    # parse_dates convierte la columna "fecha" de texto a fecha real.
    return pd.read_csv(ruta, parse_dates=["fecha"])


ventas = cargar_ventas(RUTA_CSV)

# PASO 3 · Título y explicación. st.markdown admite Markdown estándar.
st.title("📚 Ventas 2026")
st.markdown("Un tablero completo leyendo un **CSV**, solo con Python.")

# PASO 4 · Filtros en la barra lateral.
# Cada widget DEVUELVE su valor actual: es una variable normal de Python.
st.sidebar.header("Filtros")

tiendas = sorted(ventas["tienda"].unique())
tiendas_elegidas = st.sidebar.multiselect("Tiendas", tiendas, default=tiendas)

categorias = sorted(ventas["categoria"].unique())
categorias_elegidas = st.sidebar.multiselect("Categorías", categorias, default=categorias)

# Un slider con dos valores devuelve una tupla (desde, hasta).
primera = ventas["fecha"].min().date()
ultima = ventas["fecha"].max().date()
desde, hasta = st.sidebar.slider(
    "Periodo",
    min_value=primera,
    max_value=ultima,
    value=(primera, ultima),
    format="DD/MM/YY",
)

# PASO 5 · Filtrar con pandas. Nada específico de Streamlit aquí.
filtradas = ventas[
    ventas["tienda"].isin(tiendas_elegidas)
    & ventas["categoria"].isin(categorias_elegidas)
    & ventas["fecha"].between(pd.Timestamp(desde), pd.Timestamp(hasta))
]

# Si no queda nada, avisamos y detenemos el script en este punto.
if filtradas.empty:
    st.info("No hay ventas con estos filtros.")
    st.stop()

# PASO 6 · Indicadores principales en tres columnas.
def miles(valor: float) -> str:
    """12345.6 -> "12.346" (separador de miles a la española)."""
    return f"{valor:,.0f}".replace(",", ".")


col1, col2, col3 = st.columns(3)
col1.metric("Facturación", f"{miles(filtradas['importe'].sum())} €")
col2.metric("Unidades", miles(filtradas['unidades'].sum()))
col3.metric("Operaciones", miles(len(filtradas)))

# PASO 7 · Gráficos en una sola línea.
# Agrupamos por mes ("MS" = inicio de mes) y por tienda: cada columna
# del resultado se dibuja como una serie distinta.
st.subheader("Facturación mensual por tienda")
por_mes = filtradas.pivot_table(
    index=pd.Grouper(key="fecha", freq="MS"),
    columns="tienda",
    values="importe",
    aggfunc="sum",
)
st.line_chart(por_mes, y_label="€")

st.subheader("Facturación por categoría")
st.bar_chart(filtradas.groupby("categoria")["importe"].sum(), y_label="€")

# PASO 8 · La tabla de datos: se puede ordenar, buscar y ampliar sin hacer nada.
st.subheader("Detalle")
st.dataframe(
    filtradas,
    hide_index=True,
    # column_config cambia cómo se MUESTRA cada columna, no los datos.
    column_config={
        "fecha": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY"),
        "tienda": "Tienda",
        "categoria": "Categoría",
        "unidades": "Unidades",
        "importe": st.column_config.NumberColumn("Importe", format="%.2f €"),
    },
)

# PASO 9 · Descargar lo que se está viendo.
st.download_button(
    "Descargar CSV filtrado",
    data=filtradas.to_csv(index=False).encode("utf-8"),
    file_name="ventas_filtradas.csv",
    mime="text/csv",
)
