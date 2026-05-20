"""
QuantAgent AI — LLM Factory
Provides cached ChatOllama instances for different agent roles.
"""

from functools import lru_cache
from langchain_ollama import ChatOllama
from backend.core.config import settings
from loguru import logger


def get_primary_llm(temperature: float | None = None) -> ChatOllama:
    """
    Primary reasoning model (llama3.1:8b).
    Used for: planning, synthesis, report generation, debate moderation.
    """
    return ChatOllama(
        model=settings.primary_model,
        base_url=settings.ollama_base_url,
        temperature=temperature if temperature is not None else settings.agent_temperature,
        num_predict=256,
        timeout=180,
    )


def get_fast_llm(temperature: float | None = None) -> ChatOllama:
    """
    Fast analyst model (mistral).
    Used for: sentiment scoring, quick summaries, structured extraction.
    """
    # Fall back to primary model if fast model not available
    import httpx
    try:
        resp = httpx.get(f"{settings.ollama_base_url}/api/tags", timeout=3)
        available = [m["name"] for m in resp.json().get("models", [])]
        model = settings.fast_model if any(settings.fast_model.split(":")[0] in m for m in available) else settings.primary_model
    except Exception:
        model = settings.primary_model
    return ChatOllama(
        model=model,
        base_url=settings.ollama_base_url,
        temperature=temperature if temperature is not None else settings.fast_temperature,
        num_predict=256,
        timeout=180,
    )


def get_coding_llm() -> ChatOllama:
    """
    Coding / data agent model (deepseek-coder).
    Used for: technical analysis code execution, formula verification.
    """
    return ChatOllama(
        model=settings.coding_model,
        base_url=settings.ollama_base_url,
        temperature=0.0,
        num_predict=256,
        timeout=60,
    )


def check_ollama_connection() -> dict:
    """Verify Ollama is reachable and models are available."""
    import httpx
    try:
        resp = httpx.get(f"{settings.ollama_base_url}/api/tags", timeout=5)
        models = [m["name"] for m in resp.json().get("models", [])]
        primary_ok = any(settings.primary_model.split(":")[0] in m for m in models)
        fast_ok = any(settings.fast_model.split(":")[0] in m for m in models)
        return {
            "connected": True,
            "models_available": models,
            "primary_model_ready": primary_ok,
            "fast_model_ready": fast_ok,
        }
    except Exception as e:
        logger.error(f"Ollama connection failed: {e}")
        return {
            "connected": False,
            "error": str(e),
            "models_available": [],
            "primary_model_ready": False,
            "fast_model_ready": False,
        }
