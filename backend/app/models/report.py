from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.database import Base


class RiskReport(Base):
    """风险分析报告。"""

    __tablename__ = "risk_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)  # text | file
    filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    overall_risk: Mapped[str] = mapped_column(String(16), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    rule_hits: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    ai_findings: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    statistics: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    original_preview: Mapped[str] = mapped_column(Text, nullable=False)
    masked_preview: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    user = relationship("User", back_populates="reports")
