"""
QuantAgent AI — SQLite Memory Store
Persists analysis history and reflection logs for long-term agent memory.
"""

import json
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Optional
from loguru import logger
from backend.core.config import settings


class SQLiteMemory:
    """SQLite-backed persistent memory for analyses and reflections."""

    def __init__(self, db_path: str | None = None):
        self.db_path = db_path or settings.sqlite_db_path
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Create tables if they don't exist."""
        with self._get_conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS analyses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT UNIQUE NOT NULL,
                    ticker TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    trading_style TEXT,
                    horizon TEXT,
                    recommendation TEXT,
                    confidence TEXT,
                    risk_level TEXT,
                    risk_score REAL,
                    sentiment_score REAL,
                    sentiment_label TEXT,
                    allocation_pct REAL,
                    stop_loss_pct REAL,
                    reflection_score REAL,
                    report_md TEXT,
                    report_json TEXT
                );

                CREATE TABLE IF NOT EXISTS reflections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    ticker TEXT NOT NULL,
                    iteration INTEGER,
                    reflection_score REAL,
                    notes TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_analyses_ticker ON analyses(ticker);
                CREATE INDEX IF NOT EXISTS idx_analyses_created ON analyses(created_at);
            """)
        logger.debug(f"[SQLite] Database initialized: {self.db_path}")

    def save_analysis(self, ticker: str, session_id: str, state: dict):
        """Persist a completed analysis state to SQLite."""
        try:
            with self._get_conn() as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO analyses
                    (session_id, ticker, created_at, trading_style, horizon,
                     recommendation, confidence, risk_level, risk_score,
                     sentiment_score, sentiment_label, allocation_pct,
                     stop_loss_pct, reflection_score, report_md, report_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    session_id,
                    ticker.upper(),
                    datetime.now().isoformat(),
                    state.get("trading_style"),
                    state.get("horizon"),
                    state.get("recommendation"),
                    state.get("confidence"),
                    state.get("risk_level"),
                    state.get("risk_score"),
                    state.get("sentiment_score"),
                    state.get("sentiment_label"),
                    state.get("allocation_pct"),
                    state.get("stop_loss_pct"),
                    state.get("reflection_score"),
                    state.get("final_report_md"),
                    json.dumps(state.get("final_report_json") or {}),
                ))

                # Save reflection record
                if state.get("reflection_score"):
                    conn.execute("""
                        INSERT INTO reflections
                        (session_id, ticker, iteration, reflection_score, notes, created_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        session_id,
                        ticker.upper(),
                        state.get("iteration_count", 1),
                        state.get("reflection_score"),
                        state.get("reflection_notes"),
                        datetime.now().isoformat(),
                    ))

            logger.info(f"[SQLite] Saved analysis for {ticker} | session={session_id[:8]}")
        except Exception as e:
            logger.error(f"[SQLite] Save error: {e}")

    def get_analyses(self, ticker: str, limit: int = 5) -> list[dict]:
        """Get recent analyses for a ticker."""
        try:
            with self._get_conn() as conn:
                rows = conn.execute("""
                    SELECT session_id, ticker, created_at, trading_style, horizon,
                           recommendation, confidence, risk_level, sentiment_score,
                           sentiment_label, allocation_pct, reflection_score
                    FROM analyses
                    WHERE ticker = ?
                    ORDER BY created_at DESC
                    LIMIT ?
                """, (ticker.upper(), limit)).fetchall()
                return [dict(r) for r in rows]
        except Exception as e:
            logger.error(f"[SQLite] Get analyses error: {e}")
            return []

    def get_analysis_by_session(self, session_id: str) -> Optional[dict]:
        """Get a full analysis state by session ID."""
        try:
            with self._get_conn() as conn:
                row = conn.execute(
                    "SELECT * FROM analyses WHERE session_id = ?", (session_id,)
                ).fetchone()
                if row:
                    result = dict(row)
                    if result.get("report_json"):
                        result["final_report_json"] = json.loads(result["report_json"])
                    return result
                return None
        except Exception as e:
            logger.error(f"[SQLite] Get by session error: {e}")
            return None

    def get_all_tickers(self) -> list[str]:
        """Get list of all analyzed tickers."""
        try:
            with self._get_conn() as conn:
                rows = conn.execute(
                    "SELECT DISTINCT ticker FROM analyses ORDER BY ticker"
                ).fetchall()
                return [r["ticker"] for r in rows]
        except Exception as e:
            logger.error(f"[SQLite] Get tickers error: {e}")
            return []

    def get_recent_analyses(self, limit: int = 10) -> list[dict]:
        """Get most recent analyses across all tickers."""
        try:
            with self._get_conn() as conn:
                rows = conn.execute("""
                    SELECT session_id, ticker, created_at, recommendation,
                           confidence, risk_level, reflection_score
                    FROM analyses
                    ORDER BY created_at DESC
                    LIMIT ?
                """, (limit,)).fetchall()
                return [dict(r) for r in rows]
        except Exception as e:
            logger.error(f"[SQLite] Get recent error: {e}")
            return []
