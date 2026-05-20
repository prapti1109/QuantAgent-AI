"""
QuantAgent AI — Application Configuration
Uses pydantic-settings for environment-aware config management.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache
from pathlib import Path


class Settings(BaseSettings):
    # --- Ollama ---
    ollama_base_url: str = Field(default="http://localhost:11434", env="OLLAMA_BASE_URL")
    primary_model: str = Field(default="llama3.1:8b", env="PRIMARY_MODEL")
    fast_model: str = Field(default="mistral", env="FAST_MODEL")
    coding_model: str = Field(default="deepseek-coder", env="CODING_MODEL")

    # --- Vector DB ---
    chroma_persist_dir: str = Field(default="./data/chroma_db", env="CHROMA_PERSIST_DIR")

    # --- SQLite ---
    sqlite_db_path: str = Field(default="./data/sqlite/quantagent.db", env="SQLITE_DB_PATH")

    # --- Server ---
    fastapi_host: str = Field(default="0.0.0.0", env="FASTAPI_HOST")
    fastapi_port: int = Field(default=8000, env="FASTAPI_PORT")

    # --- RAG ---
    embedding_model: str = Field(default="BAAI/bge-small-en-v1.5", env="EMBEDDING_MODEL")
    rag_chunk_size: int = Field(default=512, env="RAG_CHUNK_SIZE")
    rag_chunk_overlap: int = Field(default=64, env="RAG_CHUNK_OVERLAP")
    rag_top_k: int = Field(default=5, env="RAG_TOP_K")

    # --- Agent Settings ---
    max_reflection_loops: int = Field(default=2, env="MAX_REFLECTION_LOOPS")
    agent_temperature: float = Field(default=0.3, env="AGENT_TEMPERATURE")
    fast_temperature: float = Field(default=0.1, env="FAST_TEMPERATURE")

    # --- Directories ---
    documents_dir: str = Field(default="./data/documents", env="DOCUMENTS_DIR")
    reports_dir: str = Field(default="./data/reports", env="REPORTS_DIR")

    # --- Logging ---
    log_level: str = Field(default="INFO", env="LOG_LEVEL")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

    def ensure_dirs(self):
        """Create all required data directories."""
        for d in [
            self.chroma_persist_dir,
            str(Path(self.sqlite_db_path).parent),
            self.documents_dir,
            self.reports_dir,
        ]:
            Path(d).mkdir(parents=True, exist_ok=True)


@lru_cache()
def get_settings() -> Settings:
    """Cached settings singleton."""
    s = Settings()
    s.ensure_dirs()
    return s


settings = get_settings()
