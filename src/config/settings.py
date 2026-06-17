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

# Model configuration
LLM_MODEL_LOCAL = os.getenv("LLM_MODEL_LOCAL")
LLM_MODEL_CLOUD = os.getenv("LLM_MODEL_CLOUD")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "embeddinggemma:300m")

# Logging level (default INFO)
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

__all__ = [
    "BASE_DIR",
    "VAULT_PATH",
    "DB_PATH",
    "REGISTRY_PATH",
    "LLM_MODEL",
    "EMBEDDING_MODEL",
    "LOG_LEVEL",
]