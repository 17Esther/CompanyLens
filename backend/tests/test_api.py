"""Tests for API endpoints using FastAPI TestClient with an in-memory SQLite DB."""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

os.environ["DATABASE_URL"] = "sqlite:///./test_api.db"

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.models.company import CompanyProfile
from app.models.financials import HistoricalFinancials, HistoricalKPIs
from app.models.reports import GeneratedReport

engine = create_engine("sqlite:///./test_api.db", connect_args={"check_same_thread": False})
TestSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


def setup_module():
    Base.metadata.create_all(bind=engine)
    db = TestSession()
    db.add(CompanyProfile(
        ticker="TEST", name="Test Corp", sector="Tech", industry="Software",
        description="A test company", hq_location="San Francisco, CA",
    ))
    db.add(HistoricalFinancials(
        company_ticker="TEST", period="2024", period_type="annual",
        revenue=100_000, gross_profit=60_000, gross_margin=0.60,
        operating_income=30_000, operating_margin=0.30,
    ))
    db.add(HistoricalKPIs(
        company_ticker="TEST", period="2024", period_type="annual",
        search_revenue=50_000, youtube_revenue=20_000, cloud_revenue=20_000,
    ))
    db.add(GeneratedReport(
        company_ticker="TEST", report_type="memo",
        title="Test Corp — Investor Memo",
        content_md="# Test Memo\nThis is a test.",
        model_used="test-model",
    ))
    db.commit()
    db.close()


def teardown_module():
    Base.metadata.drop_all(bind=engine)
    if os.path.exists("./test_api.db"):
        os.remove("./test_api.db")


client = TestClient(app)


def test_health_check():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["service"] == "CompanyLens"


def test_get_company_profile():
    resp = client.get("/api/company/profile/TEST")
    assert resp.status_code == 200
    data = resp.json()
    assert data["ticker"] == "TEST"
    assert data["name"] == "Test Corp"


def test_get_company_profile_not_found():
    resp = client.get("/api/company/profile/INVALID")
    assert resp.status_code == 404


def test_list_companies():
    resp = client.get("/api/company/list")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 1
    tickers = [c["ticker"] for c in data]
    assert "TEST" in tickers


def test_get_financials():
    resp = client.get("/api/analysis/financials/TEST")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 1
    assert data[0]["revenue"] == 100_000


def test_get_kpis():
    resp = client.get("/api/analysis/kpis/TEST")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 1
    assert data[0]["search_revenue"] == 50_000


def test_get_scenarios_empty():
    resp = client.get("/api/analysis/scenarios/TEST")
    assert resp.status_code == 200
    data = resp.json()
    assert "assumptions" in data
    assert "forecasts" in data


def test_get_reports():
    resp = client.get("/api/reports/TEST")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 1
    assert data[0]["report_type"] == "memo"


def test_get_latest_report():
    resp = client.get("/api/reports/TEST/latest")
    assert resp.status_code == 200
    data = resp.json()
    assert data["title"] == "Test Corp — Investor Memo"
    assert "# Test Memo" in data["content_md"]


def test_get_latest_report_not_found():
    resp = client.get("/api/reports/INVALID/latest")
    assert resp.status_code == 404


def test_pipeline_logs_empty():
    resp = client.get("/api/pipeline/logs/TEST")
    assert resp.status_code == 200
    assert resp.json() == []
