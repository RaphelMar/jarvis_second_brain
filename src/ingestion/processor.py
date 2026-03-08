import hashlib
import os
import re
import yaml
from src.core.logger import logger
from src.config.settings import EMBEDDING_MODEL
from langchain_experimental.text_splitter import SemanticChunker
from langchain_ollama import OllamaEmbeddings

class ObsidianProcessor:
    def __init__(self):
        # Motor de inteligencia para fatiamento
        self.embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL, num_gpu= -1)

        # O fatiador semantico
        self.semantic_splitter = SemanticChunker(
            self.embeddings,
            breakpoint_threshold_type= "percentile" # Corta nos picos de mudancas de assunto
        )

    def calculate_hash(self, file_path: str) -> str:
        """Gera o "CPF" do arquivo baseado no conteudo"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    def _extract_yaml(self, raw_text: str):
        """Extrai o Frontmatter do Obsidian."""
        match = re.match(r'^---\s*\n(.*?)\n---\s*\n(.*)', raw_text, re.DOTALL)
        if match:
            try:
                return yaml.safe_load(match.group(1)), match.group(2)
            except Exception as e:
                logger.warning(f"YAML parsing failed: {e}")
        return {}, raw_text

    def process_file(self, file_path: str):
        """Le e fatiua a nota semanticamente"""
        file_hash = self.calculate_hash(file_path)

        with open(file_path, "r", encoding="utf-8") as f:
            raw_text = f.read()

        yaml_meta, clean_content = self._extract_yaml(raw_text)

        # O semantic Chunker entende o texto e decide onde quebrar
        chunks = self.semantic_splitter.create_documents([clean_content])

        # Enriquecimento de Metadados:
        for i, chunk in enumerate(chunks):
            chunk.metadata.update({
                "source": os.path.basename(file_path),
                "hash": file_hash,
                "chunk_index": i
            })

        return chunks, file_hash
