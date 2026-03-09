"""RAG chat engine combining vector retrieval, chat history, and LLM prompting."""

from __future__ import annotations

from collections.abc import Generator
from typing import Any

from langchain_chroma import Chroma
from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_ollama import ChatOllama

from src.config.settings import (
    COLLECTION_NAME,
    LLM_MODEL,
    MAX_HISTORY_MESSAGES,
    NUM_GPU,
    PROMPTS_DIR,
    RETRIEVAL_K,
)
from src.core.embeddings import get_embeddings


def _load_system_prompt() -> str:
    """Load the system prompt from the external markdown file."""
    prompt_file = PROMPTS_DIR / "system_prompt.md"
    return prompt_file.read_text(encoding="utf-8")


class ChatSecondBrain:
    """Core RAG engine with session-aware chat history and sliding window memory."""

    def __init__(
        self,
        path_persist: str = "data/database",
        temperature: float = 0.4,
    ) -> None:
        self.embeddings = get_embeddings()
        self.llm = ChatOllama(model=LLM_MODEL, temperature=temperature, num_gpu=NUM_GPU)
        self.memory_global: dict[str, InMemoryChatMessageHistory] = {}
        self.db = Chroma(
            persist_directory=path_persist,
            embedding_function=self.embeddings,
            collection_name=COLLECTION_NAME,
        )
        self._system_prompt = _load_system_prompt()

    def clear_memory(self, session_id: str) -> None:
        """Reset the chat history for a given session."""
        if session_id in self.memory_global:
            self.memory_global[session_id] = InMemoryChatMessageHistory()

    def _session_history(self, session_id: str) -> InMemoryChatMessageHistory:
        """Get or create the session history, applying a sliding window if configured."""
        if session_id not in self.memory_global:
            self.memory_global[session_id] = InMemoryChatMessageHistory()

        history = self.memory_global[session_id]

        if MAX_HISTORY_MESSAGES > 0:
            messages = history.messages
            if len(messages) > MAX_HISTORY_MESSAGES:
                history.messages = messages[-MAX_HISTORY_MESSAGES:]

        return history

    def _build_prompt(self) -> ChatPromptTemplate:
        prompt_human = """
        # INPUT DO USUARIO
        {query}

        # CONTEXTO
        {context}
        """
        return ChatPromptTemplate.from_messages(
            [
                ("system", self._system_prompt),
                MessagesPlaceholder(variable_name="history"),
                ("human", prompt_human),
            ]
        )

    def _rag_context(self, query: str) -> str:
        """Retrieve top-K similar documents from the vector store."""
        results = self.db.similarity_search(query, k=RETRIEVAL_K)
        return "\n\n".join([r.page_content for r in results])

    def get_response(
        self, user_query: str, session_id: str = "default_session"
    ) -> Generator[str, None, None]:
        """Build the RAG chain and stream a response."""
        chain = self._build_prompt() | self.llm | StrOutputParser()
        chain_with_history = RunnableWithMessageHistory(
            runnable=chain,
            get_session_history=self._session_history,
            input_messages_key="query",
            history_messages_key="history",
        )
        context = self._rag_context(user_query)
        config_params: dict[str, Any] = {"configurable": {"session_id": session_id}}
        return chain_with_history.stream(
            {"query": user_query, "context": context}, config=config_params
        )
