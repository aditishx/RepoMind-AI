import { CheckCircle2, Circle, Loader2 } from "lucide-react";

interface AnalysisProgressProps {
  repoFullName: string;
  currentStep?: string | null;
}

const PIPELINE_STEPS = [
  { key: "github", label: "Fetching repository metadata & files" },
  { key: "static", label: "Running Pylint & Bandit static analysis" },
  { key: "agents1", label: "Running Explorer & Code Review AI agents" },
  { key: "agents2", label: "Running Documentation AI agent" },
  { key: "compile", label: "Compiling consolidated report" },
];

function getStepIndex(stepText?: string | null): number {
  const s = (stepText || "").toLowerCase();
  if (s.includes("compil") || s.includes("completed")) return 4;
  if (s.includes("documentation")) return 3;
  if (s.includes("explorer") || s.includes("code review")) return 2;
  if (s.includes("pylint") || s.includes("static")) return 1;
  return 0;
}

export function AnalysisProgress({ repoFullName, currentStep }: AnalysisProgressProps) {
  const activeIdx = getStepIndex(currentStep);

  return (
    <div className="mx-auto max-w-2xl rounded-2xl border border-slate-800 bg-slate-900/80 p-8 shadow-xl">
      <div className="flex items-center gap-3">
        <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-indigo-500/15 border border-indigo-500/30">
          <Loader2 className="h-6 w-6 animate-spin text-indigo-400" />
        </div>
        <div>
          <h2 className="text-lg font-semibold text-white">Analyzing {repoFullName}</h2>
          <p className="text-sm text-slate-400">
            {currentStep || "Initializing multi-agent orchestrator..."}
          </p>
        </div>
      </div>

      <ol className="mt-7 space-y-3.5">
        {PIPELINE_STEPS.map((step, idx) => {
          const isDone = idx < activeIdx;
          const isActive = idx === activeIdx;
          return (
            <li
              key={step.key}
              className={`flex items-center gap-3 rounded-xl border px-4 py-3 text-sm transition ${
                isActive
                  ? "border-indigo-500/50 bg-indigo-500/10 text-white"
                  : isDone
                    ? "border-emerald-500/30 bg-emerald-500/5 text-emerald-200"
                    : "border-slate-800/80 bg-slate-950/50 text-slate-500"
              }`}
            >
              {isDone ? (
                <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
              ) : isActive ? (
                <Loader2 className="h-4 w-4 animate-spin text-indigo-400 shrink-0" />
              ) : (
                <Circle className="h-4 w-4 text-slate-700 shrink-0" />
              )}
              <span className="font-medium">{step.label}</span>
            </li>
          );
        })}
      </ol>

      <p className="mt-6 text-xs text-slate-500">
        This typically takes 15–35 seconds depending on repository size and Gemini API latency.
      </p>
    </div>
  );
}
