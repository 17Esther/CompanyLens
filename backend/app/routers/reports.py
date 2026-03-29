from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.reports import GeneratedReport, GeneratedReportSchema

router = APIRouter()


@router.get("/{ticker}")
def get_reports(ticker: str, db: Session = Depends(get_db)):
    rows = (
        db.query(GeneratedReport)
        .filter(GeneratedReport.company_ticker == ticker.upper())
        .order_by(GeneratedReport.generated_at.desc())
        .all()
    )
    return [GeneratedReportSchema.model_validate(r) for r in rows]


@router.get("/{ticker}/latest")
def get_latest_report(ticker: str, report_type: str = "memo", db: Session = Depends(get_db)):
    report = (
        db.query(GeneratedReport)
        .filter(
            GeneratedReport.company_ticker == ticker.upper(),
            GeneratedReport.report_type == report_type,
        )
        .order_by(GeneratedReport.generated_at.desc())
        .first()
    )
    if not report:
        raise HTTPException(status_code=404, detail=f"No {report_type} report found for {ticker}")
    return GeneratedReportSchema.model_validate(report)


@router.post("/{ticker}/generate")
async def generate_report(ticker: str, db: Session = Depends(get_db)):
    from app.ai.workflow import generate_full_report
    result = await generate_full_report(ticker.upper(), db)
    return result
