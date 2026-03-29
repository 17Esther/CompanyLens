"use client";

import { PipelineLog } from "@/lib/api";

const STATUS_STYLES: Record<string, string> = {
  completed: "text-emerald-400 bg-emerald-400/10",
  failed: "text-red-400 bg-red-400/10",
  running: "text-yellow-400 bg-yellow-400/10",
};

export default function PipelineStatus({ logs }: { logs: PipelineLog[] }) {
  if (logs.length === 0) return null;

  return (
    <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-4">
      <h3 className="text-sm font-semibold text-zinc-400 uppercase tracking-wide mb-3">
        Pipeline Execution Log
      </h3>
      <div className="space-y-2">
        {logs.map((log, i) => (
          <div
            key={i}
            className="flex items-center gap-3 text-sm border-b border-zinc-800/50 pb-2"
          >
            <span className="text-zinc-600 w-6 text-right">{log.step_order}</span>
            <span
              className={`px-2 py-0.5 rounded text-xs font-medium ${
                STATUS_STYLES[log.status] || "text-zinc-400 bg-zinc-800"
              }`}
            >
              {log.status}
            </span>
            <span className="text-zinc-300 flex-1">{log.step_name}</span>
            {log.duration_seconds != null && (
              <span className="text-zinc-500 text-xs">
                {log.duration_seconds.toFixed(1)}s
              </span>
            )}
            {log.error_message && (
              <span className="text-red-400 text-xs truncate max-w-xs">
                {log.error_message}
              </span>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
