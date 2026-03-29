from datetime import datetime, date
from typing import Optional

from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, Date

from app.database import Base


class SourceDocument(Base):
    __tablename__ = "source_documents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company_ticker = Column(String(10), nullable=False, index=True)
    doc_type = Column(String(50), nullable=False)
    source_url = Column(String(1000), nullable=False)
    fetched_at = Column(DateTime, default=datetime.utcnow)
    raw_text = Column(Text)
    metadata_json = Column(Text)


class SourceDocumentSchema(BaseModel):
    id: Optional[int] = None
    company_ticker: str
    doc_type: str
    source_url: str
    fetched_at: Optional[datetime] = None
    raw_text: Optional[str] = None
    metadata_json: Optional[str] = None

    model_config = {"from_attributes": True}


class HistoricalFinancials(Base):
    __tablename__ = "historical_financials"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company_ticker = Column(String(10), nullable=False, index=True)
    period = Column(String(10), nullable=False)
    period_type = Column(String(10), nullable=False)
    revenue = Column(Float)
    cost_of_revenue = Column(Float)
    gross_profit = Column(Float)
    gross_margin = Column(Float)
    rd_expense = Column(Float)
    sga_expense = Column(Float)
    operating_income = Column(Float)
    operating_margin = Column(Float)
    net_income = Column(Float)
    free_cash_flow = Column(Float)
    total_assets = Column(Float)
    total_debt = Column(Float)
    cash_and_equivalents = Column(Float)
    source_url = Column(String(1000))


class HistoricalFinancialsSchema(BaseModel):
    id: Optional[int] = None
    company_ticker: str
    period: str
    period_type: str
    revenue: Optional[float] = None
    cost_of_revenue: Optional[float] = None
    gross_profit: Optional[float] = None
    gross_margin: Optional[float] = None
    rd_expense: Optional[float] = None
    sga_expense: Optional[float] = None
    operating_income: Optional[float] = None
    operating_margin: Optional[float] = None
    net_income: Optional[float] = None
    free_cash_flow: Optional[float] = None
    total_assets: Optional[float] = None
    total_debt: Optional[float] = None
    cash_and_equivalents: Optional[float] = None
    source_url: Optional[str] = None

    model_config = {"from_attributes": True}


class HistoricalKPIs(Base):
    """Segment-level KPIs. For Alphabet: revenue by segment + TAC."""
    __tablename__ = "historical_kpis"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company_ticker = Column(String(10), nullable=False, index=True)
    period = Column(String(10), nullable=False)
    period_type = Column(String(10), nullable=False)
    search_revenue = Column(Float)
    youtube_revenue = Column(Float)
    cloud_revenue = Column(Float)
    subscriptions_platforms_devices_revenue = Column(Float)
    other_bets_revenue = Column(Float)
    tac = Column(Float)
    cloud_operating_income = Column(Float)
    source_url = Column(String(1000))


class HistoricalKPIsSchema(BaseModel):
    id: Optional[int] = None
    company_ticker: str
    period: str
    period_type: str
    search_revenue: Optional[float] = None
    youtube_revenue: Optional[float] = None
    cloud_revenue: Optional[float] = None
    subscriptions_platforms_devices_revenue: Optional[float] = None
    other_bets_revenue: Optional[float] = None
    tac: Optional[float] = None
    cloud_operating_income: Optional[float] = None
    source_url: Optional[str] = None

    model_config = {"from_attributes": True}


class MarketData(Base):
    __tablename__ = "market_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company_ticker = Column(String(10), nullable=False, index=True)
    date = Column(Date, nullable=False)
    close_price = Column(Float)
    volume = Column(Float)
    market_cap = Column(Float)


class MarketDataSchema(BaseModel):
    id: Optional[int] = None
    company_ticker: str
    date: date
    close_price: Optional[float] = None
    volume: Optional[float] = None
    market_cap: Optional[float] = None

    model_config = {"from_attributes": True}
