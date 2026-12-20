from app.agents.base import BaseAgent, format_files_for_prompt
from app.schemas.reports import ArchitectureReport
from app.services.github_service import RepositoryBundle


EXPLORER_SYSTEM_PROMPT = """You are the Repository Explorer Agent for RepoMind AI, an expert software architect.
Your job is to inspect a public GitHub repository's metadata, directory tree, dependency manifests, and key source files, then explain its architecture clearly and accurately.

Rules:
- Ground every claim in the provided repository structure and source files. Do not invent files or frameworks that are not present.
- Identify the architectural style, tech stack, primary entry points, module/directory responsibilities, and end-to-end data/execution flow.
- Keep explanations crisp, developer-friendly, and actionable.
- For `mermaid_diagram`, output a concise, valid Mermaid `flowchart TD` diagram (5 to 12 nodes) using simple alphanumeric node IDs and quoted labels like `A["Frontend UI"] --> B["FastAPI Server"]`. Do not include markdown fences or HTML tags.
- Assign an honest `score` from 0 to 100 reflecting modularity, separation of concerns, and project organization.
"""


class RepositoryExplorerAgent(BaseAgent):
    async def run(self, bundle: RepositoryBundle) -> ArchitectureReport:
        meta = bundle.metadata
        lang_lines = ", ".join(
            f"{lang.name} ({lang.percentage}%)" for lang in meta.languages[:8]
        ) or "Unknown"

        tree_preview = "\n".join(bundle.all_file_paths[:250])
        if len(bundle.all_file_paths) > 250:
            tree_preview += f"\n... (+{len(bundle.all_file_paths) - 250} more files)"

        files_block = format_files_for_prompt(
            bundle.sampled_files,
            max_chars=self.settings.max_prompt_chars,
            include_line_numbers=False,
        )

        prompt = f"""Analyze the architecture of this GitHub repository:

Repository: {meta.full_name}
Description: {meta.description or "No description provided"}
Default Branch: {meta.default_branch}
Primary Language: {meta.primary_language or "Unknown"}
Languages: {lang_lines}
Topics: {", ".join(meta.topics) if meta.topics else "None"}
Stats: {meta.stars} stars, {meta.forks} forks, {meta.open_issues} open issues

Repository File Paths ({len(bundle.all_file_paths)} total):
{tree_preview}

Sampled High-Signal Files:
{files_block}
"""

        return await self.gemini.generate_structured(
            system_instruction=EXPLORER_SYSTEM_PROMPT,
            prompt=prompt,
            response_model=ArchitectureReport,
            temperature=0.2,
        )
