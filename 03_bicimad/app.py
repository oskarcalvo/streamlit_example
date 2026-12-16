"""
EJEMPLO 3 · Cuadro de mando de BiciMAD en tiempo (casi) real
=============================================================

Lanzar (desde la raíz del repositorio):

    streamlit run 03_bicimad/app.py

API usada: CityBikes (https://api.citybik.es/v2/), gratuita y sin clave.

Lo nuevo respecto a los ejemplos 1 y 2:
    · página ancha y mapa con color y tamaño según los datos
    · filtros combinados
    · barras de progreso dentro de una tabla
    · session_state: recordar cosas entre re-ejecuciones (favoritas)
    · fragment: refrescar SOLO una parte de la página, de forma automática
    · vaciar la caché a mano
"""

import json
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

URL_API = "https://api.citybik.es/v2/networks/bicimad"
RUTA_SNAPSHOT = Path(__file__).parent / "snapshot.json"
SEGUNDOS_REFRESCO = 60  # No bajar de aquí: es una API pública y compartida.

# Colores del mapa y de la leyenda según las bicis disponibles.
ROJO, NARANJA, VERDE = "#d62728", "#ff9f1c", "#2ca02c"

# PASO 1 · Configuración de la página. Conviene que sea lo primero.
st.set_page_config(page_title="BiciMAD", page_icon="🚲", layout="wide")


# PASO 2 · Descarga de datos, cacheada el mismo tiempo que el refresco.
@st.cache_data(ttl=SEGUNDOS_REFRESCO, show_spinner="Consultando BiciMAD…")
def pedir_red() -> dict | None:
    """Devuelve el JSON de la API, o None si la petición falla."""
    try:
        respuesta = requests.get(URL_API, timeout=5)
        respuesta.raise_for_status()
        return respuesta.json()
    except requests.RequestException:
        # A diferencia del ejemplo 2, aquí el fallo SÍ se cachea: esta página
        # se re-ejecuta con cada filtro y con una red lenta esperaríamos el
        # timeout una y otra vez. "Actualizar ahora" vacía la caché y reintenta.
        return None


def leer_snapshot() -> dict:
    """Respuesta real guardada en disco: el plan B si no hay red."""
    return json.loads(RUTA_SNAPSHOT.read_text(encoding="utf-8"))


# PASO 3 · Del JSON anidado a una tabla plana.
def a_tabla(datos: dict) -> pd.DataFrame:
    # json_normalize "aplana" los objetos anidados: extra.slots, extra.address…
    tabla = pd.json_normalize(datos["network"]["stations"])
    tabla = tabla.rename(
        columns={
            "name": "estacion",
            "free_bikes": "bicis",
            "empty_slots": "huecos",
            "extra.address": "direccion",
            "extra.slots": "anclajes",
            "extra.online": "online",
        }
    )
    tabla[["bicis", "huecos", "anclajes"]] = tabla[["bicis", "huecos", "anclajes"]].fillna(0)

    # Columnas calculadas. clip(lower=1) evita dividir por cero.
    tabla["ocupacion"] = (100 * tabla["bicis"] / tabla["anclajes"].clip(lower=1)).clip(upper=100)

    # Semáforo: 0 bicis = rojo, de 1 a 4 = naranja, 5 o más = verde.
    tabla["color"] = VERDE
    tabla.loc[tabla["bicis"] < 5, "color"] = NARANJA
    tabla.loc[tabla["bicis"] == 0, "color"] = ROJO
    # Radio del punto en metros: crece con el número de bicis.
    tabla["radio"] = 30 + tabla["bicis"] * 4
    return tabla


def cargar_estaciones(sin_red: bool) -> tuple[pd.DataFrame, bool]:
    """Devuelve (estaciones, son_datos_en_vivo). Si falla la API, usa el snapshot."""
    datos = None if sin_red else pedir_red()
    if datos is None:
        return a_tabla(leer_snapshot()), False
    return a_tabla(datos), True


# PASO 4 · session_state: un diccionario que SOBREVIVE a las re-ejecuciones
# (uno por cada pestaña del navegador). Las variables normales se pierden.
if "favoritas" not in st.session_state:
    st.session_state.favoritas = []


# Callbacks: se ejecutan ANTES de la siguiente re-ejecución del script.
def anadir_favorita():
    nombre = st.session_state.candidata
    if nombre and nombre not in st.session_state.favoritas:
        st.session_state.favoritas.append(nombre)


def vaciar_favoritas():
    st.session_state.favoritas = []


st.title("🚲 BiciMAD")

