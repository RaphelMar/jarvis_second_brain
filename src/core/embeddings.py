"""Shared embeddings factory to avoid duplicating OllamaEmbeddings initialization."""

from langchain_ollama import OllamaEmbeddings

from src.config.settings import EMBEDDING_MODEL, NUM_GPU


def get_embeddings() -> OllamaEmbeddings:
    """Create an OllamaEmbeddings instance with project-wide settings."""
    return OllamaEmbeddings(model=EMBEDDING_MODEL, num_gpu=NUM_GPU)
