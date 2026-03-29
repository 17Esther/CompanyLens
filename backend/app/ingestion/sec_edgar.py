"""Fetch financial data from SEC EDGAR for a given company."""

import json
import logging
import time
from datetime import datetime

import httpx
from sqlalchemy.orm import Session

from app.config import settings
from app.models.company import CompanyProfile
from app.models.financials import HistoricalFinancials, SourceDocument

logger = logging.getLogger(__name__)

BASE_URL = "https://data.sec.gov"
COMPANY_FACTS_URL = f"{BASE_URL}/api/xbrl/companyfacts/CIK{{cik}}.json"
SUBMISSIONS_URL = f"{BASE_URL}/submissions/CIK{{cik}}.json"

HEADERS = {
    "User-Agent": settings.sec_edgar_user_agent,
    "Accept": "application/json",
}

ALPHABET_CIK = "0001652044"

GAAP_TAGS = {
    "revenue": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "Revenue"],
    "cost_of_revenue": ["CostOfRevenue", "CostOfGoodsAndServicesSold"],
    "gross_profit": ["GrossProfit"],
    "operating_income": ["OperatingIncomeLoss"],
    "net_income": ["NetIncomeLoss", "ProfitLoss"],
    "rd": ["ResearchAndDevelopmentExpense"],
    "sga": ["SellingGeneralAndAdministrativeExpense"],
    "total_assets": ["Assets"],
    "cash": ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsAndShortTermInvestments"],
    "debt": ["LongTermDebt", "LongTermDebtNoncurrent"],
    "operating_cf": ["NetCashProvidedByUsedInOperatingActivities"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment"],
}

IFRS_TAGS = {
    "revenue": ["Revenue", "RevenueFromContractsWithCustomers"],
    "cost_of_revenue": ["CostOfSales", "CostOfRevenue"],
    "gross_profit": ["GrossProfit"],
    "operating_income": ["ProfitLossFromOperatingActivities", "OperatingProfitLoss"],
    "net_income": ["ProfitLoss", "ProfitLossAttributableToOwnersOfParent"],
    "rd": ["ResearchAndDevelopmentExpense"],
    "sga": ["SellingGeneralAndAdministrativeExpense", "DistributionCosts"],
    "total_assets": ["Assets"],
    "cash": ["CashAndCashEquivalents"],
    "debt": ["NoncurrentFinancialLiabilities", "BorrowingsNoncurrent"],
    "operating_cf": ["CashFlowsFromUsedInOperatingActivities"],
    "capex": ["PurchaseOfPropertyPlantAndEquipment"],
}


def _get_annual_values(facts: dict, tags: list[str], namespaces: list[str], units: list[str]) -> dict[str, float]:
    """Extract annual values from XBRL company facts, searching across namespaces and units."""
    all_facts = facts.get("facts", {})

    for ns in namespaces:
        ns_data = all_facts.get(ns, {})
        if not ns_data:
            continue

        for tag in tags:
            concept = ns_data.get(tag, {})
            unit_data = concept.get("units", {})

            for unit in units:
                entries = unit_data.get(unit, [])
                if not entries:
                    continue

                annual = {}
                for entry in entries:
                    form = entry.get("form", "")
                    if form not in ("10-K", "20-F"):
                        continue
                    fy = str(entry.get("fy", ""))
                    if not fy:
                        continue
                    val = entry.get("val")
                    if val is not None:
                        annual[fy] = float(val)

                if annual:
                    return annual

    return {}


def fetch_sec_financials(ticker: str, db: Session, cik: str | None = None) -> dict:
    """Pull structured annual financial data from SEC EDGAR company facts."""
    if cik is None:
        profile = db.query(CompanyProfile).filter(CompanyProfile.ticker == ticker).first()
        cik = profile.cik if profile and profile.cik else ALPHABET_CIK

    cik_padded = cik.zfill(10)
    url = COMPANY_FACTS_URL.format(cik=cik_padded)
    logger.info(f"Fetching SEC EDGAR facts from {url}")

    resp = httpx.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    facts = resp.json()
    time.sleep(0.15)

    doc = SourceDocument(
        company_ticker=ticker,
        doc_type="SEC-XBRL",
        source_url=url,
        fetched_at=datetime.utcnow(),
        raw_text=json.dumps({"entity": facts.get("entityName"), "cik": cik}),
    )
    db.add(doc)

    profile = db.query(CompanyProfile).filter(CompanyProfile.ticker == ticker).first()
    if profile:
        profile.cik = cik
        profile.name = facts.get("entityName", profile.name)

    namespaces = ["us-gaap", "ifrs-full"]
    units = ["USD", "EUR"]

    def _resolve(key: str) -> dict[str, float]:
        tags = GAAP_TAGS.get(key, []) + IFRS_TAGS.get(key, [])
        return _get_annual_values(facts, tags, namespaces, units)

    revenue = _resolve("revenue")
    cost_rev = _resolve("cost_of_revenue")
    gross_profit = _resolve("gross_profit")
    op_income = _resolve("operating_income")
    net_income = _resolve("net_income")
    rd = _resolve("rd")
    sga = _resolve("sga")
    total_assets = _resolve("total_assets")
    cash = _resolve("cash")
    debt = _resolve("debt")
    operating_cf = _resolve("operating_cf")
    capex = _resolve("capex")

    all_years = sorted(set(revenue.keys()))

    db.query(HistoricalFinancials).filter(
        HistoricalFinancials.company_ticker == ticker,
        HistoricalFinancials.period_type == "annual",
    ).delete()

    records = 0
    for year in all_years:
        rev = revenue.get(year)
        cor = cost_rev.get(year)
        gp = gross_profit.get(year)
        gm = round(gp / rev, 4) if gp and rev else None

        oi = op_income.get(year)
        om = round(oi / rev, 4) if oi and rev else None

        ocf = operating_cf.get(year)
        cx = capex.get(year)
        fcf = round(ocf - cx, 2) if ocf is not None and cx is not None else None

        row = HistoricalFinancials(
            company_ticker=ticker,
            period=year,
            period_type="annual",
            revenue=rev,
            cost_of_revenue=cor,
            gross_profit=gp,
            gross_margin=gm,
            rd_expense=rd.get(year),
            sga_expense=sga.get(year),
            operating_income=oi,
            operating_margin=om,
            net_income=net_income.get(year),
            free_cash_flow=fcf,
            total_assets=total_assets.get(year),
            total_debt=debt.get(year),
            cash_and_equivalents=cash.get(year),
            source_url=url,
        )
        db.add(row)
        records += 1

    db.commit()
    logger.info(f"Stored {records} annual financial records for {ticker} from SEC EDGAR")

    return {
        "years": all_years,
        "records_added": records,
        "source": url,
    }
