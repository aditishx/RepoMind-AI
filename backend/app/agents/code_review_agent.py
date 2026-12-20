import json

from app.agents.base import BaseAgent, format_files_for_prompt
from app.schemas.reports import CodeReviewReport, StaticAnalysisReport
from app.services.github_service import RepositoryBundle


CODE_REVIEW_SYSTEM_PROMPT = """You are the Code Review Agent for RepoMind AI, a principal software engineer and AppSec reviewer.
Your job is to evaluate code quality, maintainability, reliability, and security using the sampled source files and any Pylint/Bandit static analysis output.

Rules:
- Synthesize static analysis findings (Pylint & Bandit) when provided, filtering out obvious false positives and highlighting genuine bugs, code smells, or security risks.
- Review sampled code across ALL languages present (not just Python) for error handling, coupling, modularity, hardcoded secrets, injection risks, unsafe deserialization, weak auth/CORS, or resource leaks.
- Reference exact file paths and approximate line numbers from the numbered code listings whenever possible.
- Assign realistic `quality_score` (0-100) and `security_score` (0-100).
- Provide concrete, developer-ready recommendations for each issue and a prioritized list of refactoring priorities.
- Limit `quality_issues` to the top 8 most impactful findings and `security_issues` to the top 8 most impactful findings.
"""


class CodeReviewAgent(BaseAgent):
    async def run(
        self,
        bundle: RepositoryBundle,
        static_analysis: StaticAnalysisReport,
    ) -> CodeReviewReport:
        meta = bundle.metadata

        # Combine sampled files + python files (deduplicated) for review
        review_files: dict[str, str] = {}
        for path, content in bundle.sampled_files.items():
            review_files[path] = content
        for path, content in bundle.python_files.items():
            review_files.setdefault(path, content)

        static_summary = {
            "applicable": static_analysis.applicable,
            "message": static_analysis.message,
            "analyzed_files": static_analysis.analyzed_files,
            "pylint": {
                "ran": static_analysis.pylint.ran,
                "score": static_analysis.pylint.score,
                "issue_count": static_analysis.pylint.issue_count,
                "top_issues": [i.model_dump() for i in static_analysis.pylint.issues[:25]],
            },
            "bandit": {
                "ran": static_analysis.bandit.ran,
                "high": static_analysis.bandit.high,
                "medium": static_analysis.bandit.medium,
                "low": static_analysis.bandit.low,
                "top_issues": [i.model_dump() for i in static_analysis.bandit.issues[:25]],
            },
        }

        files_block = format_files_for_prompt(
            review_files,
            max_chars=self.settings.max_prompt_chars - 8_000,
            include_line_numbers=True,
        )

        prompt = f"""Perform a code quality and security review for this repository:

Repository: {meta.full_name}
Primary Language: {meta.primary_language or "Unknown"}
Description: {meta.description or "None"}

Static Analysis Results (Pylint & Bandit):
{json.dumps(static_summary, indent=2)}

Sampled Source Files (with line numbers):
{files_block}
"""

        return await self.gemini.generate_structured(
            system_instruction=CODE_REVIEW_SYSTEM_PROMPT,
            prompt=prompt,
            response_model=CodeReviewReport,
            temperature=0.15,
        )
