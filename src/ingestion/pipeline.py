import os
from pathlib import Path

from src.config.settings import DB_PATH, REGISTRY_PATH, VAULT_PATH
from src.core.logger import logger
from src.ingestion.processor import ObsidianProcessor
from src.database.vector_store import VectorDatabase

# Pastas estritas que compõem o nosso conhecimento filtrado
ALLOWED_FOLDERS = {"wiki/conceitos", "wiki/entidades", "wiki/fontes"}

def run_ingestion(vault_path: Path | str = VAULT_PATH) -> None:
    """
    Varre apenas os diretórios permitidos, processa as notas atômicas
    e sincroniza com o banco vetorial Chroma.
    """
    vault_path = Path(vault_path)
    if not vault_path.is_dir():
        logger.error(f"Vault path inválido ou não encontrado: {vault_path}")
        return

    # Passamos o nome do vault para o processador inferir nos metadados
    processor = ObsidianProcessor(vault_name=vault_path.name)
    db = VectorDatabase(str(DB_PATH), str(REGISTRY_PATH))

    logger.info("Iniciando pipeline de ingestão...")

    # ---------------------------------------------------------------------
    # 1. Ingestão e Atualização (Apenas pastas permitidas)
    # ---------------------------------------------------------------------
    for folder in ALLOWED_FOLDERS:
        target_dir = vault_path / folder
        
        if not target_dir.exists() or not target_dir.is_dir():
            logger.warning(f"Diretório ignorado (não encontrado): {target_dir}")
            continue
            
        logger.info(f"Escaneando diretório: {folder}")
        
        # O rglob atua como um gerador, evitando estourar a RAM com listas enormes
        for file_path in target_dir.rglob("*.md"):
            try:
                # Retorna a nota inteira como 1 documento, mais o hash
                documents, file_hash = processor.process_file(file_path)
            except Exception as exc:
                logger.warning(f"Falha ao ler {file_path.name}: {exc}")
                continue
            
            # Se a nota estava vazia (documents == []), pulamos
            if not documents:
                continue

            # Verifica o hash no banco (lookup O(1) no JSON registry)
            if not db.is_processed(str(file_path), file_hash):
                db.add_documents(str(file_path), documents, file_hash)
                logger.info(f"Indexado/Atualizado: {file_path.name}")
            else:
                logger.debug(f"Inalterado: {file_path.name}")

    # ---------------------------------------------------------------------
    # 2. Garbage Collection (Remoção de notas deletadas/movidas)
    # ---------------------------------------------------------------------
    # Transformamos chaves em lista para iterar com segurança enquanto modificamos o banco
    for registered_path in db.get_all_registered_files():
        if not os.path.exists(registered_path):
            try:
                db.delete_document(registered_path)
                logger.info(f"Removido do DB (arquivo não existe mais): {Path(registered_path).name}")
            except Exception as exc:
                logger.warning(f"Falha ao remover {registered_path}: {exc}")

    logger.info("Pipeline de Ingestão concluído com sucesso.")