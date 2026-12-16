"""
EJEMPLO 2 · Tablero del tiempo desde una API JSON
==================================================

Lanzar (desde la raíz del repositorio):

    streamlit run 02_meteo/app.py

API usada: Open-Meteo (https://open-meteo.com), gratuita y sin clave.

Lo nuevo respecto al ejemplo 1:
    · pedir un JSON con requests y convertirlo en DataFrame
    · caché con caducidad (ttl)
    · formularios: no lanzar la petición hasta pulsar el botón
    · pestañas, spinner y gestión de errores
    · plan B: si la API falla, usar una respuesta guardada (snapshot.json)
"""

import json
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

URL_API = "https://api.open-meteo.com/v1/forecast"
RUTA_SNAPSHOT = Path(__file__).parent / "snapshot.json"

# PASO 1 · Ciudades disponibles: nombre -> (latitud, longitud).
CIUDADES = {
    "Madrid": (40.4168, -3.7038),
    "Barcelona": (41.3874, 2.1686),
    "Valencia": (39.4699, -0.3763),
    "Sevilla": (37.3891, -5.9845),
    "Bilbao": (43.2630, -2.9350),
}


# PASO 2 · Pedir los datos a la API.
# ttl=600: la respuesta se reutiliza durante 10 minutos. Así no llamamos a la
# API en cada re-ejecución del script.
# show_spinner muestra un aviso mientras se ejecuta la función.
@st.cache_data(ttl=600, show_spinner="Consultando Open-Meteo…")
def pedir_prevision(latitud: float, longitud: float) -> dict:
    parametros = {
        "latitude": latitud,
        "longitude": longitud,
        "hourly": "temperature_2m,precipitation_probability",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
        "timezone": "Europe/Madrid",
        "forecast_days": 7,
    }
    # timeout: nunca dejes una petición esperando indefinidamente.
    respuesta = requests.get(URL_API, params=parametros, timeout=10)
    # Convierte un error HTTP (4xx, 5xx) en una excepción de Python.
    respuesta.raise_for_status()
    return respuesta.json()


def leer_snapshot() -> dict:
    """Respuesta real guardada en disco: el plan B si no hay red."""
    return json.loads(RUTA_SNAPSHOT.read_text(encoding="utf-8"))


st.title("🌦️ El tiempo")

# PASO 3 · Formulario.
# Sin formulario, cada cambio en un widget re-ejecuta el script. Dentro de
# st.form los cambios se acumulan hasta pulsar el botón de envío.
with st.sidebar:
    with st.form("consulta"):
        ciudad = st.selectbox("Ciudad", list(CIUDADES))
        dias = st.slider("Días de previsión", 1, 7, 3)
        st.form_submit_button("Consultar")

    # Fuera del formulario: actúa al instante.
    sin_red = st.toggle("Modo offline", help="Usa la respuesta guardada")

# PASO 4 · Obtener los datos, con control de errores.
# El try/except está FUERA de la función cacheada a propósito: así un fallo
# puntual no se queda guardado en la caché.
datos = None
if not sin_red:
    try:
        datos = pedir_prevision(*CIUDADES[ciudad])
    except requests.RequestException as error:
        st.warning(f"No se ha podido consultar la API: {error}")

if datos is None:
    datos = leer_snapshot()
    ciudad = "Madrid"  # El snapshot guardado es de Madrid.
    st.warning("Datos offline: previsión guardada de Madrid.")

# PASO 5 · Del JSON al DataFrame.
# La API devuelve un diccionario de listas paralelas:
#   {"hourly": {"time": [...], "temperature_2m": [...]}}
# y pandas lo convierte directamente en una tabla.
horario = pd.DataFrame(datos["hourly"])
horario["time"] = pd.to_datetime(horario["time"])
horario = horario.head(24 * dias).set_index("time")

diario = pd.DataFrame(datos["daily"])
diario["time"] = pd.to_datetime(diario["time"])
diario = diario.head(dias)

# PASO 6 · Resumen del primer día.
st.subheader(f"{ciudad} · {diario['time'].iloc[0]:%d/%m/%Y}")
col1, col2, col3 = st.columns(3)
col1.metric("Máxima", f"{diario['temperature_2m_max'].iloc[0]} °C")
col2.metric("Mínima", f"{diario['temperature_2m_min'].iloc[0]} °C")
col3.metric("Lluvia", f"{diario['precipitation_sum'].iloc[0]} mm")

# PASO 7 · Pestañas para organizar varias vistas sin crear más páginas.
tab_horas, tab_dias, tab_json = st.tabs(["Por horas", "Por días", "JSON"])

with tab_horas:
    st.markdown("**Temperatura (°C)**")
    st.line_chart(horario["temperature_2m"])
    st.markdown("**Probabilidad de lluvia (%)**")
    st.area_chart(horario["precipitation_probability"])

with tab_dias:
    st.dataframe(
        diario,
        hide_index=True,
        column_config={
            "time": st.column_config.DateColumn("Día", format="DD/MM"),
            "temperature_2m_max": st.column_config.NumberColumn("Máx.", format="%.1f °C"),
            "temperature_2m_min": st.column_config.NumberColumn("Mín.", format="%.1f °C"),
            "precipitation_sum": st.column_config.NumberColumn("Lluvia", format="%.1f mm"),
        },
    )

with tab_json:
    # st.json pinta un JSON navegable: muy útil mientras se desarrolla.
    st.json(datos, expanded=1)
