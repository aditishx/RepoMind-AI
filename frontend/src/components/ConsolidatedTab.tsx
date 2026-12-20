import { AlertTriangle, CheckCircle2, ListChecks, ShieldAlert } from "lucide-react";
import type { ConsolidatedReport } from "../types/analysis";

interface ConsolidatedTabProps {
  report: ConsolidatedReport;
}

function scoreTone(score: number): string {
  if (score >= 85) return "text-emerald-400 border-emerald-500/30 bg-emerald-500/10";
  if (score >= 70) return "text-indigo-300 border-indigo-500/30 bg-indigo-500/10";
  if (score >= 55) return "text-amber-300 border-amber-500/30 bg-amber-500/10";
  return "text-rose-300 border-rose-500/30 bg-rose-500/10";
}

function priorityBadge(priority: string): string {
  if (priority === "P1") return "bg-rose-500/15 text-rose-300 border-rose-500/30";
  if (priority === "P2") return "bg-amber-500/15 text-amber-300 border-amber-500/30";
  return "bg-sky-500/15 text-sky-300 border-sky-500/30";
}

export function ConsolidatedTab({ report }: ConsolidatedTabProps) {
  const categories = [
    { label: "Architecture", value: report.category_scores.architecture },
    { label: "Code Quality", value: report.category_scores.code_quality },
    { label: "Security", value: report.category_scores.security },
    { label: "Documentation", value: report.category_scores.documentation },
  ];

  return (
    <div className="space-y-6">
      {/* Score overview */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-4 rounded-2xl border border-slate-800 bg-slate-900/70 p-6 flex items-center justify-between">
          <div>
            <p className="text-xs uppercase tracking-wider text-slate-400 font-semibold">
              Overall Health Score
            </p>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="text-4xl font-extrabold text-white">{report.overall_score}</span>
              <span className="text-sm text-slate-400">/ 100</span>
            </div>
          </div>
          <div
            className={`flex h-16 w-16 items-center justify-center rounded-2xl border text-3xl font-black ${scoreTone(
              report.overall_score
            )}`}
          >
            {report.grade}
          </div>
        </div>

        <div className="lg:col-span-8 grid grid-cols-2 sm:grid-cols-4 gap-3">
          {categories.map((cat) => (
            <div
              key={cat.label}
              className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 flex flex-col justify-between"
            >
              <span className="text-xs font-medium text-slate-400">{cat.label}</span>
              <div className="mt-3">
                <div className="flex items-baseline justify-between">
                  <span className="text-2xl font-bold text-white">{cat.value}</span>
                  <span className="text-xs text-slate-500">/100</span>
                </div>
                <div className="mt-2 h-1.5 w-full rounded-full bg-slate-800 overflow-hidden">
                  <div
                    className={`h-full rounded-full ${
                      cat.value >= 80
                        ? "bg-emerald-500"
                        : cat.value >= 60
                          ? "bg-indigo-500"
                          : "bg-amber-500"
                    }`}
                    style={{ width: `${Math.min(100, Math.max(0, cat.value))}%` }}
                  />
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Executive Summary */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
        <h3 className="text-base font-semibold text-white">Executive Summary</h3>
        <p className="mt-2 text-sm leading-relaxed text-slate-300">{report.executive_summary}</p>
      </div>

      {/* Risks & Strengths */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
          <div className="flex items-center gap-2 text-rose-300 mb-3">
            <ShieldAlert className="h-4 w-4" />
            <h3 className="text-sm font-semibold text-white">Top Risks</h3>
          </div>
          {report.top_risks.length > 0 ? (
            <ul className="space-y-2.5 text-sm text-slate-300">
              {report.top_risks.map((risk, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <AlertTriangle className="h-4 w-4 text-amber-400 shrink-0 mt-0.5" />
                  <span>{risk}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-slate-400">No major critical risks detected.</p>
          )}
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
          <div className="flex items-center gap-2 text-emerald-400 mb-3">
            <CheckCircle2 className="h-4 w-4" />
            <h3 className="text-sm font-semibold text-white">Key Strengths</h3>
          </div>
          {report.key_strengths.length > 0 ? (
            <ul className="space-y-2.5 text-sm text-slate-300">
              {report.key_strengths.map((strength, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
                  <span>{strength}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-slate-400">No strengths recorded.</p>
          )}
        </div>
      </div>

      {/* Action Plan */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
        <div className="flex items-center gap-2 mb-4">
          <ListChecks className="h-4 w-4 text-indigo-400" />
          <h3 className="text-base font-semibold text-white">Prioritized Action Plan</h3>
        </div>
        {report.action_plan.length > 0 ? (
          <div className="space-y-2.5">
            {report.action_plan.map((item, idx) => (
              <div
                key={idx}
                className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/60 p-3.5"
              >
                <div className="flex items-start gap-3">
                  <span
                    className={`rounded-md border px-2 py-0.5 text-xs font-bold shrink-0 ${priorityBadge(
                      item.priority
                    )}`}
                  >
                    {item.priority}
                  </span>
                  <div>
                    <span className="text-xs font-semibold uppercase tracking-wide text-indigo-300">
                      {item.category}
                    </span>
                    <p className="text-sm text-slate-200 mt-0.5">{item.task}</p>
                  </div>
                </div>
                <span className="text-xs text-slate-400 shrink-0 self-start sm:self-center">
                  Impact: <strong className="text-slate-200">{item.impact}</strong>
                </span>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-slate-400">No immediate action items required.</p>
        )}
      </div>
    </div>
  );
}
