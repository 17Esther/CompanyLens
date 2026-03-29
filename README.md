# CompanyLens — Corporate Finance Autopilot

An Alphabet (Google)-focused corporate finance copilot that ingests public company data, structures it into a local database, produces Base / Upside / Downside forecasts, and generates a cited investor-style memo with observable AI workflow steps.

> **Disclaimer:** This is a student hackathon project. Outputs are for educational and analytical purposes only and do not constitute investment advice. All projections are scenario-based estimates, not predictions.

## Architecture

CompanyLens is a **single-page Next.js app** talking to a **FastAPI** backend over JSON (`NEXT_PUBLIC_API_URL`, default `http://localhost:8000`). On startup the API initializes **SQLite** (path from `DATABASE_URL` in `.env`) and mounts routers under `/api` for company profiles, ingestion pipeline status, analysis (financials, KPIs, market, scenarios + DCF), and reports (memo generation, PDF-style HTML, Excel model, one-pager). The browser loads data by ticker; **Run Pipeline** kicks off asynchronous ingestion on the server, which writes structured rows keyed by `company_ticker`.

**Data and modeling** live in one place: ingestion modules fetch market prices, SEC XBRL facts, curated Alphabet segment tables, and optional web text into SQLAlchemy models (`company_profiles`, `historical_financials`, `historical_kpis`, `market_data`, `source_documents`, `document_chunks`, etc.). The **forecast engine** reads the latest historical financials and segment KPIs, applies stored **Base / Upside / Downside** assumptions, writes `forecast_outputs`, and **`compute_dcf`** derives scenario DCFs from projected free cash flows. The same database backs **structured exports** (multi-sheet Excel via `openpyxl`, HTML one-pager) and the REST API the UI consumes.

**AI** is optional for browsing charts but required for memo generation and evaluation. A **multi-step workflow** runs Gemini calls in sequence with each step logged to `pipeline_logs` (`ai_*` prefixes). **Agentic** mode uses Gemini function calling against tools that read the DB and RAG index; each tool invocation is also logged. **RAG** chunks ingested documents and retrieves with TF–IDF + cosine similarity. This design keeps ingestion, modeling, and generation **decoupled** but **linked** through the shared database and observable logs.

**Repository layout:**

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
│       ├── ai/                # Agentic + sequential Gemini workflows, RAG, evaluation
│       ├── exports/           # Excel model + corporate one-pager HTML builders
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
git clone https://github.com/17Esther/CompanyLens.git
cd CompanyLens

# Create .env from template (repo root — used by Docker Compose and referenced by backend)
cp .env.example .env
```

Edit `.env` with at least:

| Variable | Purpose |
|----------|---------|
| `GEMINI_API_KEY` | Required for **Generate Memo**, agentic mode, and **Evaluate Quality** |
| `SEC_EDGAR_USER_AGENT` | Required for **Run Pipeline** SEC step — must be a descriptive string with **your name and email** (SEC policy) |
| `DATABASE_URL` | Optional; default `sqlite:///./data/companylens.db` (ensure `data/` exists or use Docker volume) |

```bash
# Backend (from repo root)
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt

# Frontend
cd frontend && npm install && cd ..
```

### Run (local)

```bash
# Terminal 1 — Backend (port 8000)
source .venv/bin/activate
cd backend && uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# Terminal 2 — Frontend (port 3000)
cd frontend && npm run dev
```

- **UI:** http://localhost:3000  
- **API docs:** http://127.0.0.1:8000/docs

**Typical flow:** **Load** `GOOGL` → **Run Pipeline** → **Build Forecast** → **Generate Memo**. Charts and exports work without Gemini; memo and evaluation require a valid `GEMINI_API_KEY`.

**Frontend API base URL:** The app uses `NEXT_PUBLIC_API_URL` if set (e.g. Docker); otherwise it calls `http://localhost:8000`. For Docker, Compose sets `NEXT_PUBLIC_API_URL=http://backend:8000` for server-side use; the browser still uses published ports **3000** (UI) and **8000** (API) on the host.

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
| SEC EDGAR | Historical financials (revenue, margins, cash flow) | XBRL company facts JSON API (`data.sec.gov`) |
| Alphabet Investor Relations | Segment KPIs (Search, YouTube, Cloud, Subs/Platforms revenue, TAC) | Curated from official 10-K filings and earnings releases |
| Alphabet / Google Website | Brand & positioning context | Official public pages (abc.xyz, about.google) |
| yfinance | Stock price, market cap | Python library wrapping Yahoo Finance–style public market data |

## Third-party data, APIs, and respectful use

