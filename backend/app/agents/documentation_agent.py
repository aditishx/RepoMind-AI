from app.agents.base import BaseAgent, format_files_for_prompt
from app.schemas.reports import ArchitectureReport, DocumentationReport
from app.services.github_service import MANIFEST_FILENAMES, RepositoryBundle


DOCUMENTATION_SYSTEM_PROMPT = """You are the Documentation Agent for RepoMind AI, a senior developer advocate and technical writer.
Your job is to audit a repository's existing README (or absence of one), identify gaps, and generate a significantly improved, ready-to-use README.md.

Rules:
- Base every setup command, environment variable, tech stack detail, and folder description on the actual repository metadata, manifests, and architecture report. Never fabricate CLI commands or endpoints that aren't supported by the files.
- Evaluate the existing README fairly and assign a `score` (0-100). If no README exists, set `has_readme` to false and score low (<= 25).
- In `improved_readme_markdown`, produce clean, well-structured GitHub-flavored Markdown including: project title & concise pitch, key features, tech stack, architecture/folder overview, prerequisites & quickstart setup, configuration/environment variables (if applicable), usage, and license/contributing notes.
"""


class DocumentationAgent(BaseAgent):
    async def run(
        self,
        bundle: RepositoryBundle,
        architecture: ArchitectureReport,
    ) -> DocumentationReport:
        meta = bundle.metadata
        has_readme = bool(bundle.readme_content and bundle.readme_content.strip())
        existing_readme = (
            bundle.readme_content[:18_000]
            if has_readme and bundle.readme_content
            else "[NO README FOUND IN REPOSITORY]"
        )

        manifest_files = {
            path: content
            for path, content in bundle.sampled_files.items()
            if path.split("/")[-1].lower() in MANIFEST_FILENAMES
        }
        manifests_block = format_files_for_prompt(
            manifest_files, max_chars=15_000, include_line_numbers=False
        )

        modules_text = "\n".join(
            f"- {m.path}: {m.responsibility}" for m in architecture.modules[:15]
        )

        prompt = f"""Audit the documentation and generate an improved README.md for this repository:

Repository: {meta.full_name}
URL: {meta.html_url}
Description: {meta.description or "None"}
License: {meta.license or "Not specified"}
Primary Language: {meta.primary_language or "Unknown"}
Topics: {", ".join(meta.topics) if meta.topics else "None"}

Detected Architecture Summary (from Repository Explorer Agent):
- Style: {architecture.architecture_style}
- Summary: {architecture.summary}
- Tech Stack: {", ".join(architecture.tech_stack)}
- Entry Points: {", ".join(architecture.entry_points)}
- Key Modules:
{modules_text or "- N/A"}

Dependency & Config Manifests:
{manifests_block or "No manifest files detected."}

Existing README ({bundle.readme_path or "missing"}):
{existing_readme}
"""

        report = await self.gemini.generate_structured(
            system_instruction=DOCUMENTATION_SYSTEM_PROMPT,
            prompt=prompt,
            response_model=DocumentationReport,
            temperature=0.3,
        )
        report.has_readme = has_readme
        return report
