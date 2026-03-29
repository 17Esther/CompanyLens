"""Agentic tool-calling workflow using Gemini function calling.

The agent uses a ReAct-style loop:
1. System prompt describes the analysis task
2. Model calls tools to gather data (RAG search, financials, market data, etc.)
3. Each tool call is executed and logged to pipeline_logs
4. Results fed back to model
5. Model reasons about what else it needs
6. Repeat until model produces final memo text

All tool calls are observable via pipeline_logs.
"""

import json
import logging
import uuid
from datetime import datetime

import google.generativeai as genai
from sqlalchemy.orm import Session

from app.config import settings
from app.models.company import CompanyProfile
from app.models.financials import MarketData, SourceDocument
from app.models.scenarios import ScenarioAssumptions, ForecastOutput
from app.models.reports import GeneratedReport, PipelineLog
from app.analysis.historical import get_historical_summary
from app.analysis.forecast import compute_dcf
from app.ai.rag import search_chunks

logger = logging.getLogger(__name__)

MODEL_NAME = "gemini-2.5-flash"
MAX_AGENT_TURNS = 15

AGENT_SYSTEM_PROMPT = """You are a senior corporate finance analyst agent. Your task is to analyze {company_name} ({ticker}) and produce a comprehensive investor memo.

You MUST use the available tools to gather real data before writing. Do NOT make up numbers.

WORKFLOW:
1. Search documents to understand the company's business model and positioning
2. Get financial summary for historical performance data
3. Get segment KPIs if available
4. Get market data for current valuation context
5. Get DCF valuation results
6. Get forecast scenario outputs
7. Once you have enough data, write the final memo

OUTPUT FORMAT — your final response (after gathering data) must be a Markdown investor memo:

# {company_name} ({ticker}) — Investor Memo

## Executive Summary
Exactly 3 bullets: investment thesis + two supporting data points with citation tags.

## Company Overview & Positioning
3 key business points as bullets, then brief context if needed.

## Historical Financial Performance
Key metrics with trends. Cite [SEC] or [IR].

## Forecast Scenarios (Base / Upside / Downside)
Commentary on each scenario with specific numbers. Cite [Model].

## Strategic & Funding Advisory
Capital allocation, strategic recommendations, investor positioning.

## Key Risks & Considerations
Exactly 3 bullets — regulation, competition, macro. End each with a citation tag.

CITATION RULES:
- [SEC] — data from SEC EDGAR filings
- [IR] — investor relations / segment data
- [Website] — company website content
- [Market] — stock price / market cap
- [Model] — forecast model outputs
- [RAG] — retrieved document chunks

IMPORTANT: This is a student hackathon project. Outputs are for educational purposes only.
Do NOT output a Sources, Data Freshness, or Disclaimer section — those are appended automatically.
"""


def _build_tool_declarations():
    return genai.protos.Tool(
        function_declarations=[
            genai.protos.FunctionDeclaration(
                name="search_documents",
                description="Search through ingested company filings, web content, and IR documents using semantic search. Use this to find specific information about the company's business, strategy, or positioning.",
                parameters=genai.protos.Schema(
                    type=genai.protos.Type.OBJECT,
                    properties={
                        "query": genai.protos.Schema(
                            type=genai.protos.Type.STRING,
                            description="Natural language search query",
                        ),
                    },
                    required=["query"],
                ),
            ),
            genai.protos.FunctionDeclaration(
                name="get_financial_summary",
                description="Get a comprehensive summary of historical financial data including revenue, margins, growth rates, and cash flow metrics across all available years.",
                parameters=genai.protos.Schema(
                    type=genai.protos.Type.OBJECT,
                    properties={},
                ),
            ),
            genai.protos.FunctionDeclaration(
                name="get_segment_kpis",
                description="Get segment-level revenue breakdown (e.g. Search, YouTube, Cloud for Alphabet). Returns KPIs by year. May be empty for companies without curated segment data.",
                parameters=genai.protos.Schema(
                    type=genai.protos.Type.OBJECT,
                    properties={},
                ),
            ),
            genai.protos.FunctionDeclaration(
                name="get_market_data",
                description="Get the latest stock price, market capitalization, and trading volume.",
                parameters=genai.protos.Schema(
                    type=genai.protos.Type.OBJECT,
                    properties={},
                ),
            ),
            genai.protos.FunctionDeclaration(
                name="get_dcf_valuation",
                description="Compute and retrieve DCF valuations for each scenario case (Base, Upside, Downside). Includes WACC, terminal growth, PV of FCFs, and enterprise value.",
                parameters=genai.protos.Schema(
                    type=genai.protos.Type.OBJECT,
                    properties={},
                ),
            ),
            genai.protos.FunctionDeclaration(
                name="get_forecast_scenarios",
                description="Get the forecast model outputs showing projected revenue, margins, and FCF for each scenario case across forecast years, plus the underlying assumptions.",
                parameters=genai.protos.Schema(
                    type=genai.protos.Type.OBJECT,
                    properties={},
                ),
            ),
        ],
    )


