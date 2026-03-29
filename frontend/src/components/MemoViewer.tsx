"use client";

import { useState, useEffect, useRef } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { GeneratedReport, MemoEvaluation, api } from "@/lib/api";

type TocEntry = { id: string; text: string; level: number };

function extractToc(markdown: string): TocEntry[] {
  const entries: TocEntry[] = [];
  const seen = new Map<string, number>();
  for (const line of markdown.split("\n")) {
    const m = line.match(/^(#{1,3})\s+(.+)$/);
    if (!m) continue;
    const level = m[1].length;
    const raw = m[2].replace(/[*_`\[\]]/g, "").trim();
    let slug = raw
      .toLowerCase()
      .replace(/[^\w\s-]/g, "")
      .replace(/\s+/g, "-");
    const count = seen.get(slug) || 0;
    seen.set(slug, count + 1);
    if (count > 0) slug += `-${count}`;
    entries.push({ id: slug, text: raw, level });
  }
  return entries;
}

function HeadingRenderer({
  level,
  children,
  ...props
}: React.HTMLAttributes<HTMLHeadingElement> & { level: number }) {
  const text =
    typeof children === "string"
      ? children
      : Array.isArray(children)
        ? children.map((c) => (typeof c === "string" ? c : "")).join("")
        : "";
  const slug = text
    .toLowerCase()
    .replace(/[^\w\s-]/g, "")
    .replace(/\s+/g, "-");
  const shared = { id: slug, className: "scroll-mt-24", ...props };
  if (level === 1) return <h1 {...shared}>{children}</h1>;
  if (level === 2) return <h2 {...shared}>{children}</h2>;
  return <h3 {...shared}>{children}</h3>;
}

type Citation = { tag?: string; type?: string; label?: string; url?: string };

function scoreColor(score: number): string {
  if (score >= 4) return "text-emerald-400";
  if (score >= 3) return "text-yellow-400";
  return "text-red-400";
}

export default function MemoViewer({
  report,
  isGenerating,
  ticker,
  evaluation,
  onEvaluate,
  isEvaluating,
}: {
  report: GeneratedReport | null;
  isGenerating: boolean;
  ticker?: string;
  evaluation?: MemoEvaluation | null;
  onEvaluate?: () => void;
  isEvaluating?: boolean;
}) {
  const [activeId, setActiveId] = useState<string | null>(null);
  const contentRef = useRef<HTMLDivElement>(null);

  const toc = report?.content_md ? extractToc(report.content_md) : [];

  useEffect(() => {
    if (!toc.length) return;
    const observer = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (e.isIntersecting) {
            setActiveId(e.target.id);
            break;
          }
        }
      },
      { rootMargin: "-80px 0px -60% 0px", threshold: 0.1 },
    );
    for (const { id } of toc) {
      const el = document.getElementById(id);
      if (el) observer.observe(el);
    }
    return () => observer.disconnect();
  }, [toc]);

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
          No memo generated yet. Click &ldquo;Generate Memo&rdquo; after running
          the pipeline and forecast.
        </p>
      </div>
    );
  }

  let citations: Citation[] = [];
  try {
    citations = report.citations_json ? JSON.parse(report.citations_json) : [];
  } catch {
    /* ignore */
  }

  const normalized = citations.map((c) => ({
    tag: (c.tag || c.type || "?").replace(/^\[(.+)\]$/, "$1"),
    label: c.label || c.type || "Source",
    url: c.url,
  }));

  const scrollTo = (id: string) => {
    const el = document.getElementById(id);
    if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  const evalDimensions = evaluation
    ? [
        { label: "Grounding", score: evaluation.factual_grounding },
        { label: "Citations", score: evaluation.citation_coverage },
        { label: "Complete", score: evaluation.completeness },
        { label: "Depth", score: evaluation.analytical_depth },
        { label: "Tone", score: evaluation.professional_tone },
      ]
    : [];

  return (
    <div className="flex gap-6 items-start">
      {toc.length > 0 && (
        <nav className="hidden lg:block w-52 shrink-0 sticky top-24 max-h-[calc(100vh-8rem)] overflow-y-auto">
          <p className="text-[10px] uppercase tracking-wider text-zinc-600 mb-2 px-2">
            Contents
          </p>
          <ul className="space-y-0.5">
            {toc.map((entry) => (
              <li key={entry.id}>
                <button
                  onClick={() => scrollTo(entry.id)}
                  className={`block w-full text-left text-xs py-1 rounded transition-colors truncate ${
                    entry.level === 1 ? "px-2 font-semibold" : "pl-4 pr-2"
                  } ${
                    activeId === entry.id
                      ? "text-emerald-400 bg-emerald-500/10"
                      : "text-zinc-500 hover:text-zinc-300 hover:bg-zinc-800/50"
                  }`}
                >
                  {entry.text}
                </button>
              </li>
            ))}
          </ul>
        </nav>
      )}

      <div className="flex-1 min-w-0 space-y-4">
        <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-bold text-white">{report.title}</h2>
            <div className="flex items-center gap-3">
              {onEvaluate && !evaluation && (
                <button
                  onClick={onEvaluate}
                  disabled={isEvaluating}
                  className="px-3 py-1.5 rounded-lg bg-amber-600 hover:bg-amber-500 disabled:bg-zinc-700 disabled:text-zinc-500 text-xs text-white font-medium transition-colors"
                >
                  {isEvaluating ? "Evaluating..." : "Evaluate Quality"}
                </button>
              )}
              {evaluation && (
                <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-500/10 border border-emerald-500/30">
                  <span
                    className={`text-sm font-bold ${scoreColor(evaluation.overall_score)}`}
                  >
                    {evaluation.overall_score.toFixed(1)}
                  </span>
                  <span className="text-[10px] text-zinc-500">/5</span>
                </div>
              )}
              {ticker && (
                <>
                  <button
                    onClick={() =>
                      window.open(api.getOnePagerUrl(ticker), "_blank")
                    }
                    className="px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs text-white font-medium transition-colors"
                  >
                    One-Pager
                  </button>
                  <button
                    onClick={() =>
                      window.open(api.getReportPdfUrl(ticker), "_blank")
                    }
                    className="px-3 py-1.5 rounded-lg bg-zinc-700 hover:bg-zinc-600 text-xs text-zinc-300 font-medium transition-colors"
                  >
                    Download PDF
                  </button>
                </>
              )}
              <div className="text-xs text-zinc-500 text-right">
                {report.model_used && <p>Model: {report.model_used}</p>}
                {report.generated_at && (
                  <p>{new Date(report.generated_at).toLocaleString()}</p>
                )}
              </div>
            </div>
          </div>

          {evaluation && (
            <div className="mb-6 p-4 rounded-lg bg-zinc-800/50 border border-zinc-700/50">
              <p className="text-[10px] uppercase tracking-wider text-zinc-500 mb-3">
                AI Quality Evaluation
              </p>
              <div className="flex items-center gap-6 mb-3">
                <div className="text-center">
                  <span
                    className={`text-2xl font-bold ${scoreColor(evaluation.overall_score)}`}
                  >
                    {evaluation.overall_score.toFixed(1)}
                  </span>
                  <span className="text-zinc-500 text-sm">/5.0</span>
                </div>
                <div className="flex gap-4">
                  {evalDimensions.map(({ label, score }) => (
                    <div key={label} className="text-center">
                      <div
                        className={`text-sm font-semibold ${scoreColor(score)}`}
                      >
                        {score}
                      </div>
                      <div className="text-[10px] text-zinc-500">{label}</div>
                    </div>
                  ))}
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4 text-xs">
                <div>
                  <p className="text-emerald-400 font-medium mb-1">Strengths</p>
                  {evaluation.strengths.map((s, i) => (
                    <p key={i} className="text-zinc-400 mb-0.5">
                      {s}
                    </p>
                  ))}
                </div>
                <div>
                  <p className="text-yellow-400 font-medium mb-1">
                    Areas to improve
                  </p>
                  {evaluation.improvements.map((s, i) => (
                    <p key={i} className="text-zinc-400 mb-0.5">
                      {s}
                    </p>
                  ))}
                </div>
              </div>
            </div>
          )}

          <div
            ref={contentRef}
            className="prose prose-invert prose-sm max-w-none prose-headings:text-emerald-400 prose-a:text-emerald-400 prose-strong:text-white"
          >
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                h1: (props) => <HeadingRenderer level={1} {...props} />,
                h2: (props) => <HeadingRenderer level={2} {...props} />,
                h3: (props) => <HeadingRenderer level={3} {...props} />,
              }}
            >
              {report.content_md}
            </ReactMarkdown>
          </div>

          {normalized.length > 0 && (
            <div className="mt-6 pt-4 border-t border-zinc-800/80">
              <p className="text-[10px] uppercase tracking-wider text-zinc-600 mb-2">
                Pipeline audit
              </p>
              <div className="flex flex-wrap gap-x-4 gap-y-1.5 text-xs text-zinc-500">
                {normalized.map((n) => (
                  <span key={n.tag} className="inline-flex items-center gap-1">
                    <span className="font-mono text-emerald-500/80">
                      [{n.tag}]
                    </span>
                    {n.url?.startsWith("http") ? (
                      <a
                        href={n.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-zinc-400 hover:text-emerald-400 underline-offset-2 hover:underline"
                      >
                        {n.label}
                      </a>
                    ) : (
                      <span className="text-zinc-400">{n.label}</span>
                    )}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
