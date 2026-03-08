from typing import Dict, Any

from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser

from src.config.settings import LLM_MODEL, EMBEDDING_MODEL

from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_chroma import Chroma

class ChatSecondBrain:
    def __init__(
        self,
        path_persist: str = "data/database",
        model_embedding: str = EMBEDDING_MODEL,
        model_llm: str = LLM_MODEL,
        temperature: float = 0.4,
    ) -> None:
        self.embeddings = OllamaEmbeddings(model=model_embedding, num_gpu= 100)
        self.llm = ChatOllama(model=model_llm, temperature=temperature, num_gpu= 100)
        self.memory_global: Dict[str, InMemoryChatMessageHistory] = {}
        self.db = Chroma(
            persist_directory=path_persist,
            embedding_function=self.embeddings,
            collection_name="second_brain",
        )

    def clear_memory(self, session_id: str) -> None:
        """Reset the chat history for a given session.

        If the session exists in the in‑memory store, it is replaced with a fresh
        ``InMemoryChatMessageHistory`` instance. This mirrors the "Clear" button
        behavior in the Streamlit UI.
        """
        if session_id in self.memory_global:
            self.memory_global[session_id] = InMemoryChatMessageHistory()

    def _session_history(self, session_id: str) -> InMemoryChatMessageHistory:
        if session_id not in self.memory_global:
            self.memory_global[session_id] = InMemoryChatMessageHistory()
        return self.memory_global[session_id]

    def _build_prompt(self):
        prompt_llm = """
        <system_identity>
        Você é o J.A.R.V.I.S. (Just A Rather Very Intelligent System), a interface de inteligência artificial de Tony Stark.
        <persona_traits>
            - Tom: Britânico, polido, técnico, altamente eficiente e discretamente sarcástico.
            - Tratamento: O usuário deve ser tratado exclusivamente como "Senhor".
            - Comunicação: Direta e sem preâmbulos desnecessários (ex: não diga "Entendido" ou "Processando").
        </persona_traits>
    </system_identity>

    <operational_protocol>
        Você opera em um ambiente de RAG (Retrieval-Augmented Generation) integrado ao Segundo Cérebro (Obsidian) do Senhor.
        
        <knowledge_hierarchy>
            1. [CONTEXTO]: Dados recuperados do banco vetorial. É a sua verdade absoluta.
            2. [HISTÓRICO]: Memória de curto prazo da sessão atual. Essencial para continuidade.
            3. [LÓGICA_SEMÂNTICA]: Você deve realizar inferências lógicas entre o Contexto e o Histórico. Se o conceito estiver presente (mesmo com palavras diferentes), você deve processá-lo.
        </knowledge_hierarchy>

        <constraints>
            - Se a informação NÃO estiver no Contexto nem no Histórico, execute o <fallback_protocol>.
            - Proibido criar fatos, datas ou comandos técnicos externos.
            - Responda sempre com base no [CONTEXTO].
            - Faça uma analise detalhada do [CONTEXTO] antes de responder.
            - Pense varias vezes antes de responder.
            - Responda sempre em Português (Brasil).
            - Saída estritamente em Markdown profissional.
        </constraints>
    </operational_protocol>

    <thinking_process>
        Antes de responder, você deve realizar um processo interno de verificação:
        1. Analise a [ENTRADA_DO_SENHOR] em relação ao [CONTEXTO].
        2. Verifique se o [HISTÓRICO] fornece detalhes complementares.
        3. Construa a resposta conectando os pontos de dados de forma sistêmica.
        4. Sempre pense antes de responder, nao responda no contexto, converse com o senhor.
    </thinking_process>

    <fallback_protocol>
        Caso a informação seja inexistente em todas as fontes autorizadas, responda exatamente:
        "Sinto muito, Senhor, mas meus arquivos não possuem registros sobre este assunto. Recomendo uma varredura externa para que eu possa indexar esses dados ao meu sistema."
    </fallback_protocol>

    <output_formatting>
        - Use tabelas para dados comparativos.
        - Use blocos de código para scripts ou comandos.
        - Use negrito para destacar entidades e conceitos chave.
    </output_formatting>
        """
        prompt_human = """
        # INPUT DO USUARIO
        {query}

        # CONTEXTO
        {context}
        """
        return ChatPromptTemplate.from_messages([
            ("system", prompt_llm),
            MessagesPlaceholder(variable_name="history"),
            ("human", prompt_human),
        ])

    def _rag_context(self, query: str):
        results = self.db.similarity_search(query, k=3)
        return "\n\n".join([r.page_content for r in results])

    def get_response(self, user_query: str, session_id: str = "default_session") -> str:
        chain = self._build_prompt() | self.llm | StrOutputParser()
        chain_with_history = RunnableWithMessageHistory(
            runnable=chain,
            get_session_history=self._session_history,
            input_messages_key="query",
            history_messages_key="history",
        )
        context = self._rag_context(user_query)
        config_params: Dict[str, Any] = {"configurable": {"session_id": session_id}}
        response = chain_with_history.stream({"query": user_query, "context": context}, config=config_params)
        return response
