# CLAUDE.md

Guia de contexto para o Claude Code trabalhar neste repositório.

## Visão geral do projeto
J.A.R.V.I.S. — assistente RAG ("Second Brain") que indexa notas do Obsidian (Markdown)
e responde perguntas com citação de fontes. Stack: Chainlit (UI) + LangChain (orquestração)
+ ChromaDB (vector store) + Ollama (LLMs, embeddings). 100% local-first.

## Hardware e ambiente de execução (IMPORTANTE)
- Máquina de desenvolvimento: **Mac M3, 16GB de RAM unificada**.
- O motor de chat (`src/services/chat_engine.py`) usa
  `self.llm_cloud.with_fallbacks([self.llm_local])`: o modelo primário roda na
  Ollama Cloud (`gemma4:31b-cloud`), mas em caso de falha/indisponibilidade
  o sistema cai automaticamente para o modelo **local**: `gemma4:12b-mlx`.
- Por causa desse fallback, o usuário PRECISA conseguir rodar o app inteiramente
  local, com o modelo `gemma4:12b-mlx` servido via Ollama (build MLX, otimizado
  para Apple Silicon) compartilhando os mesmos 16GB de RAM com SO, ChromaDB e
  o processo do Ollama.

### Critérios de otimização obrigatórios para qualquer código novo/alterado
Sempre que for implementar, alterar ou revisar código (prompts, chains, ingestão,
chamadas ao LLM), considere que ele pode rodar com o modelo local `gemma4:12b-mlx`
em 16GB de RAM, não apenas com o modelo cloud de 31B:
- **Não assuma capacidade de raciocínio de modelo grande**: prompts devem ser
  claros e diretos o suficiente para funcionar também com o modelo local de 12B.
- **Cuidado com `num_ctx`**: contextos grandes (hoje 32768 em ambos os LLMs)
  custam RAM proporcionalmente em modelos locais. Não aumente o contexto sem
  necessidade real; ao adicionar histórico/contexto recuperado, prefira truncar
  ou resumir em vez de simplesmente crescer o prompt.
- **Minimize chamadas concorrentes ao LLM**: evite paralelizar múltiplas chamadas
  de LLM simultâneas (ex.: multi-query, reranking com outro modelo) sem medir o
  impacto de memória — em 16GB, dois modelos carregados ao mesmo tempo competem
  por RAM.
- **Streaming sempre que possível**: mantenha o padrão de streaming token-a-token
  (`stream_token`) em vez de acumular respostas completas em memória.
- **Embeddings/retrieval leves**: `top_k` de busca vetorial (hoje 3) deve
  permanecer baixo; não aumente sem necessidade, pois mais contexto = mais
  tokens para o modelo local processar.
- **Teste mentalmente (ou de fato) o caminho de fallback**: ao alterar
  `chat_engine.py` ou prompts, considere explicitamente se a mudança ainda
  funciona se `self.llm_cloud` falhar e a chamada cair para `self.llm_local`.

## Arquitetura e estrutura de diretórios
- `app.py` — entrypoint do Chainlit (`@cl.on_chat_start`, `@cl.on_message`).
- `src/config/settings.py` — carrega variáveis de ambiente (.env): paths,
  nomes de modelos, log level.
- `src/core/logger.py` — logger centralizado, importado como
  `from src.core.logger import logger`.
- `src/database/vector_store.py` — wrapper do ChromaDB + registry de hashes
  de arquivos processados.
- `src/ingestion/pipeline.py` + `processor.py` — pipeline incremental de
  ingestão (hash SHA-256, chunking semântico, extração de frontmatter YAML).
- `src/services/chat_engine.py` — `ChatSecondBrain`: monta prompt, busca
  contexto no vector store, gerencia histórico de sessão, executa o LLM
  (com fallback) e retorna stream de resposta + fontes.
- `data/database/` — ChromaDB persistente (ignorado no git).
- `data/registry/registry.json` — registry de hashes para sync incremental.

## Comandos de build/run
- Rodar a aplicação: `chainlit run app.py` (disponível em `http://localhost:8000`).
- Instalar dependências: `pip install -r requirements.txt` (sem pyproject.toml/poetry).
- Pré-requisito: Ollama instalado e rodando, com os modelos do `.env` já
  baixados (`ollama pull <modelo>`).

## Testes e lint
- **Não há suíte de testes** (sem `tests/`, `pytest.ini`, CI) nem configuração
  de lint/format (sem `.flake8`, `ruff`, `black`, `pre-commit`) no momento.
  Se for adicionar testes/lint, siga convenções padrão de Python (pytest, ruff)
  a menos que o usuário peça outra coisa.

## Configuração (.env)
Variáveis usadas em `src/config/settings.py`:
`OBSIDIAN_VAULT_PATH`, `LLM_MODEL_LOCAL` (gemma4:12b-mlx), `LLM_MODEL_CLOUD`
(gemma4:31b-cloud), `EMBEDDING_MODEL` (embeddinggemma:300m), `LOG_LEVEL`.
Nunca commitar `.env`; ele já está no `.gitignore`.

## Convenções de código observadas no repositório
- Classes em `PascalCase` (`ChatSecondBrain`, `VectorDatabase`); funções/métodos
  em `snake_case`; métodos privados com `_` (`_session_history`, `_build_prompt`).
- Type hints extensivos, incluindo sintaxe `X | Y` (Python 3.10+).
- Docstrings estilo Google em alguns módulos (`vector_store.py`, `processor.py`).
- Tratamento de erro com `try/except` + log de warning e `continue` (graceful
  degradation), não exceptions fatais, no pipeline de ingestão.
- Logging centralizado via `src/core/logger.py`, nunca `print()`.
- Async/await usado nos handlers do Chainlit (`app.py`).
- Prompts do sistema escritos em PT-BR com tags pseudo-XML
  (`<system_identity>`, `<constraints>`, `<fallback_protocol>` etc.) — siga
  esse padrão ao editar `_build_prompt()`.
