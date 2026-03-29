"""Tests for the financial forecast model."""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.models.scenarios import ScenarioAssumptionsSchema


def test_scenario_validation_valid_cases():
    for case in ["base", "upside", "downside"]:
        s = ScenarioAssumptionsSchema(
            company_ticker="GOOGL",
            case_name=case,
            year=2025,
            search_growth_rate=0.08,
        )
        assert s.case_name == case


def test_scenario_validation_rejects_bad_case():
    try:
        ScenarioAssumptionsSchema(
            company_ticker="GOOGL",
            case_name="invalid_case",
            year=2025,
        )
        assert False, "Should have raised ValueError"
    except Exception:
        pass


def test_scenario_defaults():
    s = ScenarioAssumptionsSchema(
        company_ticker="GOOGL",
        case_name="base",
        year=2025,
    )
    assert s.tax_rate == 0.15
    assert s.search_growth_rate is None


def test_upside_assumptions_higher_than_downside():
    from app.analysis.forecast import DEFAULT_ASSUMPTIONS

    upside = DEFAULT_ASSUMPTIONS["upside"]
    downside = DEFAULT_ASSUMPTIONS["downside"]

    assert upside["search_growth_rate"] > downside["search_growth_rate"]
    assert upside["youtube_growth_rate"] > downside["youtube_growth_rate"]
    assert upside["cloud_growth_rate"] > downside["cloud_growth_rate"]
    assert upside["gross_margin"] > downside["gross_margin"]
    assert upside["operating_margin"] > downside["operating_margin"]


def test_alphabet_kpis_data_integrity():
    from app.ingestion.google_kpis import ALPHABET_ANNUAL_KPIS

    for kpi in ALPHABET_ANNUAL_KPIS:
        assert kpi["search_revenue"] > 0, f"Search revenue must be positive for {kpi['period']}"
        assert kpi["youtube_revenue"] > 0
        assert kpi["cloud_revenue"] > 0
        assert kpi["search_revenue"] > kpi["youtube_revenue"], "Search should exceed YouTube"

    for i in range(1, len(ALPHABET_ANNUAL_KPIS)):
        assert int(ALPHABET_ANNUAL_KPIS[i]["period"]) > int(ALPHABET_ANNUAL_KPIS[i - 1]["period"])


def test_alphabet_financials_data_integrity():
    from app.ingestion.google_financials import ALPHABET_ANNUAL_FINANCIALS

    for fin in ALPHABET_ANNUAL_FINANCIALS:
        assert fin["revenue"] > 0, f"Revenue must be positive for {fin['period']}"
        assert fin["gross_profit"] > 0
        assert fin["gross_margin"] > 0.4, "Alphabet gross margin should be > 40%"
        assert fin["operating_income"] > 0

    for i in range(1, len(ALPHABET_ANNUAL_FINANCIALS)):
        assert int(ALPHABET_ANNUAL_FINANCIALS[i]["period"]) > int(ALPHABET_ANNUAL_FINANCIALS[i - 1]["period"])


if __name__ == "__main__":
    test_scenario_validation_valid_cases()
    test_scenario_validation_rejects_bad_case()
    test_scenario_defaults()
    test_upside_assumptions_higher_than_downside()
    test_alphabet_kpis_data_integrity()
    test_alphabet_financials_data_integrity()
    print("All tests passed!")