def _dispatch_tool(name: str, args: dict, ticker: str, db: Session) -> dict:
    """Execute a tool call and return the result."""
    if name == "search_documents":
        query = args.get("query", "")
        results = search_chunks(query, ticker, db, top_k=5)
        if not results:
            return {"results": [], "message": "No relevant documents found."}
        return {"results": results}

    elif name == "get_financial_summary":
        summary = get_historical_summary(ticker, db)
        return {
            "financials": summary.get("financials", []),
            "latest": summary.get("latest_financials", {}),
            "avg_revenue_growth": summary.get("avg_revenue_growth"),
            "avg_cloud_growth": summary.get("avg_cloud_growth"),
            "years_available": summary.get("years_available", []),
        }

    elif name == "get_segment_kpis":
        summary = get_historical_summary(ticker, db)
        kpis = summary.get("kpis", [])
        if not kpis:
            return {"kpis": [], "message": "No segment KPI data available."}
        return {"kpis": kpis}

    elif name == "get_market_data":
        market = db.query(MarketData).filter(
            MarketData.company_ticker == ticker
        ).order_by(MarketData.date.desc()).first()
        if not market:
            return {"message": "No market data available."}
        return {
            "date": str(market.date),
            "close_price": market.close_price,
            "market_cap": market.market_cap,
            "volume": market.volume,
        }

    elif name == "get_dcf_valuation":
        dcf_results = compute_dcf(ticker, db)
        if not dcf_results:
            return {"message": "No DCF data available. Run the forecast first."}
        return {"dcf_valuations": dcf_results}

    elif name == "get_forecast_scenarios":
        forecasts = (
            db.query(ForecastOutput)
            .filter(ForecastOutput.company_ticker == ticker)
            .order_by(ForecastOutput.case_name, ForecastOutput.year)
            .all()
        )
        if not forecasts:
            return {"message": "No forecast data available. Run the forecast first."}

        assumptions = (
            db.query(ScenarioAssumptions)
            .filter(ScenarioAssumptions.company_ticker == ticker)
            .order_by(ScenarioAssumptions.case_name, ScenarioAssumptions.year)
            .all()
        )

        return {
            "forecasts": [
                {
                    "case": f.case_name, "year": f.year,
                    "total_revenue": f.total_revenue,
                    "search_revenue": f.search_revenue,
                    "youtube_revenue": f.youtube_revenue,
                    "cloud_revenue": f.cloud_revenue,
                    "other_revenue": f.other_revenue,
                    "operating_income": f.operating_income,
                    "operating_margin": f.operating_margin,
                    "free_cash_flow": f.free_cash_flow,
                    "implied_ev": f.implied_ev,
                }
                for f in forecasts
            ],
            "assumptions": [
                {
                    "case": a.case_name, "year": a.year,
                    "search_growth": a.search_growth_rate,
                    "youtube_growth": a.youtube_growth_rate,
                    "cloud_growth": a.cloud_growth_rate,
                    "other_growth": a.other_google_growth_rate,
                    "gross_margin": a.gross_margin,
                    "operating_margin": a.operating_margin,
                }
                for a in assumptions
            ],
        }

    return {"error": f"Unknown tool: {name}"}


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
        output_summary=output_summary[:2000] if output_summary else "",
        error_message=error[:2000] if error else None,
    )
    db.add(log)
    db.commit()


def _build_sources_footer(ticker: str, market_date: str, generation_ts: str) -> str:
    yahoo_url = f"https://finance.yahoo.com/quote/{ticker}/"
    return f"""

## Sources

| Tag | Source | Link |
|-----|--------|------|
| [SEC] | SEC EDGAR XBRL company facts | [data.sec.gov](https://data.sec.gov/) |
| [IR] | Investor Relations | Company IR page |
| [Website] | Official company website | Company website |
| [Market] | Yahoo Finance (via yfinance library) | [{ticker}]({yahoo_url}) |
| [RAG] | Retrieved document chunks | Internal document search |

## Data Freshness

- Market data as of: {market_date}
- Memo generated: {generation_ts}
- All figures in USD unless noted

## Disclaimer

This memo is generated for educational and analytical purposes as part of a hackathon project.
It does not constitute investment advice. All projections are scenario-based estimates, not predictions.
AI model: {MODEL_NAME} (agentic mode with tool calling).
"""


