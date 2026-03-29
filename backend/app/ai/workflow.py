"""Multi-step AI workflow for generating investor memo with observable steps.

Pipeline:
1. Gather context (company profile, financials, KPIs, scenarios, web content)
2. Generate positioning summary (structured JSON output)
3. Generate financial analysis
4. Generate scenario commentary
5. Generate advisory recommendations
6. Compile final memo
7. Store report with citations and pipeline log
"""

import json
import logging
import time
from datetime import datetime
from typing import Optional

import google.generativeai as genai
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.models.company import CompanyProfile
from app.models.financials import HistoricalFinancials, HistoricalKPIs, MarketData, SourceDocument
from app.models.scenarios import ScenarioAssumptions, ForecastOutput
from app.models.reports import GeneratedReport, PipelineLog
from app.analysis.historical import get_historical_summary
from app.ai.prompts import (
    POSITIONING_PROMPT,
    FINANCIAL_ANALYSIS_PROMPT,
    SCENARIO_COMMENTARY_PROMPT,
    ADVISORY_PROMPT,
    MEMO_PROMPT,
)

logger = logging.getLogger(__name__)

MODEL_NAME = "gemini-2.5-flash"


class RevenueStream(BaseModel):
    name: str
    description: str


class PositioningAnalysis(BaseModel):
    """Structured output schema for the positioning step."""
    business_model: str
    competitive_moat: str
    revenue_streams: list[RevenueStream]
    geographic_presence: str
    strategic_direction: str
    key_risks: list[str]


def _init_gemini():
    genai.configure(api_key=settings.gemini_api_key)
    return genai.GenerativeModel(MODEL_NAME)


def _log_ai_step(db: Session, ticker: str, run_id: str, step_order: int,
                 step_name: str, status: str, started: datetime,
                 output_summary: str = "", error: str = ""):
    completed = datetime.utcnow()
    duration = (completed - started).total_seconds()
    log = PipelineLog(
        company_ticker=ticker,
        run_id=run_id,
        step_name=f"ai_{step_name}",
        step_order=step_order,
        status=status,
        started_at=started,
        completed_at=completed,
        duration_seconds=round(duration, 2),
        output_summary=output_summary[:2000] if output_summary else "",
        error_message=error[:2000] if error else None,
    )
    db.add(log)
    db.commit()


def _call_gemini(model, prompt: str) -> str:
    response = model.generate_content(prompt)
    return response.text


def _call_gemini_structured(model, prompt: str, schema: type[BaseModel]) -> BaseModel:
    """Call Gemini with JSON structured output and parse into a Pydantic model."""
    response = model.generate_content(
        prompt,
        generation_config=genai.GenerationConfig(
            response_mime_type="application/json",
            response_schema=schema,
        ),
    )
    parsed = schema.model_validate_json(response.text)
    return parsed


def _format_positioning_markdown(analysis: PositioningAnalysis) -> str:
    """Convert structured positioning data into readable Markdown for the memo."""
    lines = []
    lines.append(f"**Business Model:** {analysis.business_model}")
    lines.append("")
    lines.append(f"**Competitive Moat:** {analysis.competitive_moat}")
    lines.append("")
    lines.append("**Revenue Streams:**")
    for stream in analysis.revenue_streams:
        lines.append(f"- **{stream.name}:** {stream.description}")
    lines.append("")
    lines.append(f"**Geographic Presence:** {analysis.geographic_presence}")
    lines.append("")
    lines.append(f"**Strategic Direction:** {analysis.strategic_direction}")
    lines.append("")
    if analysis.key_risks:
        lines.append("**Key Risks:**")
        for risk in analysis.key_risks:
            lines.append(f"- {risk}")
    return "\n".join(lines)


def _build_canonical_citations(ticker: str) -> list[dict]:
    """Four deduplicated canonical source entries for citations_json."""
    return [
        {"tag": "SEC", "label": "SEC XBRL company facts", "url": "https://data.sec.gov/"},
        {"tag": "IR", "label": "Alphabet Investor Relations", "url": "https://abc.xyz/investor/"},
        {"tag": "Website", "label": "About Google / official website", "url": "https://about.google/"},
        {
            "tag": "Market",
            "label": "Yahoo Finance (via yfinance)",
            "url": f"https://finance.yahoo.com/quote/{ticker}/",
        },
    ]


def _build_sources_footer(ticker: str, market_date: str, generation_ts: str, model_name: str) -> str:
    """Deterministic Sources + Data Freshness + Disclaimer block appended in code."""
    yahoo_url = f"https://finance.yahoo.com/quote/{ticker}/"
    return f"""

## Sources

| Tag | Source | Link |
|-----|--------|------|
| [SEC] | SEC EDGAR XBRL company facts | [data.sec.gov](https://data.sec.gov/) |
| [IR] | Alphabet Investor Relations | [abc.xyz/investor](https://abc.xyz/investor/) |
| [Website] | About Google / official website | [about.google](https://about.google/) |
| [Market] | Yahoo Finance (via yfinance library) | [{ticker}]({yahoo_url}) |

> **Note on [Market] data:** Price and market-cap figures are end-of-day aggregates
> retrieved via the open-source **yfinance** library from **Yahoo Finance**.
> Yahoo Finance is a third-party aggregator — verify material figures against
> exchange or issuer filings.

## Data Freshness

- Market data as of: {market_date}
- Memo generated: {generation_ts}
- All figures in USD unless noted

## Disclaimer

This memo is generated for educational and analytical purposes as part of a hackathon project.
It does not constitute investment advice. All projections are scenario-based estimates, not predictions.
AI model: {model_name}.
"""


