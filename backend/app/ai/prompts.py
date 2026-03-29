"""Prompt templates for the AI workflow steps."""

POSITIONING_PROMPT = """You are a corporate finance analyst. Based on the following company data and web content,
produce a structured positioning analysis for {company_name} ({ticker}).

Return a JSON object with these exact fields:
- "business_model": 2-3 sentence summary of core business model and value proposition
- "competitive_moat": 2-3 sentence summary of competitive positioning and moat
- "revenue_streams": list of objects, each with "name" (string) and "description" (string), covering Search, YouTube, Cloud, Other
- "geographic_presence": 1-2 sentence summary of target markets and geographic reach
- "strategic_direction": 2-3 sentence summary of strategic direction (AI, Cloud, autonomous vehicles, etc.)
- "key_risks": list of 2-4 short risk strings
- "sources_used": list of source type strings (e.g., "SEC filing", "company website", "investor relations")

Company Info:
{company_info}

Web Content Excerpts:
{web_content}

IMPORTANT: Only use facts from the provided data. If something is uncertain, say so explicitly.
"""

FINANCIAL_ANALYSIS_PROMPT = """You are a senior equity research analyst. Analyze the following historical
financial data for {company_name} ({ticker}).

Write a financial performance summary (3-5 paragraphs) covering:
1. Revenue trajectory and growth trends (total and by segment)
2. Profitability evolution (gross margin, operating margin)
3. Cash flow generation and capital allocation (buybacks, capex)
4. Key financial inflection points
5. Segment trends: Search vs YouTube vs Cloud vs Other — which are accelerating/decelerating?

Historical Financials:
{financials_data}

Segment KPIs:
{kpis_data}

IMPORTANT:
- Reference specific numbers and years
- Calculate and mention growth rates where relevant
- Note any data gaps or limitations
- Distinguish between reported figures and calculated metrics
- All financial figures sourced from SEC EDGAR filings and official Alphabet IR materials
- Figures are in USD
"""

SCENARIO_COMMENTARY_PROMPT = """You are a financial modeler. Given the following 3-case forecast
for {company_name} ({ticker}), provide commentary on each scenario.

For each case (Base, Upside, Downside), write 1-2 paragraphs explaining:
1. What assumptions drive this scenario (Search growth, YouTube growth, Cloud growth, margins)
2. What market or business conditions would need to hold
3. Key risks to the case (regulatory, AI disruption, cloud competition, macro)
4. Implied valuation and what it means

Scenario Assumptions and Forecasts:
{scenario_data}

Historical Context:
{historical_context}

IMPORTANT:
- Be specific about the numbers
- Label each scenario clearly
- These are projections, not predictions — state this clearly
- Note sensitivity of outputs to key assumptions
"""

ADVISORY_PROMPT = """You are a senior investment banking advisor. Based on all the analysis below
for {company_name} ({ticker}), provide strategic and funding advisory recommendations.

Cover these areas:
1. Capital Allocation: How should the company deploy its massive free cash flow? (buybacks, dividends, M&A, CapEx)
2. Strategic Options: AI monetization, Cloud growth levers, YouTube Premium, Waymo commercialization, potential divestitures
3. Regulatory Risk: Antitrust exposure (DOJ, EU), impact on Search and ad business
4. Investor Positioning: How should the company present itself to equity and debt capital providers?
5. Key Risks: What should investors and advisors watch most carefully?

Company Profile:
{positioning}

Financial Summary:
{financial_analysis}

Forecast Scenarios:
{scenario_commentary}

Market Data:
{market_context}

IMPORTANT:
- Provide actionable, specific recommendations
- Tie recommendations to the company's actual financial position
- Note uncertainties and conditional factors
- This is for educational/analytical purposes only, not investment advice
"""

MEMO_PROMPT = """You are a senior analyst writing an investor memo. Compile the following sections
into a cohesive, professional investment memo for {company_name} ({ticker}).

Structure the memo with these sections:
1. Executive Summary (2-3 sentences)
2. Company Overview & Positioning
3. Historical Financial Performance
4. Forecast Scenarios (Base / Upside / Downside)
5. Strategic & Funding Advisory
6. Key Risks & Considerations
7. Disclaimer

Use the following pre-written analysis sections:

=== POSITIONING ===
{positioning}

=== FINANCIAL ANALYSIS ===
{financial_analysis}

=== SCENARIO COMMENTARY ===
{scenario_commentary}

=== ADVISORY ===
{advisory}

IMPORTANT:
- Maintain a professional, analytical tone
- Keep all source citations from the individual sections
- Add an executive summary that synthesizes the key points
- End with a clear disclaimer: "This memo is generated for educational and analytical purposes
  as part of a hackathon project. It does not constitute investment advice. All projections
  are scenario-based estimates, not predictions."
- Format in clean Markdown
"""
