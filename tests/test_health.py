"""Tests for Ollama health check.

Mocks heavy third-party dependencies so tests run without the full venv.
"""

from __future__ import annotations

import sys
from unittest.mock import MagicMock, patch

import httpx
import pytest

# ---------------------------------------------------------------------------
# Mock heavy third-party modules before importing the module under test
# ---------------------------------------------------------------------------
_MOCKED_MODULES = [
    "dotenv",
    "langchain_ollama",
]

for mod_name in _MOCKED_MODULES:
    if mod_name not in sys.modules:
        sys.modules[mod_name] = MagicMock()

dotenv_mock = MagicMock()
dotenv_mock.load_dotenv = lambda **kwargs: None
sys.modules["dotenv"] = dotenv_mock

from src.core.health import OllamaHealthError, check_ollama_health  # noqa: E402


class TestOllamaHealthCheck:
    """Tests for the check_ollama_health function."""

    @patch("src.core.health.httpx.get")
    def test_passes_when_all_models_available(self, mock_get: MagicMock) -> None:
        mock_get.return_value.status_code = 200
        mock_get.return_value.raise_for_status = lambda: None
        mock_get.return_value.json.return_value = {
            "models": [
                {"name": "llama3.1:8b"},
                {"name": "embeddinggemma:300m"},
            ]
        }
        check_ollama_health()

    @patch("src.core.health.httpx.get")
    def test_raises_when_ollama_unreachable(self, mock_get: MagicMock) -> None:
        mock_get.side_effect = httpx.ConnectError("Connection refused")
        with pytest.raises(OllamaHealthError, match="not running"):
            check_ollama_health()

    @patch("src.core.health.httpx.get")
    def test_raises_when_models_missing(self, mock_get: MagicMock) -> None:
        mock_get.return_value.status_code = 200
        mock_get.return_value.raise_for_status = lambda: None
        mock_get.return_value.json.return_value = {"models": [{"name": "llama3.1:8b"}]}
        with pytest.raises(OllamaHealthError, match="Missing required models"):
            check_ollama_health()
