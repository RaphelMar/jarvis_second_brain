import os
import json
from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings

from src.config.settings import EMBEDDING_MODEL


class VectorDatabase:
    """Wrapper around Chroma vector store with a registry of processed files.

    The registry maps absolute file paths to the hash of the file contents at the time it was indexed.
    This allows incremental ingestion and garbage collection of removed files.
    """

    def __init__(self, path_persist: str, registry_path: str):
        self.path_persist = path_persist
        self.registry_path = registry_path
        # Removed the num_gpu argument for Apple Silicon compatibility
        self.embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL, num_gpu= -1)
        self.db = Chroma(
            persist_directory=path_persist,
            embedding_function=self.embeddings,
            collection_name="second_brain",
        )
        # Load the registry of processed files (hashes)
        self.registry = self._load_registry()

    # ---------------------------------------------------------------------
    # Registry handling
    # ---------------------------------------------------------------------
    def _load_registry(self) -> dict:
        """Load the JSON registry if it exists, otherwise start with an empty dict."""
        if os.path.exists(self.registry_path):
            with open(self.registry_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def _save_registry(self) -> None:
        """Persist the current registry to disk."""
        with open(self.registry_path, "w", encoding="utf-8") as f:
            json.dump(self.registry, f, ensure_ascii=False, indent=2)

    def get_all_registered_files(self) -> list:
        """Return a list of all file paths currently registered in the DB."""
        return list(self.registry.keys())

    # ---------------------------------------------------------------------
    # Public API used by the ingestion pipeline
    # ---------------------------------------------------------------------
    def is_processed(self, file_path: str, current_hash: str) -> bool:
        """Check if a file has already been indexed with the same hash."""
        return self.registry.get(file_path) == current_hash

    def add_documents(self, file_path: str, documents, file_hash: str) -> None:
        """Add new documents to the vector store.

        If the file was previously indexed with a different hash, the old entries are removed first.
        """
        if file_path in self.registry:
            # Remove previous entries for this source file
            self.db.delete(where={"source": os.path.basename(file_path)})
        self.db.add_documents(documents)
        self.registry[file_path] = file_hash
        self._save_registry()

    def delete_document(self, file_path: str) -> None:
        """Delete a document from the vector store and the registry.

        This is used by the garbage collector to remove entries whose source files no longer exist on disk.
        """
        # Delete from Chroma using the file basename as the source metadata
        self.db.delete(where={"source": os.path.basename(file_path)})
        # Remove from the registry if present
        if file_path in self.registry:
            del self.registry[file_path]
            self._save_registry()
