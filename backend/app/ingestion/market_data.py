"""Fetch market data from yfinance for a given ticker."""

import logging
from datetime import datetime

import pandas as pd
import yfinance as yf
from sqlalchemy.orm import Session

from app.models.financials import MarketData
from app.models.company import CompanyProfile

logger = logging.getLogger(__name__)


def fetch_market_data(ticker: str, db: Session, period: str = "5y") -> dict:
    """Fetch stock price history and company info from yfinance."""
    logger.info(f"Fetching market data for {ticker}")

    stock = yf.Ticker(ticker)
    info = stock.info or {}
    hist = stock.history(period=period)

    db.query(MarketData).filter(MarketData.company_ticker == ticker).delete()

    records_added = 0
    for date_idx, row in hist.iterrows():
        dt = date_idx.date() if hasattr(date_idx, "date") else date_idx
        md = MarketData(
            company_ticker=ticker,
            date=dt,
            close_price=round(float(row["Close"]), 2),
            volume=float(row["Volume"]),
            market_cap=info.get("marketCap"),
        )
        db.add(md)
        records_added += 1

    profile = db.query(CompanyProfile).filter(CompanyProfile.ticker == ticker).first()
    if not profile:
        profile = CompanyProfile(
            ticker=ticker,
            name=info.get("longName", info.get("shortName", ticker)),
            sector=info.get("sector"),
            industry=info.get("industry"),
            description=info.get("longBusinessSummary"),
            hq_location=f"{info.get('city', '')}, {info.get('country', '')}".strip(", "),
            website=info.get("website"),
            ceo=info.get("companyOfficers", [{}])[0].get("name") if info.get("companyOfficers") else None,
            employees=info.get("fullTimeEmployees"),
        )
        db.add(profile)
    else:
        profile.description = info.get("longBusinessSummary", profile.description)
        profile.employees = info.get("fullTimeEmployees", profile.employees)
        profile.sector = info.get("sector", profile.sector)
        profile.industry = info.get("industry", profile.industry)

    db.commit()
    logger.info(f"Stored {records_added} market data records for {ticker}")

    return {
        "records_added": records_added,
        "latest_price": round(float(hist["Close"].iloc[-1]), 2) if len(hist) > 0 else None,
        "market_cap": info.get("marketCap"),
        "source": "yfinance",
    }
