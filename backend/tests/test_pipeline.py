"""Tests for the forecast pipeline: seeding assumptions and building forecasts."""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

os.environ["DATABASE_URL"] = "sqlite:///./test_pipeline.db"

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models.company import CompanyProfile
from app.models.financials import HistoricalFinancials, HistoricalKPIs
from app.models.scenarios import ScenarioAssumptions, ForecastOutput
from app.analysis.forecast import build_forecast, DEFAULT_ASSUMPTIONS, FORECAST_YEARS

engine = create_engine("sqlite:///./test_pipeline.db", connect_args={"check_same_thread": False})
TestSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def setup_module():
    Base.metadata.create_all(bind=engine)
    db = TestSession()
    db.add(CompanyProfile(ticker="TEST", name="Test Corp"))
    db.add(HistoricalFinancials(
        company_ticker="TEST", period="2024", period_type="annual",
        revenue=350_000_000_000, gross_profit=200_000_000_000, gross_margin=0.57,
        operating_income=100_000_000_000, operating_margin=0.29,
        net_income=80_000_000_000, free_cash_flow=70_000_000_000,
    ))
    db.add(HistoricalKPIs(
        company_ticker="TEST", period="2024", period_type="annual",
        search_revenue=190_000_000_000, youtube_revenue=50_000_000_000,
        cloud_revenue=40_000_000_000,
        subscriptions_platforms_devices_revenue=35_000_000_000,
        other_bets_revenue=2_000_000_000,
    ))
    db.commit()
    db.close()


def teardown_module():
    Base.metadata.drop_all(bind=engine)
    if os.path.exists("./test_pipeline.db"):
        os.remove("./test_pipeline.db")


def test_build_forecast_returns_all_cases():
    db = TestSession()
    result = build_forecast("TEST", db)
    db.close()

    assert "error" not in result
    assert result["ticker"] == "TEST"
    assert result["base_year"] == 2024
    assert result["forecast_years"] == FORECAST_YEARS
    assert set(result["cases"]) == {"base", "upside", "downside"}
    assert result["forecasts_generated"] == FORECAST_YEARS * 3


def test_forecast_seeds_default_assumptions():
    db = TestSession()
    count = db.query(ScenarioAssumptions).filter(
        ScenarioAssumptions.company_ticker == "TEST"
    ).count()
    db.close()
    assert count == FORECAST_YEARS * 3


def test_forecast_outputs_exist():
    db = TestSession()
    outputs = db.query(ForecastOutput).filter(
        ForecastOutput.company_ticker == "TEST"
    ).all()
    db.close()

    assert len(outputs) == FORECAST_YEARS * 3
    for o in outputs:
        assert o.total_revenue > 0
        assert o.search_revenue > 0
        assert o.cloud_revenue > 0
        assert o.free_cash_flow is not None


def test_upside_revenue_exceeds_downside():
    db = TestSession()
    upside = db.query(ForecastOutput).filter(
        ForecastOutput.company_ticker == "TEST",
        ForecastOutput.case_name == "upside",
    ).order_by(ForecastOutput.year.desc()).first()

    downside = db.query(ForecastOutput).filter(
        ForecastOutput.company_ticker == "TEST",
        ForecastOutput.case_name == "downside",
    ).order_by(ForecastOutput.year.desc()).first()
    db.close()

    assert upside.total_revenue > downside.total_revenue
    assert upside.implied_ev > downside.implied_ev


def test_forecast_insufficient_data():
    db = TestSession()
    result = build_forecast("NONEXISTENT", db)
    db.close()
    assert "error" in result


def test_ev_multiples_correct():
    db = TestSession()
    for case_name, expected_mult in [("upside", 9.0), ("base", 7.0), ("downside", 5.0)]:
        row = db.query(ForecastOutput).filter(
            ForecastOutput.company_ticker == "TEST",
            ForecastOutput.case_name == case_name,
        ).first()
        assert row.ev_revenue_multiple == expected_mult, f"{case_name} should use {expected_mult}x"
    db.close()
