import uuid

import streamlit as st

from src.core.health import OllamaHealthError, check_ollama_health
from src.core.logger import logger
from src.ingestion.pipeline import run_ingestion
from src.services.chat_engine import ChatSecondBrain

# ------------------------------------------------------------
# Ollama Health Check (runs once per session)
# ------------------------------------------------------------
if "health_checked" not in st.session_state:
    try:
        check_ollama_health()
        st.session_state.health_checked = True
    except OllamaHealthError as exc:
        st.error(f"**Ollama is not ready:** {exc}")
        st.stop()


# ------------------------------------------------------------
# Resource Initialization & Caching
# ------------------------------------------------------------
@st.cache_resource
def get_backend_engine() -> ChatSecondBrain:
    """Instantiate and cache the LLM engine.

    Caching prevents re-initializing heavy components (vector DB connections,
    embedding models) on every Streamlit rerun.
    """
    return ChatSecondBrain()


# ------------------------------------------------------------
# Session State Management
# ------------------------------------------------------------
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
    logger.info("Created new session: %s", st.session_state.session_id)

if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []

if "ingestion_done" not in st.session_state:
    with st.spinner("Synchronizing Second Brain..."):
        run_ingestion()
    st.session_state.ingestion_done = True
    logger.info("Ingestion completed on startup.")

backend_engine = get_backend_engine()

# ------------------------------------------------------------
# User Interface (UI) Layout
# ------------------------------------------------------------
st.title("J.A.R.V.I.S. – Second Brain")

if st.button("Clear Memory"):
    st.session_state.chat_messages = []
    backend_engine.clear_memory(st.session_state.session_id)
    logger.info("Chat cleared by user.")
    st.rerun()

for msg in st.session_state.chat_messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if user_input := st.chat_input(placeholder="Ask something…"):
    st.session_state.chat_messages.append({"role": "user", "content": user_input})

    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        response_generator = backend_engine.get_response(user_input, st.session_state.session_id)
        full_response = st.write_stream(response_generator)

    st.session_state.chat_messages.append({"role": "assistant", "content": full_response})
