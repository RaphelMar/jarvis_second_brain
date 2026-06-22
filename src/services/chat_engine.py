from typing import Any, Iterator
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_chroma import Chroma
from langchain_core.messages import trim_messages
from langchain_core.runnables import RunnablePassthrough

from src.config.settings import LLM_MODEL_LOCAL, LLM_MODEL_CLOUD, EMBEDDING_MODEL
from src.core.logger import logger

class ChatSecondBrain:
    def __init__(self, path_persist: str = "data/database") -> None:
        # Remoção do num_gpu=100. O Ollama no Mac (Metal) gerencia a Unified Memory nativamente.
        self.embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL)

        self.llm_local = ChatOllama(model=LLM_MODEL_LOCAL, temperature=0.4, num_ctx= 8192)
        self.llm_cloud = ChatOllama(model=LLM_MODEL_CLOUD, temperature=0.4, num_ctx= 8192)
        self.llm = self.llm_cloud.with_fallbacks([self.llm_local])
        
        self.memory_global: dict[str, InMemoryChatMessageHistory] = {}
        self.db = Chroma(
            persist_directory=path_persist,
            embedding_function=self.embeddings,
            collection_name="second_brain",
        )

    def clear_memory(self, session_id: str) -> None:
        if session_id in self.memory_global:
            self.memory_global[session_id] = InMemoryChatMessageHistory()
            logger.info(f"Memória limpa para a sessão: {session_id}")

    def _session_history(self, session_id: str) -> InMemoryChatMessageHistory:
        if session_id not in self.memory_global:
            self.memory_global[session_id] = InMemoryChatMessageHistory()
        return self.memory_global[session_id]

    def _build_prompt(self) -> ChatPromptTemplate:
        prompt_llm = """
        <|think|>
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
        # ENTRADA DO SENHOR
        {query}

        # CONTEXTO RECUPERADO DOS ARQUIVOS
        {context}
        """
        return ChatPromptTemplate.from_messages([
            ("system", prompt_llm),
            MessagesPlaceholder(variable_name="history"),
            ("human", prompt_human),
        ])

    def _get_context_and_sources(self, query: str, top_k: int = 6) -> tuple[str, list[dict[str, str]]]:
        """
        Recupera os documentos, monta o texto para o LLM e extrai os metadados 
        limpos para o frontend renderizar as fontes.
        """
        results = self.db.similarity_search(query, k=top_k)
        
        context_blocks = []
        sources = []
        seen_sources = set()

        for doc in results:
            source_name = doc.metadata.get("source", "Nota Desconhecida")
            vault_name = doc.metadata.get("vault", "Vault Desconhecido")
            
            # Constrói o texto do contexto para a LLM ler
            context_blocks.append(f"--- Documento: {source_name} ---\n{doc.page_content}")
            
            # Guarda a fonte estruturada para o Streamlit (Deduplicada)
            if source_name not in seen_sources:
                sources.append({"nota": source_name, "vault": vault_name})
                seen_sources.add(source_name)

        context_str = "\n\n".join(context_blocks)
        return context_str, sources

    def get_response(self, user_query: str, session_id: str = "default_session") -> tuple[Iterator, list[dict[str, str]]]:
        """
        Retorna uma tupla contendo o stream de resposta do modelo e a lista de fontes utilizadas.
        """
        trimmer = trim_messages(
            max_tokens=2048,          # Reserva 2k tokens SÓ para o histórico
            strategy="last",          # Mantém as mensagens mais recentes
            token_counter=self.llm,   # Conta usando o tokenizer do próprio Ollama
            include_system=False,     # Não mexemos no prompt de sistema (que já vai no template)
            allow_partial=False       # Nunca corta uma frase no meio
        )

        chain = (
            RunnablePassthrough.assign(history=lambda x: trimmer.invoke(x["history"]))
            | self._build_prompt() 
            | self.llm 
            | StrOutputParser()
        )
        
        chain_with_history = RunnableWithMessageHistory(
            runnable=chain,
            get_session_history=self._session_history,
            input_messages_key="query",
            history_messages_key="history",
        )
        
        # 1. Recuperamos o contexto e os metadados blindados
        context_str, sources_list = self._get_context_and_sources(user_query)
        
        config_params: dict[str, Any] = {"configurable": {"session_id": session_id}}
        
        # 2. Geramos o stream
        response_stream = chain_with_history.stream(
            {"query": user_query, "context": context_str}, 
            config=config_params
        )
        
        # 3. Entregamos os dois mastigados para o Streamlit
        return response_stream, sources_list