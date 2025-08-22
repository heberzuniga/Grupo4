import streamlit as st
import pandas as pd
import time
from processor import JobProcessor, HistoryManager, PrintJob

st.set_page_config(page_title="PrintQueue – Streamlit", layout="wide")

# --- Session State ---
if "history" not in st.session_state:
    st.session_state.history = HistoryManager()
if "processor" not in st.session_state:
    st.session_state.processor = JobProcessor(concurrency=2, processing_time_sec=0.3, history=st.session_state.history)
if "next_id" not in st.session_state:
    st.session_state.next_id = 1
if "jobs_buffer" not in st.session_state:
    st.session_state.jobs_buffer = []  # en cola visual, no la del procesador

proc: JobProcessor = st.session_state.processor
hist: HistoryManager = st.session_state.history

st.title("🖨️ PrintQueue – Simulador tipo Go, con Streamlit")

with st.sidebar:
    st.header("⚙️ Configuración")
    conc = st.number_input("Workers (concurrency)", 1, 64, value=proc.concurrency)
    ptime = st.number_input("Tiempo base por página (seg)", 0.05, 10.0, value=proc.processing_time, step=0.05)
    col1, col2 = st.columns(2)
    with col1:
        if st.button("▶️ Start", use_container_width=True):
            # aplicar cambios antes de arrancar
            if proc.is_running():
                proc.stop()
                time.sleep(0.1)
            proc.concurrency = int(conc)
            proc.processing_time = float(ptime)
            proc.start()
            st.success("Procesador iniciado.")
    with col2:
        if st.button("⏹️ Stop", type="secondary", use_container_width=True):
            proc.stop()
            st.warning("Procesador detenido.")

    st.divider()
    if st.button("🗑️ Vaciar Historial"):
        st.session_state.history = HistoryManager()
        st.session_state.processor.history = st.session_state.history
        st.toast("Historial reiniciado")
    if st.button("♻️ Reiniciar Procesador"):
        proc.stop()
        st.session_state.processor = JobProcessor(concurrency=int(conc), processing_time_sec=float(ptime), history=st.session_state.history)
        st.success("Procesador reiniciado con nueva instancia.")

st.subheader("➕ Agregar trabajos a la cola")
with st.form("add_job_form", clear_on_submit=True):
    c1, c2, c3, c4 = st.columns([1.5, 1.5, 1, 1])
    client_id = c1.text_input("Client ID", value="client-1")
    document = c2.text_input("Documento", value="doc.pdf")
    pages = c3.number_input("Páginas", 1, 500, value=3)
    priority = c4.selectbox("Prioridad", options=[1,2,3], index=1, help="1=Alta, 2=Media, 3=Baja")

    submit = st.form_submit_button("Agregar")
    if submit:
        jid = st.session_state.next_id
        st.session_state.next_id += 1
        job = PrintJob(id=jid, client_id=client_id, document=document, pages=int(pages), priority=int(priority))
        st.session_state.jobs_buffer.append(job)
        proc.submit(job)
        st.success(f"Trabajo {jid} agregado")

colL, colR = st.columns([1.2, 1])
with colL:
    st.subheader("📥 Cola & Estado actual")
    queued = [j for j in st.session_state.jobs_buffer if j.status in ("queued", "processing")]
    df_q = pd.DataFrame([{
        "ID": j.id, "Cliente": j.client_id, "Doc": j.document, "Pág": j.pages, "Prioridad": j.priority, "Estado": j.status
    } for j in queued])
    st.dataframe(df_q, use_container_width=True, height=260)

    st.subheader("✅ Completados")
    completed = hist.get_history()
    df_c = pd.DataFrame([{
        "ID": j.id, "Cliente": j.client_id, "Doc": j.document, "Pág": j.pages, "Prioridad": j.priority,
        "Inicio": pd.to_datetime(j.processed_at_start, unit="s") if j.processed_at_start else None,
        "Fin": pd.to_datetime(j.processed_at_end, unit="s") if j.processed_at_end else None,
        "Duración (s)": (j.processed_at_end - j.processed_at_start) if (j.processed_at_start and j.processed_at_end) else None,
    } for j in completed])
    st.dataframe(df_c, use_container_width=True, height=260)

with colR:
    st.subheader("📊 Estadísticas")
    stats = proc.stats()
    st.metric("Workers", stats["concurrency"])
    st.metric("Tiempo base (s/pág)", stats["processing_time_sec"])
    st.metric("En cola", stats["queue_size"])
    st.metric("Historial", stats["history_size"])
    st.write(f"**Estado:** {stats['status']}")

    st.divider()
    if st.button("🎲 Jobs de demo (10)"):
        import random
        for _ in range(10):
            jid = st.session_state.next_id
            st.session_state.next_id += 1
            job = PrintJob(
                id=jid,
                client_id=f"cli-{random.randint(1,5)}",
                document=f"doc-{jid}.pdf",
                pages=random.randint(1, 15),
                priority=random.choice([1,2,3])
            )
            st.session_state.jobs_buffer.append(job)
            proc.submit(job)
        st.info("Se agregaron 10 trabajos de demostración.")

st.caption("Tip: Puedes detener, cambiar la concurrencia/tiempo y volver a arrancar sin reiniciar toda la app.")

# Auto-refresco suave mientras corre
if proc.is_running():
    time.sleep(0.2)
    st.rerun()