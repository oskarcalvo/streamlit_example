"""
PUNTO DE ENTRADA · Los tres ejemplos en una sola aplicación
============================================================

Este es el fichero que se despliega en Streamlit Community Cloud:

    streamlit run streamlit_app.py

st.navigation crea un menú y ejecuta el script de la página elegida.
Cada ejemplo sigue funcionando también por separado.
"""

import streamlit as st

# PASO 1 · Cada página apunta a un script. url_path es su dirección propia
# (…/ventas, …/tiempo, …/bicimad): sin él las tres se llamarían "app".
paginas = [
    st.Page("01_csv/app.py", title="Ventas (CSV)", icon="📚", url_path="ventas", default=True),
    st.Page("02_meteo/app.py", title="El tiempo (API)", icon="🌦️", url_path="tiempo"),
    st.Page("03_bicimad/app.py", title="BiciMAD (API)", icon="🚲", url_path="bicimad"),
]

# PASO 2 · Pintar el menú y ejecutar la página seleccionada.
st.navigation(paginas).run()
