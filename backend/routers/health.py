"""
QuantAgent AI — Health Router
"""

from fastapi import APIRouter
from backend.utils.llm_factory import check_ollama_connection
from backend.tools.rag_tools import get_rag_store
from backend.core.config import settings

router = APIRouter()


@router.get("/health")
async def health_check():
    """Full system health check."""
    ollama_status = check_ollama_connection()

    try:
        rag = get_rag_store()
        rag_status = {
            "connected": True,
            "docs_count": rag.docs_collection.count(),
            "memory_count": rag.memory_collection.count(),
        }
    except Exception as e:
        rag_status = {"connected": False, "error": str(e)}

    return {
        "status": "healthy" if ollama_status["connected"] else "degraded",
        "ollama": ollama_status,
        "rag": rag_status,
        "config": {
            "primary_model": settings.primary_model,
            "fast_model": settings.fast_model,
            "embedding_model": settings.embedding_model,
        },
    }


@router.get("/health/simple")
async def simple_health():
    return {"status": "ok", "service": "QuantAgent AI"}
