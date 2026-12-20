import {
  AlertCircle,
  ExternalLink,
  GitBranch,
  GitFork,
  Scale,
  Star,
} from "lucide-react";
import type { RepoMetadata } from "../types/analysis";

const LANG_COLORS = [
  "bg-indigo-500",
  "bg-emerald-500",
  "bg-amber-500",
  "bg-sky-500",
  "bg-rose-500",
  "bg-purple-500",
  "bg-teal-500",
];

interface RepoMetadataCardProps {
  metadata: RepoMetadata;
}

export function RepoMetadataCard({ metadata }: RepoMetadataCardProps) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-xl sm:text-2xl font-bold text-white">{metadata.full_name}</h1>
            <a
              href={metadata.html_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800/80 px-2.5 py-1 text-xs font-medium text-slate-300 hover:text-white hover:border-slate-600 transition"
            >
              GitHub
              <ExternalLink className="h-3 w-3" />
            </a>
          </div>
          {metadata.description && (
            <p className="max-w-3xl text-sm text-slate-300">{metadata.description}</p>
          )}
          {metadata.topics.length > 0 && (
            <div className="flex flex-wrap gap-1.5 pt-1">
              {metadata.topics.slice(0, 10).map((topic) => (
                <span
                  key={topic}
                  className="rounded-full bg-indigo-500/10 border border-indigo-500/25 px-2.5 py-0.5 text-xs text-indigo-300"
                >
                  #{topic}
                </span>
              ))}
            </div>
          )}
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 shrink-0">
          <StatPill icon={<Star className="h-3.5 w-3.5 text-amber-400" />} label="Stars" value={metadata.stars.toLocaleString()} />
          <StatPill icon={<GitFork className="h-3.5 w-3.5 text-sky-400" />} label="Forks" value={metadata.forks.toLocaleString()} />
          <StatPill icon={<AlertCircle className="h-3.5 w-3.5 text-rose-400" />} label="Open Issues" value={metadata.open_issues.toLocaleString()} />
          <StatPill
            icon={<Scale className="h-3.5 w-3.5 text-emerald-400" />}
            label="License"
            value={metadata.license || "None"}
          />
        </div>
      </div>

      {/* Languages & Branch bar */}
      <div className="mt-5 pt-5 border-t border-slate-800/80">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400 mb-2">
          <span className="font-medium text-slate-300">Language Distribution</span>
          <span className="inline-flex items-center gap-1.5">
            <GitBranch className="h-3.5 w-3.5 text-slate-500" />
            Default branch: <code className="text-slate-200">{metadata.default_branch}</code>
          </span>
        </div>

        {metadata.languages.length > 0 ? (
          <>
            <div className="flex h-2.5 w-full overflow-hidden rounded-full bg-slate-800">
              {metadata.languages.map((lang, idx) => (
                <div
                  key={lang.name}
                  style={{ width: `${Math.max(lang.percentage, 1)}%` }}
                  className={`${LANG_COLORS[idx % LANG_COLORS.length]} transition-all`}
                  title={`${lang.name}: ${lang.percentage}%`}
                />
              ))}
            </div>
            <div className="mt-2.5 flex flex-wrap gap-x-4 gap-y-1.5">
              {metadata.languages.slice(0, 8).map((lang, idx) => (
                <div key={lang.name} className="flex items-center gap-1.5 text-xs">
                  <span className={`h-2.5 w-2.5 rounded-full ${LANG_COLORS[idx % LANG_COLORS.length]}`} />
                  <span className="font-medium text-slate-200">{lang.name}</span>
                  <span className="text-slate-400">{lang.percentage}%</span>
                </div>
              ))}
            </div>
          </>
        ) : (
          <p className="text-xs text-slate-500">No language statistics available from GitHub.</p>
        )}
      </div>
    </div>
  );
}

function StatPill({
  icon,
  label,
  value,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
}) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/70 px-3 py-2 min-w-[100px]">
      <div className="flex items-center gap-1.5 text-[11px] text-slate-400">
        {icon}
        {label}
      </div>
      <div className="mt-0.5 text-sm font-semibold text-white truncate">{value}</div>
    </div>
  );
}
