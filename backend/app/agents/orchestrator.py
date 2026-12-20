import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.agents.code_review_agent import CodeReviewAgent
from app.agents.documentation_agent import DocumentationAgent
from app.agents.explorer_agent import RepositoryExplorerAgent
from app.config import Settings, get_settings
from app.database import SessionLocal
from app.models.analysis import Analysis
from app.schemas.reports import (
    ActionItem,
    ArchitectureReport,
    CategoryScores,
    CodeReviewReport,
    ConsolidatedReport,
    DocumentationReport,
    StaticAnalysisReport,
)
from app.services.gemini_client import GeminiClient, GeminiClientError
from app.services.github_service import GitHubService, GitHubServiceError, RepositoryBundle
from app.services.static_analysis import StaticAnalysisService

logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _score_to_grade(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


class AnalysisOrchestrator:
    """Coordinates GitHub ingestion, Pylint/Bandit static analysis, and the 3 specialized AI agents."""

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or get_settings()
        self.github = GitHubService(self.settings)
        self.static_analyzer = StaticAnalysisService(self.settings)
        self.gemini = GeminiClient(self.settings)
        self.explorer_agent = RepositoryExplorerAgent(self.gemini, self.settings)
        self.code_review_agent = CodeReviewAgent(self.gemini, self.settings)
        self.documentation_agent = DocumentationAgent(self.gemini, self.settings)

    async def run_analysis(self, analysis_id: str) -> None:
        db: Session = SessionLocal()
        try:
            record = db.get(Analysis, analysis_id)
            if not record:
                logger.warning("Analysis %s not found.", analysis_id)
                return

            self._update_progress(db, record, "running", "Fetching repository metadata & files")

            bundle = await self.github.fetch_repository_bundle(record.owner, record.repo_name)
            record.default_branch = bundle.metadata.default_branch
            record.metadata_json = bundle.metadata.model_dump()
            record.file_tree_json = bundle.file_tree.model_dump()
            db.commit()

            self._update_progress(db, record, "running", "Running Pylint & Bandit static analysis")
            static_report = await asyncio.to_thread(
                self.static_analyzer.analyze_python_files, bundle.python_files
            )
            record.static_analysis_json = static_report.model_dump()
            db.commit()

            self._update_progress(
                db, record, "running", "Running Explorer & Code Review AI agents"
            )
            architecture_report, code_review_report = await asyncio.gather(
                self.explorer_agent.run(bundle),
                self.code_review_agent.run(bundle, static_report),
            )
            record.architecture_report_json = architecture_report.model_dump()
            record.code_review_report_json = code_review_report.model_dump()
            db.commit()

            self._update_progress(db, record, "running", "Running Documentation AI agent")
            documentation_report = await self.documentation_agent.run(
                bundle, architecture_report
            )
            record.documentation_report_json = documentation_report.model_dump()
            db.commit()

            self._update_progress(db, record, "running", "Compiling consolidated report")
            consolidated = self._build_consolidated_report(
                bundle=bundle,
                static_report=static_report,
                architecture=architecture_report,
                code_review=code_review_report,
                documentation=documentation_report,
            )

            record.consolidated_report_json = consolidated.model_dump()
            record.overall_score = consolidated.overall_score
            record.status = "completed"
            record.current_step = "Completed"
            record.error_message = None
            record.completed_at = _utcnow()
            db.commit()

        except (GitHubServiceError, GeminiClientError) as exc:
            logger.error("Analysis %s failed: %s", analysis_id, exc)
            self._mark_failed(db, analysis_id, str(exc))
        except Exception as exc:
            logger.exception("Unexpected error during analysis %s", analysis_id)
            self._mark_failed(db, analysis_id, f"Unexpected analysis error: {exc}")
        finally:
            db.close()

    @staticmethod
    def _update_progress(db: Session, record: Analysis, status: str, step: str) -> None:
        record.status = status
        record.current_step = step
        db.commit()

    @staticmethod
    def _mark_failed(db: Session, analysis_id: str, message: str) -> None:
        try:
            db.rollback()
            record = db.get(Analysis, analysis_id)
            if record:
                record.status = "failed"
                record.current_step = "Failed"
                record.error_message = message[:1000]
                record.completed_at = _utcnow()
                db.commit()
        except Exception:
            logger.exception("Failed to persist failure state for %s", analysis_id)

    @staticmethod
    def _build_consolidated_report(
        *,
        bundle: RepositoryBundle,
        static_report: StaticAnalysisReport,
        architecture: ArchitectureReport,
        code_review: CodeReviewReport,
        documentation: DocumentationReport,
    ) -> ConsolidatedReport:
        scores = CategoryScores(
            architecture=architecture.score,
            code_quality=code_review.quality_score,
            security=code_review.security_score,
            documentation=documentation.score,
        )
        overall = round(
            (scores.architecture + scores.code_quality + scores.security + scores.documentation)
            / 4
        )
        grade = _score_to_grade(overall)

        top_risks: list[str] = []
        for issue in code_review.security_issues:
            if issue.severity in ("critical", "high", "medium"):
                top_risks.append(f"[{issue.severity.upper()} Security] {issue.title} ({issue.file})")
        for issue in code_review.quality_issues:
            if issue.severity in ("critical", "high"):
                top_risks.append(f"[{issue.severity.upper()} Quality] {issue.title} ({issue.file})")
        if static_report.applicable and static_report.bandit.high > 0:
            top_risks.append(
                f"Bandit detected {static_report.bandit.high} high-severity security finding(s) in Python files."
            )
        if not documentation.has_readme:
            top_risks.append("Repository is missing a README file, hindering onboarding.")
        top_risks = list(dict.fromkeys(top_risks))[:6]

        key_strengths = list(
            dict.fromkeys(
                architecture.strengths[:2]
                + code_review.strengths[:2]
                + documentation.strengths[:2]
            )
        )[:6]

        action_plan: list[ActionItem] = []
        for sec in code_review.security_issues[:2]:
            action_plan.append(
                ActionItem(
                    priority="P1" if sec.severity in ("critical", "high") else "P2",
                    category="Security",
                    task=f"{sec.title}: {sec.recommendation}",
                    impact="High" if sec.severity in ("critical", "high") else "Medium",
                )
            )
        for qual in code_review.quality_issues[:2]:
            action_plan.append(
                ActionItem(
                    priority="P1" if qual.severity in ("critical", "high") else "P2",
                    category="Code Quality",
                    task=f"{qual.title}: {qual.recommendation}",
                    impact="High" if qual.severity in ("critical", "high") else "Medium",
                )
            )
        for imp in architecture.improvements[:2]:
            action_plan.append(
                ActionItem(
                    priority="P2",
                    category="Architecture",
                    task=imp,
                    impact="Medium",
                )
            )
        for gap in documentation.gaps[:2]:
            action_plan.append(
                ActionItem(
                    priority="P3" if documentation.has_readme else "P2",
                    category="Documentation",
                    task=f"Address README gap: {gap}",
                    impact="Medium",
                )
            )

        static_note = ""
        if static_report.applicable:
            pylint_part = (
                f"Pylint score {static_report.pylint.score}/10 ({static_report.pylint.issue_count} issues)"
                if static_report.pylint.ran
                else "Pylint unavailable"
            )
            bandit_part = (
                f"Bandit found {static_report.bandit.high} high / {static_report.bandit.medium} medium / {static_report.bandit.low} low security alerts"
                if static_report.bandit.ran
                else "Bandit unavailable"
            )
            static_note = f" Python static analysis ({pylint_part}; {bandit_part}) was combined with AI review."

        executive_summary = (
            f"{bundle.metadata.full_name} scored {overall}/100 (Grade {grade}) across architecture "
            f"({scores.architecture}), code quality ({scores.code_quality}), security ({scores.security}), "
            f"and documentation ({scores.documentation}). {architecture.summary}{static_note}"
        )

        return ConsolidatedReport(
            overall_score=overall,
            grade=grade,
            executive_summary=executive_summary,
            category_scores=scores,
            top_risks=top_risks,
            key_strengths=key_strengths,
            action_plan=action_plan[:8],
        )
