"""Obsidian markdown processor with semantic chunking and metadata extraction."""

from __future__ import annotations

import hashlib
import os
import re

import yaml
from langchain_core.documents import Document
from langchain_experimental.text_splitter import SemanticChunker

from src.core.embeddings import get_embeddings
from src.core.logger import logger


class ObsidianProcessor:
    """Parse Obsidian `.md` files, extract YAML frontmatter, and split
    content into semantically coherent chunks."""

    def __init__(self) -> None:
        self.embeddings = get_embeddings()
        self.semantic_splitter = SemanticChunker(
            self.embeddings,
            breakpoint_threshold_type="percentile",
        )

    @staticmethod
    def calculate_hash(file_path: str) -> str:
        """Generate a SHA-256 hash of the file contents."""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    @staticmethod
    def _extract_yaml(raw_text: str) -> tuple[dict, str]:
        """Extract YAML frontmatter from Obsidian notes.

        Returns a tuple of (metadata_dict, clean_content).
        """
        match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)", raw_text, re.DOTALL)
        if match:
            try:
                return yaml.safe_load(match.group(1)) or {}, match.group(2)
            except Exception as exc:
                logger.warning("YAML parsing failed: %s", exc)
        return {}, raw_text

    def process_file(self, file_path: str) -> tuple[list[Document], str]:
        """Read and semantically chunk a markdown note.

        Returns a tuple of (chunks, file_hash).
        """
        file_hash = self.calculate_hash(file_path)

        with open(file_path, encoding="utf-8") as f:
            raw_text = f.read()

        _yaml_meta, clean_content = self._extract_yaml(raw_text)

        chunks = self.semantic_splitter.create_documents([clean_content])

        for i, chunk in enumerate(chunks):
            chunk.metadata.update(
                {
                    "source": os.path.basename(file_path),
                    "hash": file_hash,
                    "chunk_index": i,
                }
            )

        return chunks, file_hash
