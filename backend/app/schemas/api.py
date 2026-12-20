from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, Field


class AnalyzeRepoRequest(BaseModel):
    repo_url: str = Field(
        ...,
        min_length=3,
        max_length=500,
        examples=["https://github.com/tiangolo/fastapi"],
    )


class AnalysisSummaryResponse(BaseModel):
    id: str
    repo_url: str
    owner: str
    repo_name: str
    repo_full_name: str
    default_branch: Optional[str] = None
    status: str
    current_step: Optional[str] = None
    error_message: Optional[str] = None
    overall_score: Optional[int] = None
    primary_language: Optional[str] = None
    stars: Optional[int] = None
    created_at: datetime
    completed_at: Optional[datetime] = None


class AnalysisListResponse(BaseModel):
    items: List[AnalysisSummaryResponse]
    total: int


class AnalysisDetailResponse(BaseModel):
    id: str
    repo_url: str
    owner: str
    repo_name: str
    repo_full_name: str
    default_branch: Optional[str] = None
    status: str
    current_step: Optional[str] = None
    error_message: Optional[str] = None
    overall_score: Optional[int] = None
    metadata: Optional[dict[str, Any]] = None
    file_tree: Optional[dict[str, Any]] = None
    static_analysis: Optional[dict[str, Any]] = None
    architecture_report: Optional[dict[str, Any]] = None
    code_review_report: Optional[dict[str, Any]] = None
    documentation_report: Optional[dict[str, Any]] = None
    consolidated_report: Optional[dict[str, Any]] = None
    created_at: datetime
    completed_at: Optional[datetime] = None


class FileContentResponse(BaseModel):
    path: str
    content: str
    size: int
    truncated: bool = False


class HealthResponse(BaseModel):
    status: str
    database: str
    gemini_configured: bool
    github_token_configured: bool
