import { BrainCircuit, Github, History, Sparkles } from "lucide-react";
import { Link, useLocation } from "react-router-dom";

interface NavbarProps {
  geminiConfigured?: boolean | null;
}

export function Navbar({ geminiConfigured }: NavbarProps) {
  const location = useLocation();

  return (
    <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-slate-950/90 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
        <Link to="/" className="flex items-center gap-2.5 group">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600/20 border border-indigo-500/40 text-indigo-400 group-hover:bg-indigo-600/30 transition">
            <BrainCircuit className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-1.5">
              <span className="text-base font-bold tracking-tight text-white">RepoMind AI</span>
              <span className="rounded-full bg-indigo-500/15 px-2 py-0.5 text-[10px] font-medium text-indigo-300 border border-indigo-500/30">
                MVP
              </span>
            </div>
            <p className="text-[11px] text-slate-400 hidden sm:block">
              Intelligent GitHub Repository Analyst
            </p>
          </div>
        </Link>

        <nav className="flex items-center gap-3">
          {geminiConfigured === false && (
            <span
              title="Add GEMINI_API_KEY in backend/.env to run AI analyses"
              className="hidden md:inline-flex items-center gap-1.5 rounded-full bg-amber-500/10 border border-amber-500/30 px-2.5 py-1 text-xs text-amber-300"
            >
              <Sparkles className="h-3.5 w-3.5" />
              GEMINI_API_KEY missing
            </span>
          )}
          <Link
            to="/"
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition ${
              location.pathname === "/"
                ? "bg-slate-800 text-white"
                : "text-slate-300 hover:bg-slate-800/60 hover:text-white"
            }`}
          >
            <History className="h-4 w-4" />
            Analyze &amp; History
          </Link>
          <a
            href="https://github.com"
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-900 px-3 py-1.5 text-sm text-slate-300 hover:border-slate-700 hover:text-white transition"
          >
            <Github className="h-4 w-4" />
            <span className="hidden sm:inline">GitHub</span>
          </a>
        </nav>
      </div>
    </header>
  );
}
