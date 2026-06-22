import hashlib
from pathlib import Path
from langchain_core.documents import Document
from langchain_text_splitters import MarkdownHeaderTextSplitter
from src.core.logger import logger

class ObsidianProcessor:
    def __init__(self, vault_name: str = "InteligenciaArtificial"):
        """
        Inicializa o processador focado em eficiência.
        Nenhum modelo de embedding é carregado aqui. Zero consumo de VRAM/RAM.
        """
        self.vault_name = vault_name

        headers_to_split_on = [
            ("#", "Header_1"),
            ("##", "Header_2"),
            ("###", "Header_3"),
        ]

        self.md_splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=headers_to_split_on,
            strip_headers=False 
        )

    def calculate_hash(self, file_path: Path | str) -> str:
        """Gera o 'CPF' do arquivo baseado no conteúdo."""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    def process_file(self, file_path: Path | str) -> tuple[list[Document], str]:
        """
        Lê a nota markdown e a converte em um único documento.
        Sem YAML, os metadados são inferidos diretamente do sistema de arquivos.
        """
        path_obj = Path(file_path)
        file_hash = self.calculate_hash(path_obj)

        try:
            with open(path_obj, "r", encoding="utf-8") as f:
                content = f.read().strip()
        except Exception as e:
            logger.error(f"Erro ao ler arquivo {path_obj.name}: {e}")
            return [], file_hash

        # Edge case: Nota vazia (só o arquivo criado, sem texto)
        if not content:
            logger.debug(f"Nota ignorada por estar vazia: {path_obj.name}")
            return [], file_hash

        docs = self.md_splitter.split_text(content)

        # Metadados essenciais e limpos
        for doc in docs:
            doc.metadata["source"] = path_obj.name
            doc.metadata["vault"] = self.vault_name
            doc.metadata["hash"] = file_hash

        return docs, file_hash