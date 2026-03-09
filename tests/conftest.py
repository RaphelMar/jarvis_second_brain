"""Shared test fixtures."""

from __future__ import annotations

import json
from pathlib import Path

import pytest


@pytest.fixture
def tmp_vault(tmp_path: Path) -> Path:
    """Create a temporary Obsidian vault with sample markdown files."""
    note = tmp_path / "sample_note.md"
    note.write_text(
        "---\ntitle: Test Note\ntags: [python, testing]\n---\n\n"
        "# Test Note\n\nThis is a sample note for testing the ingestion pipeline.\n"
        "It contains multiple paragraphs to allow semantic chunking.\n\n"
        "## Section Two\n\nAnother section with different content about machine learning.\n",
        encoding="utf-8",
    )
    return tmp_path


@pytest.fixture
def tmp_registry(tmp_path: Path) -> Path:
    """Create a temporary registry JSON file."""
    registry_file = tmp_path / "registry.json"
    registry_file.write_text("{}", encoding="utf-8")
    return registry_file


@pytest.fixture
def sample_registry(tmp_path: Path) -> Path:
    """Create a registry with pre-existing entries."""
    registry_file = tmp_path / "registry.json"
    registry_file.write_text(
        json.dumps({"/fake/path/note.md": "abc123hash"}),
        encoding="utf-8",
    )
    return registry_file
