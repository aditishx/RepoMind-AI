from typing import List, Literal, Optional

from pydantic import BaseModel, Field


# --- Repository Metadata & Tree ---


class LanguageStat(BaseModel):
    name: str
    bytes: int
    percentage: float


class RepoMetadata(BaseModel):
    full_name: str
    owner: str
    name: str
    html_url: str
    description: Optional[str] = None
    default_branch: str = "main"
    primary_language: Optional[str] = None
    stars: int = 0
    forks: int = 0
    watchers: int = 0
    open_issues: int = 0
    size_kb: int = 0
    license: Optional[str] = None
    homepage: Optional[str] = None
    topics: List[str] = Field(default_factory=list)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    languages: List[LanguageStat] = Field(default_factory=list)


class FileTreeNode(BaseModel):
    name: str
    path: str
    type: Literal["tree", "blob"]
    size: Optional[int] = None
    analyzed: bool = False
    children: List["FileTreeNode"] = Field(default_factory=list)


FileTreeNode.model_rebuild()


class FileTreePayload(BaseModel):
    truncated: bool = False
    total_files: int = 0
    total_directories: int = 0
    analyzed_paths: List[str] = Field(default_factory=list)
    nodes: List[FileTreeNode] = Field(default_factory=list)


# --- Static Analysis (Pylint & Bandit) ---


class PylintIssue(BaseModel):
    type: str
    symbol: str
    message_id: str
    path: str
    line: int
    column: int = 0
    message: str


class PylintSummary(BaseModel):
    ran: bool = False
    score: Optional[float] = None
    issue_count: int = 0
    error: Optional[str] = None
    issues: List[PylintIssue] = Field(default_factory=list)


class BanditIssue(BaseModel):
    test_id: str
    test_name: str
    severity: str
    confidence: str
    path: str
    line: int
    issue_text: str
    more_info: Optional[str] = None


class BanditSummary(BaseModel):
    ran: bool = False
    high: int = 0
    medium: int = 0
    low: int = 0
    issue_count: int = 0
    error: Optional[str] = None
    issues: List[BanditIssue] = Field(default_factory=list)


class StaticAnalysisReport(BaseModel):
    applicable: bool = False
    message: str = ""
    analyzed_files: List[str] = Field(default_factory=list)
    pylint: PylintSummary = Field(default_factory=PylintSummary)
    bandit: BanditSummary = Field(default_factory=BanditSummary)


# --- Agent 1: Repository Explorer Agent ---


class ModuleSummary(BaseModel):
    path: str = Field(description="Directory or file path in the repository")
    responsibility: str = Field(description="Concise explanation of this module's role")


class ArchitectureReport(BaseModel):
    score: int = Field(ge=0, le=100, description="Architecture clarity and modularity score (0-100)")
    summary: str = Field(description="High-level architectural overview of the repository")
    architecture_style: str = Field(description="Detected architectural pattern, e.g. Layered REST API, Monorepo, CLI Tool")
    tech_stack: List[str] = Field(description="Detected frameworks, libraries, and runtimes")
    entry_points: List[str] = Field(description="Primary entry point files")
    modules: List[ModuleSummary] = Field(description="Key directories/modules and their responsibilities")
    data_flow: str = Field(description="How requests, data, or execution flow through the system")
    strengths: List[str] = Field(description="Architectural strengths")
    improvements: List[str] = Field(description="Suggested architectural improvements")
    mermaid_diagram: str = Field(
        description="Valid Mermaid flowchart (flowchart TD) illustrating major components without HTML tags, or empty string if unavailable",
    )


# --- Agent 2: Code Review Agent ---


class ReviewFinding(BaseModel):
    severity: Literal["critical", "high", "medium", "low", "info"]
    file: str = Field(description="Relative file path or 'repository' if general")
    line: Optional[int] = Field(description="Approximate line number if applicable, or null")
    title: str
    description: str
    recommendation: str


class CodeReviewReport(BaseModel):
    quality_score: int = Field(ge=0, le=100, description="Code quality and maintainability score (0-100)")
    security_score: int = Field(ge=0, le=100, description="Security posture score (0-100)")
    summary: str = Field(description="Overall code quality and security assessment")
    strengths: List[str] = Field(description="Notable code quality and security strengths")
    quality_issues: List[ReviewFinding] = Field(description="Top code quality findings")
    security_issues: List[ReviewFinding] = Field(description="Top security findings")
    refactoring_priorities: List[str] = Field(description="Prioritized refactoring recommendations")


# --- Agent 3: Documentation Agent ---


class DocumentationReport(BaseModel):
    score: int = Field(ge=0, le=100, description="Documentation quality and completeness score (0-100)")
    has_readme: bool = Field(description="Whether an existing README was present in the repository")
    summary: str = Field(description="Evaluation of the repository's current documentation")
    strengths: List[str] = Field(description="Strengths of the current documentation")
    gaps: List[str] = Field(description="Missing or unclear README sections")
    improved_readme_markdown: str = Field(
        description="Complete, ready-to-use improved README.md content in clean Markdown"
    )


# --- Consolidated Analysis Report ---


class CategoryScores(BaseModel):
    architecture: int
    code_quality: int
    security: int
    documentation: int


class ActionItem(BaseModel):
    priority: Literal["P1", "P2", "P3"]
    category: Literal["Architecture", "Code Quality", "Security", "Documentation"]
    task: str
    impact: Literal["High", "Medium", "Low"]


class ConsolidatedReport(BaseModel):
    overall_score: int = Field(ge=0, le=100)
    grade: str
    executive_summary: str
    category_scores: CategoryScores
    top_risks: List[str] = Field(default_factory=list)
    key_strengths: List[str] = Field(default_factory=list)
    action_plan: List[ActionItem] = Field(default_factory=list)
