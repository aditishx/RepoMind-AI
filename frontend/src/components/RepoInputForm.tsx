import { FormEvent, useState } from "react";
import { ArrowRight, Github, Loader2, Sparkles } from "lucide-react";

interface RepoInputFormProps {
  onSubmit: (repoUrl: string) => Promise<void>;
  loading: boolean;
  error: string | null;
}

const EXAMPLES = [
  { label: "tiangolo/fastapi", url: "https://github.com/tiangolo/fastapi" },
  { label: "pallets/flask", url: "https://github.com/pallets/flask" },
  { label: "expressjs/express", url: "https://github.com/expressjs/express" },
];

export function RepoInputForm({ onSubmit, loading, error }: RepoInputFormProps) {
  const [url, setUrl] = useState("");

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!url.trim() || loading) return;
    await onSubmit(url.trim());
  }

  return (
    <div className="rounded-2xl border border-slate-800 bg-gradient-to-b from-slate-900 to-slate-950 p-6 sm:p-8 shadow-xl">
      <div className="max-w-2xl">
        <div className="inline-flex items-center gap-1.5 rounded-full border border-indigo-500/30 bg-indigo-500/10 px-3 py-1 text-xs font-medium text-indigo-300 mb-4">
          <Sparkles className="h-3.5 w-3.5" />
          3 Specialized AI Agents + Pylint &amp; Bandit Static Analysis
        </div>
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">
          Analyze any public GitHub repository in seconds
        </h1>
        <p className="mt-2 text-sm sm:text-base text-slate-400">
          Get an architectural breakdown, automated Python static analysis, AI code quality &amp;
          security review, an improved README.md, and exportable JSON/PDF reports.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="mt-6 flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Github className="pointer-events-none absolute left-3.5 top-1/2 h-5 w-5 -translate-y-1/2 text-slate-500" />
          <input
            type="text"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://github.com/owner/repository or owner/repo"
            disabled={loading}
            className="w-full rounded-xl border border-slate-700 bg-slate-950 pl-11 pr-4 py-3 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/30 disabled:opacity-60"
          />
        </div>
        <button
          type="submit"
          disabled={loading || !url.trim()}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-6 py-3 text-sm font-semibold text-white hover:bg-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 disabled:cursor-not-allowed disabled:opacity-50 transition"
        >
          {loading ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Starting...
            </>
          ) : (
            <>
              Analyze Repository
              <ArrowRight className="h-4 w-4" />
            </>
          )}
        </button>
      </form>

      <div className="mt-4 flex flex-wrap items-center gap-2 text-xs text-slate-400">
        <span>Try an example:</span>
        {EXAMPLES.map((ex) => (
          <button
            key={ex.label}
            type="button"
            disabled={loading}
            onClick={() => setUrl(ex.url)}
            className="rounded-md border border-slate-800 bg-slate-900 px-2.5 py-1 text-slate-300 hover:border-indigo-500/40 hover:text-indigo-300 transition"
          >
            {ex.label}
          </button>
        ))}
      </div>

      {error && (
        <div className="mt-4 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
          {error}
        </div>
      )}
    </div>
  );
}