async def run_agent_memo(ticker: str, db: Session) -> dict:
    """Run the agentic tool-calling workflow to generate an investor memo."""
    run_id = f"agent-{str(uuid.uuid4())[:8]}"

    genai.configure(api_key=settings.gemini_api_key)

    profile = db.query(CompanyProfile).filter(CompanyProfile.ticker == ticker).first()
    if not profile:
        return {"error": f"No company profile found for {ticker}. Run the ingestion pipeline first."}

    company_name = profile.name or ticker

    tools = _build_tool_declarations()
    model = genai.GenerativeModel(MODEL_NAME, tools=[tools])

    system_prompt = AGENT_SYSTEM_PROMPT.format(
        company_name=company_name,
        ticker=ticker,
    )

    step_order = 0
    tool_trace = []
    turn = 0

    step_order += 1
    started = datetime.utcnow()
    _log_step(db, ticker, run_id, step_order, "agent_init", "completed", started,
              f"Initialized agent for {company_name} ({ticker})")

    try:
        chat = model.start_chat()
        response = chat.send_message(system_prompt)
    except Exception as e:
        _log_step(db, ticker, run_id, step_order + 1, "agent_start", "failed", started, error=str(e))
        return {"error": f"Failed to start agent: {e}"}

    for turn in range(MAX_AGENT_TURNS):
        function_calls = []
        for part in response.parts:
            if part.function_call and part.function_call.name:
                function_calls.append(part.function_call)

        if not function_calls:
            break

        response_parts = []
        for fc in function_calls:
            step_order += 1
            tool_name = fc.name
            tool_args = dict(fc.args) if fc.args else {}

            started = datetime.utcnow()
            try:
                result = _dispatch_tool(tool_name, tool_args, ticker, db)
                result_json = json.dumps(result, default=str)

                tool_trace.append({
                    "turn": turn + 1,
                    "tool": tool_name,
                    "args": tool_args,
                    "result_preview": result_json[:500],
                })

                _log_step(db, ticker, run_id, step_order,
                          f"agent_tool:{tool_name}", "completed", started,
                          f"Args: {json.dumps(tool_args)} | Result: {result_json[:300]}")

                response_parts.append(
                    genai.protos.Part(
                        function_response=genai.protos.FunctionResponse(
                            name=tool_name,
                            response={"result": result_json[:15000]},
                        )
                    )
                )
            except Exception as e:
                logger.error(f"Tool {tool_name} failed: {e}", exc_info=True)
                _log_step(db, ticker, run_id, step_order,
                          f"agent_tool:{tool_name}", "failed", started, error=str(e))

                response_parts.append(
                    genai.protos.Part(
                        function_response=genai.protos.FunctionResponse(
                            name=tool_name,
                            response={"error": str(e)},
                        )
                    )
                )

        try:
            response = chat.send_message(genai.protos.Content(parts=response_parts))
        except Exception as e:
            _log_step(db, ticker, run_id, step_order + 1,
                      "agent_continue", "failed", started, error=str(e))
            return {"error": f"Agent loop failed: {e}"}

    # Extract final memo text
    step_order += 1
    started = datetime.utcnow()

    memo_body = ""
    for part in response.parts:
        if part.text:
            memo_body += part.text

    if not memo_body:
        _log_step(db, ticker, run_id, step_order, "agent_finalize", "failed", started,
                  error="Agent produced no text output")
        return {"error": "Agent did not produce a memo."}

    lower = memo_body.lower()
    for label in ("\n## sources", "\n## data freshness", "\n## disclaimer"):
        p = lower.find(label)
        if p >= 0:
            memo_body = memo_body[:p].rstrip()
            lower = memo_body.lower()

    market = db.query(MarketData).filter(
        MarketData.company_ticker == ticker
    ).order_by(MarketData.date.desc()).first()

    market_date = market.date.isoformat() if market else "N/A"
    generation_ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

    memo = memo_body + _build_sources_footer(ticker, market_date, generation_ts)

    _log_step(db, ticker, run_id, step_order, "agent_finalize", "completed", started,
              f"Generated memo: {len(memo)} chars, {len(tool_trace)} tool calls across {turn + 1} turns")

    citations = [
        {"tag": "SEC", "label": "SEC XBRL company facts", "url": "https://data.sec.gov/"},
        {"tag": "IR", "label": "Investor Relations", "url": profile.ir_url or ""},
        {"tag": "Website", "label": "Official company website", "url": profile.website or ""},
        {"tag": "Market", "label": "Yahoo Finance (via yfinance)", "url": f"https://finance.yahoo.com/quote/{ticker}/"},
        {"tag": "RAG", "label": "Retrieved document chunks", "url": ""},
    ]

    report = GeneratedReport(
        company_ticker=ticker,
        report_type="memo",
        title=f"{company_name} — Investor Memo (Agentic)",
        content_md=memo,
        citations_json=json.dumps(citations),
        model_used=f"{MODEL_NAME} (agentic)",
        pipeline_log_json=json.dumps({
            "run_id": run_id,
            "mode": "agentic",
            "tool_calls": len(tool_trace),
            "turns": turn + 1,
            "trace": tool_trace,
        }),
    )
    db.add(report)
    db.commit()

    return {
        "report_id": report.id,
        "run_id": run_id,
        "title": report.title,
        "content_md": memo,
        "citations": citations,
        "model_used": f"{MODEL_NAME} (agentic)",
        "tool_trace": tool_trace,
    }
