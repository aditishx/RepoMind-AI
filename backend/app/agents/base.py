from app.config import Settings, get_settings
from app.services.gemini_client import GeminiClient


def format_files_for_prompt(
    files: dict[str, str],
    max_chars: int,
    include_line_numbers: bool = False,
) -> str:
    """Format a dictionary of {path: content} into a bounded prompt block."""
    blocks: list[str] = []
    used = 0

    for path, content in files.items():
        if include_line_numbers:
            lines = content.splitlines()
            body = "\n".join(f"{idx + 1:4d}: {line}" for idx, line in enumerate(lines))
        else:
            body = content

        header = f"--- FILE: {path} ---\n"
        remaining = max_chars - used - len(header) - 64
        if remaining <= 200:
            break

        if len(body) > remaining:
            body = body[:remaining] + "\n... [truncated]"

        block = f"{header}{body}\n"
        blocks.append(block)
        used += len(block)

    return "\n".join(blocks)


class BaseAgent:
    def __init__(self, gemini_client: GeminiClient, settings: Settings | None = None):
        self.gemini = gemini_client
        self.settings = settings or get_settings()
