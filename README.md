# CompanyLens — Corporate Finance Autopilot

An Alphabet (Google)-focused corporate finance copilot that ingests public company data, structures it into a local database, produces Base / Upside / Downside forecasts, and generates a cited investor-style memo with observable AI workflow steps.

> **Disclaimer:** This is a student hackathon project. Outputs are for educational and analytical purposes only and do not constitute investment advice. All projections are scenario-based estimates, not predictions.

## Architecture

CompanyLens is a full-stack application with a clear pipeline architecture:

**Backend (FastAPI + SQLite + Pydantic)** handles data ingestion, storage, financial modeling, and AI orchestration. The pipeline runs in discrete, logged steps: fetch market data → pull SEC EDGAR filings → load curated segment KPIs → scrape official web content. Each step is recorded in `pipeline_logs` for full observability.

**Financial Model** takes historical data (total revenue, segment revenue, margins) and projects 3 years forward under Base, Upside, and Downside scenarios. The model is segment-aware — it independently forecasts Google Search, YouTube, Google Cloud, and Other Google revenue with distinct growth assumptions for each segment.

**AI Workflow (Gemini)** runs a 6-step observable pipeline: gather context → generate positioning summary → analyze financials → comment on scenarios → write advisory recommendations → compile final investor memo. Every step is logged with timing, input/output summaries, and error states.

**Frontend (Next.js + Recharts)** provides four dashboard views: Company Overview, Historical Financials (charts), Scenario Model (assumptions + forecasts), and Generated Investor Memo (Markdown with source citations). The dashboard auto-loads existing data on mount and supports full pipeline re-runs.

```
CompanyLens/
├── backend/
│   └── app/
│       ├── main.py            # FastAPI app with CORS, routers, DB init
│       ├── config.py          # Pydantic settings from .env
│       ├── database.py        # SQLite + SQLAlchemy setup
│       ├── models/            # Pydantic schemas + SQLAlchemy ORM models
│       ├── ingestion/         # Data pipeline (SEC, yfinance, web, segment KPIs)
│       ├── analysis/          # Historical processing + 3-case segment forecast
│       ├── ai/                # Multi-step Gemini workflow + prompts
│       └── routers/           # API endpoints
│   └── tests/                 # pytest test suite (API, forecast, data integrity)
├── frontend/                  # Next.js 16 + Tailwind v4 + Recharts
├── data/                      # SQLite DB + raw/processed files
├── docker-compose.yml
├── Makefile
└── .env.example
```

## How to Run

### Prerequisites
- Python 3.12+
- Node.js 18+
- A Gemini API key (for AI features)

### Setup

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/CompanyLens.git
cd CompanyLens

# Create .env from template
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY

# Backend
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt

