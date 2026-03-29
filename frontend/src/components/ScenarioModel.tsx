"use client";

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
import { ForecastOutput, ScenarioAssumptions } from "@/lib/api";

const CASE_COLORS: Record<string, string> = {
  upside: "#10b981",
  base: "#6366f1",
  downside: "#ef4444",
};

function pct(val: number | undefined) {
  if (val === undefined || val === null) return "—";
  return `${(val * 100).toFixed(1)}%`;
}

export default function ScenarioModel({
  forecasts,
  assumptions,
}: {
  forecasts: ForecastOutput[];
  assumptions: ScenarioAssumptions[];
}) {
  if (forecasts.length === 0) {
    return (
      <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-6">
        <p className="text-zinc-500">
          No forecast data yet. Run the pipeline and forecast first.
        </p>
      </div>
    );
  }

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

  return (
    <div className="space-y-6">
      {/* Assumptions Table */}
      <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-4 overflow-x-auto">
        <h3 className="text-sm font-semibold text-zinc-400 uppercase tracking-wide mb-3">
          Scenario Assumptions
        </h3>
        <table className="w-full text-sm text-zinc-300">
          <thead>
            <tr className="border-b border-zinc-800">
              <th className="text-left py-2 px-2 text-zinc-500">Case</th>
              <th className="text-left py-2 px-2 text-zinc-500">Year</th>
              <th className="text-right py-2 px-2 text-zinc-500">Search Growth</th>
              <th className="text-right py-2 px-2 text-zinc-500">YouTube Growth</th>
              <th className="text-right py-2 px-2 text-zinc-500">Cloud Growth</th>
              <th className="text-right py-2 px-2 text-zinc-500">Other Growth</th>
              <th className="text-right py-2 px-2 text-zinc-500">Gross Margin</th>
              <th className="text-right py-2 px-2 text-zinc-500">Op Margin</th>
            </tr>
          </thead>
          <tbody>
            {assumptions.map((a, i) => (
              <tr
                key={i}
                className="border-b border-zinc-800/50 hover:bg-zinc-800/30"
              >
                <td className="py-2 px-2 font-medium" style={{ color: CASE_COLORS[a.case_name] || "#fff" }}>
                  {a.case_name}
                </td>
                <td className="py-2 px-2">{a.year}</td>
                <td className="text-right py-2 px-2">{pct(a.search_growth_rate)}</td>
                <td className="text-right py-2 px-2">{pct(a.youtube_growth_rate)}</td>
                <td className="text-right py-2 px-2">{pct(a.cloud_growth_rate)}</td>
                <td className="text-right py-2 px-2">{pct(a.other_google_growth_rate)}</td>
                <td className="text-right py-2 px-2">{pct(a.gross_margin)}</td>
                <td className="text-right py-2 px-2">{pct(a.operating_margin)}</td>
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
                <td className="py-2 px-2 font-medium" style={{ color: CASE_COLORS[f.case_name] || "#fff" }}>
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
