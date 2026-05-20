"""
QuantAgent AI — RAG Tools
ChromaDB-backed vector store for semantic retrieval of financial documents.
"""

import os
from pathlib import Path
from typing import Optional
from loguru import logger

import chromadb
from chromadb.config import Settings as ChromaSettings
try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from backend.core.config import settings


class RAGStore:
    """Singleton ChromaDB RAG store with HuggingFace embeddings."""

    _instance: Optional["RAGStore"] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        logger.info("[RAG] Initializing ChromaDB RAG store...")
        persist_dir = settings.chroma_persist_dir
        Path(persist_dir).mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(
            path=persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False),
        )

        # Collections
        self.docs_collection = self.client.get_or_create_collection(
            name="financial_documents",
            metadata={"hnsw:space": "cosine"},
        )
        self.memory_collection = self.client.get_or_create_collection(
            name="past_analyses",
            metadata={"hnsw:space": "cosine"},
        )

        # Embeddings (local, no API needed)
        logger.info(f"[RAG] Loading embedding model: {settings.embedding_model}")
        self.embeddings = HuggingFaceEmbeddings(
            model_name=settings.embedding_model,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )

        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.rag_chunk_size,
            chunk_overlap=settings.rag_chunk_overlap,
        )

        self._initialized = True
        logger.info(f"[RAG] Store ready. Docs: {self.docs_collection.count()}, Memory: {self.memory_collection.count()}")

    def ingest_text(self, text: str, source: str, metadata: dict | None = None) -> int:
        """Chunk, embed, and store a raw text string."""
        chunks = self.splitter.split_text(text)
        if not chunks:
            return 0

        embeddings = self.embeddings.embed_documents(chunks)
        ids = [f"{source}_{i}" for i in range(len(chunks))]
        metas = [{**(metadata or {}), "source": source, "chunk": i} for i in range(len(chunks))]

        self.docs_collection.upsert(
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metas,
        )
        logger.info(f"[RAG] Ingested {len(chunks)} chunks from '{source}'")
        return len(chunks)

    def ingest_file(self, file_path: str) -> int:
        """Ingest a text or PDF file into the vector store."""
        path = Path(file_path)
        if not path.exists():
            logger.error(f"[RAG] File not found: {file_path}")
            return 0

        if path.suffix.lower() == ".pdf":
            try:
                from langchain_community.document_loaders import PyPDFLoader
                loader = PyPDFLoader(str(path))
                pages = loader.load()
                text = "\n".join(p.page_content for p in pages)
            except Exception as e:
                logger.error(f"[RAG] PDF load error: {e}")
                return 0
        else:
            text = path.read_text(encoding="utf-8", errors="ignore")

        return self.ingest_text(text, source=path.stem, metadata={"file": str(path)})

    def retrieve(self, query: str, k: int | None = None, collection: str = "financial_documents") -> list[dict]:
        """Semantic search. Returns list of {text, source, score}."""
        top_k = k or settings.rag_top_k
        coll = self.docs_collection if collection == "financial_documents" else self.memory_collection

        if coll.count() == 0:
            logger.warning("[RAG] Collection is empty — no documents ingested.")
            return []

        query_embedding = self.embeddings.embed_query(query)
        results = coll.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, coll.count()),
            include=["documents", "metadatas", "distances"],
        )

        output = []
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            output.append({
                "text": doc,
                "source": meta.get("source", "Unknown"),
                "score": round(1 - dist, 3),  # cosine similarity
                "metadata": meta,
            })

        return output

    def store_analysis_memory(self, ticker: str, session_id: str, report_md: str) -> None:
        """Store completed analysis in long-term memory collection."""
        chunks = self.splitter.split_text(report_md)
        if not chunks:
            return
        embeddings = self.embeddings.embed_documents(chunks)
        ids = [f"analysis_{session_id}_{i}" for i in range(len(chunks))]
        metas = [{"ticker": ticker, "session_id": session_id, "chunk": i} for i in range(len(chunks))]
        self.memory_collection.upsert(ids=ids, documents=chunks, embeddings=embeddings, metadatas=metas)
        logger.info(f"[RAG] Stored analysis memory for {ticker} ({len(chunks)} chunks)")

    def format_context_for_llm(self, results: list[dict]) -> str:
        """Convert retrieval results to a formatted context string for LLM prompts."""
        if not results:
            return "No relevant historical context found in knowledge base."
        lines = ["Retrieved Financial Knowledge Base Context:\n"]
        for i, r in enumerate(results, 1):
            lines.append(f"[Source: {r['source']} | Relevance: {r['score']:.2f}]")
            lines.append(r["text"])
            lines.append("")
        return "\n".join(lines)


def get_rag_store() -> RAGStore:
    """Get or create the RAGStore singleton."""
    return RAGStore()
