"""
QuantAgent AI — Analysis Router
Endpoints for triggering and streaming agent analysis.
"""

import uuid
import json
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import Optional
from loguru import logger

from backend.graph.workflow import run_analysis, stream_analysis
from backend.memory.sqlite_memory import SQLiteMemory
from backend.utils.report_builder import save_report, build_pdf_report

router = APIRouter()


class AnalysisRequest(BaseModel):
    ticker: str = Field(..., description="Stock ticker symbol", example="NVDA")
    trading_style: str = Field(default="swing", description="swing / momentum / value / growth")
    horizon: str = Field(default="1w", description="1d / 1w / 1m / 3m / 6m / 1y")
    session_id: Optional[str] = Field(default=None, description="Optional session ID for resuming")


class IngestRequest(BaseModel):
    text: str = Field(..., description="Text content to ingest")
    source: str = Field(..., description="Source label for the document")


@router.post("/analyze")
async def analyze(request: AnalysisRequest):
    """
    Run a full analysis pipeline. Returns complete results when all agents finish.
    Use /analyze/stream for live agent-by-agent updates.
    """
    session_id = request.session_id or str(uuid.uuid4())
    ticker = request.ticker.upper().strip()

    logger.info(f"[API] /analyze | ticker={ticker} | style={request.trading_style} | horizon={request.horizon}")

    try:
        final_state = await run_analysis(
            ticker=ticker,
            trading_style=request.trading_style,
            horizon=request.horizon,
            session_id=session_id,
        )

        # Save to SQLite memory
        try:
            mem = SQLiteMemory()
            mem.save_analysis(ticker, session_id, final_state)
        except Exception as e:
            logger.warning(f"[API] SQLite save failed: {e}")

        return {
            "session_id": session_id,
            "ticker": ticker,
            "status": "completed",
            "recommendation": final_state.get("recommendation"),
            "confidence": final_state.get("confidence"),
            "risk_level": final_state.get("risk_level"),
            "sentiment_score": final_state.get("sentiment_score"),
            "sentiment_label": final_state.get("sentiment_label"),
            "allocation_pct": final_state.get("allocation_pct"),
            "stop_loss_pct": final_state.get("stop_loss_pct"),
            "reflection_score": final_state.get("reflection_score"),
            "agent_log": final_state.get("agent_log", []),
            "final_report_md": final_state.get("final_report_md"),
            "final_report_json": final_state.get("final_report_json"),
            "debate_transcript": final_state.get("debate_transcript"),
            "technical_signals": final_state.get("technical_signals"),
            "market_data": {
                k: v for k, v in (final_state.get("market_data") or {}).items()
                if not k.startswith("_")  # Exclude internal OHLCV JSON
            },
            "error_log": final_state.get("error_log", []),
        }

    except Exception as e:
        logger.error(f"[API] Analysis failed for {ticker}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analyze/stream")
async def analyze_stream(request: AnalysisRequest):
    """
    Stream analysis results via Server-Sent Events.
    Each agent update is emitted as a separate SSE event.
    """
    session_id = request.session_id or str(uuid.uuid4())
    ticker = request.ticker.upper().strip()

    logger.info(f"[API] /analyze/stream | ticker={ticker}")

    async def event_generator():
        try:
            async for update in stream_analysis(
                ticker=ticker,
                trading_style=request.trading_style,
                horizon=request.horizon,
                session_id=session_id,
            ):
                data = json.dumps({**update, "session_id": session_id})
                yield f"data: {data}\n\n"

            yield f"data: {json.dumps({'node': '__done__', 'session_id': session_id})}\n\n"

        except Exception as e:
            logger.error(f"[API] Stream error for {ticker}: {e}")
            yield f"data: {json.dumps({'node': '__error__', 'error': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/analyze/history/{ticker}")
async def get_history(ticker: str, limit: int = 5):
    """Retrieve past analyses for a ticker from SQLite memory."""
    try:
        mem = SQLiteMemory()
        history = mem.get_analyses(ticker.upper(), limit=limit)
        return {"ticker": ticker.upper(), "count": len(history), "analyses": history}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/documents/ingest")
async def ingest_document(request: IngestRequest):
    """Ingest text into the RAG knowledge base."""
    try:
        from backend.tools.rag_tools import get_rag_store
        rag = get_rag_store()
        count = rag.ingest_text(request.text, source=request.source)
        return {"status": "ingested", "chunks": count, "source": request.source}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analyze/report/{session_id}/pdf")
async def download_pdf(session_id: str):
    """Generate and download PDF report for a session."""
    import os
    from fastapi.responses import FileResponse
    try:
        mem = SQLiteMemory()
        state = mem.get_analysis_by_session(session_id)
        if not state:
            raise HTTPException(status_code=404, detail="Session not found")

        pdf_path = f"/tmp/quantagent_{session_id[:8]}.pdf"
        build_pdf_report(state, pdf_path)
        if not os.path.exists(pdf_path):
            raise HTTPException(status_code=500, detail="PDF generation failed")
        return FileResponse(pdf_path, media_type="application/pdf",
                            filename=f"{state.get('ticker', 'report')}_{session_id[:8]}.pdf")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
