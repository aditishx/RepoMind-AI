import { useState } from "react";
import { Check, Copy, Cpu, GitCommitHorizontal, Layers, Lightbulb } from "lucide-react";
import type { ArchitectureReport } from "../types/analysis";

interface ArchitectureTabProps {
  report: ArchitectureReport;
}

export function ArchitectureTab({ report }: ArchitectureTabProps) {
  const [copiedMermaid, setCopiedMermaid] = useState(false);

  async function copyDiagram() {
    if (!report.mermaid_diagram) return;
    await navigator.clipboard.writeText(report.mermaid_diagram);
    setCopiedMermaid(true);
    setTimeout(() => setCopiedMermaid(false), 2000);
  }

  return (
    <div className="space-y-6">
      {/* Header Summary */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
          <div className="flex items-center gap-2.5">
            <Layers className="h-5 w-5 text-indigo-400" />
            <h3 className="text-base font-semibold text-white">Architecture Overview</h3>
            <span className="rounded-full bg-indigo-500/15 border border-indigo-500/30 px-2.5 py-0.5 text-xs font-medium text-indigo-300">
              {report.architecture_style}
            </span>
          </div>
          <span className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1 text-xs font-semibold text-slate-200">
            Architecture Score: <span className="text-indigo-400">{report.score}/100</span>
          </span>
        </div>
        <p className="text-sm leading-relaxed text-slate-300">{report.summary}</p>

        <div className="mt-5 grid grid-cols-1 md:grid-cols-2 gap-4 pt-4 border-t border-slate-800/80">
          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
              Detected Tech Stack
            </h4>
            <div className="flex flex-wrap gap-1.5">
              {report.tech_stack.length > 0 ? (
                report.tech_stack.map((tech) => (
                  <span
                    key={tech}
                    className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs font-medium text-slate-200"
                  >
                    {tech}
                  </span>
                ))
              ) : (
                <span className="text-xs text-slate-500">Not identified</span>
              )}
            </div>
          </div>

          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
              Primary Entry Points
            </h4>
            <div className="flex flex-wrap gap-1.5">
              {report.entry_points.length > 0 ? (
                report.entry_points.map((ep) => (
                  <code
                    key={ep}
                    className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-1 text-xs text-emerald-300"
                  >
                    {ep}
                  </code>
                ))
              ) : (
                <span className="text-xs text-slate-500">Not identified</span>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Data Flow */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
        <div className="flex items-center gap-2 mb-2">
          <GitCommitHorizontal className="h-4 w-4 text-sky-400" />
          <h3 className="text-sm font-semibold text-white">Data &amp; Execution Flow</h3>
        </div>
        <p className="text-sm leading-relaxed text-slate-300">{report.data_flow}</p>
      </div>

      {/* Modules Table */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
        <div className="flex items-center gap-2 mb-4">
          <Cpu className="h-4 w-4 text-indigo-400" />
          <h3 className="text-sm font-semibold text-white">Module &amp; Directory Responsibilities</h3>
        </div>
        {report.modules.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-800 text-xs uppercase text-slate-400">
                  <th className="pb-2.5 pr-4 font-semibold">Module / Path</th>
                  <th className="pb-2.5 font-semibold">Responsibility</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {report.modules.map((mod, idx) => (
                  <tr key={idx}>
                    <td className="py-3 pr-4 align-top font-mono text-xs text-indigo-300 whitespace-nowrap">
                      {mod.path}
                    </td>
                    <td className="py-3 text-slate-300">{mod.responsibility}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-sm text-slate-400">No module breakdown returned.</p>
        )}
      </div>

      {/* Strengths & Improvements */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
          <h4 className="text-sm font-semibold text-emerald-300 mb-3">Architectural Strengths</h4>
          <ul className="space-y-2 text-sm text-slate-300 list-disc pl-4">
            {report.strengths.map((s, idx) => (
              <li key={idx}>{s}</li>
            ))}
          </ul>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
          <div className="flex items-center gap-1.5 mb-3">
            <Lightbulb className="h-4 w-4 text-amber-400" />
            <h4 className="text-sm font-semibold text-amber-300">Suggested Improvements</h4>
          </div>
          <ul className="space-y-2 text-sm text-slate-300 list-disc pl-4">
            {report.improvements.map((imp, idx) => (
              <li key={idx}>{imp}</li>
            ))}
          </ul>
        </div>
      </div>

      {/* Mermaid Diagram Source */}
      {report.mermaid_diagram && (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
          <div className="flex items-center justify-between mb-3">
            <h4 className="text-sm font-semibold text-white">Architecture Diagram (Mermaid)</h4>
            <button
              type="button"
              onClick={copyDiagram}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1 text-xs text-slate-200 hover:bg-slate-700 transition"
            >
              {copiedMermaid ? (
                <>
                  <Check className="h-3.5 w-3.5 text-emerald-400" />
                  Copied
                </>
              ) : (
                <>
                  <Copy className="h-3.5 w-3.5" />
                  Copy Mermaid
                </>
              )}
            </button>
          </div>
          <pre className="rounded-xl border border-slate-800 bg-slate-950 p-4 text-xs font-mono text-indigo-200 overflow-x-auto">
            <code>{report.mermaid_diagram}</code>
          </pre>
        </div>
      )}
    </div>
  );
}
