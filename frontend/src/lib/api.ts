const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function fetchAPI<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });
  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }
  return res.json();
}

export interface CompanyProfile {
  id: number;
  ticker: string;
  name: string;
  sector?: string;
  industry?: string;
  description?: string;
  hq_location?: string;
  website?: string;
  ir_url?: string;
  cik?: string;
  ceo?: string;
  employees?: number;
  positioning_summary?: string;
}

export interface HistoricalFinancials {
  period: string;
  revenue?: number;
  cost_of_revenue?: number;
  gross_profit?: number;
  gross_margin?: number;
  operating_income?: number;
  operating_margin?: number;
  net_income?: number;
  free_cash_flow?: number;
}

export interface HistoricalKPIs {
  period: string;
  search_revenue?: number;
  youtube_revenue?: number;
  cloud_revenue?: number;
  subscriptions_platforms_devices_revenue?: number;
  other_bets_revenue?: number;
  tac?: number;
  cloud_operating_income?: number;
}

export interface MarketData {
  date: string;
  close_price?: number;
  volume?: number;
  market_cap?: number;
}

export interface ScenarioAssumptions {
  company_ticker?: string;
  case_name: string;
  year: number;
  search_growth_rate?: number;
  youtube_growth_rate?: number;
  cloud_growth_rate?: number;
  other_google_growth_rate?: number;
  gross_margin?: number;
  operating_margin?: number;
  capex_pct_revenue?: number;
  tax_rate?: number;
}

export interface ForecastOutput {
  case_name: string;
  year: number;
  search_revenue?: number;
  youtube_revenue?: number;
  cloud_revenue?: number;
  other_revenue?: number;
  total_revenue?: number;
  gross_profit?: number;
  gross_margin?: number;
  operating_income?: number;
  operating_margin?: number;
  free_cash_flow?: number;
  ev_revenue_multiple?: number;
  implied_ev?: number;
}

export interface DCFResult {
  case_name: string;
  wacc: number;
  terminal_growth_rate: number;
  pv_fcfs: number;
  terminal_value: number;
  pv_terminal_value: number;
  dcf_enterprise_value: number;
}

export interface PipelineLog {
  step_name: string;
  step_order: number;
  status: string;
  started_at?: string;
  completed_at?: string;
  duration_seconds?: number;
  output_summary?: string;
  error_message?: string;
}

export interface GeneratedReport {
  id: number;
  report_type: string;
  title?: string;
  content_md?: string;
  citations_json?: string;
  generated_at?: string;
  model_used?: string;
  evaluation_json?: string;
}

export interface MemoEvaluation {
  factual_grounding: number;
  citation_coverage: number;
  completeness: number;
  analytical_depth: number;
  professional_tone: number;
  overall_score: number;
  strengths: string[];
  improvements: string[];
}

export const api = {
  getProfile: (ticker: string) =>
    fetchAPI<CompanyProfile>(`/api/company/profile/${ticker}`),

  getFinancials: (ticker: string) =>
    fetchAPI<HistoricalFinancials[]>(`/api/analysis/financials/${ticker}`),

  getKPIs: (ticker: string) =>
    fetchAPI<HistoricalKPIs[]>(`/api/analysis/kpis/${ticker}`),

  getMarketData: (ticker: string) =>
    fetchAPI<MarketData[]>(`/api/analysis/market/${ticker}`),

  getScenarios: (ticker: string) =>
    fetchAPI<{
      assumptions: ScenarioAssumptions[];
      forecasts: ForecastOutput[];
      dcf: DCFResult[];
    }>(`/api/analysis/scenarios/${ticker}`),

  runPipeline: (ticker: string) =>
    fetchAPI<{ status: string; run_id: string }>(
      `/api/pipeline/run/${ticker}`,
      { method: "POST" },
    ),

  getPipelineStatus: (runId: string) =>
    fetchAPI<PipelineLog[]>(`/api/pipeline/status/${runId}`),

  getPipelineLogs: (ticker: string) =>
    fetchAPI<PipelineLog[]>(`/api/pipeline/logs/${ticker}`),

  runForecast: (ticker: string) =>
    fetchAPI<Record<string, unknown>>(
      `/api/analysis/scenarios/${ticker}/run`,
      { method: "POST" },
    ),

  generateReport: (ticker: string) =>
    fetchAPI<{ content_md: string; citations: unknown[]; run_id: string }>(
      `/api/reports/${ticker}/generate`,
      { method: "POST" },
    ),

  generateAgenticReport: (ticker: string) =>
    fetchAPI<{
      content_md: string;
      citations: unknown[];
      run_id: string;
      tool_trace: unknown[];
    }>(`/api/reports/${ticker}/generate-agentic`, { method: "POST" }),

  getLatestReport: (ticker: string) =>
    fetchAPI<GeneratedReport>(`/api/reports/${ticker}/latest`),

  evaluateReport: (ticker: string) =>
    fetchAPI<MemoEvaluation>(`/api/reports/${ticker}/evaluate`, {
      method: "POST",
    }),

  updateAssumptions: (ticker: string, assumptions: ScenarioAssumptions[]) =>
    fetchAPI<Record<string, unknown>>(
      `/api/analysis/scenarios/${ticker}/assumptions`,
      { method: "PUT", body: JSON.stringify(assumptions) },
    ),

  getReportPdfUrl: (ticker: string) => `${API_BASE}/api/reports/${ticker}/pdf`,

  getExcelModelUrl: (ticker: string) =>
    `${API_BASE}/api/reports/${ticker}/excel-model`,

  getOnePagerUrl: (ticker: string) =>
    `${API_BASE}/api/reports/${ticker}/one-pager`,
};
