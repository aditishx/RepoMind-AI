import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import DateTime, Index, Integer, JSON, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

JSONType = JSON().with_variant(JSONB, "postgresql")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Analysis(Base):
    __tablename__ = "analyses"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    repo_url: Mapped[str] = mapped_column(String(500), nullable=False)
    owner: Mapped[str] = mapped_column(String(255), nullable=False)
    repo_name: Mapped[str] = mapped_column(String(255), nullable=False)
    repo_full_name: Mapped[str] = mapped_column(String(512), nullable=False)
    default_branch: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    current_step: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    overall_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    metadata_json: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONType, nullable=True
    )
    file_tree_json: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONType, nullable=True
    )
    static_analysis_json: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONType, nullable=True
    )
    architecture_report_json: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONType, nullable=True
    )
    code_review_report_json: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONType, nullable=True
    )
    documentation_report_json: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONType, nullable=True
    )
    consolidated_report_json: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONType, nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __table_args__ = (
        Index("idx_analyses_created_at", created_at.desc()),
        Index("idx_analyses_repo_full_name", repo_full_name),
    )
