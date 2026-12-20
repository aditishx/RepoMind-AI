export interface LanguageStat {
  name: string;
  bytes: number;
  percentage: number;
}

export interface RepoMetadata {
  full_name: string;
  owner: string;
  name: string;
  html_url: string;
  description?: string | null;
  default_branch: string;
  primary_language?: string | null;
  stars: number;
  forks: number;
  watchers: number;
  open_issues: number;
  size_kb: number;
  license?: string | null;
  homepage?: string | null;
  topics: string[];
  created_at?: string | null;
  updated_at?: string | null;
  languages: LanguageStat[];
}

export interface FileTreeNode {
  name: string;
  path: string;
  type: "tree" | "blob";
  size?: number | null;
  analyzed?: boolean;
  children: FileTreeNode[];
}

export interface FileTreePayload {
  truncated: boolean;
  total_files: number;
  total_directories: number;
  analyzed_paths: string[];
  nodes: FileTreeNode[];
}

export interface PylintIssue {
  type: string;
  symbol: string;
  message_id: string;
  path: string;
  line: number;
  column: number;
  message: string;
}

export interface BanditIssue {
  test_id: string;
  test_name: string;
  severity: string;
  confidence: string;
  path: string;
  line: number;
  issue_text: string;
  more_info?: string | null;
}

export interface StaticAnalysisReport {
  applicable: boolean;
  message: string;
  analyzed_files: string[];
  pylint: {
    ran: boolean;
    score?: number | null;
    issue_count: number;
    error?: string | null;
    issues: PylintIssue[];
  };
  bandit: {
    ran: boolean;
    high: number;
    medium: number;
    low: number;
    issue_count: number;
    error?: string | null;
    issues: BanditIssue[];
  };
}

export interface ModuleSummary {
  path: string;
  responsibility: string;
}

export interface ArchitectureReport {
  score: number;
  summary: string;
  architecture_style: string;
  tech_stack: string[];
  entry_points: string[];
  modules: ModuleSummary[];
  data_flow: string;
  strengths: string[];
  improvements: string[];
  mermaid_diagram?: string;
}

export interface ReviewFinding {
  severity: "critical" | "high" | "medium" | "low" | "info";
  file: string;
  line?: number | null;
  title: string;
  description: string;
  recommendation: string;
}

export interface CodeReviewReport {
  quality_score: number;
  security_score: number;
  summary: string;
  strengths: string[];
  quality_issues: ReviewFinding[];
  security_issues: ReviewFinding[];
  refactoring_priorities: string[];
}

export interface DocumentationReport {
  score: number;
  has_readme: boolean;
  summary: string;
  strengths: string[];
  gaps: string[];
  improved_readme_markdown: string;
}

export interface ActionItem {
  priority: "P1" | "P2" | "P3";
  category: "Architecture" | "Code Quality" | "Security" | "Documentation";
  task: string;
  impact: "High" | "Medium" | "Low";
}

export interface ConsolidatedReport {
  overall_score: number;
  grade: string;
  executive_summary: string;
  category_scores: {
    architecture: number;
    code_quality: number;
    security: number;
    documentation: number;
  };
  top_risks: string[];
  key_strengths: string[];
  action_plan: ActionItem[];
}

export interface AnalysisSummary {
  id: string;
  repo_url: string;
  owner: string;
  repo_name: string;
  repo_full_name: string;
  default_branch?: string | null;
  status: "pending" | "running" | "completed" | "failed" | string;
  current_step?: string | null;
  error_message?: string | null;
  overall_score?: number | null;
  primary_language?: string | null;
  stars?: number | null;
  created_at: string;
  completed_at?: string | null;
}

export interface AnalysisDetail {
  id: string;
  repo_url: string;
  owner: string;
  repo_name: string;
  repo_full_name: string;
  default_branch?: string | null;
  status: "pending" | "running" | "completed" | "failed" | string;
  current_step?: string | null;
  error_message?: string | null;
  overall_score?: number | null;
  metadata?: RepoMetadata | null;
  file_tree?: FileTreePayload | null;
  static_analysis?: StaticAnalysisReport | null;
  architecture_report?: ArchitectureReport | null;
  code_review_report?: CodeReviewReport | null;
  documentation_report?: DocumentationReport | null;
  consolidated_report?: ConsolidatedReport | null;
  created_at: string;
  completed_at?: string | null;
}

export interface AnalysisListResponse {
  items: AnalysisSummary[];
  total: number;
}

export interface FileContentResponse {
  path: string;
  content: string;
  size: number;
  truncated: boolean;
}

export interface HealthResponse {
  status: string;
  database: string;
  gemini_configured: boolean;
  github_token_configured: boolean;
}
