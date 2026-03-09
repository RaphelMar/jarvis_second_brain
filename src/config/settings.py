"""Configuration settings for the project.

Loads environment variables from a `.env` file at the project root and defines
constants used throughout the codebase. Paths are built with :class:`pathlib.Path`
so they work on both macOS and Windows.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env file from the project root (two levels up from this file)
BASE_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH)

# Core directories
VAULT_PATH = Path(os.getenv("OBSIDIAN_VAULT_PATH", ""))
DB_PATH = BASE_DIR / "data" / "database"
REGISTRY_PATH = BASE_DIR / "data" / "registry" / "registry.json"
PROMPTS_DIR = BASE_DIR / "src" / "prompts"

# Model configuration
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.1:8b")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "embeddinggemma:300m")

# GPU configuration (-1 = auto-detect for Apple Silicon / CPU fallback)
NUM_GPU = int(os.getenv("NUM_GPU", "-1"))

# RAG retrieval settings
RETRIEVAL_K = int(os.getenv("RETRIEVAL_K", "5"))

# Chat memory: max messages kept in session history (0 = unlimited)
MAX_HISTORY_MESSAGES = int(os.getenv("MAX_HISTORY_MESSAGES", "20"))

# ChromaDB collection name
COLLECTION_NAME = "second_brain"

# Logging level (default INFO)
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

__all__ = [
    "BASE_DIR",
    "COLLECTION_NAME",
    "DB_PATH",
    "EMBEDDING_MODEL",
    "LLM_MODEL",
    "LOG_LEVEL",
    "MAX_HISTORY_MESSAGES",
    "NUM_GPU",
    "PROMPTS_DIR",
    "REGISTRY_PATH",
    "RETRIEVAL_K",
    "VAULT_PATH",
]