- **SEC EDGAR** — Public JSON endpoints only (`data.sec.gov`). The app sends a **`User-Agent` header** identifying you (name + contact email), as [SEC fair access policy](https://www.sec.gov/os/webmaster-faq#code-support) requires. No SEC API key; add a small delay between requests in code. Do not overload EDGAR; this project is for light, educational traffic.
- **yfinance** — Unofficial access to market data surfaced on Yahoo Finance. It is convenient for hackathon demos but **not** an official Yahoo API; behavior and availability can change. Use reasonable request volume; do not rely on it for production compliance without a licensed data vendor.
- **Google Gemini** — Memo generation and evaluation call the **Gemini API** using `GEMINI_API_KEY`. Usage is subject to [Google AI / Gemini terms](https://ai.google.dev/terms). Keys must not be committed; keep them in `.env`.
- **Web scraping** — Only **official, public** investor and corporate pages configured in code (low volume, same domains you would open in a browser). Prefer APIs and published filings where possible; respect `robots.txt` and site terms if you extend URL lists.
- **Curated tables** — Segment and supplemental financial series in the repo are **manually transcribed from public filings** for reproducibility, not scraped from paywalled sources.

**Attribution:** Outputs should cite or label data by source type (SEC, IR, market, model). The app is not affiliated with the SEC, Alphabet, or Yahoo.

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
| AI model | Google Gemini 2.5 Flash (structured JSON output + function calling) |
| Document retrieval | scikit-learn (TF-IDF + cosine similarity for RAG) |
| Frontend framework | Next.js 16 (App Router) |
| Styling | Tailwind CSS |
| Charts | Recharts |
| Markdown rendering | react-markdown + remark-gfm |
| PDF export | markdown (Python) + browser print |
| Excel export | openpyxl (`.xlsx` financial model) |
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

### Two Generation Modes

**Sequential Pipeline (Standard):** A 6-step observable pipeline where each step runs in order: gather context → positioning (structured JSON) → financial analysis → scenario commentary → advisory → memo compilation.

**Agentic Mode (Tool Calling):** A ReAct-style agent loop where Gemini autonomously decides which tools to call and in what order. Available tools:
- `search_documents` — RAG search over ingested company documents (TF-IDF retrieval)
- `get_financial_summary` — historical revenue, margins, growth rates
- `get_segment_kpis` — segment-level revenue breakdowns
- `get_market_data` — current stock price and market cap
- `get_dcf_valuation` — DCF valuations per scenario
- `get_forecast_scenarios` — forecast outputs and assumptions

Every tool call is logged to `pipeline_logs` with timing, arguments, and result previews for full observability.

### RAG (Retrieval-Augmented Generation)

Source documents (SEC filings, web content, IR data) are chunked into overlapping segments (~1500 chars with 300-char overlap) during ingestion. The agent's `search_documents` tool uses TF-IDF vectors + cosine similarity (scikit-learn) to retrieve the most relevant chunks for a given query, grounding the memo in real company data.

### Structured Output & Evaluation

The **positioning step** uses Gemini's structured JSON output with a Pydantic schema (`PositioningAnalysis`) to extract typed fields. A **self-evaluation step** scores the generated memo on 5 dimensions (factual grounding, citation coverage, completeness, analytical depth, professional tone) using Gemini's structured output to return a typed `MemoEvaluation` with scores, strengths, and improvement suggestions.

### Structured Exports

Beyond the AI-generated investor memo, the platform produces two additional structured outputs:

- **Excel Financial Model** — A multi-sheet `.xlsx` workbook (Company Profile, Historical Financials, Segment KPIs, Scenario Assumptions, Forecast Output, DCF Valuation) downloadable from the Scenarios tab. Judges (or analysts) can open, audit, and extend the model in Excel.
- **Corporate One-Pager** — A print-ready HTML summary with key metrics, segment breakdown, historical financials, forecast scenarios, and DCF valuation on a single page. Opens in a new tab for `Ctrl+P` → PDF export.

## Limitations

- **Issuer scope:** The **demo path is built for Alphabet (`GOOGL`)** — curated segment KPIs, segment forecast drivers, and IR/web targets match Google’s reporting. The UI accepts any ticker string, but **forecast + segment charts need GOOGL-shaped KPI data**; other tickers are not fully supported without extending loaders and the model.
- **SEC / CIK:** XBRL fetch uses the company profile’s **CIK** when present; if CIK is missing, ingestion may fall back to a **hard-coded Alphabet CIK** in code — so you must not assume SEC data is correct for arbitrary tickers until CIK resolution is implemented per symbol.
- **Financial model:** The engine is a **simplified segment revenue roll-forward** with margin and FCF heuristics plus **EV/Revenue multiples** and a **DCF** block — not a full three-statement linked model. Multiples and WACC/terminal assumptions are **illustrative** for the hackathon, not a valuation opinion.
- **Segment KPI data:** Alphabet segment breakdowns are **curated from public 10-Ks**, not dynamically scraped. New fiscal years require edits to `google_kpis.py` / `google_financials.py`.
- **RAG retrieval:** Uses **TF–IDF**, not embedding search — strong on keyword overlap, weaker on paraphrase. Production systems would typically use vector embeddings.
- **AI grounding:** Memos are grounded in DB + retrieval, but **LLM hallucination** is still possible. Treat narrative and advisory text as **draft analysis**, verify figures against filings, and use citations as audit hints, not proof.
- **Currency:** Figures are **USD** where sourced from Alphabet reporting.
- **CORS:** Backend allows `http://localhost:3000` only; change `main.py` if you deploy to another origin.

## What I'd Do With Another Week

1. Dynamic segment data extraction from 10-K PDFs using document parsing (for any company)
2. Peer comparison (Microsoft, Amazon, Meta) across Cloud and advertising segments
3. PowerPoint slide-deck export of the investor memo
4. Embedding-based RAG retrieval (replacing TF-IDF with Gemini embeddings for semantic search)
5. Full integration tests with mocked Gemini responses
6. Antitrust scenario modeling (DOJ/EU regulatory impact on Search)
7. Agent planning traces visualized in the UI (interactive tool-call graph)

## Why Alphabet (Google)

Alphabet has a rich, multi-segment business (Search, YouTube, Cloud, Other Bets) with distinct growth profiles, making it ideal for demonstrating a segment-level financial model. Its massive scale ($350B+ revenue), capital allocation story (buybacks, AI investment, moonshots), and regulatory backdrop provide deep material for advisory analysis. As a US-domiciled 10-K filer, its XBRL data is among the richest available on SEC EDGAR.
