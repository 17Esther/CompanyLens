import markdown as md
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.reports import GeneratedReport, GeneratedReportSchema

router = APIRouter()

PDF_HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
  @media print {{ @page {{ margin: 1in; }} }}
  body {{ font-family: 'Helvetica Neue', Arial, sans-serif; line-height: 1.6;
         color: #1a1a1a; max-width: 800px; margin: 0 auto; padding: 40px 20px; }}
  h1 {{ font-size: 24px; border-bottom: 2px solid #10b981; padding-bottom: 8px; }}
  h2 {{ font-size: 18px; color: #333; margin-top: 32px; }}
  h3 {{ font-size: 15px; color: #555; }}
  table {{ border-collapse: collapse; width: 100%; margin: 16px 0; font-size: 13px; }}
  th, td {{ border: 1px solid #ddd; padding: 6px 10px; text-align: left; }}
  th {{ background: #f5f5f5; font-weight: 600; }}
  strong {{ color: #111; }}
  .meta {{ color: #888; font-size: 12px; margin-bottom: 24px; }}
  .disclaimer {{ background: #f9f9f9; border-left: 3px solid #10b981;
                 padding: 12px 16px; margin-top: 32px; font-size: 13px; color: #666; }}
</style>
</head>
<body>
<div class="meta">Model: {model} &middot; Generated: {date}</div>
{content}
<script>window.onload = function() {{ window.print(); }}</script>
</body>
</html>"""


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


@router.get("/{ticker}/pdf")
def get_report_pdf(ticker: str, db: Session = Depends(get_db)):
    """Return a print-ready HTML page of the latest memo. Opens print dialog automatically."""
    report = (
        db.query(GeneratedReport)
        .filter(
            GeneratedReport.company_ticker == ticker.upper(),
            GeneratedReport.report_type == "memo",
        )
        .order_by(GeneratedReport.generated_at.desc())
        .first()
    )
    if not report:
        raise HTTPException(status_code=404, detail=f"No memo found for {ticker}")

    html_content = md.markdown(
        report.content_md or "",
        extensions=["tables", "fenced_code"],
    )
    date_str = report.generated_at.strftime("%Y-%m-%d %H:%M") if report.generated_at else "N/A"

    page = PDF_HTML_TEMPLATE.format(
        title=report.title or f"{ticker} Investor Memo",
        model=report.model_used or "N/A",
        date=date_str,
        content=html_content,
    )
    return HTMLResponse(content=page)


@router.post("/{ticker}/generate")
async def generate_report(ticker: str, db: Session = Depends(get_db)):
    from app.ai.workflow import generate_full_report
    result = await generate_full_report(ticker.upper(), db)
    return result


@router.post("/{ticker}/generate-agentic")
async def generate_agentic_report(ticker: str, db: Session = Depends(get_db)):
    from app.ai.agent import run_agent_memo
    result = await run_agent_memo(ticker.upper(), db)
    return result


@router.post("/{ticker}/evaluate")
async def evaluate_latest_report(ticker: str, db: Session = Depends(get_db)):
    from app.ai.evaluation import evaluate_memo
    report = (
        db.query(GeneratedReport)
        .filter(
            GeneratedReport.company_ticker == ticker.upper(),
            GeneratedReport.report_type == "memo",
        )
        .order_by(GeneratedReport.generated_at.desc())
        .first()
    )
    if not report:
        raise HTTPException(status_code=404, detail=f"No memo found for {ticker}")
    return evaluate_memo(report.id, db)


@router.get("/{ticker}/excel-model")
def download_excel_model(ticker: str, db: Session = Depends(get_db)):
    """Download a multi-sheet Excel financial model workbook."""
    from app.exports.excel_model import generate_excel_model
    buf = generate_excel_model(ticker.upper(), db)
    filename = f"{ticker.upper()}_financial_model.xlsx"
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{ticker}/one-pager")
def get_one_pager(ticker: str, db: Session = Depends(get_db)):
    """Return a print-ready corporate one-pager HTML summary."""
    from app.exports.one_pager import generate_one_pager_html
    html = generate_one_pager_html(ticker.upper(), db)
    return HTMLResponse(content=html)
