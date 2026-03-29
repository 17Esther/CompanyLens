"""Generate a print-ready corporate one-pager HTML summary."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.company import CompanyProfile
from app.models.financials import HistoricalFinancials, HistoricalKPIs, MarketData
from app.models.scenarios import ForecastOutput
from app.analysis.forecast import compute_dcf


def _fmt(val, kind="money"):
    if val is None:
        return "N/A"
    if kind == "money":
        if abs(val) >= 1e12:
            return f"${val / 1e12:,.2f}T"
        if abs(val) >= 1e9:
            return f"${val / 1e9:,.1f}B"
        if abs(val) >= 1e6:
            return f"${val / 1e6:,.0f}M"
        return f"${val:,.0f}"
    if kind == "pct":
        return f"{val * 100:.1f}%"
    if kind == "int":
        return f"{int(val):,}"
    return str(val)


ONE_PAGER_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
  @media print {{ @page {{ margin: 0.6in; size: A4; }} }}
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ font-family: 'Helvetica Neue', Arial, sans-serif; color: #1a1a1a;
         max-width: 900px; margin: 0 auto; padding: 32px 24px; line-height: 1.45; }}
  .header {{ display: flex; justify-content: space-between; align-items: flex-end;
             border-bottom: 3px solid #10b981; padding-bottom: 12px; margin-bottom: 20px; }}
  .header h1 {{ font-size: 22px; color: #111; }}
  .header .sub {{ font-size: 12px; color: #666; }}
  .header .meta {{ text-align: right; font-size: 11px; color: #888; }}
  .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 18px; }}
  .card {{ border: 1px solid #e5e7eb; border-radius: 8px; padding: 14px; }}
  .card h3 {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.6px;
              color: #10b981; margin-bottom: 8px; font-weight: 700; }}
  .card-full {{ grid-column: 1 / -1; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
  th {{ text-align: left; padding: 4px 6px; border-bottom: 2px solid #e5e7eb;
       font-size: 10px; text-transform: uppercase; color: #888; font-weight: 600; }}
  td {{ padding: 4px 6px; border-bottom: 1px solid #f3f4f6; }}
  td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  th.num {{ text-align: right; }}
  .kpi {{ text-align: center; }}
  .kpi .val {{ font-size: 22px; font-weight: 700; color: #111; }}
  .kpi .label {{ font-size: 10px; color: #888; text-transform: uppercase; letter-spacing: 0.5px; }}
  .kpi-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }}
  .case-up {{ color: #10b981; }}
  .case-base {{ color: #6366f1; }}
  .case-down {{ color: #ef4444; }}
  .disclaimer {{ margin-top: 20px; padding: 10px 14px; background: #f9fafb;
                 border-left: 3px solid #10b981; font-size: 10px; color: #888; }}
  .footer {{ margin-top: 12px; font-size: 9px; color: #aaa; text-align: center; }}
</style>
</head>
<body>

<div class="header">
  <div>
    <h1>{company_name} ({ticker})</h1>
    <div class="sub">{sector} · {industry}</div>
  </div>
  <div class="meta">
    Corporate One-Pager<br>
    Generated {date}
  </div>
</div>

<!-- Key metrics -->
<div class="card card-full" style="margin-bottom:16px">
  <div class="kpi-grid">
    <div class="kpi"><div class="val">{market_cap}</div><div class="label">Market Cap</div></div>
    <div class="kpi"><div class="val">{latest_revenue}</div><div class="label">Revenue (LTM)</div></div>
    <div class="kpi"><div class="val">{latest_margin}</div><div class="label">Op. Margin</div></div>
    <div class="kpi"><div class="val">{latest_fcf}</div><div class="label">Free Cash Flow</div></div>
  </div>
</div>

<div class="grid">

  <!-- Company overview -->
  <div class="card">
    <h3>Company Overview</h3>
    <table>
      <tr><td><strong>HQ</strong></td><td>{hq}</td></tr>
      <tr><td><strong>CEO</strong></td><td>{ceo}</td></tr>
      <tr><td><strong>Employees</strong></td><td>{employees}</td></tr>
      <tr><td><strong>Website</strong></td><td>{website}</td></tr>
    </table>
    {description_block}
  </div>

  <!-- Segment revenue -->
  <div class="card">
    <h3>Revenue by Segment (Latest Year)</h3>
    {segment_table}
  </div>

  <!-- Historical financials -->
  <div class="card card-full">
    <h3>Historical Financial Summary</h3>
    {financials_table}
  </div>

  <!-- Forecast scenarios -->
  <div class="card card-full">
    <h3>3-Year Forecast Scenarios</h3>
    {forecast_table}
  </div>

  <!-- DCF valuation -->
  <div class="card card-full">
    <h3>DCF Valuation Summary</h3>
    {dcf_table}
  </div>

</div>

<div class="disclaimer">
  <strong>Disclaimer:</strong> This one-pager is generated for educational/analytical purposes only and does not constitute
  investment advice. Data sourced from SEC EDGAR, official company filings, yfinance, and curated public sources.
  Outputs should be independently verified. Label uncertainty; do not treat projections as facts.
</div>

<div class="footer">CompanyLens — Corporate Finance Autopilot · Hackathon Project</div>

</body>
</html>"""


