"""Prompt templates for the AI workflow steps.

Citation tags used throughout the memo:
  [SEC]     — SEC EDGAR XBRL filings
  [IR]      — Alphabet Investor Relations (curated segment data)
  [Website] — Official company website / newsroom
  [Market]  — Yahoo Finance market data (retrieved via yfinance)
  [Model]   — Internal forecast model output
"""

POSITIONING_PROMPT = """You are a corporate finance analyst. Based on the following company data and web content,
produce a structured positioning analysis for {company_name} ({ticker}).

Return a JSON object with these exact fields:
- "business_model": 2-3 sentence summary of core business model and value proposition
- "competitive_moat": 2-3 sentence summary of competitive positioning and moat
- "revenue_streams": list of objects, each with "name" (string) and "description" (string), covering Search, YouTube, Cloud, Other
- "geographic_presence": 1-2 sentence summary of target markets and geographic reach
- "strategic_direction": 2-3 sentence summary of strategic direction (AI, Cloud, autonomous vehicles, etc.)
- "key_risks": exactly 3 short risk strings (the most material risks only)

Company Info:
{company_info}

Web Content Excerpts:
{web_content}

IMPORTANT: Only use facts from the provided data. If something is uncertain, say so explicitly.
"""

FINANCIAL_ANALYSIS_PROMPT = """You are a senior equity research analyst. Analyze the following historical
financial data for {company_name} ({ticker}).

Be concise — judges prefer sharp over long.

Structure your output as:
1. One short paragraph (2-3 sentences) on overall revenue and profitability trajectory.
2. A markdown bullet list titled "**Three Key Financial Takeaways**" with exactly 3 bullets.
   Each bullet: one sentence with a specific number, ending with [SEC] or [IR] citation tag.

CITATION RULES — you MUST follow these:
- When citing a number from the financial data, add [SEC] at the end of the sentence.
- When citing segment KPI data, add [IR] at the end of the sentence.
- Do NOT fabricate numbers. Only cite numbers present in the data below.

Historical Financials:
{financials_data}

Segment KPIs:
{kpis_data}

All figures are in USD.
"""

SCENARIO_COMMENTARY_PROMPT = """You are a financial modeler. Given the following 3-case forecast
for {company_name} ({ticker}), provide commentary on each scenario.

Keep each case to ONE tight paragraph (4-6 sentences max).

For each case (Base, Upside, Downside), in that paragraph cover:
1. What assumptions drive this scenario
2. What market conditions would need to hold
3. Key risks to the case
4. Implied valuation context

CITATION RULES:
- All forecast numbers: cite as [Model].
- When comparing to historical figures: cite [SEC] or [IR].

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

Be concise. Structure your output as:

1. **Capital Allocation** — one short paragraph. Cite [SEC] when referencing reported cash/FCF.
2. **Three Strategic Recommendations** — markdown bullet list, exactly 3 bullets, one sentence each.
3. **Investor Positioning** — one short paragraph on how to present the equity/credit story.

Do NOT include a separate "Key Risks" section (risks are handled in the memo compilation step).

CITATION RULES:
- Financial references: [SEC]
- Market positioning / product info: [IR] or [Website]
- Forward-looking inferences: [Model]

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
- This is for educational/analytical purposes only, not investment advice
"""

MEMO_PROMPT = """You are a senior analyst writing a tight investor memo for {company_name} ({ticker}).
Judges prefer shorter, sharper memos. Hit the highlights; do not pad.

Output ONLY the sections below. Do NOT output "## Sources", "## Data Freshness", or "## Disclaimer"
— those are appended automatically after your text.

# {company_name} ({ticker}) — Investor Memo

## Executive Summary
Exactly 3 short bullets (one line each): investment thesis, then two supporting facts with citation tags.

## Company Overview & Positioning
From POSITIONING below, distill **3 key business points** as a bullet list (exactly 3 bullets, one sentence each).
Then one optional short paragraph only if needed for context.

## Historical Financial Performance
Paste FINANCIAL ANALYSIS section below largely as-is (it is already concise). Preserve [SEC]/[IR] tags.

## Forecast Scenarios (Base / Upside / Downside)
Paste SCENARIO COMMENTARY below. Preserve [Model] and [SEC]/[IR] tags. Trim any filler.

## Strategic & Funding Advisory
Paste ADVISORY below. Preserve citation tags.

## Key Risks & Considerations
Exactly 3 bullets — one sentence each — the most material risks across regulation, competition, and macro.
End each bullet with an appropriate citation tag.
Do NOT add a "Sources:" line or any source list here.

---

=== POSITIONING ===
{positioning}

=== FINANCIAL ANALYSIS ===
{financial_analysis}

=== SCENARIO COMMENTARY ===
{scenario_commentary}

=== ADVISORY ===
{advisory}

IMPORTANT:
- Professional, analytical tone
- PRESERVE all inline tags: [SEC], [IR], [Website], [Market], [Model]
- Do NOT add any Sources section, Data Freshness section, or Disclaimer — they are added automatically
- Format in clean Markdown
"""
