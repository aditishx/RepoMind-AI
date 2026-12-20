import { useState } from "react";
import {
  Bug,
  ChevronDown,
  ChevronUp,
  Info,
  Shield,
  ShieldAlert,
  Wrench,
} from "lucide-react";
import type { CodeReviewReport, ReviewFinding, StaticAnalysisReport } from "../types/analysis";

interface CodeReviewTabProps {
  review: CodeReviewReport;
  staticAnalysis?: StaticAnalysisReport | null;
}

function severityBadge(sev: string): string {
  const s = sev.toLowerCase();
  if (s === "critical" || s === "high") {
    return "bg-rose-500/15 text-rose-300 border-rose-500/30";
  }
  if (s === "medium") {
    return "bg-amber-500/15 text-amber-300 border-amber-500/30";
  }
  return "bg-sky-500/15 text-sky-300 border-sky-500/30";
}

export function CodeReviewTab({ review, staticAnalysis }: CodeReviewTabProps) {
  const [showPylint, setShowPylint] = useState(false);
  const [showBandit, setShowBandit] = useState(false);

  return (
    <div className="space-y-6">
      {/* Scores + Summary */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
          <h3 className="text-base font-semibold text-white">Code Quality &amp; Security Assessment</h3>
          <div className="flex flex-wrap gap-2">
            <span className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1 text-xs font-semibold text-slate-200">
              Quality: <span className="text-indigo-400">{review.quality_score}/100</span>
            </span>
            <span className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1 text-xs font-semibold text-slate-200">
              Security: <span className="text-emerald-400">{review.security_score}/100</span>
            </span>
          </div>
        </div>
        <p className="text-sm leading-relaxed text-slate-300">{review.summary}</p>
      </div>

      {/* Static Analysis (Pylint & Bandit) */}
      {staticAnalysis && (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-white">
              Python Static Analysis (Pylint &amp; Bandit)
            </h3>
            {staticAnalysis.applicable && (
              <span className="text-xs text-slate-400">
                {staticAnalysis.analyzed_files.length} Python file(s) scanned
              </span>
            )}
          </div>

          {!staticAnalysis.applicable ? (
            <div className="flex items-start gap-2.5 rounded-xl border border-slate-800 bg-slate-950/70 p-4 text-xs text-slate-400">
              <Info className="h-4 w-4 text-sky-400 shrink-0 mt-0.5" />
              <span>{staticAnalysis.message}</span>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Pylint Card */}
              <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                      Pylint Code Quality
                    </p>
                    <p className="mt-1 text-xl font-bold text-white">
                      {staticAnalysis.pylint.ran
                        ? `${staticAnalysis.pylint.score ?? "-"}/10`
                        : "Unavailable"}
                    </p>
                    <p className="text-xs text-slate-400 mt-0.5">
                      {staticAnalysis.pylint.error
                        ? staticAnalysis.pylint.error
                        : `${staticAnalysis.pylint.issue_count} total finding(s)`}
                    </p>
                  </div>
                  {staticAnalysis.pylint.issues.length > 0 && (
                    <button
                      type="button"
                      onClick={() => setShowPylint((v) => !v)}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-2.5 py-1 text-xs text-slate-300 hover:text-white"
                    >
                      {showPylint ? "Hide" : "Inspect"}
                      {showPylint ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                    </button>
                  )}
                </div>

                {showPylint && staticAnalysis.pylint.issues.length > 0 && (
                  <div className="mt-3 max-h-60 overflow-y-auto space-y-2 border-t border-slate-800 pt-3 text-xs">
                    {staticAnalysis.pylint.issues.map((item, idx) => (
                      <div key={idx} className="rounded-lg bg-slate-900 p-2.5 border border-slate-800">
                        <div className="flex items-center justify-between gap-2">
                          <code className="text-indigo-300 truncate">
                            {item.path}:{item.line}
                          </code>
                          <span className="uppercase text-[10px] font-semibold text-slate-400">
                            {item.type} ({item.message_id})
                          </span>
                        </div>
                        <p className="mt-1 text-slate-300">{item.message}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Bandit Card */}
              <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                      Bandit Security Scanner
                    </p>
                    <div className="mt-1.5 flex items-center gap-2 text-xs font-semibold">
                      <span className="rounded bg-rose-500/15 border border-rose-500/30 px-2 py-0.5 text-rose-300">
                        High: {staticAnalysis.bandit.high}
                      </span>
                      <span className="rounded bg-amber-500/15 border border-amber-500/30 px-2 py-0.5 text-amber-300">
                        Med: {staticAnalysis.bandit.medium}
                      </span>
                      <span className="rounded bg-sky-500/15 border border-sky-500/30 px-2 py-0.5 text-sky-300">
                        Low: {staticAnalysis.bandit.low}
                      </span>
                    </div>
                    {staticAnalysis.bandit.error && (
                      <p className="text-xs text-rose-300 mt-1">{staticAnalysis.bandit.error}</p>
                    )}
                  </div>
                  {staticAnalysis.bandit.issues.length > 0 && (
                    <button
                      type="button"
                      onClick={() => setShowBandit((v) => !v)}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-2.5 py-1 text-xs text-slate-300 hover:text-white"
                    >
                      {showBandit ? "Hide" : "Inspect"}
                      {showBandit ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                    </button>
                  )}
                </div>

                {showBandit && staticAnalysis.bandit.issues.length > 0 && (
                  <div className="mt-3 max-h-60 overflow-y-auto space-y-2 border-t border-slate-800 pt-3 text-xs">
                    {staticAnalysis.bandit.issues.map((item, idx) => (
                      <div key={idx} className="rounded-lg bg-slate-900 p-2.5 border border-slate-800">
                        <div className="flex items-center justify-between gap-2">
                          <code className="text-amber-300 truncate">
                            {item.path}:{item.line}
                          </code>
                          <span className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold ${severityBadge(item.severity)}`}>
                            {item.severity} ({item.test_id})
                          </span>
                        </div>
                        <p className="mt-1 text-slate-300">{item.issue_text}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {/* AI Security Findings */}
      <FindingsSection
        title="AI Security Review Findings"
        icon={<ShieldAlert className="h-4 w-4 text-rose-400" />}
        findings={review.security_issues}
        emptyMessage="No significant security vulnerabilities identified in the sampled files."
      />

      {/* AI Code Quality Findings */}
      <FindingsSection
        title="AI Code Quality Findings"
        icon={<Bug className="h-4 w-4 text-amber-400" />}
        findings={review.quality_issues}
        emptyMessage="No major code quality issues identified in the sampled files."
      />

      {/* Refactoring Priorities */}
      {review.refactoring_priorities.length > 0 && (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
          <div className="flex items-center gap-2 mb-3">
            <Wrench className="h-4 w-4 text-indigo-400" />
            <h3 className="text-sm font-semibold text-white">Refactoring Priorities</h3>
          </div>
          <ol className="list-decimal pl-5 space-y-2 text-sm text-slate-300">
            {review.refactoring_priorities.map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ol>
        </div>
      )}
    </div>
  );
}

function FindingsSection({
  title,
  icon,
  findings,
  emptyMessage,
}: {
  title: string;
  icon: React.ReactNode;
  findings: ReviewFinding[];
  emptyMessage: string;
}) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          {icon}
          <h3 className="text-sm font-semibold text-white">{title}</h3>
        </div>
        <span className="text-xs text-slate-400">{findings.length} finding(s)</span>
      </div>

      {findings.length === 0 ? (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-500/25 bg-emerald-500/5 p-4 text-xs text-emerald-300">
          <Shield className="h-4 w-4 shrink-0" />
          <span>{emptyMessage}</span>
        </div>
      ) : (
        <div className="space-y-3">
          {findings.map((finding, idx) => (
            <div
              key={idx}
              className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-2"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span
                    className={`rounded-md border px-2 py-0.5 text-[11px] font-bold uppercase ${severityBadge(
                      finding.severity
                    )}`}
                  >
                    {finding.severity}
                  </span>
                  <h4 className="text-sm font-semibold text-white">{finding.title}</h4>
                </div>
                <code className="text-xs text-indigo-300">
                  {finding.file}
                  {finding.line ? `:${finding.line}` : ""}
                </code>
              </div>
              <p className="text-sm text-slate-300">{finding.description}</p>
              <p className="text-xs text-emerald-300/90 bg-emerald-500/5 border border-emerald-500/20 rounded-lg px-3 py-2">
                <strong>Recommendation:</strong> {finding.recommendation}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
