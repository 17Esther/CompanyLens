import uuid
from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.reports import PipelineLog, PipelineLogSchema

router = APIRouter()


@router.post("/run/{ticker}")
async def run_pipeline(ticker: str, background_tasks: BackgroundTasks):
    from app.ingestion.pipeline import run_full_pipeline

    run_id = str(uuid.uuid4())[:8]
    background_tasks.add_task(run_full_pipeline, ticker.upper(), run_id, None)
    return {"status": "started", "run_id": run_id, "ticker": ticker.upper()}


@router.get("/status/{run_id}")
def get_pipeline_status(run_id: str, db: Session = Depends(get_db)):
    logs = db.query(PipelineLog).filter(PipelineLog.run_id == run_id).order_by(PipelineLog.step_order).all()
    return [PipelineLogSchema.model_validate(log) for log in logs]


@router.get("/logs/{ticker}")
def get_pipeline_logs(ticker: str, db: Session = Depends(get_db)):
    logs = (
        db.query(PipelineLog)
        .filter(PipelineLog.company_ticker == ticker.upper())
        .order_by(PipelineLog.id.desc())
        .limit(50)
        .all()
    )
    return [PipelineLogSchema.model_validate(log) for log in logs]