# PASO 5 · Controles de la barra lateral.
with st.sidebar:
    st.header("Datos")
    sin_red = st.toggle("Modo offline", help="Usa la respuesta guardada")
    # st.button devuelve True solo en la ejecución posterior al clic.
    if st.button("Actualizar ahora"):
        st.cache_data.clear()

    st.header("Filtros")
    solo_online = st.checkbox("Solo estaciones operativas", value=True)
    minimo_bicis = st.slider("Mínimo de bicis", 0, 20, 0)
    texto = st.text_input("Buscar por nombre o dirección", placeholder="Atocha")

estaciones, en_vivo = cargar_estaciones(sin_red)
if not en_vivo:
    st.warning("Datos offline: estado guardado, no es el actual.")


# PASO 6 · Fragmento: este trozo se re-ejecuta solo cada X segundos
# sin volver a ejecutar el resto de la página.
@st.fragment(run_every=SEGUNDOS_REFRESCO)
def indicadores(sin_red: bool):
    tabla, en_vivo = cargar_estaciones(sin_red)
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Estaciones", len(tabla), border=True)
    col2.metric("Bicis disponibles", f"{int(tabla['bicis'].sum()):,}".replace(",", "."), border=True)
    col3.metric("Anclajes libres", f"{int(tabla['huecos'].sum()):,}".replace(",", "."), border=True)
    col4.metric("Estaciones sin bicis", int((tabla["bicis"] == 0).sum()), border=True)
    origen = "en vivo" if en_vivo else "⚠️ datos guardados, no actuales"
    st.caption(f"Indicadores de toda la red · {origen} · pintados a las {pd.Timestamp.now():%H:%M:%S}")


indicadores(sin_red)

# PASO 7 · Aplicar los filtros. Se va componiendo una máscara booleana.
mascara = estaciones["bicis"] >= minimo_bicis
if solo_online:
    mascara &= estaciones["online"].astype(bool)
if texto:
    # regex=False: lo que escribe el usuario se busca como texto literal.
    mascara &= estaciones["estacion"].str.contains(
        texto, case=False, regex=False
    ) | estaciones["direccion"].str.contains(texto, case=False, regex=False, na=False)
filtradas = estaciones[mascara]

tab_mapa, tab_tabla, tab_favoritas = st.tabs(["Mapa", "Tabla", "Favoritas"])

# Configuración de columnas compartida por las dos tablas.
COLUMNAS = ["estacion", "direccion", "bicis", "huecos", "ocupacion"]
CONFIG = {
    "estacion": "Estación",
    "direccion": "Dirección",
    "bicis": "Bicis",
    "huecos": "Huecos",
    "ocupacion": st.column_config.ProgressColumn(
        "Ocupación", format="%.0f%%", min_value=0, max_value=100
    ),
}

# PASO 8 · Mapa y, al lado, las estaciones con más bicis.
with tab_mapa:
    st.caption(f"{len(filtradas)} estaciones · 🔴 sin bicis · 🟠 de 1 a 4 · 🟢 5 o más")
    # columns([3, 1]): la primera columna es tres veces más ancha.
    izquierda, derecha = st.columns([3, 1])
    with izquierda:
        if filtradas.empty:
            st.info("Ninguna estación cumple los filtros.")
        else:
            st.map(filtradas, color="color", size="radio", height=500)
    with derecha:
        st.markdown("**Top 10 con más bicis**")
        st.dataframe(
            filtradas.nlargest(10, "bicis")[["estacion", "bicis"]],
            hide_index=True,
            # Anchos fijos (en píxeles) para que quepan las dos columnas.
            column_config={
                "estacion": st.column_config.TextColumn("Estación", width=190),
                "bicis": st.column_config.NumberColumn("Bicis", width=50),
            },
        )

with tab_tabla:
    st.dataframe(filtradas[COLUMNAS], hide_index=True, column_config=CONFIG, height=500)

# PASO 9 · Favoritas, guardadas en session_state.
with tab_favoritas:
    st.selectbox("Estación", sorted(estaciones["estacion"]), key="candidata")
    with st.container(horizontal=True):
        st.button("Añadir a favoritas", on_click=anadir_favorita, type="primary")
        st.button("Vaciar", on_click=vaciar_favoritas)

    if st.session_state.favoritas:
        mias = estaciones[estaciones["estacion"].isin(st.session_state.favoritas)]
        st.dataframe(mias[COLUMNAS], hide_index=True, column_config=CONFIG)
    else:
        st.info("Todavía no tienes favoritas.")

# PASO 10 · Contenido plegado: está disponible sin ocupar sitio.
with st.expander("Ver una estación tal y como llega de la API"):
    datos = pedir_red() if en_vivo else None
    st.json((datos or leer_snapshot())["network"]["stations"][0])
