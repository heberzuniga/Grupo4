# PrintQueue – Streamlit

Simulador de cola de impresión inspirado en tu `JobProcessor` de Go, implementado en Python con Streamlit para poder desplegarlo fácilmente en **Streamlit Community Cloud**.

## 🚀 Cómo correr en local

```bash
pip install -r requirements.txt
streamlit run app.py
```

## ☁️ Deploy en Streamlit Cloud

1. Sube esta carpeta a un **repositorio de GitHub** (por ejemplo `printqueue-streamlit`).
2. Ve a https://share.streamlit.io/ e inicia sesión.
3. Crea una nueva app y selecciona tu repo + branch (main) + `app.py` como entrypoint.
4. ¡Listo! La app se construye y queda pública.

## 🧠 Notas técnicas

- La lógica de procesamiento está en `processor.py`:
  - `JobProcessor` con `concurrency`, `processing_time_sec`, `start()`, `stop()`, `submit()`.
  - Workers en threads con `queue.Queue` y `Event` para cancelación segura (Stop).
  - Responde a la prioridad (1 más rápido, 3 más lento).
- La UI (`app.py`) usa `st.session_state` para persistir:
  - Historial
  - Procesador
  - Contador incremental de IDs
  - Buffer de trabajos para visualizar estados

Si más adelante quieres **conectar tu backend en Go**, puedes exponer un HTTP API en Go y consumirlo desde `app.py` con `requests`. Para Streamlit Cloud es más fácil mantener todo en Python.