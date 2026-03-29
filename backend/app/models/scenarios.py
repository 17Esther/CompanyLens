from typing import Optional

from pydantic import BaseModel, field_validator
from sqlalchemy import Column, Integer, String, Float

from app.database import Base


class ScenarioAssumptions(Base):
    __tablename__ = "scenario_assumptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company_ticker = Column(String(10), nullable=False, index=True)
    case_name = Column(String(20), nullable=False)
    year = Column(Integer, nullable=False)
    search_growth_rate = Column(Float)
    youtube_growth_rate = Column(Float)
    cloud_growth_rate = Column(Float)
    other_google_growth_rate = Column(Float)
    gross_margin = Column(Float)
    operating_margin = Column(Float)
    capex_pct_revenue = Column(Float)
    tax_rate = Column(Float, default=0.15)


class ScenarioAssumptionsSchema(BaseModel):
    id: Optional[int] = None
    company_ticker: str
    case_name: str
    year: int
    search_growth_rate: Optional[float] = None
    youtube_growth_rate: Optional[float] = None
    cloud_growth_rate: Optional[float] = None
    other_google_growth_rate: Optional[float] = None
    gross_margin: Optional[float] = None
    operating_margin: Optional[float] = None
    capex_pct_revenue: Optional[float] = None
    tax_rate: float = 0.15

    @field_validator("case_name")
    @classmethod
    def validate_case(cls, v: str) -> str:
        allowed = {"base", "upside", "downside"}
        if v.lower() not in allowed:
            raise ValueError(f"case_name must be one of {allowed}")
        return v.lower()

    model_config = {"from_attributes": True}


class ForecastOutput(Base):
    __tablename__ = "forecast_outputs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company_ticker = Column(String(10), nullable=False, index=True)
    case_name = Column(String(20), nullable=False)
    year = Column(Integer, nullable=False)
    search_revenue = Column(Float)
    youtube_revenue = Column(Float)
    cloud_revenue = Column(Float)
    other_revenue = Column(Float)
    total_revenue = Column(Float)
    gross_profit = Column(Float)
    gross_margin = Column(Float)
    operating_income = Column(Float)
    operating_margin = Column(Float)
    free_cash_flow = Column(Float)
    ev_revenue_multiple = Column(Float)
    implied_ev = Column(Float)


class ForecastOutputSchema(BaseModel):
    id: Optional[int] = None
    company_ticker: str
    case_name: str
    year: int
    search_revenue: Optional[float] = None
    youtube_revenue: Optional[float] = None
    cloud_revenue: Optional[float] = None
    other_revenue: Optional[float] = None
    total_revenue: Optional[float] = None
    gross_profit: Optional[float] = None
    gross_margin: Optional[float] = None
    operating_income: Optional[float] = None
    operating_margin: Optional[float] = None
    free_cash_flow: Optional[float] = None
    ev_revenue_multiple: Optional[float] = None
    implied_ev: Optional[float] = None

    model_config = {"from_attributes": True}
