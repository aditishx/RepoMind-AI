from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "RepoMind AI"
    app_version: str = "1.0.0"

    # API Keys & AI Config
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    github_token: str = ""

    # Database
    database_url: str = "sqlite:///./repomind.db"

    # CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Limits to keep analysis fast, safe, and within token/memory budgets
    max_tree_nodes: int = 1000
    max_sampled_files: int = 15
    max_python_static_files: int = 15
    max_file_size_bytes: int = 40_000
    max_prompt_chars: int = 55_000
    static_analysis_timeout_seconds: int = 25
    github_timeout_seconds: float = 20.0

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def normalized_database_url(self) -> str:
        url = self.database_url.strip()
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+psycopg://", 1)
        if url.startswith("postgresql://") and "+psycopg" not in url:
            return url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()
