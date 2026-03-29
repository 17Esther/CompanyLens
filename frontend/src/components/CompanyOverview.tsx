"use client";

import { CompanyProfile } from "@/lib/api";

export default function CompanyOverview({
  profile,
}: {
  profile: CompanyProfile | null;
}) {
  if (!profile) {
    return (
      <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-6">
        <p className="text-zinc-500">No company data loaded yet. Run the pipeline first.</p>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-6 space-y-4">
      <div className="flex items-start justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white">{profile.name}</h2>
          <p className="text-zinc-400">
            {profile.ticker} · {profile.sector} · {profile.industry}
          </p>
        </div>
        <div className="text-right text-sm text-zinc-500">
          {profile.hq_location && <p>{profile.hq_location}</p>}
          {profile.employees && (
            <p>{profile.employees.toLocaleString()} employees</p>
          )}
        </div>
      </div>

      {profile.description && (
        <p className="text-sm text-zinc-300 leading-relaxed">
          {profile.description.length > 500
            ? profile.description.slice(0, 500) + "..."
            : profile.description}
        </p>
      )}

      {profile.positioning_summary && (
        <div className="border-t border-zinc-800 pt-4">
          <h3 className="text-sm font-semibold text-zinc-400 uppercase tracking-wide mb-2">
            Positioning
          </h3>
          <p className="text-sm text-zinc-300 leading-relaxed">
            {profile.positioning_summary}
          </p>
        </div>
      )}

      <div className="flex gap-4 text-xs text-zinc-500">
        {profile.website && (
          <a
            href={profile.website}
            target="_blank"
            rel="noopener noreferrer"
            className="hover:text-emerald-400 transition-colors"
          >
            Website ↗
          </a>
        )}
        {profile.ir_url && (
          <a
            href={profile.ir_url}
            target="_blank"
            rel="noopener noreferrer"
            className="hover:text-emerald-400 transition-colors"
          >
            Investor Relations ↗
          </a>
        )}
        {profile.cik && (
          <a
            href={`https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${profile.cik}&type=&dateb=&owner=include&count=40`}
            target="_blank"
            rel="noopener noreferrer"
            className="hover:text-emerald-400 transition-colors"
          >
            SEC Filings ↗
          </a>
        )}
      </div>
    </div>
  );
}
