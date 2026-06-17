# 🧠 J.A.R.V.I.S. - Second Brain RAG

![Python Version](https://img.shields.io/badge/python-3.10%2B-blue)
![Chainlit](https://img.shields.io/badge/Chainlit-2.0%2B-0F172A)
![LangChain](https://img.shields.io/badge/LangChain-Integration-green)
![Ollama](https://img.shields.io/badge/Ollama-Local_LLM-black)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_Store-orange)

## 📌 Overview
**J.A.R.V.I.S.** is a conversational virtual assistant designed to act as a "Second Brain," processing and inferring about personal notes. (Markdown/Obsidian). Uses a 100% local RAG (Retrieval-Augmented Generation) architecture, guaranteeing total data privacy through integration with the Ollama ecosystem.

## 🚀 System Architecture
The project adopts Clean Architecture principles, separating the frontend from business logic and data processing. The main components include:

1. **Incremental Ingestion Pipeline (`src/ingestion`):** - Uses intelligent processing of `.md` files.
	- Generates a cryptographic hash (SHA-256) for each file, updating the vector database only when real changes occur in the content.
	- Applies Semantic Chunking (`langchain_experimental`) to ensure that text fragments respect logical and semantic boundaries.
	- Automatic extraction of YAML metadata (Frontmatter).

2. **Vector Database (`src/database`):** - Local persistent storage via ChromaDB.
	- Includes a Garbage Collection system that removes vector fragments whose original files have been deleted from the file system.

3. **LLM Chat Engine (`src/services`):** - Maintains the conversation state through memories injected semantically into the prompt.
	- Performs complex inferences by merging the vector context and the history of the active session.

## ⚙️ Prerequisites
Before starting, make sure you have:
* Python 3.10 or higher installed.
* [Ollama](https://ollama.com/download) installed and running in your local environment.

You should also pull the necessary local templates from your terminal:
```bash
# Main LLM Template
ollama pull llama3.1:8b

# Embeddings Template
ollama pull embeddinggemma:300m
```

## 🛠️ Installation and Configuration
1. **Clone the repository:**
```Bash
git clone https://github.com/RaphelMar/jarvis_second_brain.git
cd jarvis-second-brain
```

2. **Create and activate the virtual environment:**
```Bash
python -m venv venv

# On macOS/Linux:
source venv/bin/activate

# On Windows:

# venv\Scripts\activate
```

3. **Install the dependencies:**
```Bash
pip install -r requirements.txt
```

4. **Environment Variable Configuration:**
Create a `.env` file in the project root containing the following configuration variables:

```python
# Absolute path to the Obsidian vault
OBSIDIAN_VAULT_PATH="/path/to/your/Obsidian/Vault"

# Ollama Templates
LLM_MODEL="llama3.1:8b"
EMBEDDING_MODEL="embeddinggemma:300m"

# Log Level
LOG_LEVEL="INFO"

```

## 💻 How to Run
Start the Chainlit application by running:

```Bash
chainlit run app.py
```

The interface will be available at `http://localhost:8000`.

> Note: During the first run, the system will synchronize and index all your notes. This process may take some time depending on the size of your vault.

## 📂 Directory Structure
```Plaintext
📦 jarvis-second-brain
┣ 📂 data
┃ ┣ 📂 database # Persistent ChromaDB files
┃ ┗ 📂 registry # JSON registry for hash control
┣ 📂 src
┃ ┣ 📂 config # Loading environment variables (settings.py)
┃ ┣ 📂 core # Shared utilities (logger.py)
┃ ┣ 📂 database # VectorStore wrapper and Garbage Collector
┃ ┣ 📂 ingestion # Ingestion pipeline, Hash checker and Semantic Chunker
┃ ┗ 📂 services # RAG engine with LangChain (chat_engine.py)
┣ 📜 .env # Environment variables (not versioned)
┣ 📜 app.py # Chainlit application entry point
┣ 📜 chainlit.md # Chainlit welcome screen content
┣ 📜 requirements.txt # Python dependencies
┗ 📜 README.md # Project documentation
```

## 📝 Technical Decision Log (ADR)
- **Semantic Chunking:** Preferred over classic _RecursiveCharacterTextSplitter_ to avoid context breakage in the middle of critical paragraphs in knowledge notes.
- **Hash-based Syncing:** Instead of truncating the database on each startup, the system efficiently scans by comparing SHA-256 hashes.
- **UI Streaming:** Chainlit's native `stream_token` provides near-zero latency feedback (typewriter effect), with built-in support for message elements (citations) and action buttons.

## 🗺️ Upcoming Implementations (RAG Optimization)
Although the current performance of the Vector Database is solid, the focus now is on optimizing retrieval through:
- [ ] **Hybrid Search** (Vectors + Keywords)
- [ ] **Reranking** (Precision refinement with re-rank models)
- [ ] **Multi-Query** (Query expansion for greater scope)
- [ ] **Combination Benchmark** (Analysis of which mix delivers the best Hit Rate)