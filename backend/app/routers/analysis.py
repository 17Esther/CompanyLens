from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.financials import (
    HistoricalFinancials, HistoricalFinancialsSchema,
    HistoricalKPIs, HistoricalKPIsSchema,
    MarketData, MarketDataSchema,
)
from app.models.scenarios import (
    ScenarioAssumptions, ScenarioAssumptionsSchema,
    ForecastOutput, ForecastOutputSchema,
)

router = APIRouter()


@router.get("/financials/{ticker}")
def get_financials(ticker: str, period_type: str = "annual", db: Session = Depends(get_db)):
    rows = (
        db.query(HistoricalFinancials)
        .filter(
            HistoricalFinancials.company_ticker == ticker.upper(),
            HistoricalFinancials.period_type == period_type,
        )
        .order_by(HistoricalFinancials.period)
        .all()
    )
    return [HistoricalFinancialsSchema.model_validate(r) for r in rows]


@router.get("/kpis/{ticker}")
def get_kpis(ticker: str, period_type: str = "annual", db: Session = Depends(get_db)):
    rows = (
        db.query(HistoricalKPIs)
        .filter(
            HistoricalKPIs.company_ticker == ticker.upper(),
            HistoricalKPIs.period_type == period_type,
        )
        .order_by(HistoricalKPIs.period)
        .all()
    )
    return [HistoricalKPIsSchema.model_validate(r) for r in rows]


@router.get("/market/{ticker}")
def get_market_data(ticker: str, db: Session = Depends(get_db)):
    rows = (
        db.query(MarketData)
        .filter(MarketData.company_ticker == ticker.upper())
        .order_by(MarketData.date)
        .all()
    )
    return [MarketDataSchema.model_validate(r) for r in rows]


@router.get("/scenarios/{ticker}")
def get_scenarios(ticker: str, db: Session = Depends(get_db)):
    from app.analysis.forecast import compute_dcf

    assumptions = (
        db.query(ScenarioAssumptions)
        .filter(ScenarioAssumptions.company_ticker == ticker.upper())
        .order_by(ScenarioAssumptions.case_name, ScenarioAssumptions.year)
        .all()
    )
    forecasts = (
        db.query(ForecastOutput)
        .filter(ForecastOutput.company_ticker == ticker.upper())
        .order_by(ForecastOutput.case_name, ForecastOutput.year)
        .all()
    )
    dcf = compute_dcf(ticker.upper(), db)
    return {
        "assumptions": [ScenarioAssumptionsSchema.model_validate(a) for a in assumptions],
        "forecasts": [ForecastOutputSchema.model_validate(f) for f in forecasts],
        "dcf": dcf,
    }


@router.post("/scenarios/{ticker}/run")
def run_forecast(ticker: str, assumptions: list[ScenarioAssumptionsSchema] | None = None, db: Session = Depends(get_db)):
    from app.analysis.forecast import build_forecast

    result = build_forecast(ticker.upper(), db, custom_assumptions=assumptions)
    return result


@router.put("/scenarios/{ticker}/assumptions")
def update_assumptions(ticker: str, assumptions: list[ScenarioAssumptionsSchema], db: Session = Depends(get_db)):
    db.query(ScenarioAssumptions).filter(ScenarioAssumptions.company_ticker == ticker.upper()).delete()
    for a in assumptions:
        row = ScenarioAssumptions(**a.model_dump(exclude={"id"}))
        row.company_ticker = ticker.upper()
        db.add(row)
    db.commit()

    from app.analysis.forecast import build_forecast
    result = build_forecast(ticker.upper(), db)
    return result
