"use client";

import { useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import { ForecastOutput, ScenarioAssumptions, DCFResult, api } from "@/lib/api";

const CASE_COLORS: Record<string, string> = {
  upside: "#10b981",
  base: "#6366f1",
  downside: "#ef4444",
};

const EDITABLE_FIELDS = [
  { key: "search_growth_rate", label: "Search Growth" },
  { key: "youtube_growth_rate", label: "YouTube Growth" },
  { key: "cloud_growth_rate", label: "Cloud Growth" },
  { key: "other_google_growth_rate", label: "Other Growth" },
  { key: "gross_margin", label: "Gross Margin" },
  { key: "operating_margin", label: "Op Margin" },
] as const;

type FieldKey = (typeof EDITABLE_FIELDS)[number]["key"];

function pct(val: number | undefined) {
  if (val === undefined || val === null) return "—";
  return `${(val * 100).toFixed(1)}%`;
}

export default function ScenarioModel({
  forecasts,
  assumptions,
  dcf,
  onSaveAssumptions,
  isSaving,
  ticker,
}: {
  forecasts: ForecastOutput[];
  assumptions: ScenarioAssumptions[];
  dcf?: DCFResult[];
  onSaveAssumptions?: (updated: ScenarioAssumptions[]) => void;
  isSaving?: boolean;
  ticker?: string;
}) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState<ScenarioAssumptions[]>([]);

  if (forecasts.length === 0) {
    return (
      <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-6">
        <p className="text-zinc-500">
          No forecast data yet. Run the pipeline and forecast first.
        </p>
      </div>
    );
  }

  const startEditing = () => {
    setDraft(assumptions.map((a) => ({ ...a })));
    setEditing(true);
  };

  const cancelEditing = () => {
    setEditing(false);
    setDraft([]);
  };

  const updateField = (index: number, field: FieldKey, rawValue: string) => {
    const val = parseFloat(rawValue) / 100;
    setDraft((prev) => {
      const next = [...prev];
      next[index] = { ...next[index], [field]: isNaN(val) ? null : val };
      return next;
    });
  };

  const handleSave = () => {
    if (onSaveAssumptions) {
      onSaveAssumptions(draft);
    }
    setEditing(false);
  };

  const years = [...new Set(forecasts.map((f) => f.year))].sort();
  const cases = [...new Set(forecasts.map((f) => f.case_name))];

  const revenueChart = years.map((year) => {
    const row: Record<string, unknown> = { year: String(year) };
    for (const c of cases) {
      const f = forecasts.find((x) => x.year === year && x.case_name === c);
      row[c] = f?.total_revenue ? Math.round(f.total_revenue / 1e9) : 0;
    }
    return row;
  });

  const fcfChart = years.map((year) => {
    const row: Record<string, unknown> = { year: String(year) };
    for (const c of cases) {
      const f = forecasts.find((x) => x.year === year && x.case_name === c);
      row[c] = f?.free_cash_flow ? Math.round(f.free_cash_flow / 1e9) : 0;
    }
    return row;
  });

  const displayAssumptions = editing ? draft : assumptions;

  return (
    <div className="space-y-6">
      {/* Assumptions Table */}
      <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-4 overflow-x-auto">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-zinc-400 uppercase tracking-wide">
            Scenario Assumptions
          </h3>
          <div className="flex gap-2">
            {editing ? (
              <>
                <button
                  onClick={cancelEditing}
                  className="px-3 py-1 rounded-lg bg-zinc-700 hover:bg-zinc-600 text-xs text-zinc-300 transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={handleSave}
                  disabled={isSaving}
                  className="px-3 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:bg-zinc-700 text-xs text-white font-medium transition-colors"
                >
                  {isSaving ? "Saving..." : "Save & Rebuild"}
                </button>
              </>
            ) : (
              <button
                onClick={startEditing}
                className="px-3 py-1 rounded-lg bg-zinc-700 hover:bg-zinc-600 text-xs text-zinc-300 transition-colors"
              >
                Edit Assumptions
              </button>
            )}
          </div>
        </div>
        <table className="w-full text-sm text-zinc-300">
          <thead>
            <tr className="border-b border-zinc-800">
              <th className="text-left py-2 px-2 text-zinc-500">Case</th>
              <th className="text-left py-2 px-2 text-zinc-500">Year</th>
              {EDITABLE_FIELDS.map((f) => (
                <th key={f.key} className="text-right py-2 px-2 text-zinc-500">
                  {f.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {displayAssumptions.map((a, i) => (
              <tr
                key={i}
                className="border-b border-zinc-800/50 hover:bg-zinc-800/30"
              >
                <td
                  className="py-2 px-2 font-medium"
                  style={{ color: CASE_COLORS[a.case_name] || "#fff" }}
                >
                  {a.case_name}
                </td>
                <td className="py-2 px-2">{a.year}</td>
                {EDITABLE_FIELDS.map((f) => (
                  <td key={f.key} className="text-right py-2 px-2">
                    {editing ? (
                      <input
                        type="number"
                        step="0.1"
                        className="w-16 bg-zinc-800 border border-zinc-600 rounded px-1 py-0.5 text-right text-xs text-white focus:border-emerald-500 focus:outline-none"
                        value={
                          a[f.key] != null
                            ? (a[f.key]! * 100).toFixed(1)
                            : ""
                        }
                        onChange={(e) =>
                          updateField(i, f.key, e.target.value)
                        }
                      />
                    ) : (
                      pct(a[f.key])
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Forecast Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-4">
          <h3 className="text-sm font-semibold text-zinc-400 uppercase tracking-wide mb-3">
            Forecast Revenue by Scenario ($B)
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={revenueChart}>
                <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                <XAxis dataKey="year" stroke="#888" fontSize={12} />
                <YAxis stroke="#888" fontSize={12} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#1a1a1a",
                    border: "1px solid #333",
                    borderRadius: "8px",
                  }}
                />
                <Legend />
                {cases.map((c) => (
                  <Bar
                    key={c}
                    dataKey={c}
                    fill={CASE_COLORS[c] || "#888"}
                    radius={[4, 4, 0, 0]}
                  />
                ))}
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-4">
          <h3 className="text-sm font-semibold text-zinc-400 uppercase tracking-wide mb-3">
            Forecast Free Cash Flow by Scenario ($B)
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={fcfChart}>
                <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                <XAxis dataKey="year" stroke="#888" fontSize={12} />
                <YAxis stroke="#888" fontSize={12} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#1a1a1a",
                    border: "1px solid #333",
                    borderRadius: "8px",
                  }}
                />
                <Legend />
                {cases.map((c) => (
                  <Bar
                    key={c}
                    dataKey={c}
                    fill={CASE_COLORS[c] || "#888"}
                    radius={[4, 4, 0, 0]}
                  />
                ))}
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* DCF Valuation Table */}
      {dcf && dcf.length > 0 && (
        <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-4 overflow-x-auto">
          <h3 className="text-sm font-semibold text-zinc-400 uppercase tracking-wide mb-3">
            DCF Valuation (WACC + Terminal Value)
          </h3>
          <table className="w-full text-sm text-zinc-300">
            <thead>
              <tr className="border-b border-zinc-800">
                <th className="text-left py-2 px-2 text-zinc-500">Case</th>
                <th className="text-right py-2 px-2 text-zinc-500">WACC</th>
                <th className="text-right py-2 px-2 text-zinc-500">Terminal Growth</th>
                <th className="text-right py-2 px-2 text-zinc-500">PV of FCFs</th>
                <th className="text-right py-2 px-2 text-zinc-500">Terminal Value</th>
                <th className="text-right py-2 px-2 text-zinc-500">PV of Terminal</th>
                <th className="text-right py-2 px-2 text-zinc-500 font-bold">DCF Enterprise Value</th>
              </tr>
            </thead>
            <tbody>
              {dcf.map((d, i) => (
                <tr
                  key={i}
                  className="border-b border-zinc-800/50 hover:bg-zinc-800/30"
                >
                  <td
                    className="py-2 px-2 font-medium"
                    style={{ color: CASE_COLORS[d.case_name] || "#fff" }}
                  >
                    {d.case_name}
                  </td>
                  <td className="text-right py-2 px-2">{pct(d.wacc)}</td>
                  <td className="text-right py-2 px-2">{pct(d.terminal_growth_rate)}</td>
                  <td className="text-right py-2 px-2">
                    ${(d.pv_fcfs / 1e9).toFixed(0)}B
                  </td>
                  <td className="text-right py-2 px-2">
                    ${(d.terminal_value / 1e12).toFixed(2)}T
                  </td>
                  <td className="text-right py-2 px-2">
                    ${(d.pv_terminal_value / 1e12).toFixed(2)}T
                  </td>
                  <td className="text-right py-2 px-2 font-bold text-emerald-400">
                    ${(d.dcf_enterprise_value / 1e12).toFixed(2)}T
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Export Buttons */}
      {ticker && forecasts.length > 0 && (
        <div className="flex gap-3">
          <a
            href={api.getExcelModelUrl(ticker)}
            download
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-sm text-white font-medium transition-colors"
          >
            <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor">
              <path fillRule="evenodd" d="M3 17a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm3.293-7.707a1 1 0 011.414 0L9 10.586V3a1 1 0 112 0v7.586l1.293-1.293a1 1 0 111.414 1.414l-3 3a1 1 0 01-1.414 0l-3-3a1 1 0 010-1.414z" clipRule="evenodd" />
            </svg>
            Download Excel Model
          </a>
          <button
            onClick={() => window.open(api.getOnePagerUrl(ticker), "_blank")}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm text-white font-medium transition-colors"
          >
            <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor">
              <path fillRule="evenodd" d="M4 4a2 2 0 012-2h4.586A2 2 0 0112 2.586L15.414 6A2 2 0 0116 7.414V16a2 2 0 01-2 2H6a2 2 0 01-2-2V4z" clipRule="evenodd" />
            </svg>
            Corporate One-Pager
          </button>
        </div>
      )}

      {/* Forecast Output Table */}
      <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-4 overflow-x-auto">
        <h3 className="text-sm font-semibold text-zinc-400 uppercase tracking-wide mb-3">
          Forecast Output
        </h3>
        <table className="w-full text-sm text-zinc-300">
          <thead>
            <tr className="border-b border-zinc-800">
              <th className="text-left py-2 px-2 text-zinc-500">Case</th>
              <th className="text-left py-2 px-2 text-zinc-500">Year</th>
              <th className="text-right py-2 px-2 text-zinc-500">Search</th>
              <th className="text-right py-2 px-2 text-zinc-500">YouTube</th>
              <th className="text-right py-2 px-2 text-zinc-500">Cloud</th>
              <th className="text-right py-2 px-2 text-zinc-500">Total Rev</th>
              <th className="text-right py-2 px-2 text-zinc-500">Gross Margin</th>
              <th className="text-right py-2 px-2 text-zinc-500">Op Income</th>
              <th className="text-right py-2 px-2 text-zinc-500">FCF</th>
              <th className="text-right py-2 px-2 text-zinc-500">Implied EV</th>
            </tr>
          </thead>
          <tbody>
            {forecasts.map((f, i) => (
              <tr
                key={i}
                className="border-b border-zinc-800/50 hover:bg-zinc-800/30"
              >
                <td
                  className="py-2 px-2 font-medium"
                  style={{ color: CASE_COLORS[f.case_name] || "#fff" }}
                >
                  {f.case_name}
                </td>
                <td className="py-2 px-2">{f.year}</td>
                <td className="text-right py-2 px-2">
                  {f.search_revenue
                    ? `$${(f.search_revenue / 1e9).toFixed(0)}B`
                    : "—"}
                </td>
                <td className="text-right py-2 px-2">
                  {f.youtube_revenue
                    ? `$${(f.youtube_revenue / 1e9).toFixed(0)}B`
                    : "—"}
                </td>
                <td className="text-right py-2 px-2">
                  {f.cloud_revenue
                    ? `$${(f.cloud_revenue / 1e9).toFixed(0)}B`
                    : "—"}
                </td>
                <td className="text-right py-2 px-2">
                  {f.total_revenue
                    ? `$${(f.total_revenue / 1e9).toFixed(0)}B`
                    : "—"}
                </td>
                <td className="text-right py-2 px-2">{pct(f.gross_margin)}</td>
                <td className="text-right py-2 px-2">
                  {f.operating_income
                    ? `$${(f.operating_income / 1e9).toFixed(0)}B`
                    : "—"}
                </td>
                <td className="text-right py-2 px-2">
                  {f.free_cash_flow
                    ? `$${(f.free_cash_flow / 1e9).toFixed(0)}B`
                    : "—"}
                </td>
                <td className="text-right py-2 px-2">
                  {f.implied_ev
                    ? `$${(f.implied_ev / 1e12).toFixed(2)}T`
                    : "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
