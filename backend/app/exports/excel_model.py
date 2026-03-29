"""Generate a multi-sheet Excel financial model workbook for a company."""

import io
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side, numbers
from sqlalchemy.orm import Session

from app.models.company import CompanyProfile
from app.models.financials import HistoricalFinancials, HistoricalKPIs, MarketData
from app.models.scenarios import ScenarioAssumptions, ForecastOutput
from app.analysis.forecast import compute_dcf

HEADER_FONT = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
HEADER_FILL = PatternFill(start_color="10B981", end_color="10B981", fill_type="solid")
SECTION_FONT = Font(name="Calibri", bold=True, size=12)
THIN_BORDER = Border(
    bottom=Side(style="thin", color="DDDDDD"),
)
PCT_FORMAT = "0.0%"
NUM_FORMAT = '#,##0'
MONEY_FORMAT = '#,##0'


def _style_header_row(ws, col_count: int):
    for col in range(1, col_count + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", wrap_text=True)


def _auto_width(ws):
    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            val = str(cell.value) if cell.value is not None else ""
            max_len = max(max_len, len(val))
        ws.column_dimensions[col_letter].width = min(max_len + 4, 30)


def _add_profile_sheet(wb: Workbook, profile: CompanyProfile):
    ws = wb.create_sheet("Company Profile")
    fields = [
        ("Ticker", profile.ticker),
        ("Name", profile.name),
        ("Sector", profile.sector),
        ("Industry", profile.industry),
        ("HQ Location", profile.hq_location),
        ("Website", profile.website),
        ("IR URL", profile.ir_url),
        ("CIK", profile.cik),
        ("CEO", profile.ceo),
        ("Employees", profile.employees),
        ("Description", profile.description),
    ]
    ws.append(["Field", "Value"])
    _style_header_row(ws, 2)
    for label, val in fields:
        ws.append([label, val])
    if profile.positioning_summary:
        ws.append([])
        ws.append(["Positioning Summary"])
        ws.cell(row=ws.max_row, column=1).font = SECTION_FONT
        ws.append([profile.positioning_summary])
    _auto_width(ws)


def _add_financials_sheet(wb: Workbook, rows: list[HistoricalFinancials]):
    ws = wb.create_sheet("Historical Financials")
    headers = [
        "Period", "Revenue", "Cost of Revenue", "Gross Profit", "Gross Margin",
        "R&D Expense", "SG&A Expense", "Operating Income", "Operating Margin",
        "Net Income", "Free Cash Flow", "Total Assets", "Total Debt", "Cash",
    ]
    ws.append(headers)
    _style_header_row(ws, len(headers))
    for r in sorted(rows, key=lambda x: x.period):
        ws.append([
            r.period, r.revenue, r.cost_of_revenue, r.gross_profit, r.gross_margin,
            r.rd_expense, r.sga_expense, r.operating_income, r.operating_margin,
            r.net_income, r.free_cash_flow, r.total_assets, r.total_debt,
            r.cash_and_equivalents,
        ])
    for row in ws.iter_rows(min_row=2, min_col=2, max_col=4):
        for cell in row:
            cell.number_format = MONEY_FORMAT
    for row in ws.iter_rows(min_row=2, min_col=5, max_col=5):
        for cell in row:
            cell.number_format = PCT_FORMAT
    for row in ws.iter_rows(min_row=2, min_col=6, max_col=8):
        for cell in row:
            cell.number_format = MONEY_FORMAT
    for row in ws.iter_rows(min_row=2, min_col=9, max_col=9):
        for cell in row:
            cell.number_format = PCT_FORMAT
    for row in ws.iter_rows(min_row=2, min_col=10, max_col=14):
        for cell in row:
            cell.number_format = MONEY_FORMAT
    _auto_width(ws)


def _add_kpis_sheet(wb: Workbook, rows: list[HistoricalKPIs]):
    ws = wb.create_sheet("Segment KPIs")
    headers = [
        "Period", "Search Revenue", "YouTube Revenue", "Cloud Revenue",
        "Subs/Platforms Revenue", "Other Bets Revenue", "TAC",
        "Cloud Operating Income",
    ]
    ws.append(headers)
    _style_header_row(ws, len(headers))
    for r in sorted(rows, key=lambda x: x.period):
        ws.append([
            r.period, r.search_revenue, r.youtube_revenue, r.cloud_revenue,
            r.subscriptions_platforms_devices_revenue, r.other_bets_revenue,
            r.tac, r.cloud_operating_income,
        ])
    for row in ws.iter_rows(min_row=2, min_col=2, max_col=8):
        for cell in row:
            cell.number_format = MONEY_FORMAT
    _auto_width(ws)


def _add_assumptions_sheet(wb: Workbook, rows: list[ScenarioAssumptions]):
    ws = wb.create_sheet("Scenario Assumptions")
    headers = [
        "Case", "Year", "Search Growth", "YouTube Growth", "Cloud Growth",
        "Other Growth", "Gross Margin", "Operating Margin", "CapEx % Rev", "Tax Rate",
    ]
    ws.append(headers)
    _style_header_row(ws, len(headers))
    for r in sorted(rows, key=lambda x: (x.case_name, x.year)):
        ws.append([
            r.case_name, r.year, r.search_growth_rate, r.youtube_growth_rate,
            r.cloud_growth_rate, r.other_google_growth_rate, r.gross_margin,
            r.operating_margin, r.capex_pct_revenue, r.tax_rate,
        ])
    for row in ws.iter_rows(min_row=2, min_col=3, max_col=10):
        for cell in row:
            cell.number_format = PCT_FORMAT
    _auto_width(ws)


def _add_forecasts_sheet(wb: Workbook, rows: list[ForecastOutput]):
    ws = wb.create_sheet("Forecast Output")
    headers = [
        "Case", "Year", "Search Rev", "YouTube Rev", "Cloud Rev", "Other Rev",
        "Total Revenue", "Gross Profit", "Gross Margin", "Operating Income",
        "Operating Margin", "Free Cash Flow", "EV/Rev Multiple", "Implied EV",
    ]
    ws.append(headers)
    _style_header_row(ws, len(headers))
    for r in sorted(rows, key=lambda x: (x.case_name, x.year)):
        ws.append([
            r.case_name, r.year, r.search_revenue, r.youtube_revenue,
            r.cloud_revenue, r.other_revenue, r.total_revenue, r.gross_profit,
            r.gross_margin, r.operating_income, r.operating_margin,
            r.free_cash_flow, r.ev_revenue_multiple, r.implied_ev,
        ])
    for row in ws.iter_rows(min_row=2, min_col=3, max_col=8):
        for cell in row:
            cell.number_format = MONEY_FORMAT
    for row in ws.iter_rows(min_row=2, min_col=9, max_col=9):
        for cell in row:
            cell.number_format = PCT_FORMAT
    for row in ws.iter_rows(min_row=2, min_col=10, max_col=10):
        for cell in row:
            cell.number_format = MONEY_FORMAT
    for row in ws.iter_rows(min_row=2, min_col=11, max_col=11):
        for cell in row:
            cell.number_format = PCT_FORMAT
    for row in ws.iter_rows(min_row=2, min_col=12, max_col=14):
        for cell in row:
            cell.number_format = MONEY_FORMAT
    _auto_width(ws)


def _add_dcf_sheet(wb: Workbook, dcf_results: list[dict]):
    ws = wb.create_sheet("DCF Valuation")
    headers = [
        "Case", "WACC", "Terminal Growth", "PV of FCFs",
        "Terminal Value", "PV of Terminal Value", "DCF Enterprise Value",
    ]
    ws.append(headers)
    _style_header_row(ws, len(headers))
    for d in dcf_results:
        ws.append([
            d["case_name"], d["wacc"], d["terminal_growth_rate"],
            d["pv_fcfs"], d["terminal_value"], d["pv_terminal_value"],
            d["dcf_enterprise_value"],
        ])
    for row in ws.iter_rows(min_row=2, min_col=2, max_col=3):
        for cell in row:
            cell.number_format = PCT_FORMAT
    for row in ws.iter_rows(min_row=2, min_col=4, max_col=7):
        for cell in row:
            cell.number_format = MONEY_FORMAT
    _auto_width(ws)


def _add_cover_sheet(wb: Workbook, ticker: str, company_name: str):
    ws = wb.active
    ws.title = "Cover"
    ws.merge_cells("A2:D2")
    title_cell = ws["A2"]
    title_cell.value = f"{company_name} ({ticker}) — Financial Model"
    title_cell.font = Font(name="Calibri", bold=True, size=18, color="10B981")

    ws["A4"] = "Generated by CompanyLens"
    ws["A4"].font = Font(name="Calibri", size=11, color="888888")
    ws["A5"] = f"Date: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}"
    ws["A5"].font = Font(name="Calibri", size=11, color="888888")

    ws["A7"] = "Sheets:"
    ws["A7"].font = SECTION_FONT
    sheets_info = [
        ("Company Profile", "Company overview, sector, description"),
        ("Historical Financials", "Annual income statement & balance sheet items"),
        ("Segment KPIs", "Revenue by business segment + TAC + Cloud P&L"),
        ("Scenario Assumptions", "Base / Upside / Downside driver inputs"),
        ("Forecast Output", "Projected revenue, margins, FCF by scenario"),
        ("DCF Valuation", "WACC-discounted enterprise value per case"),
    ]
    for i, (name, desc) in enumerate(sheets_info, 8):
        ws[f"A{i}"] = name
        ws[f"A{i}"].font = Font(name="Calibri", bold=True, size=11)
        ws[f"B{i}"] = desc

    ws["A16"] = "DISCLAIMER: This model is generated for educational/analytical purposes only."
    ws["A16"].font = Font(name="Calibri", italic=True, size=10, color="999999")
    ws["A17"] = "Outputs do not constitute investment advice. Data sourced from SEC EDGAR, Alphabet IR, and yfinance."
    ws["A17"].font = Font(name="Calibri", italic=True, size=10, color="999999")

    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 55


def generate_excel_model(ticker: str, db: Session) -> io.BytesIO:
    """Build a multi-sheet Excel workbook with all financial model data."""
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
    assumptions = (
        db.query(ScenarioAssumptions)
        .filter(ScenarioAssumptions.company_ticker == ticker)
        .order_by(ScenarioAssumptions.case_name, ScenarioAssumptions.year)
        .all()
    )
    forecasts = (
        db.query(ForecastOutput)
        .filter(ForecastOutput.company_ticker == ticker)
        .order_by(ForecastOutput.case_name, ForecastOutput.year)
        .all()
    )
    dcf = compute_dcf(ticker, db)

    wb = Workbook()
    _add_cover_sheet(wb, ticker, company_name)
    if profile:
        _add_profile_sheet(wb, profile)
    if financials:
        _add_financials_sheet(wb, financials)
    if kpis:
        _add_kpis_sheet(wb, kpis)
    if assumptions:
        _add_assumptions_sheet(wb, assumptions)
    if forecasts:
        _add_forecasts_sheet(wb, forecasts)
    if dcf:
        _add_dcf_sheet(wb, dcf)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf
