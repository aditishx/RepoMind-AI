from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agents.orchestrator import AnalysisOrchestrator
from app.database import get_db
from app.models.analysis import Analysis
from app.schemas.api import (
    AnalysisDetailResponse,
    AnalysisListResponse,
    AnalysisSummaryResponse,
    AnalyzeRepoRequest,
    FileContentResponse,
)
from app.services.export_service import build_json_export, build_pdf_export
from app.services.gemini_client import GeminiClient
from app.services.github_service import GitHubService, GitHubServiceError, parse_github_url

router = APIRouter(prefix="/analyses", tags=["analyses"])


def _to_summary(record: Analysis) -> AnalysisSummaryResponse:
    meta = record.metadata_json or {}
    return AnalysisSummaryResponse(
        id=record.id,
        repo_url=record.repo_url,
        owner=record.owner,
        repo_name=record.repo_name,
        repo_full_name=record.repo_full_name,
        default_branch=record.default_branch,
        status=record.status,
        current_step=record.current_step,
        error_message=record.error_message,
        overall_score=record.overall_score,
        primary_language=meta.get("primary_language"),
        stars=meta.get("stars"),
        created_at=record.created_at,
        completed_at=record.completed_at,
    )


def _to_detail(record: Analysis) -> AnalysisDetailResponse:
    return AnalysisDetailResponse(
        id=record.id,
        repo_url=record.repo_url,
        owner=record.owner,
        repo_name=record.repo_name,
        repo_full_name=record.repo_full_name,
        default_branch=record.default_branch,
        status=record.status,
        current_step=record.current_step,
        error_message=record.error_message,
        overall_score=record.overall_score,
        metadata=record.metadata_json,
        file_tree=record.file_tree_json,
        static_analysis=record.static_analysis_json,
        architecture_report=record.architecture_report_json,
        code_review_report=record.code_review_report_json,
        documentation_report=record.documentation_report_json,
        consolidated_report=record.consolidated_report_json,
        created_at=record.created_at,
        completed_at=record.completed_at,
    )


@router.post("", response_model=AnalysisSummaryResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_analysis(
    payload: AnalyzeRepoRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> AnalysisSummaryResponse:
    gemini = GeminiClient()
    if not gemini.is_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GEMINI_API_KEY is not configured on the backend server. Add it to backend/.env and restart.",
        )

    try:
        owner, repo, canonical_url = parse_github_url(payload.repo_url)
    except GitHubServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    record = Analysis(
        repo_url=canonical_url,
        owner=owner,
        repo_name=repo,
        repo_full_name=f"{owner}/{repo}",
        status="pending",
        current_step="Queued for analysis",
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    orchestrator = AnalysisOrchestrator()
    background_tasks.add_task(orchestrator.run_analysis, record.id)

    return _to_summary(record)


@router.get("", response_model=AnalysisListResponse)
def list_analyses(
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    search: str = Query(default="", max_length=100),
    db: Session = Depends(get_db),
) -> AnalysisListResponse:
    base_stmt = select(Analysis)
    count_stmt = select(func.count()).select_from(Analysis)

    if search.strip():
        pattern = f"%{search.strip()}%"
        base_stmt = base_stmt.where(Analysis.repo_full_name.ilike(pattern))
        count_stmt = count_stmt.where(Analysis.repo_full_name.ilike(pattern))

    total = db.scalar(count_stmt) or 0
    rows = db.scalars(
        base_stmt.order_by(Analysis.created_at.desc()).offset(offset).limit(limit)
    ).all()

    return AnalysisListResponse(
        items=[_to_summary(r) for r in rows],
        total=total,
    )


@router.get("/{analysis_id}", response_model=AnalysisDetailResponse)
def get_analysis(analysis_id: str, db: Session = Depends(get_db)) -> AnalysisDetailResponse:
    record = db.get(Analysis, analysis_id)
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    return _to_detail(record)


@router.delete("/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_analysis(analysis_id: str, db: Session = Depends(get_db)) -> Response:
    record = db.get(Analysis, analysis_id)
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    db.delete(record)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{analysis_id}/file", response_model=FileContentResponse)
async def get_repository_file(
    analysis_id: str,
    path: str = Query(..., min_length=1, max_length=500),
    db: Session = Depends(get_db),
) -> FileContentResponse:
    record = db.get(Analysis, analysis_id)
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")

    branch = record.default_branch or "main"
    gh = GitHubService()
    try:
        content, size, truncated = await gh.fetch_single_file(
            record.owner, record.repo_name, branch, path
        )
    except GitHubServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return FileContentResponse(path=path, content=content, size=size, truncated=truncated)


@router.get("/{analysis_id}/export/json")
def export_analysis_json(analysis_id: str, db: Session = Depends(get_db)) -> Response:
    record = db.get(Analysis, analysis_id)
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    if record.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Report export is only available for completed analyses.",
        )

    filename = f"repomind-{record.owner}-{record.repo_name}.json"
    data = build_json_export(record)
    return Response(
        content=data,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{analysis_id}/export/pdf")
def export_analysis_pdf(analysis_id: str, db: Session = Depends(get_db)) -> Response:
    record = db.get(Analysis, analysis_id)
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    if record.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Report export is only available for completed analyses.",
        )

    filename = f"repomind-{record.owner}-{record.repo_name}.pdf"
    pdf_bytes = build_pdf_export(record)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
