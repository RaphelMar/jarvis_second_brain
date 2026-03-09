"""Ollama health check utilities."""

import httpx

from src.config.settings import EMBEDDING_MODEL, LLM_MODEL
from src.core.logger import logger


class OllamaHealthError(Exception):
    """Raised when Ollama is unreachable or required models are missing."""


def check_ollama_health(base_url: str = "http://localhost:11434") -> None:
    """Verify that Ollama is running and the required models are available.

    Raises
    ------
    OllamaHealthError
        If the Ollama server is unreachable or any required model is not pulled.
    """
    required_models = {LLM_MODEL, EMBEDDING_MODEL}

    try:
        resp = httpx.get(f"{base_url}/api/tags", timeout=10)
        resp.raise_for_status()
    except (httpx.ConnectError, httpx.TimeoutException) as exc:
        raise OllamaHealthError("Ollama is not running. Start it with: ollama serve") from exc
    except httpx.HTTPStatusError as exc:
        raise OllamaHealthError(
            f"Ollama returned an unexpected status: {exc.response.status_code}"
        ) from exc

    available = {m["name"] for m in resp.json().get("models", [])}
    # Ollama may return names with or without ":latest" tag
    available_base = {name.split(":")[0] for name in available}
    available_full = available | available_base

    missing = []
    for model in required_models:
        base_name = model.split(":")[0]
        if model not in available_full and base_name not in available_full:
            missing.append(model)

    if missing:
        cmds = " && ".join(f"ollama pull {m}" for m in sorted(missing))
        raise OllamaHealthError(
            f"Missing required models: {', '.join(sorted(missing))}. Pull them with: {cmds}"
        )

    logger.info("Ollama health check passed — all models available.")
