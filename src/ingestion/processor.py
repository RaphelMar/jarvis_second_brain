import hashlib
from pathlib import Path
from langchain_core.documents import Document
from src.core.logger import logger

class ObsidianProcessor:
    def __init__(self, vault_name: str = "InteligenciaArtificial"):
        """
        Inicializa o processador focado em eficiência.
        Nenhum modelo de embedding é carregado aqui. Zero consumo de VRAM/RAM.
        """
        self.vault_name = vault_name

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

        # Metadados essenciais e limpos
        metadata = {
            "source": path_obj.name,
            "vault": self.vault_name,
            "hash": file_hash,
        }

        # Tratando a nota inteira como um contexto atômico
        doc = Document(page_content=content, metadata=metadata)

        return [doc], file_hash