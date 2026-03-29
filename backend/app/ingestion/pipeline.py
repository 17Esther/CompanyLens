"""Main ingestion pipeline orchestrator.

Runs all ingestion steps in sequence, logging each step to pipeline_logs
for observability.
"""

import logging
import time
from datetime import datetime

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.reports import PipelineLog
from app.ingestion.market_data import fetch_market_data
from app.ingestion.sec_edgar import fetch_sec_financials
from app.ingestion.google_kpis import load_google_kpis
from app.ingestion.google_financials import load_google_financials
from app.ingestion.web_scraper import fetch_web_content
from app.ai.rag import chunk_and_index

logger = logging.getLogger(__name__)


def _log_step(db: Session, ticker: str, run_id: str, step_order: int,
              step_name: str, status: str, started: datetime,
              output_summary: str = "", error: str = ""):
    completed = datetime.utcnow()
    duration = (completed - started).total_seconds()

    log = PipelineLog(
        company_ticker=ticker,
        run_id=run_id,
        step_name=step_name,
        step_order=step_order,
        status=status,
        started_at=started,
        completed_at=completed,
        duration_seconds=round(duration, 2),
        output_summary=output_summary[:2000],
        error_message=error[:2000] if error else None,
    )
    db.add(log)
    db.commit()


def run_full_pipeline(ticker: str, run_id: str, db: Session | None = None):
    """Execute the full data ingestion pipeline for a company."""
    own_session = db is None
    if own_session:
        db = SessionLocal()

    ticker = ticker.upper()
    logger.info(f"=== Starting ingestion pipeline for {ticker} (run_id={run_id}) ===")

    steps = [
        ("fetch_market_data", lambda: fetch_market_data(ticker, db)),
        ("fetch_sec_financials", lambda: fetch_sec_financials(ticker, db)),
        ("load_curated_financials", lambda: load_google_financials(ticker, db)),
        ("load_kpis", lambda: load_google_kpis(ticker, db)),
        ("fetch_web_content", lambda: fetch_web_content(ticker, db)),
        ("chunk_documents", lambda: chunk_and_index(ticker, db)),
    ]

    for i, (step_name, step_fn) in enumerate(steps, 1):
        started = datetime.utcnow()
        try:
            logger.info(f"Step {i}/{len(steps)}: {step_name}")
            result = step_fn()
            _log_step(db, ticker, run_id, i, step_name, "completed", started,
                      output_summary=str(result))
            logger.info(f"Step {i} completed: {result}")
        except Exception as e:
            logger.error(f"Step {i} failed: {e}", exc_info=True)
            _log_step(db, ticker, run_id, i, step_name, "failed", started,
                      error=str(e))

    logger.info(f"=== Pipeline complete for {ticker} (run_id={run_id}) ===")

    if own_session:
        db.close()

    return {"ticker": ticker, "run_id": run_id, "status": "completed"}


if __name__ == "__main__":
    import argparse
    logging.basicConfig(level=logging.INFO)

    parser = argparse.ArgumentParser()
    parser.add_argument("--ticker", default="GOOGL")
    args = parser.parse_args()

    run_full_pipeline(args.ticker, "cli-run")
