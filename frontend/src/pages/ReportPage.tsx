import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  AlertTriangle,
  ArrowLeft,
  Download,
  FileJson,
  FileText,
  FolderTree,
  Layers,
  LayoutDashboard,
  Loader2,
  ShieldCheck,
} from "lucide-react";
import { api } from "../api/client";
import { AnalysisProgress } from "../components/AnalysisProgress";
import { ArchitectureTab } from "../components/ArchitectureTab";
import { CodeReviewTab } from "../components/CodeReviewTab";
import { ConsolidatedTab } from "../components/ConsolidatedTab";
import { FileExplorer } from "../components/FileExplorer";
import { ReadmeGeneratorTab } from "../components/ReadmeGeneratorTab";
import { RepoMetadataCard } from "../components/RepoMetadataCard";
import type { AnalysisDetail } from "../types/analysis";

type TabId = "overview" | "architecture" | "code-review" | "readme" | "files";

export function ReportPage() {
  const { id } = useParams<{ id: string }>();
  const [analysis, setAnalysis] = useState<AnalysisDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<TabId>("overview");

  useEffect(() => {
    if (!id) return;
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;

    async function poll() {
      if (!id || cancelled) return;
      try {
        const data = await api.getAnalysis(id);
        if (cancelled) return;
        setAnalysis(data);
        setError(null);
        setLoading(false);

        if (data.status === "pending" || data.status === "running") {
          timer = setTimeout(poll, 2000);
        }
      } catch (err) {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "Failed to load analysis.");
        setLoading(false);
      }
    }

    poll();

    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
    };
  }, [id]);

  if (loading) {
    return (
      <div className="flex items-center justify-center gap-2 py-24 text-slate-400">
        <Loader2 className="h-5 w-5 animate-spin text-indigo-400" />
        Loading analysis report...
      </div>
    );
  }

  if (error || !analysis) {
    return (
      <div className="mx-auto max-w-xl rounded-2xl border border-rose-500/30 bg-rose-500/10 p-6 text-center space-y-4">
        <AlertTriangle className="mx-auto h-8 w-8 text-rose-400" />
        <h2 className="text-lg font-semibold text-white">Unable to Load Analysis</h2>
        <p className="text-sm text-rose-200">{error || "Analysis record was not found."}</p>
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 rounded-lg bg-slate-800 px-4 py-2 text-sm text-white hover:bg-slate-700"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Home
        </Link>
      </div>
    );
  }

  if (analysis.status === "pending" || analysis.status === "running") {
    return (
      <div className="space-y-6">
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-sm text-slate-400 hover:text-white transition"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Dashboard
        </Link>
        <AnalysisProgress
          repoFullName={analysis.repo_full_name}
          currentStep={analysis.current_step}
        />
      </div>
    );
  }

  if (analysis.status === "failed") {
    return (
      <div className="space-y-6">
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-sm text-slate-400 hover:text-white transition"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Dashboard
        </Link>
        <div className="mx-auto max-w-2xl rounded-2xl border border-rose-500/40 bg-rose-500/10 p-8 space-y-3">
          <div className="flex items-center gap-2 text-rose-300">
            <AlertTriangle className="h-5 w-5" />
            <h2 className="text-lg font-semibold text-white">
              Analysis Failed for {analysis.repo_full_name}
            </h2>
          </div>
          <p className="text-sm text-rose-200">
            {analysis.error_message || "An unexpected error occurred during repository analysis."}
          </p>
        </div>
      </div>
    );
  }

  const tabs: { id: TabId; label: string; icon: React.ReactNode }[] = [
    { id: "overview", label: "Consolidated Report", icon: <LayoutDashboard className="h-4 w-4" /> },
    { id: "architecture", label: "AI Architecture", icon: <Layers className="h-4 w-4" /> },
    { id: "code-review", label: "Quality & Security", icon: <ShieldCheck className="h-4 w-4" /> },
    { id: "readme", label: "README Generator", icon: <FileText className="h-4 w-4" /> },
    { id: "files", label: "File Explorer", icon: <FolderTree className="h-4 w-4" /> },
  ];

  return (
    <div className="space-y-6">
      {/* Top Action Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-sm text-slate-400 hover:text-white transition"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Analyses
        </Link>

        <div className="flex flex-wrap items-center gap-2">
          <a
            href={api.exportJsonUrl(analysis.id)}
            download
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-medium text-slate-200 hover:border-indigo-500/50 hover:text-white transition"
          >
            <FileJson className="h-4 w-4 text-indigo-400" />
            Export JSON
          </a>
          <a
            href={api.exportPdfUrl(analysis.id)}
            download
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-indigo-500 transition"
          >
            <Download className="h-4 w-4" />
            Export PDF
          </a>
        </div>
      </div>

      {/* Repo Metadata + Languages */}
      {analysis.metadata && <RepoMetadataCard metadata={analysis.metadata} />}

      {/* Tabs Navigation */}
      <div className="flex gap-1.5 overflow-x-auto border-b border-slate-800 pb-2">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setActiveTab(tab.id)}
            className={`inline-flex items-center gap-2 whitespace-nowrap rounded-xl px-4 py-2.5 text-sm font-medium transition ${
              activeTab === tab.id
                ? "bg-indigo-600 text-white shadow-sm"
                : "text-slate-400 hover:bg-slate-800/70 hover:text-white"
            }`}
          >
            {tab.icon}
            {tab.label}
          </button>
        ))}
      </div>

      {/* Active Tab Content */}
      <div>
        {activeTab === "overview" && analysis.consolidated_report && (
          <ConsolidatedTab report={analysis.consolidated_report} />
        )}
        {activeTab === "architecture" && analysis.architecture_report && (
          <ArchitectureTab report={analysis.architecture_report} />
        )}
        {activeTab === "code-review" && analysis.code_review_report && (
          <CodeReviewTab
            review={analysis.code_review_report}
            staticAnalysis={analysis.static_analysis}
          />
        )}
        {activeTab === "readme" && analysis.documentation_report && (
          <ReadmeGeneratorTab
            report={analysis.documentation_report}
            repoName={analysis.repo_name}
          />
        )}
        {activeTab === "files" && analysis.file_tree && (
          <FileExplorer analysisId={analysis.id} fileTree={analysis.file_tree} />
        )}
      </div>
    </div>
  );
}
