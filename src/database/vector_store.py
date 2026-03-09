"""Wrapper around Chroma vector store with a registry of processed files."""

from __future__ import annotations

import json
import os
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document

from src.config.settings import COLLECTION_NAME
from src.core.embeddings import get_embeddings


class VectorDatabase:
    """Chroma vector store with a JSON registry for incremental ingestion.

    The registry maps absolute file paths to the hash of the file contents at
    the time it was indexed.  This allows incremental ingestion and garbage
    collection of removed files.
    """

    def __init__(self, path_persist: str, registry_path: str) -> None:
        self.path_persist = path_persist
        self.registry_path = registry_path
        self.embeddings = get_embeddings()
        self.db = Chroma(
            persist_directory=path_persist,
            embedding_function=self.embeddings,
            collection_name=COLLECTION_NAME,
        )
        self.registry: dict[str, str] = self._load_registry()

    # -----------------------------------------------------------------
    # Registry handling
    # -----------------------------------------------------------------
    def _load_registry(self) -> dict[str, str]:
        """Load the JSON registry if it exists, otherwise start with an empty dict."""
        if os.path.exists(self.registry_path):
            with open(self.registry_path, encoding="utf-8") as f:
                return json.load(f)
        return {}

    def _save_registry(self) -> None:
        """Persist the current registry to disk."""
        Path(self.registry_path).parent.mkdir(parents=True, exist_ok=True)
        with open(self.registry_path, "w", encoding="utf-8") as f:
            json.dump(self.registry, f, ensure_ascii=False, indent=2)

    def get_all_registered_files(self) -> list[str]:
        """Return a list of all file paths currently registered in the DB."""
        return list(self.registry.keys())

    # -----------------------------------------------------------------
    # Public API used by the ingestion pipeline
    # -----------------------------------------------------------------
    def is_processed(self, file_path: str, current_hash: str) -> bool:
        """Check if a file has already been indexed with the same hash."""
        return self.registry.get(file_path) == current_hash

    def add_documents(self, file_path: str, documents: list[Document], file_hash: str) -> None:
        """Add new documents to the vector store.

        If the file was previously indexed with a different hash, the old
        entries are removed first.
        """
        if file_path in self.registry:
            self.db.delete(where={"source": os.path.basename(file_path)})
        self.db.add_documents(documents)
        self.registry[file_path] = file_hash
        self._save_registry()

    def delete_document(self, file_path: str) -> None:
        """Delete a document from the vector store and the registry.

        Used by the garbage collector to remove entries whose source files
        no longer exist on disk.
        """
        self.db.delete(where={"source": os.path.basename(file_path)})
        if file_path in self.registry:
            del self.registry[file_path]
            self._save_registry()
