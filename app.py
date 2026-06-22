import uuid
import os
import warnings
import chainlit as cl

from src.core.logger import logger
from src.services.chat_engine import ChatSecondBrain
from src.ingestion.pipeline import run_ingestion

os.environ["TRANSFORMERS_VERBOSITY"] = "error"
warnings.filterwarnings("ignore", message=".*Accessing __path__.*")
warnings.filterwarnings("ignore", category=UserWarning)

engine = ChatSecondBrain()
run_ingestion()


@cl.on_chat_start
async def on_chat_start():
    session_id = str(uuid.uuid4())
    cl.user_session.set("session_id", session_id)
    logger.info(f"Sessão iniciada: {session_id}")


@cl.on_message
async def on_message(message: cl.Message):
    session_id = cl.user_session.get("session_id")

    response_stream, sources = engine.get_response(message.content, session_id)

    msg = cl.Message(content="")
    await msg.send()

    for chunk in response_stream:
        await msg.stream_token(chunk)

    if sources:
        text_elements = [
            cl.Text(
                name=s["nota"],
                content=f"Vault: {s['vault']}",
                display="page",
            )
            for s in sources
        ]
        msg.elements = text_elements
        source_names = [el.name for el in text_elements]
        msg.content += f"\n\n**Fontes:** {', '.join(source_names)}"

    await msg.update()
