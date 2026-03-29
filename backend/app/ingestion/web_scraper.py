"""Fetch and parse public web content from official company pages."""

import logging
from datetime import datetime

import httpx
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from app.models.financials import SourceDocument
from app.models.company import CompanyProfile

logger = logging.getLogger(__name__)

ALPHABET_PAGES = {
    "about": {
        "url": "https://about.google/",
        "doc_type": "website",
    },
    "blog": {
        "url": "https://blog.google/",
        "doc_type": "website",
    },
    "ir_overview": {
        "url": "https://abc.xyz/investor/",
        "doc_type": "IR",
    },
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (CompanyLens Hackathon Project)",
}


def _extract_text(html: str) -> str:
    """Strip HTML to readable text."""
    soup = BeautifulSoup(html, "lxml")

    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()

    text = soup.get_text(separator="\n", strip=True)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n".join(lines)


def fetch_web_content(ticker: str, db: Session) -> dict:
    """Fetch public web pages for the company and store as source documents."""
    if ticker == "GOOGL":
        pages = ALPHABET_PAGES
    else:
        profile = db.query(CompanyProfile).filter(CompanyProfile.ticker == ticker).first()
        pages = {}
        if profile and profile.website:
            pages["website"] = {"url": profile.website, "doc_type": "website"}

    if not pages:
        logger.info(f"No web pages available for {ticker}, skipping web scrape")
        return {"pages_fetched": 0, "note": "No URLs configured for this ticker"}

    results = []
    for name, page_info in pages.items():
        url = page_info["url"]
        try:
            resp = httpx.get(url, headers=HEADERS, timeout=15, follow_redirects=True)
            resp.raise_for_status()
            text = _extract_text(resp.text)

            doc = SourceDocument(
                company_ticker=ticker,
                doc_type=page_info["doc_type"],
                source_url=url,
                fetched_at=datetime.utcnow(),
                raw_text=text[:50000],
            )
            db.add(doc)
            results.append({"page": name, "url": url, "chars": len(text), "status": "ok"})
            logger.info(f"Fetched {name}: {len(text)} chars from {url}")

        except Exception as e:
            logger.error(f"Failed to fetch {name} from {url}: {e}")
            results.append({"page": name, "url": url, "status": "error", "error": str(e)})

    profile = db.query(CompanyProfile).filter(CompanyProfile.ticker == ticker).first()
    if profile and ticker == "GOOGL":
        profile.website = profile.website or "https://about.google"
        profile.ir_url = profile.ir_url or "https://abc.xyz/investor/"
        profile.positioning_summary = (
            "Alphabet Inc. is the parent company of Google, the world's largest search engine "
            "and digital advertising platform. Its portfolio spans Search, YouTube, Google Cloud, "
            "Android, Waymo (autonomous vehicles), and DeepMind (AI research). The company serves "
            "billions of users globally and generates the majority of its revenue from advertising, "
            "with Google Cloud as its fastest-growing segment."
        )

    db.commit()

    return {
        "pages_fetched": len([r for r in results if r["status"] == "ok"]),
        "results": results,
    }
