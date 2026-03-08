'''Pipeline for ingesting Obsidian markdown files into Chroma vector store.

This module defines a single public function `run_ingestion(vault_path: str | Path)`
that performs two complementary actions:

1. **Add/Update** – Walks the vault directory, processes ```.md``` files with
   :class:`ObsidianProcessor`, and adds them to the vector database only when the
   file's content hash differs from the previously stored hash.
2. **Garbage collection** – Removes entries from the vector store whose source
   files no longer exist on disk.

The implementation relies on the existing ``ObsidianProcessor`` and
``VectorDatabase`` classes, and uses the project‑wide ``logger`` for diagnostics.
'''""

import os
from pathlib import Path

from src.config.settings import DB_PATH, REGISTRY_PATH, VAULT_PATH
from src.core.logger import logger
from src.ingestion.processor import ObsidianProcessor
from src.database.vector_store import VectorDatabase


def run_ingestion(vault_path: str | Path = VAULT_PATH) -> None:
    """Ingest markdown files from an Obsidian vault.

    Parameters
    ----------
    vault_path: str | Path
        Path to the root of the Obsidian vault containing ``*.md`` notes.
    """
    vault_path = Path(vault_path)
    if not vault_path.is_dir():
        logger.error(f"Vault path does not exist or is not a directory: {vault_path}")
        return

    # Initialise processor and vector DB wrappers
    processor = ObsidianProcessor()
    db = VectorDatabase(str(DB_PATH), str(REGISTRY_PATH))

    # ---------------------------------------------------------------------
    # Add or update documents
    # ---------------------------------------------------------------------
    for file_path in vault_path.rglob("*.md"):
        try:
            chunks, file_hash = processor.process_file(str(file_path))
        except Exception as exc:
            logger.warning(f"Failed to process {file_path}: {exc}")
            continue

        if not db.is_processed(str(file_path), file_hash):
            db.add_documents(str(file_path), chunks, file_hash)
            logger.info(f"Indexed/updated file: {file_path}")
        else:
            logger.debug(f"File unchanged, skipping: {file_path}")

    # ---------------------------------------------------------------------
    # Garbage collection – remove stale entries
    # ---------------------------------------------------------------------
    for registered_path in db.get_all_registered_files():
        if not os.path.exists(registered_path):
            try:
                db.delete_document(registered_path)
                logger.info(f"Deleted missing file from DB: {registered_path}")
            except Exception as exc:
                logger.warning(f"Failed to delete {registered_path}: {exc}")

    logger.info("Ingestion run completed.")
