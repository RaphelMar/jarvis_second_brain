import uuid
import streamlit as st
from src.core.logger import logger
from src.services.chat_engine import ChatSecondBrain
from src.ingestion.pipeline import run_ingestion

# ------------------------------------------------------------
# Resource Initialization & Caching
# ------------------------------------------------------------
@st.cache_resource
def get_backend_engine() -> ChatSecondBrain:
    """
    Instantiates and caches the LLM engine.
    Caching is critical here to prevent re-initializing heavy components 
    (like vector DB connections or embedding models) on every Streamlit rerun.
    """
    return ChatSecondBrain()

# ------------------------------------------------------------
# Session State Management
# ------------------------------------------------------------
# Initialize a deterministic UUID for tracking the user session context
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
    logger.info(f"Created new session: {st.session_state.session_id}")

# Initialize the chat memory in the UI state
if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []

# Ensure document ingestion runs only once upon the first startup
if "ingestion_done" not in st.session_state:
    with st.spinner("Synchronizing Second Brain..."):
        run_ingestion()
    st.session_state.ingestion_done = True
    logger.info("Ingestion completed on startup.")

# Load the cached backend engine
backend_engine = get_backend_engine()

# ------------------------------------------------------------
# User Interface (UI) Layout
# ------------------------------------------------------------
st.title("J.A.R.V.I.S. – Second Brain")

# Memory clearance mechanism: resets both frontend state and backend context
if st.button("Clear Memory"):
    st.session_state.chat_messages = []
    backend_engine.clear_memory(st.session_state.session_id)
    logger.info("Chat cleared by user.")
    st.rerun()

# 1. Render historical chat messages using native UI components
for msg in st.session_state.chat_messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 2. Capture and process real-time user input
if user_input := st.chat_input(placeholder="Ask something…"):
    
    # Append the user's prompt to the session state
    st.session_state.chat_messages.append({"role": "user", "content": user_input})
    
    # Render the user's message immediately for a responsive UX
    with st.chat_message("user"):
        st.markdown(user_input)

    # 3. Handle the LLM response processing and streaming
    with st.chat_message("assistant"):
        # Fetch the response generator from the RAG backend
        response_generator = backend_engine.get_response(user_input, st.session_state.session_id)
        
        # st.write_stream consumes the generator, provides a typewriter effect, 
        # and returns the fully concatenated string once execution finishes.
        full_response = st.write_stream(response_generator)
        
    # Persist the final assistant response in the session state for future reruns
    st.session_state.chat_messages.append({"role": "assistant", "content": full_response})