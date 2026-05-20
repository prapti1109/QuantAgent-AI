"""
QuantAgent AI — FastAPI Main Application
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from loguru import logger

from backend.core.config import settings
from backend.routers import analysis, health


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info("=" * 60)
    logger.info("QuantAgent AI Backend Starting...")
    logger.info(f"Primary Model: {settings.primary_model}")
    logger.info(f"Ollama URL: {settings.ollama_base_url}")
    logger.info(f"ChromaDB: {settings.chroma_persist_dir}")
    logger.info("=" * 60)

    # Pre-warm the graph on startup
    try:
        from backend.graph.workflow import get_graph
        get_graph()
        logger.info("LangGraph workflow pre-compiled successfully")
    except Exception as e:
        logger.warning(f"Graph pre-compilation failed (non-fatal): {e}")

    yield

    logger.info("QuantAgent AI Backend shutting down...")


app = FastAPI(
    title="QuantAgent AI",
    description="Fully Local Autonomous Multi-Agent Trading Intelligence Platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS for Streamlit frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8501",
        "http://127.0.0.1:8501",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(health.router, prefix="/api", tags=["Health"])
app.include_router(analysis.router, prefix="/api", tags=["Analysis"])


@app.get("/", tags=["Root"])
async def root():
    return {
        "service": "QuantAgent AI",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "primary_model": settings.primary_model,
    }
