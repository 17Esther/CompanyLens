"""Process and validate historical financial data."""

import logging
from typing import Optional

import pandas as pd
from sqlalchemy.orm import Session

from app.models.financials import HistoricalFinancials, HistoricalKPIs

logger = logging.getLogger(__name__)


def get_historical_summary(ticker: str, db: Session) -> dict:
    """Build a summary of all historical data for the forecast model and AI."""
    financials = (
        db.query(HistoricalFinancials)
        .filter(
            HistoricalFinancials.company_ticker == ticker,
            HistoricalFinancials.period_type == "annual",
        )
        .order_by(HistoricalFinancials.period)
        .all()
    )

    kpis = (
        db.query(HistoricalKPIs)
        .filter(
            HistoricalKPIs.company_ticker == ticker,
            HistoricalKPIs.period_type == "annual",
        )
        .order_by(HistoricalKPIs.period)
        .all()
    )

    fin_df = pd.DataFrame([{
        "period": f.period,
        "revenue": f.revenue,
        "gross_profit": f.gross_profit,
        "gross_margin": f.gross_margin,
        "operating_income": f.operating_income,
        "operating_margin": f.operating_margin,
        "net_income": f.net_income,
        "free_cash_flow": f.free_cash_flow,
        "rd_expense": f.rd_expense,
    } for f in financials])

    kpi_df = pd.DataFrame([{
        "period": k.period,
        "search_revenue": k.search_revenue,
        "youtube_revenue": k.youtube_revenue,
        "cloud_revenue": k.cloud_revenue,
        "subscriptions_platforms_devices_revenue": k.subscriptions_platforms_devices_revenue,
        "other_bets_revenue": k.other_bets_revenue,
        "tac": k.tac,
        "cloud_operating_income": k.cloud_operating_income,
    } for k in kpis])

    latest_fin = fin_df.iloc[-1].to_dict() if len(fin_df) > 0 else {}
    latest_kpi = kpi_df.iloc[-1].to_dict() if len(kpi_df) > 0 else {}

    revenue_growth_rates = []
    if len(fin_df) > 1:
        for i in range(1, len(fin_df)):
            prev = fin_df.iloc[i - 1]["revenue"]
            curr = fin_df.iloc[i]["revenue"]
            if prev and curr and prev > 0:
                revenue_growth_rates.append(round((curr - prev) / prev, 4))

    cloud_growth_rates = []
    if len(kpi_df) > 1:
        for i in range(1, len(kpi_df)):
            prev = kpi_df.iloc[i - 1]["cloud_revenue"]
            curr = kpi_df.iloc[i]["cloud_revenue"]
            if prev and curr and prev > 0:
                cloud_growth_rates.append(round((curr - prev) / prev, 4))

    return {
        "financials": fin_df.to_dict("records") if len(fin_df) > 0 else [],
        "kpis": kpi_df.to_dict("records") if len(kpi_df) > 0 else [],
        "latest_financials": latest_fin,
        "latest_kpis": latest_kpi,
        "revenue_growth_rates": revenue_growth_rates,
        "avg_revenue_growth": round(sum(revenue_growth_rates) / len(revenue_growth_rates), 4) if revenue_growth_rates else None,
        "cloud_growth_rates": cloud_growth_rates,
        "avg_cloud_growth": round(sum(cloud_growth_rates) / len(cloud_growth_rates), 4) if cloud_growth_rates else None,
        "years_available": list(fin_df["period"]) if len(fin_df) > 0 else [],
    }
