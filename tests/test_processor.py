"""Tests for ObsidianProcessor - hash calculation and YAML extraction.

These tests mock heavy dependencies (langchain, yaml) so they can run
without the full project virtualenv.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock

# ---------------------------------------------------------------------------
# Mock heavy third-party modules before importing the module under test.
# Note: yaml is NOT mocked because _extract_yaml tests need real parsing.
# ---------------------------------------------------------------------------
_MOCKED_MODULES = [
    "langchain_core",
    "langchain_core.documents",
    "langchain_experimental",
    "langchain_experimental.text_splitter",
    "langchain_ollama",
    "langchain_chroma",
]

for mod_name in _MOCKED_MODULES:
    if mod_name not in sys.modules:
        sys.modules[mod_name] = MagicMock()

# Make dotenv.load_dotenv a no-op so settings.py loads cleanly
dotenv_mock = MagicMock()
dotenv_mock.load_dotenv = lambda **kwargs: None
sys.modules["dotenv"] = dotenv_mock

# Now we can safely import
from src.ingestion.processor import ObsidianProcessor  # noqa: E402


class TestCalculateHash:
    """Tests for the static calculate_hash method."""

    def test_hash_deterministic(self, tmp_path: Path) -> None:
        f = tmp_path / "test.md"
        f.write_text("hello world", encoding="utf-8")
        h1 = ObsidianProcessor.calculate_hash(str(f))
        h2 = ObsidianProcessor.calculate_hash(str(f))
        assert h1 == h2

    def test_hash_changes_with_content(self, tmp_path: Path) -> None:
        f = tmp_path / "test.md"
        f.write_text("version 1", encoding="utf-8")
        h1 = ObsidianProcessor.calculate_hash(str(f))
        f.write_text("version 2", encoding="utf-8")
        h2 = ObsidianProcessor.calculate_hash(str(f))
        assert h1 != h2

    def test_hash_is_sha256_hex(self, tmp_path: Path) -> None:
        f = tmp_path / "test.md"
        f.write_text("content", encoding="utf-8")
        h = ObsidianProcessor.calculate_hash(str(f))
        assert len(h) == 64
        assert all(c in "0123456789abcdef" for c in h)


class TestExtractYaml:
    """Tests for the static _extract_yaml method."""

    def test_extracts_frontmatter(self) -> None:
        text = "---\ntitle: My Note\ntags: [a, b]\n---\n\nBody content here."
        meta, body = ObsidianProcessor._extract_yaml(text)
        assert meta["title"] == "My Note"
        assert meta["tags"] == ["a", "b"]
        assert "Body content here." in body

    def test_no_frontmatter(self) -> None:
        text = "# Just a heading\n\nSome text."
        meta, body = ObsidianProcessor._extract_yaml(text)
        assert meta == {}
        assert body == text

    def test_malformed_yaml_graceful(self) -> None:
        text = "---\n: invalid: yaml: [unclosed\n---\n\nBody."
        meta, _body = ObsidianProcessor._extract_yaml(text)
        assert isinstance(meta, dict)
