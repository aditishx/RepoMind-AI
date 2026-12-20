import type {
  AnalysisDetail,
  AnalysisListResponse,
  AnalysisSummary,
  FileContentResponse,
  HealthResponse,
} from "../types/analysis";

const RAW_BASE = (import.meta.env.VITE_API_BASE_URL || "").trim().replace(/\/+$/, "");
export const API_BASE = RAW_BASE ? `${RAW_BASE}/api` : "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    ...init,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) {
        detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
      }
    } catch {
      // ignore parse failure
    }
    throw new Error(detail);
  }

  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export const api = {
  health(): Promise<HealthResponse> {
    return request<HealthResponse>("/health");
  },

  startAnalysis(repoUrl: string): Promise<AnalysisSummary> {
    return request<AnalysisSummary>("/analyses", {
      method: "POST",
      body: JSON.stringify({ repo_url: repoUrl }),
    });
  },

  listAnalyses(search = "", limit = 30): Promise<AnalysisListResponse> {
    const params = new URLSearchParams({ limit: String(limit) });
    if (search.trim()) params.set("search", search.trim());
    return request<AnalysisListResponse>(`/analyses?${params.toString()}`);
  },

  getAnalysis(id: string): Promise<AnalysisDetail> {
    return request<AnalysisDetail>(`/analyses/${encodeURIComponent(id)}`);
  },

  deleteAnalysis(id: string): Promise<void> {
    return request<void>(`/analyses/${encodeURIComponent(id)}`, {
      method: "DELETE",
    });
  },

  getFileContent(analysisId: string, filePath: string): Promise<FileContentResponse> {
    const params = new URLSearchParams({ path: filePath });
    return request<FileContentResponse>(
      `/analyses/${encodeURIComponent(analysisId)}/file?${params.toString()}`
    );
  },

  exportJsonUrl(analysisId: string): string {
    return `${API_BASE}/analyses/${encodeURIComponent(analysisId)}/export/json`;
  },

  exportPdfUrl(analysisId: string): string {
    return `${API_BASE}/analyses/${encodeURIComponent(analysisId)}/export/pdf`;
  },
};
