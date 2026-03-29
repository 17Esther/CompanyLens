"""Extract Alphabet segment-level KPIs from public earnings data.

Alphabet reports segment revenue (Google Search, YouTube Ads, Google Cloud,
Subscriptions/Platforms/Devices, Other Bets) in 10-K filings and earnings
releases. Since segment breakdowns aren't in standard XBRL tags, we maintain
a curated dataset from official Alphabet IR sources.

Sources:
- Alphabet Investor Relations: https://abc.xyz/investor/
- Alphabet 10-K annual reports filed with SEC
- Alphabet quarterly earnings press releases (public)
"""

import logging
from sqlalchemy.orm import Session

from app.models.financials import HistoricalKPIs, SourceDocument

logger = logging.getLogger(__name__)

IR_SOURCE = "https://abc.xyz/investor/"

# Curated from Alphabet's 10-K filings and earnings releases.
# All revenue figures in USD millions. TAC in USD millions.
# Cloud operating income in USD millions (reported from 2022 onward).
ALPHABET_ANNUAL_KPIS = [
    {
        "period": "2019", "period_type": "annual",
        "search_revenue": 98115e6, "youtube_revenue": 15149e6,
        "cloud_revenue": 8918e6, "subscriptions_platforms_devices_revenue": 17014e6,
        "other_bets_revenue": 659e6, "tac": 30613e6,
        "cloud_operating_income": None,
    },
    {
        "period": "2020", "period_type": "annual",
        "search_revenue": 104062e6, "youtube_revenue": 19772e6,
        "cloud_revenue": 13059e6, "subscriptions_platforms_devices_revenue": 21711e6,
        "other_bets_revenue": 657e6, "tac": 32778e6,
        "cloud_operating_income": None,
    },
    {
        "period": "2021", "period_type": "annual",
        "search_revenue": 148951e6, "youtube_revenue": 28845e6,
        "cloud_revenue": 19206e6, "subscriptions_platforms_devices_revenue": 28032e6,
        "other_bets_revenue": 753e6, "tac": 45566e6,
        "cloud_operating_income": None,
    },
    {
        "period": "2022", "period_type": "annual",
        "search_revenue": 162450e6, "youtube_revenue": 29243e6,
        "cloud_revenue": 26280e6, "subscriptions_platforms_devices_revenue": 29055e6,
        "other_bets_revenue": 1068e6, "tac": 48955e6,
        "cloud_operating_income": -3085e6,
    },
    {
        "period": "2023", "period_type": "annual",
        "search_revenue": 175033e6, "youtube_revenue": 31510e6,
        "cloud_revenue": 33088e6, "subscriptions_platforms_devices_revenue": 34688e6,
        "other_bets_revenue": 1527e6, "tac": 49071e6,
        "cloud_operating_income": 1716e6,
    },
    {
        "period": "2024", "period_type": "annual",
        "search_revenue": 198117e6, "youtube_revenue": 36147e6,
        "cloud_revenue": 43232e6, "subscriptions_platforms_devices_revenue": 38275e6,
        "other_bets_revenue": 2277e6, "tac": 53027e6,
        "cloud_operating_income": 8908e6,
    },
]


def load_google_kpis(ticker: str, db: Session) -> dict:
    """Load curated Alphabet segment KPIs into the database."""
    if ticker != "GOOGL":
        logger.warning(f"Google KPI loader called for non-Google ticker: {ticker}")
        return {"records_added": 0, "warning": "Only GOOGL is supported"}

    logger.info("Loading Alphabet segment KPIs from curated public data")

    doc = SourceDocument(
        company_ticker=ticker,
        doc_type="IR-KPIs",
        source_url=IR_SOURCE,
        raw_text="Curated from Alphabet 10-K filings and earnings releases",
    )
    db.add(doc)

    db.query(HistoricalKPIs).filter(HistoricalKPIs.company_ticker == ticker).delete()

    for kpi in ALPHABET_ANNUAL_KPIS:
        row = HistoricalKPIs(
            company_ticker=ticker,
            period=kpi["period"],
            period_type=kpi["period_type"],
            search_revenue=kpi["search_revenue"],
            youtube_revenue=kpi["youtube_revenue"],
            cloud_revenue=kpi["cloud_revenue"],
            subscriptions_platforms_devices_revenue=kpi["subscriptions_platforms_devices_revenue"],
            other_bets_revenue=kpi["other_bets_revenue"],
            tac=kpi.get("tac"),
            cloud_operating_income=kpi.get("cloud_operating_income"),
            source_url=IR_SOURCE,
        )
        db.add(row)

    db.commit()
    logger.info(f"Loaded {len(ALPHABET_ANNUAL_KPIS)} KPI records for {ticker}")

    return {
        "records_added": len(ALPHABET_ANNUAL_KPIS),
        "source": IR_SOURCE,
        "years": [k["period"] for k in ALPHABET_ANNUAL_KPIS],
    }
