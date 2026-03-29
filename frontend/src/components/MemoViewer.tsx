"use client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { GeneratedReport, api } from "@/lib/api";

export default function MemoViewer({
  report,
  isGenerating,
  ticker,
}: {
  report: GeneratedReport | null;
  isGenerating: boolean;
  ticker?: string;
}) {
  if (isGenerating) {
    return (
      <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-6">
        <div className="flex items-center gap-3">
          <div className="h-5 w-5 animate-spin rounded-full border-2 border-emerald-500 border-t-transparent" />
          <p className="text-zinc-400">
            Generating investor memo with AI pipeline...
          </p>
        </div>
        <p className="text-xs text-zinc-600 mt-2">
          This runs multiple AI steps: positioning → financial analysis →
          scenario commentary → advisory → memo compilation
        </p>
      </div>
    );
  }

  if (!report || !report.content_md) {
    return (
      <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-6">
        <p className="text-zinc-500">
          No memo generated yet. Click &ldquo;Generate Memo&rdquo; after running the
          pipeline and forecast.
        </p>
      </div>
    );
  }

  let citations: { type: string; url: string }[] = [];
  try {
    citations = report.citations_json ? JSON.parse(report.citations_json) : [];
  } catch {
    /* ignore parse errors */
  }

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-bold text-white">{report.title}</h2>
          <div className="flex items-center gap-3">
            {ticker && (
              <button
                onClick={() => window.open(api.getReportPdfUrl(ticker), "_blank")}
                className="px-3 py-1.5 rounded-lg bg-zinc-700 hover:bg-zinc-600 text-xs text-zinc-300 font-medium transition-colors"
              >
                Download PDF
              </button>
            )}
            <div className="text-xs text-zinc-500 text-right">
              {report.model_used && <p>Model: {report.model_used}</p>}
              {report.generated_at && (
                <p>
                  {new Date(report.generated_at).toLocaleString()}
                </p>
              )}
            </div>
          </div>
        </div>

        <div className="prose prose-invert prose-sm max-w-none prose-headings:text-emerald-400 prose-a:text-emerald-400 prose-strong:text-white">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {report.content_md}
          </ReactMarkdown>
        </div>
      </div>

      {citations.length > 0 && (
        <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-4">
          <h3 className="text-sm font-semibold text-zinc-400 uppercase tracking-wide mb-2">
            Sources
          </h3>
          <ul className="text-xs text-zinc-500 space-y-1">
            {citations.map((c, i) => (
              <li key={i}>
                <span className="text-zinc-400">[{c.type}]</span>{" "}
                {c.url.startsWith("http") ? (
                  <a
                    href={c.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="hover:text-emerald-400 underline"
                  >
                    {c.url}
                  </a>
                ) : (
                  c.url
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
