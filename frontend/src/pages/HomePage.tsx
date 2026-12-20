import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { HistoryList } from "../components/HistoryList";
import { RepoInputForm } from "../components/RepoInputForm";
import type { AnalysisSummary } from "../types/analysis";

export function HomePage() {
  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const [history, setHistory] = useState<AnalysisSummary[]>([]);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [search, setSearch] = useState("");

  const loadHistory = useCallback(async (query: string) => {
    try {
      const data = await api.listAnalyses(query);
      setHistory(data.items);
    } catch {
      // Keep UI usable even if backend is waking up
    } finally {
      setLoadingHistory(false);
    }
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      loadHistory(search);
    }, 200);
    return () => clearTimeout(timer);
  }, [search, loadHistory]);

  async function handleAnalyze(repoUrl: string) {
    setSubmitting(true);
    setSubmitError(null);
    try {
      const created = await api.startAnalysis(repoUrl);
      navigate(`/analysis/${created.id}`);
    } catch (err) {
      setSubmitError(err instanceof Error ? err.message : "Failed to start repository analysis.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleDelete(id: string) {
    try {
      await api.deleteAnalysis(id);
      setHistory((prev) => prev.filter((item) => item.id !== id));
    } catch (err) {
      setSubmitError(err instanceof Error ? err.message : "Failed to delete analysis.");
    }
  }

  return (
    <div className="space-y-8">
      <RepoInputForm onSubmit={handleAnalyze} loading={submitting} error={submitError} />
      <HistoryList
        items={history}
        loading={loadingHistory}
        search={search}
        onSearchChange={setSearch}
        onDelete={handleDelete}
      />
    </div>
  );
}