def _build_financials_table(rows: list[HistoricalFinancials]) -> str:
    sorted_rows = sorted(rows, key=lambda x: x.period)[-6:]
    if not sorted_rows:
        return "<p style='font-size:12px;color:#888'>No historical data available.</p>"
    html = "<table><tr><th>Year</th><th class='num'>Revenue</th><th class='num'>Gross Margin</th>"
    html += "<th class='num'>Op. Income</th><th class='num'>Op. Margin</th><th class='num'>Net Income</th><th class='num'>FCF</th></tr>"
    for r in sorted_rows:
        html += f"<tr><td>{r.period}</td>"
        html += f"<td class='num'>{_fmt(r.revenue)}</td>"
        html += f"<td class='num'>{_fmt(r.gross_margin, 'pct')}</td>"
        html += f"<td class='num'>{_fmt(r.operating_income)}</td>"
        html += f"<td class='num'>{_fmt(r.operating_margin, 'pct')}</td>"
        html += f"<td class='num'>{_fmt(r.net_income)}</td>"
        html += f"<td class='num'>{_fmt(r.free_cash_flow)}</td></tr>"
    html += "</table>"
    return html


def _build_segment_table(kpis: list[HistoricalKPIs]) -> str:
    if not kpis:
        return "<p style='font-size:12px;color:#888'>No segment data available.</p>"
    latest = sorted(kpis, key=lambda x: x.period)[-1]
    segments = [
        ("Google Search", latest.search_revenue),
        ("YouTube Ads", latest.youtube_revenue),
        ("Google Cloud", latest.cloud_revenue),
        ("Subs/Platforms/Devices", latest.subscriptions_platforms_devices_revenue),
        ("Other Bets", latest.other_bets_revenue),
    ]
    html = "<table><tr><th>Segment</th><th class='num'>Revenue</th></tr>"
    for name, val in segments:
        if val:
            html += f"<tr><td>{name}</td><td class='num'>{_fmt(val)}</td></tr>"
    html += "</table>"
    return html


def _build_forecast_table(forecasts: list[ForecastOutput]) -> str:
    if not forecasts:
        return "<p style='font-size:12px;color:#888'>No forecast data. Run Build Forecast first.</p>"
    sorted_f = sorted(forecasts, key=lambda x: (x.case_name, x.year))
    case_class = {"upside": "case-up", "base": "case-base", "downside": "case-down"}
    html = "<table><tr><th>Case</th><th>Year</th><th class='num'>Revenue</th>"
    html += "<th class='num'>Op. Margin</th><th class='num'>FCF</th><th class='num'>Implied EV</th></tr>"
    for f in sorted_f:
        cls = case_class.get(f.case_name, "")
        html += f"<tr><td class='{cls}'><strong>{f.case_name}</strong></td><td>{f.year}</td>"
        html += f"<td class='num'>{_fmt(f.total_revenue)}</td>"
        html += f"<td class='num'>{_fmt(f.operating_margin, 'pct')}</td>"
        html += f"<td class='num'>{_fmt(f.free_cash_flow)}</td>"
        html += f"<td class='num'>{_fmt(f.implied_ev)}</td></tr>"
    html += "</table>"
    return html