# Frontend
cd frontend && npm install && cd ..
```

### Run

```bash
# Terminal 1 — Backend
source .venv/bin/activate
cd backend && uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend && npm run dev
```

Open http://localhost:3000. Click **Run Pipeline** → **Build Forecast** → **Generate Memo**.

### Run Tests

```bash
cd backend && python -m pytest tests/ -v
```

Or via the Makefile:

```bash
make test
```

### Run with Docker

```bash
cp .env.example .env   # edit with your keys
docker-compose up --build
```

## Data Sources

| Source | What | How |
|--------|------|-----|
| SEC EDGAR | Historical financials (revenue, margins, cash flow) | XBRL company facts JSON API |
| Alphabet Investor Relations | Segment KPIs (Search, YouTube, Cloud, Subs/Platforms revenue, TAC) | Curated from official 10-K filings and earnings releases |
| Alphabet / Google Website | Brand & positioning context | Official public pages (abc.xyz, about.google) |
| yfinance | Stock price, market cap | Python library (public market data) |

## Libraries, APIs & AI Models

| Component | Technology |
|-----------|-----------|
| Backend framework | FastAPI |
| Database | SQLite + SQLAlchemy |
| Validation | Pydantic v2 |
| Data processing | pandas |
| Market data | yfinance |
| Web parsing | BeautifulSoup + lxml |
| HTTP client | httpx |
| AI model | Google Gemini 2.5 Flash (with structured JSON output) |
| Frontend framework | Next.js 16 (App Router) |
| Styling | Tailwind CSS |
| Charts | Recharts |
| Markdown rendering | react-markdown + remark-gfm |
| PDF export | markdown (Python) + browser print |
| CI/CD | GitHub Actions |

## Financial Model

The forecast model projects 3 years from the latest available data with segment-level revenue drivers:

- **Search growth rate** — Google Search & other advertising revenue
- **YouTube growth rate** — YouTube advertising revenue
- **Cloud growth rate** — Google Cloud Platform revenue
- **Other Google growth rate** — Subscriptions, Platforms & Devices + Other Bets
- **Gross margin** — After content acquisition costs (TAC) and other COGS
- **Operating margin** — After R&D and SG&A
- **Capex % of revenue** — Capital expenditure intensity (data centers, etc.)

Three cases are defined:

| Driver | Downside | Base | Upside |
|--------|----------|------|--------|
| Search growth | 3% | 8% | 12% |
| YouTube growth | 5% | 12% | 18% |
| Cloud growth | 15% | 25% | 35% |
| Other Google growth | 3% | 8% | 12% |
| Gross margin | 54% | 57% | 59% |
| Operating margin | 24% | 30% | 34% |

Valuation uses EV/Revenue multiples appropriate for mega-cap tech: 5.0x (downside), 7.0x (base), 9.0x (upside).

### DCF Valuation

Alongside the EV/Revenue approach, the model computes a **Discounted Cash Flow (DCF)** valuation for each scenario:

| Parameter | Downside | Base | Upside |
|-----------|----------|------|--------|
| WACC | 10.5% | 9.5% | 8.5% |
| Terminal growth rate | 2.0% | 3.0% | 3.5% |

DCF uses the projected FCFs discounted at the case-specific WACC, plus a Gordon Growth terminal value on the final year's FCF.

### Editable Assumptions

Users can edit scenario assumptions directly in the UI. Changes are saved to the database and the forecast model re-runs automatically, updating all charts and the DCF valuation in real time.

## AI Approach

The AI layer uses Google Gemini in a 6-step observable pipeline. Notably, the **positioning step** uses Gemini's structured JSON output with a Pydantic schema (`PositioningAnalysis`) to extract typed fields — business model, competitive moat, revenue streams, risks, and sources — rather than relying on free-form text. This structured data is then formatted into Markdown for the final memo, demonstrating how to combine LLM generation with typed extraction and validation.

Other steps (financial analysis, scenario commentary, advisory, memo compilation) use standard text generation with detailed prompts that enforce source citation and analytical structure.

## Limitations

- **Single company scope:** Built and optimised for Alphabet/Google (GOOGL). The SEC EDGAR fetcher works for any US-listed company, but the curated segment KPI loaders and web scraper URLs are GOOGL-specific. Extending to other companies requires adding company-specific KPI data sources.
- **Segment KPI data:** Alphabet segment breakdowns are curated from public 10-K filings, not dynamically scraped. Adding new fiscal years requires manual update to `google_kpis.py` and `google_financials.py`.
- **Financial model simplicity:** The model uses top-line segment drivers, not a full DCF or LBO. This is intentional — the model is designed to be understandable and auditable.
- **AI grounding:** The memo is grounded in retrieved data and model outputs, but LLM hallucination risk remains. All major claims cite source type. The structured output step adds type safety but doesn't eliminate this risk.
- **Currency:** All figures in USD (Alphabet's reporting currency).

## What I'd Do With Another Week

1. Dynamic segment data extraction from Alphabet 10-K PDFs using document parsing
2. Peer comparison (Microsoft, Amazon, Meta) across Cloud and advertising segments
3. PowerPoint export of the investor memo
4. Evaluation framework to score AI output quality
5. Multi-company support with automatic CIK lookup
6. Antitrust scenario modeling (DOJ/EU regulatory impact on Search)
7. Full integration tests with mocked Gemini responses

## Why Alphabet (Google)

Alphabet has a rich, multi-segment business (Search, YouTube, Cloud, Other Bets) with distinct growth profiles, making it ideal for demonstrating a segment-level financial model. Its massive scale ($350B+ revenue), capital allocation story (buybacks, AI investment, moonshots), and regulatory backdrop provide deep material for advisory analysis. As a US-domiciled 10-K filer, its XBRL data is among the richest available on SEC EDGAR.
