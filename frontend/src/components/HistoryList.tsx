import {
  CheckCircle2,
  Clock,
  ExternalLink,
  Loader2,
  Search,
  Star,
  Trash2,
  XCircle,
} from "lucide-react";
import { Link } from "react-router-dom";
import type { AnalysisSummary } from "../types/analysis";

interface HistoryListProps {
  items: AnalysisSummary[];
  loading: boolean;
  search: string;
  onSearchChange: (val: string) => void;
  onDelete: (id: string) => Promise<void>;
}

function StatusBadge({ status }: { status: string }) {
  if (status === "completed") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/10 border border-emerald-500/30 px-2.5 py-0.5 text-xs font-medium text-emerald-300">
        <CheckCircle2 className="h-3 w-3" />
        Completed
      </span>
    );
  }
  if (status === "failed") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-rose-500/10 border border-rose-500/30 px-2.5 py-0.5 text-xs font-medium text-rose-300">
        <XCircle className="h-3 w-3" />
        Failed
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-indigo-500/10 border border-indigo-500/30 px-2.5 py-0.5 text-xs font-medium text-indigo-300">
      <Loader2 className="h-3 w-3 animate-spin" />
      Running
    </span>
  );
}

export function HistoryList({
  items,
  loading,
  search,
  onSearchChange,
  onDelete,
}: HistoryListProps) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/60 overflow-hidden">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800 px-6 py-4">
        <div>
          <h2 className="text-base font-semibold text-white">Analysis History</h2>
          <p className="text-xs text-slate-400">
            Reopen previous reports or export them to JSON / PDF.
          </p>
        </div>
        <div className="relative w-full sm:w-64">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-500" />
          <input
            type="text"
            value={search}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Search repositories..."
            className="w-full rounded-lg border border-slate-700 bg-slate-950 pl-8 pr-3 py-1.5 text-xs text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
          />
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center gap-2 py-14 text-sm text-slate-400">
          <Loader2 className="h-4 w-4 animate-spin text-indigo-400" />
          Loading history...
        </div>
      ) : items.length === 0 ? (
        <div className="py-14 text-center text-sm text-slate-500">
          No repository analyses yet. Paste a public GitHub URL above to run your first analysis.
        </div>
      ) : (
        <div className="divide-y divide-slate-800/80">
          {items.map((item) => (
            <div
              key={item.id}
              className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 px-6 py-4 hover:bg-slate-800/30 transition"
            >
              <div className="min-w-0 space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <Link
                    to={`/analysis/${item.id}`}
                    className="text-sm font-semibold text-white hover:text-indigo-300 transition truncate"
                  >
                    {item.repo_full_name}
                  </Link>
                  <StatusBadge status={item.status} />
                  {item.primary_language && (
                    <span className="rounded-md bg-slate-800 px-2 py-0.5 text-[11px] text-slate-300">
                      {item.primary_language}
                    </span>
                  )}
                </div>
                <div className="flex flex-wrap items-center gap-3 text-xs text-slate-400">
                  <span className="inline-flex items-center gap-1">
                    <Clock className="h-3 w-3" />
                    {new Date(item.created_at).toLocaleString()}
                  </span>
                  {item.stars != null && (
                    <span className="inline-flex items-center gap-1">
                      <Star className="h-3 w-3 text-amber-400" />
                      {item.stars.toLocaleString()}
                    </span>
                  )}
                  {item.error_message && (
                    <span className="text-rose-400 truncate max-w-md">{item.error_message}</span>
                  )}
                </div>
              </div>

              <div className="flex items-center gap-3 shrink-0">
                {item.overall_score != null && (
                  <div className="text-right">
                    <div className="text-[10px] uppercase tracking-wider text-slate-500">Score</div>
                    <div className="text-sm font-bold text-indigo-300">{item.overall_score}/100</div>
                  </div>
                )}
                <Link
                  to={`/analysis/${item.id}`}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-indigo-500/50 hover:text-white transition"
                >
                  Open
                  <ExternalLink className="h-3 w-3" />
                </Link>
                <button
                  type="button"
                  onClick={() => onDelete(item.id)}
                  title="Delete analysis"
                  className="rounded-lg border border-slate-800 p-1.5 text-slate-400 hover:border-rose-500/40 hover:bg-rose-500/10 hover:text-rose-300 transition"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