def _build_dcf_table(dcf_results: list[dict]) -> str:
    if not dcf_results:
        return "<p style='font-size:12px;color:#888'>No DCF results available.</p>"
    case_class = {"upside": "case-up", "base": "case-base", "downside": "case-down"}
    html = "<table><tr><th>Case</th><th class='num'>WACC</th><th class='num'>Terminal Growth</th>"
    html += "<th class='num'>PV of FCFs</th><th class='num'>Terminal Value</th><th class='num'>Enterprise Value</th></tr>"
    for d in dcf_results:
        cls = case_class.get(d["case_name"], "")
        html += f"<tr><td class='{cls}'><strong>{d['case_name']}</strong></td>"
        html += f"<td class='num'>{_fmt(d['wacc'], 'pct')}</td>"
        html += f"<td class='num'>{_fmt(d['terminal_growth_rate'], 'pct')}</td>"
        html += f"<td class='num'>{_fmt(d['pv_fcfs'])}</td>"
        html += f"<td class='num'>{_fmt(d['terminal_value'])}</td>"
        html += f"<td class='num'><strong>{_fmt(d['dcf_enterprise_value'])}</strong></td></tr>"
    html += "</table>"
    return html


def generate_one_pager_html(ticker: str, db: Session) -> str:
    """Build a self-contained HTML corporate one-pager."""
    profile = db.query(CompanyProfile).filter(CompanyProfile.ticker == ticker).first()
    company_name = profile.name if profile else ticker

    financials = (
        db.query(HistoricalFinancials)
        .filter(HistoricalFinancials.company_ticker == ticker,
                HistoricalFinancials.period_type == "annual")
        .order_by(HistoricalFinancials.period)
        .all()
    )
    kpis = (
        db.query(HistoricalKPIs)
        .filter(HistoricalKPIs.company_ticker == ticker)
        .order_by(HistoricalKPIs.period)
        .all()
    )
    forecasts = (
        db.query(ForecastOutput)
        .filter(ForecastOutput.company_ticker == ticker)
        .order_by(ForecastOutput.case_name, ForecastOutput.year)
        .all()
    )
    dcf = compute_dcf(ticker, db)

    latest_market = (
        db.query(MarketData)
        .filter(MarketData.company_ticker == ticker)
        .order_by(MarketData.date.desc())
        .first()
    )

    latest_fin = financials[-1] if financials else None

    desc = ""
    if profile and profile.description:
        short = profile.description[:300]
        if len(profile.description) > 300:
            short += "..."
        desc = f"<p style='font-size:11px;color:#555;margin-top:8px'>{short}</p>"

    return ONE_PAGER_TEMPLATE.format(
        title=f"{company_name} ({ticker}) — One-Pager",
        company_name=company_name,
        ticker=ticker,
        sector=profile.sector or "—" if profile else "—",
        industry=profile.industry or "—" if profile else "—",
        date=datetime.utcnow().strftime("%Y-%m-%d"),
        market_cap=_fmt(latest_market.market_cap if latest_market else None),
        latest_revenue=_fmt(latest_fin.revenue if latest_fin else None),
        latest_margin=_fmt(latest_fin.operating_margin if latest_fin else None, "pct"),
        latest_fcf=_fmt(latest_fin.free_cash_flow if latest_fin else None),
        hq=profile.hq_location or "—" if profile else "—",
        ceo=profile.ceo or "—" if profile else "—",
        employees=_fmt(profile.employees, "int") if profile and profile.employees else "—",
        website=profile.website or "—" if profile else "—",
        description_block=desc,
        segment_table=_build_segment_table(kpis),
        financials_table=_build_financials_table(financials),
        forecast_table=_build_forecast_table(forecasts),
        dcf_table=_build_dcf_table(dcf),
    )
