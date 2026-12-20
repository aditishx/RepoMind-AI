from fastapi import APIRouter

from app.config import get_settings
from app.database import check_db_connection
from app.schemas.api import HealthResponse
from app.services.gemini_client import GeminiClient

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    settings = get_settings()
    db_ok = check_db_connection()
    gemini = GeminiClient(settings)
    return HealthResponse(
        status="ok" if db_ok else "degraded",
        database="connected" if db_ok else "disconnected",
        gemini_configured=gemini.is_configured(),
        github_token_configured=bool(settings.github_token.strip()),
    )
