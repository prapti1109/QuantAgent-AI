"""
QuantAgent AI — Agent 5: Financial RAG Agent
Retrieves historical context from ChromaDB knowledge base.
"""

import time
from datetime import datetime
from langchain_core.messages import AIMessage
from backend.core.state import AgentState
from backend.tools.rag_tools import get_rag_store
from loguru import logger


def rag_agent(state: AgentState) -> AgentState:
    """RAG Agent Node — semantic search over financial knowledge base."""
    start_time = time.time()
    ticker = state["ticker"]
    trading_style = state["trading_style"]
    logger.info(f"[RAG] Querying knowledge base for {ticker}")

    rag_store = get_rag_store()

    queries = [
        f"{ticker} risks opportunities analysis",
        f"{ticker} earnings revenue growth financial performance",
        f"{trading_style} trading strategy {ticker} sector",
    ]

    all_results = []
    seen_texts = set()
    for query in queries:
        results = rag_store.retrieve(query, k=3)
        for r in results:
            key = r["text"][:80]
            if key not in seen_texts:
                seen_texts.add(key)
                all_results.append(r)

    # Also search past analyses memory
    memory_results = rag_store.retrieve(
        f"{ticker} previous analysis recommendation",
        k=2,
        collection="past_analyses",
    )
    for r in memory_results:
        key = r["text"][:80]
        if key not in seen_texts:
            seen_texts.add(key)
            r["source"] = f"[Memory] {r['source']}"
            all_results.append(r)

    context_str = rag_store.format_context_for_llm(all_results[:6])
    sources = [{"source": r["source"], "score": r["score"]} for r in all_results[:6]]

    duration = round(time.time() - start_time, 2)
    doc_count = rag_store.docs_collection.count()
    memory_count = rag_store.memory_collection.count()

    logger.info(f"[RAG] Retrieved {len(all_results)} chunks in {duration}s | Docs={doc_count}, Memory={memory_count}")

    agent_log = list(state.get("agent_log", []))
    agent_log.append({
        "agent": "RAG Agent",
        "status": "completed",
        "timestamp": datetime.now().isoformat(),
        "duration_s": duration,
        "summary": f"{len(all_results)} chunks retrieved | KB: {doc_count} docs, {memory_count} memories",
    })

    return {
        **state,
        "rag_context": context_str,
        "rag_sources": sources,
        "messages": [*state.get("messages", []),
                     AIMessage(content=f"[RAG] Retrieved {len(all_results)} relevant knowledge chunks.")],
        "agent_log": agent_log,
    }
