"use client";

import {
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import { HistoricalFinancials, HistoricalKPIs } from "@/lib/api";

function formatBillions(val: number) {
  if (Math.abs(val) >= 1000) return `$${(val / 1000).toFixed(0)}B`;
  return `$${val.toFixed(0)}B`;
}

function ChartCard({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-4">
      <h3 className="text-sm font-semibold text-zinc-400 uppercase tracking-wide mb-3">
        {title}
      </h3>
      <div className="h-64">{children}</div>
    </div>
  );
}

export default function FinancialCharts({
  financials,
  kpis,
}: {
  financials: HistoricalFinancials[];
  kpis: HistoricalKPIs[];
}) {
  if (financials.length === 0 && kpis.length === 0) {
    return (
      <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-6">
        <p className="text-zinc-500">No financial data available yet.</p>
      </div>
    );
  }

  const revenueData = financials.map((f) => ({
    year: f.period,
    Revenue: f.revenue ? Math.round(f.revenue / 1e9) : 0,
    "Gross Profit": f.gross_profit ? Math.round(f.gross_profit / 1e9) : 0,
    "Operating Income": f.operating_income
      ? Math.round(f.operating_income / 1e9)
      : 0,
  }));

  const marginData = financials.map((f) => ({
    year: f.period,
    "Gross Margin": f.gross_margin ? +(f.gross_margin * 100).toFixed(1) : 0,
    "Operating Margin": f.operating_margin
      ? +(f.operating_margin * 100).toFixed(1)
      : 0,
  }));

  const segmentData = kpis.map((k) => ({
    year: k.period,
    Search: k.search_revenue ? Math.round(k.search_revenue / 1e9) : 0,
    YouTube: k.youtube_revenue ? Math.round(k.youtube_revenue / 1e9) : 0,
    Cloud: k.cloud_revenue ? Math.round(k.cloud_revenue / 1e9) : 0,
    "Subs/Platforms": k.subscriptions_platforms_devices_revenue
      ? Math.round(k.subscriptions_platforms_devices_revenue / 1e9)
      : 0,
  }));

  const cloudProfitData = kpis
    .filter((k) => k.cloud_operating_income !== null && k.cloud_operating_income !== undefined)
    .map((k) => ({
      year: k.period,
      "Cloud Op. Income": k.cloud_operating_income
        ? Math.round(k.cloud_operating_income / 1e9)
        : 0,
    }));

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
      <ChartCard title="Revenue & Profitability ($B)">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={revenueData}>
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
            <Bar dataKey="Revenue" fill="#10b981" radius={[4, 4, 0, 0]} />
            <Bar dataKey="Gross Profit" fill="#6366f1" radius={[4, 4, 0, 0]} />
            <Bar
              dataKey="Operating Income"
              fill="#f59e0b"
              radius={[4, 4, 0, 0]}
            />
          </BarChart>
        </ResponsiveContainer>
      </ChartCard>

      <ChartCard title="Margins (%)">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={marginData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#333" />
            <XAxis dataKey="year" stroke="#888" fontSize={12} />
            <YAxis stroke="#888" fontSize={12} unit="%" />
            <Tooltip
              contentStyle={{
                backgroundColor: "#1a1a1a",
                border: "1px solid #333",
                borderRadius: "8px",
              }}
            />
            <Legend />
            <Line
              type="monotone"
              dataKey="Gross Margin"
              stroke="#10b981"
              strokeWidth={2}
              dot={{ r: 4 }}
            />
            <Line
              type="monotone"
              dataKey="Operating Margin"
              stroke="#f59e0b"
              strokeWidth={2}
              dot={{ r: 4 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </ChartCard>

      <ChartCard title="Revenue by Segment ($B)">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={segmentData}>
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
            <Bar dataKey="Search" fill="#10b981" radius={[4, 4, 0, 0]} />
            <Bar dataKey="YouTube" fill="#ef4444" radius={[4, 4, 0, 0]} />
            <Bar dataKey="Cloud" fill="#3b82f6" radius={[4, 4, 0, 0]} />
            <Bar dataKey="Subs/Platforms" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </ChartCard>

      {cloudProfitData.length > 0 ? (
        <ChartCard title="Google Cloud Operating Income ($B)">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={cloudProfitData}>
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
              <Bar
                dataKey="Cloud Op. Income"
                fill="#3b82f6"
                radius={[4, 4, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      ) : (
        <ChartCard title="Google Cloud Operating Income ($B)">
          <div className="flex items-center justify-center h-full">
            <p className="text-zinc-500 text-sm">No Cloud profitability data available yet.</p>
          </div>
        </ChartCard>
      )}
    </div>
  );
}
