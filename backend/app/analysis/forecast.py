"""3-case financial forecast model for Alphabet (Google).

Builds Base, Upside, and Downside scenarios using segment-level revenue:
- Google Search & other advertising
- YouTube advertising
- Google Cloud
- Other Google (Subscriptions, Platforms & Devices)
- Gross margin and operating margin
- CapEx intensity and tax rate

Forecasts 3 years forward from the latest available data.
"""

import logging
from typing import Optional

from sqlalchemy.orm import Session

from app.models.financials import HistoricalFinancials, HistoricalKPIs
from app.models.scenarios import ScenarioAssumptions, ScenarioAssumptionsSchema, ForecastOutput
from app.analysis.historical import get_historical_summary

logger = logging.getLogger(__name__)

FORECAST_YEARS = 3

DEFAULT_ASSUMPTIONS = {
    "base": {
        "search_growth_rate": 0.08,
        "youtube_growth_rate": 0.12,
        "cloud_growth_rate": 0.25,
        "other_google_growth_rate": 0.08,
        "gross_margin": 0.57,
        "operating_margin": 0.30,
        "capex_pct_revenue": 0.10,
        "tax_rate": 0.15,
    },
    "upside": {
        "search_growth_rate": 0.12,
        "youtube_growth_rate": 0.18,
        "cloud_growth_rate": 0.35,
        "other_google_growth_rate": 0.12,
        "gross_margin": 0.59,
        "operating_margin": 0.34,
        "capex_pct_revenue": 0.09,
        "tax_rate": 0.14,
    },
    "downside": {
        "search_growth_rate": 0.03,
        "youtube_growth_rate": 0.05,
        "cloud_growth_rate": 0.15,
        "other_google_growth_rate": 0.03,
        "gross_margin": 0.54,
        "operating_margin": 0.24,
        "capex_pct_revenue": 0.12,
        "tax_rate": 0.17,
    },
}


def _seed_default_assumptions(ticker: str, db: Session, base_year: int):
    """Insert default scenario assumptions if none exist."""
    existing = db.query(ScenarioAssumptions).filter(
        ScenarioAssumptions.company_ticker == ticker
    ).count()

    if existing > 0:
        return

    for case_name, params in DEFAULT_ASSUMPTIONS.items():
        for offset in range(1, FORECAST_YEARS + 1):
            row = ScenarioAssumptions(
                company_ticker=ticker,
                case_name=case_name,
                year=base_year + offset,
                **params,
            )
            db.add(row)

    db.commit()
    logger.info(f"Seeded default assumptions for {ticker}")


def build_forecast(
    ticker: str,
    db: Session,
    custom_assumptions: list[ScenarioAssumptionsSchema] | None = None,
) -> dict:
    """Build 3-case forecast from historical data and assumptions."""
    summary = get_historical_summary(ticker, db)

    if not summary["latest_financials"] or not summary["latest_kpis"]:
        return {"error": "Insufficient historical data to build forecast"}

    latest_fin = summary["latest_financials"]
    latest_kpi = summary["latest_kpis"]
    base_year = int(latest_fin["period"])

    latest_search = latest_kpi.get("search_revenue", 0) or 0
    latest_youtube = latest_kpi.get("youtube_revenue", 0) or 0
    latest_cloud = latest_kpi.get("cloud_revenue", 0) or 0
    latest_subs_platforms = latest_kpi.get("subscriptions_platforms_devices_revenue", 0) or 0
    latest_other_bets = latest_kpi.get("other_bets_revenue", 0) or 0
    latest_other = latest_subs_platforms + latest_other_bets

    if custom_assumptions:
        db.query(ScenarioAssumptions).filter(
            ScenarioAssumptions.company_ticker == ticker
        ).delete()
        for a in custom_assumptions:
            row = ScenarioAssumptions(**a.model_dump(exclude={"id"}))
            row.company_ticker = ticker
            db.add(row)
        db.commit()
    else:
        _seed_default_assumptions(ticker, db, base_year)

    db.query(ForecastOutput).filter(ForecastOutput.company_ticker == ticker).delete()

    assumptions = (
        db.query(ScenarioAssumptions)
        .filter(ScenarioAssumptions.company_ticker == ticker)
        .order_by(ScenarioAssumptions.case_name, ScenarioAssumptions.year)
        .all()
    )

    cases = {}
    for a in assumptions:
        cases.setdefault(a.case_name, []).append(a)

    all_forecasts = []

    for case_name, case_assumptions in cases.items():
        prev_search = latest_search
        prev_youtube = latest_youtube
        prev_cloud = latest_cloud
        prev_other = latest_other

        for a in sorted(case_assumptions, key=lambda x: x.year):
            search_rev = prev_search * (1 + (a.search_growth_rate or 0))
            youtube_rev = prev_youtube * (1 + (a.youtube_growth_rate or 0))
            cloud_rev = prev_cloud * (1 + (a.cloud_growth_rate or 0))
            other_rev = prev_other * (1 + (a.other_google_growth_rate or 0))
            total_rev = search_rev + youtube_rev + cloud_rev + other_rev

            gp = total_rev * (a.gross_margin or 0.57)
            gm = a.gross_margin

            oi = total_rev * (a.operating_margin or 0.30)
            om = a.operating_margin

            capex = total_rev * (a.capex_pct_revenue or 0.10)
            tax = oi * (a.tax_rate or 0.15)
            fcf = oi - tax - capex

            ev_multiple = _get_ev_multiple(case_name)
            implied_ev = total_rev * ev_multiple

            forecast = ForecastOutput(
                company_ticker=ticker,
                case_name=case_name,
                year=a.year,
                search_revenue=round(search_rev, 0),
                youtube_revenue=round(youtube_rev, 0),
                cloud_revenue=round(cloud_rev, 0),
                other_revenue=round(other_rev, 0),
                total_revenue=round(total_rev, 0),
                gross_profit=round(gp, 0),
                gross_margin=round(gm, 4),
                operating_income=round(oi, 0),
                operating_margin=round(om, 4),
                free_cash_flow=round(fcf, 0),
                ev_revenue_multiple=ev_multiple,
                implied_ev=round(implied_ev, 0),
            )
            db.add(forecast)
            all_forecasts.append(forecast)

            prev_search = search_rev
            prev_youtube = youtube_rev
            prev_cloud = cloud_rev
            prev_other = other_rev

    db.commit()

    return {
        "ticker": ticker,
        "base_year": base_year,
        "forecast_years": FORECAST_YEARS,
        "cases": list(cases.keys()),
        "forecasts_generated": len(all_forecasts),
    }


