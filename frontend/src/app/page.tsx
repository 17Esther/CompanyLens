"use client";

import { useState, useCallback, useEffect } from "react";
import {
  api,
  CompanyProfile,
  HistoricalFinancials,
  HistoricalKPIs,
  ForecastOutput,
  ScenarioAssumptions,
  DCFResult,
  PipelineLog,
  GeneratedReport,
} from "@/lib/api";
import CompanyOverview from "@/components/CompanyOverview";
import FinancialCharts from "@/components/FinancialCharts";
import ScenarioModel from "@/components/ScenarioModel";
import MemoViewer from "@/components/MemoViewer";
import PipelineStatus from "@/components/PipelineStatus";

type Tab = "overview" | "financials" | "scenarios" | "memo";

export default function Home() {
  const [ticker] = useState("GOOGL");
  const [activeTab, setActiveTab] = useState<Tab>("overview");

  const [profile, setProfile] = useState<CompanyProfile | null>(null);
  const [financials, setFinancials] = useState<HistoricalFinancials[]>([]);
  const [kpis, setKpis] = useState<HistoricalKPIs[]>([]);
  const [forecasts, setForecasts] = useState<ForecastOutput[]>([]);
  const [assumptions, setAssumptions] = useState<ScenarioAssumptions[]>([]);
  const [dcf, setDcf] = useState<DCFResult[]>([]);
  const [report, setReport] = useState<GeneratedReport | null>(null);
  const [pipelineLogs, setPipelineLogs] = useState<PipelineLog[]>([]);

  const [pipelineRunning, setPipelineRunning] = useState(false);
  const [forecastRunning, setForecastRunning] = useState(false);
  const [memoGenerating, setMemoGenerating] = useState(false);
  const [assumptionsSaving, setAssumptionsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadAllData = useCallback(async () => {
    try {
      const [p, f, k, s, logs] = await Promise.all([
        api.getProfile(ticker).catch(() => null),
        api.getFinancials(ticker).catch(() => []),
        api.getKPIs(ticker).catch(() => []),
        api.getScenarios(ticker).catch(() => ({ assumptions: [], forecasts: [] })),
        api.getPipelineLogs(ticker).catch(() => []),
      ]);
      if (p) setProfile(p);
      setFinancials(f);
      setKpis(k);
      setForecasts(s.forecasts);
      setAssumptions(s.assumptions);
      setDcf(s.dcf || []);
      setPipelineLogs(logs);
    } catch (e) {
      console.error("Failed to load data", e);
    }
  }, [ticker]);

  const loadLatestReport = useCallback(async () => {
    try {
      const r = await api.getLatestReport(ticker);
      if (r) setReport(r);
    } catch {
      // no existing report yet
    }
  }, [ticker]);

  useEffect(() => {
    loadAllData();
    loadLatestReport();
  }, [loadAllData, loadLatestReport]);

  const runPipeline = async () => {
    setError(null);
    setPipelineRunning(true);
    try {
      const { run_id } = await api.runPipeline(ticker);

      let done = false;
      for (let i = 0; i < 30; i++) {
        await new Promise((r) => setTimeout(r, 2000));
        const logs = await api.getPipelineStatus(run_id);
        setPipelineLogs(logs);
        const allDone = logs.length >= 5 && logs.every(
          (l) => l.status === "completed" || l.status === "failed"
        );
        if (allDone) {
          done = true;
          break;
        }
      }

      await loadAllData();
      if (!done) setError("Pipeline may still be running in background.");
    } catch (e: unknown) {
      setError(`Pipeline failed: ${e instanceof Error ? e.message : String(e)}`);
    } finally {
      setPipelineRunning(false);
    }
  };

  const runForecast = async () => {
    setForecastRunning(true);
    setError(null);
    try {
      await api.runForecast(ticker);
      const s = await api.getScenarios(ticker);
      setForecasts(s.forecasts);
      setAssumptions(s.assumptions);
      setDcf(s.dcf || []);
    } catch (e: unknown) {
      setError(`Forecast failed: ${e instanceof Error ? e.message : String(e)}`);
    } finally {
      setForecastRunning(false);
    }
  };

  const generateMemo = async () => {
    setMemoGenerating(true);
    setError(null);
    try {
      const result = await api.generateReport(ticker);
      setReport({
        id: 0,
        report_type: "memo",
        title: `${profile?.name || ticker} — Investor Memo`,
        content_md: result.content_md,
        citations_json: JSON.stringify(result.citations),
        model_used: "gemini-2.5-flash",
        generated_at: new Date().toISOString(),
      });

      if (result.run_id) {
        const logs = await api.getPipelineStatus(result.run_id);
        setPipelineLogs((prev) => [...prev, ...logs]);
      }
    } catch (e: unknown) {
      setError(`Memo generation failed: ${e instanceof Error ? e.message : String(e)}`);
    } finally {
      setMemoGenerating(false);
    }
  };

  const saveAssumptions = async (updated: ScenarioAssumptions[]) => {
    setAssumptionsSaving(true);
    setError(null);
    try {
      const withTicker = updated.map((a) => ({
        ...a,
        company_ticker: a.company_ticker || ticker,
      }));
      await api.updateAssumptions(ticker, withTicker);
      const s = await api.getScenarios(ticker);
      setForecasts(s.forecasts);
      setAssumptions(s.assumptions);
      setDcf(s.dcf || []);
    } catch (e: unknown) {
      setError(`Save failed: ${e instanceof Error ? e.message : String(e)}`);
    } finally {
      setAssumptionsSaving(false);
    }
  };

  const tabs: { id: Tab; label: string }[] = [
    { id: "overview", label: "Overview" },
    { id: "financials", label: "Financials" },
    { id: "scenarios", label: "Scenarios" },
    { id: "memo", label: "Investor Memo" },
  ];

  return (
    <div className="min-h-screen bg-zinc-950 text-white">
      {/* Header */}
      <header className="border-b border-zinc-800 bg-zinc-900/80 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="h-8 w-8 rounded-lg bg-emerald-500/20 flex items-center justify-center">
              <span className="text-emerald-400 font-bold text-sm">CL</span>
            </div>
            <div>
              <h1 className="text-lg font-bold">CompanyLens</h1>
              <p className="text-xs text-zinc-500">Corporate Finance Autopilot</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="px-3 py-1.5 rounded-lg bg-zinc-800 text-sm text-zinc-300 border border-zinc-700">
              {ticker}
            </div>
            <button
              onClick={runPipeline}
              disabled={pipelineRunning}
              className="px-4 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:bg-zinc-700 disabled:text-zinc-500 text-sm font-medium transition-colors"
            >
              {pipelineRunning ? "Running..." : "Run Pipeline"}
            </button>
            <button
              onClick={runForecast}
              disabled={forecastRunning || financials.length === 0}
              className="px-4 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:bg-zinc-700 disabled:text-zinc-500 text-sm font-medium transition-colors"
            >
              {forecastRunning ? "Computing..." : "Build Forecast"}
            </button>
            <button
              onClick={generateMemo}
              disabled={memoGenerating || financials.length === 0}
              className="px-4 py-1.5 rounded-lg bg-purple-600 hover:bg-purple-500 disabled:bg-zinc-700 disabled:text-zinc-500 text-sm font-medium transition-colors"
            >
              {memoGenerating ? "Generating..." : "Generate Memo"}
            </button>
          </div>
        </div>
      </header>

      {/* Error banner */}
      {error && (
        <div className="max-w-7xl mx-auto px-6 pt-4">
          <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-400 text-sm">
            {error}
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="max-w-7xl mx-auto px-6 pt-6">
        <div className="flex gap-1 border-b border-zinc-800">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-4 py-2 text-sm font-medium transition-colors border-b-2 ${
                activeTab === tab.id
                  ? "text-emerald-400 border-emerald-400"
                  : "text-zinc-500 border-transparent hover:text-zinc-300"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Content */}
      <main className="max-w-7xl mx-auto px-6 py-6 space-y-6">
        {activeTab === "overview" && (
          <>
            <CompanyOverview profile={profile} />
            <PipelineStatus logs={pipelineLogs} />
          </>
        )}

        {activeTab === "financials" && (
          <FinancialCharts financials={financials} kpis={kpis} />
        )}

        {activeTab === "scenarios" && (
          <ScenarioModel
            forecasts={forecasts}
            assumptions={assumptions}
            dcf={dcf}
            onSaveAssumptions={saveAssumptions}
            isSaving={assumptionsSaving}
          />
        )}

        {activeTab === "memo" && (
          <MemoViewer report={report} isGenerating={memoGenerating} ticker={ticker} />
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-zinc-800 mt-12">
        <div className="max-w-7xl mx-auto px-6 py-4 text-xs text-zinc-600">
          <p>
            CompanyLens — Hackathon Project. Outputs are for educational/analytical
            purposes only and do not constitute investment advice. Data sourced from
            SEC EDGAR, Alphabet Investor Relations, and yfinance.
          </p>
        </div>
      </footer>
    </div>
  );
}