def _strip_model_footer(memo_body: str) -> str:
    """Truncate from first model-echoed Sources/Data Freshness/Disclaimer heading."""
    text = memo_body.strip()
    lower = text.lower()
    cut: int | None = None
    for label in ("\n## sources", "\n## data freshness", "\n## disclaimer"):
        p = lower.find(label)
        if p >= 0:
            cut = p if cut is None else min(cut, p)
    if cut is not None:
        text = text[:cut].rstrip()
    return text


async def generate_full_report(ticker: str, db: Session) -> dict:
    """Run the full AI memo generation workflow."""
    import uuid
    run_id = f"ai-{str(uuid.uuid4())[:8]}"

    model = _init_gemini()

    profile = db.query(CompanyProfile).filter(CompanyProfile.ticker == ticker).first()
    if not profile:
        return {"error": f"No company profile found for {ticker}. Run the ingestion pipeline first."}

    company_name = profile.name or ticker

    # Step 1: Gather context
    started = datetime.utcnow()
    try:
        historical = get_historical_summary(ticker, db)

        web_docs = (
            db.query(SourceDocument)
            .filter(SourceDocument.company_ticker == ticker)
            .all()
        )
        web_content = "\n\n---\n\n".join([
            f"[Source: {d.doc_type} — {d.source_url}]\n{(d.raw_text or '')[:3000]}"
            for d in web_docs
        ])

        scenarios = (
            db.query(ForecastOutput)
            .filter(ForecastOutput.company_ticker == ticker)
            .order_by(ForecastOutput.case_name, ForecastOutput.year)
            .all()
        )
        scenario_data = "\n".join([
            f"{s.case_name} {s.year}: Rev=${s.total_revenue:,.0f} "
            f"Search=${s.search_revenue:,.0f} YouTube=${s.youtube_revenue:,.0f} "
            f"Cloud=${s.cloud_revenue:,.0f} Other=${s.other_revenue:,.0f} "
            f"OI=${s.operating_income:,.0f} FCF=${s.free_cash_flow:,.0f}"
            for s in scenarios
        ]) if scenarios else "No forecast data available yet."

        assumptions = (
            db.query(ScenarioAssumptions)
            .filter(ScenarioAssumptions.company_ticker == ticker)
            .order_by(ScenarioAssumptions.case_name, ScenarioAssumptions.year)
            .all()
        )
        assumptions_text = "\n".join([
            f"{a.case_name} {a.year}: SearchGrowth={a.search_growth_rate:.0%} "
            f"YouTubeGrowth={a.youtube_growth_rate:.0%} CloudGrowth={a.cloud_growth_rate:.0%} "
            f"OtherGrowth={a.other_google_growth_rate:.0%} "
            f"GM={a.gross_margin:.0%} OM={a.operating_margin:.0%}"
            for a in assumptions
        ]) if assumptions else ""

        market = db.query(MarketData).filter(
            MarketData.company_ticker == ticker
        ).order_by(MarketData.date.desc()).first()

        market_context = ""
        if market:
            market_context = f"Latest price: ${market.close_price:.2f}, Market cap: ${market.market_cap:,.0f}" if market.market_cap else f"Latest price: ${market.close_price:.2f}"

        company_info = (
            f"Name: {profile.name}\n"
            f"Ticker: {profile.ticker}\n"
            f"Sector: {profile.sector}\n"
            f"Industry: {profile.industry}\n"
            f"HQ: {profile.hq_location}\n"
            f"Employees: {profile.employees}\n"
            f"Description: {profile.description}\n"
        )

        _log_ai_step(db, ticker, run_id, 1, "gather_context", "completed", started,
                     f"Gathered {len(web_docs)} docs, {len(historical.get('financials', []))} financial periods")
    except Exception as e:
        _log_ai_step(db, ticker, run_id, 1, "gather_context", "failed", started, error=str(e))
        return {"error": f"Failed to gather context: {e}"}

    # Step 2: Positioning (structured JSON output → Markdown)
    started = datetime.utcnow()
    try:
        positioning_data = _call_gemini_structured(
            model,
            POSITIONING_PROMPT.format(
                company_name=company_name, ticker=ticker,
                company_info=company_info, web_content=web_content[:8000],
            ),
            PositioningAnalysis,
        )
        positioning = _format_positioning_markdown(positioning_data)
        _log_ai_step(db, ticker, run_id, 2, "positioning", "completed", started,
                     f"Structured output: {len(positioning_data.revenue_streams)} streams, "
                     f"{len(positioning_data.key_risks)} risks identified")
    except Exception as e:
        positioning = profile.positioning_summary or "Positioning analysis unavailable."
        _log_ai_step(db, ticker, run_id, 2, "positioning", "failed", started, error=str(e))

    # Step 3: Financial Analysis
    started = datetime.utcnow()
    try:
        financial_analysis = _call_gemini(model, FINANCIAL_ANALYSIS_PROMPT.format(
            company_name=company_name, ticker=ticker,
            financials_data=json.dumps(historical.get("financials", []), indent=2, default=str),
            kpis_data=json.dumps(historical.get("kpis", []), indent=2, default=str),
        ))
        _log_ai_step(db, ticker, run_id, 3, "financial_analysis", "completed", started,
                     f"Generated {len(financial_analysis)} chars")
    except Exception as e:
        financial_analysis = "Financial analysis unavailable."
        _log_ai_step(db, ticker, run_id, 3, "financial_analysis", "failed", started, error=str(e))

    # Step 4: Scenario Commentary
    started = datetime.utcnow()
    try:
        full_scenario_text = f"Assumptions:\n{assumptions_text}\n\nForecast Outputs:\n{scenario_data}"
        historical_context = json.dumps({
            "avg_revenue_growth": historical.get("avg_revenue_growth"),
            "avg_cloud_growth": historical.get("avg_cloud_growth"),
            "latest_financials": historical.get("latest_financials"),
        }, indent=2, default=str)

        scenario_commentary = _call_gemini(model, SCENARIO_COMMENTARY_PROMPT.format(
            company_name=company_name, ticker=ticker,
            scenario_data=full_scenario_text,
            historical_context=historical_context,
        ))
        _log_ai_step(db, ticker, run_id, 4, "scenario_commentary", "completed", started,
                     f"Generated {len(scenario_commentary)} chars")
    except Exception as e:
        scenario_commentary = "Scenario commentary unavailable."
        _log_ai_step(db, ticker, run_id, 4, "scenario_commentary", "failed", started, error=str(e))

    # Step 5: Advisory
    started = datetime.utcnow()
    try:
        advisory = _call_gemini(model, ADVISORY_PROMPT.format(
            company_name=company_name, ticker=ticker,
            positioning=positioning[:3000],
            financial_analysis=financial_analysis[:3000],
            scenario_commentary=scenario_commentary[:3000],
            market_context=market_context,
        ))
        _log_ai_step(db, ticker, run_id, 5, "advisory", "completed", started,
                     f"Generated {len(advisory)} chars")
    except Exception as e:
        advisory = "Advisory recommendations unavailable."
        _log_ai_step(db, ticker, run_id, 5, "advisory", "failed", started, error=str(e))

    # Metadata for footer
    generation_ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    market_date = market.date.isoformat() if market else "N/A"

    # Step 6: Compile final memo (model writes body; footer appended in code)
    started = datetime.utcnow()
    try:
        memo_body = _call_gemini(model, MEMO_PROMPT.format(
            company_name=company_name, ticker=ticker,
            positioning=positioning,
            financial_analysis=financial_analysis,
            scenario_commentary=scenario_commentary,
            advisory=advisory,
        ))
        memo = _strip_model_footer(memo_body) + _build_sources_footer(
            ticker, market_date, generation_ts, MODEL_NAME
        )
        _log_ai_step(db, ticker, run_id, 6, "compile_memo", "completed", started,
                     f"Generated memo: {len(memo)} chars")
    except Exception as e:
        memo_body = (
            f"# {company_name} — Investor Memo\n\n"
            f"## Positioning\n{positioning}\n\n"
            f"## Financial Analysis\n{financial_analysis}\n\n"
            f"## Scenarios\n{scenario_commentary}\n\n"
            f"## Advisory\n{advisory}"
        )
        memo = memo_body + _build_sources_footer(ticker, market_date, generation_ts, MODEL_NAME)
        _log_ai_step(db, ticker, run_id, 6, "compile_memo", "failed", started, error=str(e))

    citations = _build_canonical_citations(ticker)

    report = GeneratedReport(
        company_ticker=ticker,
        report_type="memo",
        title=f"{company_name} — Investor Memo",
        content_md=memo,
        citations_json=json.dumps(citations),
        model_used=MODEL_NAME,
        pipeline_log_json=json.dumps({"run_id": run_id}),
    )
    db.add(report)
    db.commit()

    return {
        "report_id": report.id,
        "run_id": run_id,
        "title": report.title,
        "content_md": memo,
        "citations": citations,
        "model_used": MODEL_NAME,
    }


if __name__ == "__main__":
    import argparse
    import asyncio
    from app.database import SessionLocal

    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description="Generate investor memo via AI workflow")
    parser.add_argument("--ticker", default="GOOGL")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        result = asyncio.run(generate_full_report(args.ticker, db))
        if "error" in result:
            print(f"Error: {result['error']}")
        else:
            print(f"Report generated: {result['title']}")
            print(f"Run ID: {result['run_id']}")
            print(f"Length: {len(result['content_md'])} chars")
    finally:
        db.close()
