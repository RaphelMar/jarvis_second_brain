"""Tests for VectorDatabase - registry management logic.

Mocks all heavy third-party dependencies so tests run without the full venv.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

# ---------------------------------------------------------------------------
# Mock heavy third-party modules before importing the module under test
# ---------------------------------------------------------------------------
_MOCKED_MODULES = [
    "dotenv",
    "langchain_core",
    "langchain_core.documents",
    "langchain_chroma",
    "langchain_ollama",
]

for mod_name in _MOCKED_MODULES:
    if mod_name not in sys.modules:
        sys.modules[mod_name] = MagicMock()

# Make dotenv.load_dotenv a no-op
dotenv_mock = MagicMock()
dotenv_mock.load_dotenv = lambda **kwargs: None
sys.modules["dotenv"] = dotenv_mock

from src.database.vector_store import VectorDatabase  # noqa: E402


@patch("src.database.vector_store.get_embeddings")
@patch("src.database.vector_store.Chroma")
class TestVectorDatabaseRegistry:
    """Tests for registry load/save and hash-based deduplication."""

    def test_loads_empty_registry(
        self, mock_chroma: MagicMock, mock_emb: MagicMock, tmp_path: Path
    ) -> None:
        registry_file = tmp_path / "registry.json"
        db = VectorDatabase(str(tmp_path / "db"), str(registry_file))
        assert db.registry == {}

    def test_loads_existing_registry(
        self, mock_chroma: MagicMock, mock_emb: MagicMock, tmp_path: Path
    ) -> None:
        registry_file = tmp_path / "registry.json"
        registry_file.write_text(json.dumps({"/path/note.md": "hash123"}), encoding="utf-8")
        db = VectorDatabase(str(tmp_path / "db"), str(registry_file))
        assert db.registry == {"/path/note.md": "hash123"}

    def test_is_processed_true_for_same_hash(
        self, mock_chroma: MagicMock, mock_emb: MagicMock, tmp_path: Path
    ) -> None:
        registry_file = tmp_path / "registry.json"
        registry_file.write_text(json.dumps({"/path/note.md": "hash123"}), encoding="utf-8")
        db = VectorDatabase(str(tmp_path / "db"), str(registry_file))
        assert db.is_processed("/path/note.md", "hash123") is True

    def test_is_processed_false_for_different_hash(
        self, mock_chroma: MagicMock, mock_emb: MagicMock, tmp_path: Path
    ) -> None:
        registry_file = tmp_path / "registry.json"
        registry_file.write_text(json.dumps({"/path/note.md": "hash123"}), encoding="utf-8")
        db = VectorDatabase(str(tmp_path / "db"), str(registry_file))
        assert db.is_processed("/path/note.md", "newhash") is False

    def test_is_processed_false_for_unknown_file(
        self, mock_chroma: MagicMock, mock_emb: MagicMock, tmp_path: Path
    ) -> None:
        registry_file = tmp_path / "registry.json"
        registry_file.write_text("{}", encoding="utf-8")
        db = VectorDatabase(str(tmp_path / "db"), str(registry_file))
        assert db.is_processed("/unknown/file.md", "anyhash") is False

    def test_get_all_registered_files(
        self, mock_chroma: MagicMock, mock_emb: MagicMock, tmp_path: Path
    ) -> None:
        registry_file = tmp_path / "registry.json"
        registry_file.write_text(json.dumps({"/a.md": "h1", "/b.md": "h2"}), encoding="utf-8")
        db = VectorDatabase(str(tmp_path / "db"), str(registry_file))
        assert sorted(db.get_all_registered_files()) == ["/a.md", "/b.md"]

    def test_save_registry_persists_changes(
        self, mock_chroma: MagicMock, mock_emb: MagicMock, tmp_path: Path
    ) -> None:
        registry_file = tmp_path / "registry.json"
        registry_file.write_text("{}", encoding="utf-8")
        db = VectorDatabase(str(tmp_path / "db"), str(registry_file))
        db.registry["/new.md"] = "newhash"
        db._save_registry()
        loaded = json.loads(registry_file.read_text(encoding="utf-8"))
        assert loaded == {"/new.md": "newhash"}

    def test_delete_document_removes_from_registry(
        self, mock_chroma: MagicMock, mock_emb: MagicMock, tmp_path: Path
    ) -> None:
        registry_file = tmp_path / "registry.json"
        registry_file.write_text(json.dumps({"/note.md": "hash"}), encoding="utf-8")
        db = VectorDatabase(str(tmp_path / "db"), str(registry_file))
        db.delete_document("/note.md")
        assert "/note.md" not in db.registry
        loaded = json.loads(registry_file.read_text(encoding="utf-8"))
        assert "/note.md" not in loaded