def _get_ev_multiple(case_name: str) -> float:
    """EV/Revenue multiples by scenario case for a mega-cap tech company."""
    multiples = {
        "upside": 9.0,
        "base": 7.0,
        "downside": 5.0,
    }
    return multiples.get(case_name, 7.0)


DCF_PARAMS = {
    "base": {"wacc": 0.095, "terminal_growth": 0.03},
    "upside": {"wacc": 0.085, "terminal_growth": 0.035},
    "downside": {"wacc": 0.105, "terminal_growth": 0.02},
}


def compute_dcf(ticker: str, db: Session) -> list[dict]:
    """Compute DCF valuation per scenario case from stored forecast outputs.

    Uses WACC-discounted projected FCFs + Gordon Growth terminal value on the
    final year's FCF, then discounts all cash flows back to present value.
    """
    outputs = (
        db.query(ForecastOutput)
        .filter(ForecastOutput.company_ticker == ticker)
        .order_by(ForecastOutput.case_name, ForecastOutput.year)
        .all()
    )
    if not outputs:
        return []

    cases: dict[str, list[ForecastOutput]] = {}
    for o in outputs:
        cases.setdefault(o.case_name, []).append(o)

    results = []
    for case_name, rows in cases.items():
        params = DCF_PARAMS.get(case_name, DCF_PARAMS["base"])
        wacc = params["wacc"]
        g = params["terminal_growth"]

        sorted_rows = sorted(rows, key=lambda x: x.year)
        fcfs = [r.free_cash_flow or 0 for r in sorted_rows]
        years = [r.year for r in sorted_rows]

        pv_fcfs = []
        for i, fcf in enumerate(fcfs):
            discount_factor = (1 + wacc) ** (i + 1)
            pv_fcfs.append(fcf / discount_factor)

        terminal_fcf = fcfs[-1]
        terminal_value = terminal_fcf * (1 + g) / (wacc - g)
        pv_terminal = terminal_value / ((1 + wacc) ** len(fcfs))

        enterprise_value = sum(pv_fcfs) + pv_terminal

        results.append({
            "case_name": case_name,
            "wacc": wacc,
            "terminal_growth_rate": g,
            "projected_fcfs": {y: round(f, 0) for y, f in zip(years, fcfs)},
            "pv_fcfs": round(sum(pv_fcfs), 0),
            "terminal_value": round(terminal_value, 0),
            "pv_terminal_value": round(pv_terminal, 0),
            "dcf_enterprise_value": round(enterprise_value, 0),
        })

    return sorted(results, key=lambda x: x["dcf_enterprise_value"], reverse=True)


if __name__ == "__main__":
    import argparse
    from app.database import SessionLocal

    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser()
    parser.add_argument("--ticker", default="GOOGL")
    args = parser.parse_args()

    db = SessionLocal()
    result = build_forecast(args.ticker, db)
    print(result)
    db.close()
