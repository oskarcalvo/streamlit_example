# streamlit_example

Repositorio con el código de la charla sobre Streamlit impartida en Madrid Web Dev.

Tres tableros, de menos a más. Cada fichero `app.py` está comentado paso a paso (`PASO 1…N`).

| Ejemplo | Datos | Nivel | Qué enseña |
|---|---|---|---|
| [`01_csv`](01_csv/app.py) | CSV local (ventas inventadas) | Sencillo | filtros, métricas, gráficos, tabla, caché, descarga |
| [`02_meteo`](02_meteo/app.py) | API [Open-Meteo](https://open-meteo.com) | Intermedio | JSON → DataFrame, `ttl`, formularios, pestañas, errores |
| [`03_bicimad`](03_bicimad/app.py) | API [CityBikes](https://api.citybik.es/v2/) (BiciMAD) | Complejo | mapa, `column_config`, `session_state`, `fragment` |

## Puesta en marcha

Requiere Python 3.10 o superior.

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

En Debian/Ubuntu, si `venv` falla: `sudo apt install python3-venv`.

## Lanzar los ejemplos

Desde la raíz del repositorio:

```bash
streamlit run 01_csv/app.py
streamlit run 02_meteo/app.py
streamlit run 03_bicimad/app.py
```

Para tenerlos los tres abiertos a la vez, cada uno en su terminal, añade `--server.port 8501`, `8502` y `8503`.

O los tres juntos, con menú de navegación:

```bash
streamlit run streamlit_app.py
```

## Despliegue en Streamlit Community Cloud

1. Entra en [share.streamlit.io](https://share.streamlit.io) con tu cuenta de GitHub.
2. **Create app** → elige este repositorio y la rama.
3. En **Main file path** pon `streamlit_app.py`.
4. **Deploy**. Las dependencias se instalan desde `requirements.txt`.

## Sin conexión

Los ejemplos 2 y 3 incluyen una respuesta real guardada (`snapshot.json`). Se usa sola si la API falla,
o a voluntad con el interruptor **Modo offline**. El mapa de fondo del ejemplo 3 sí necesita red.
