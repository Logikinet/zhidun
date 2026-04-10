from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ReportStatsOut(BaseModel):
    total_reports: int = Field(title="报告总数")
    high_risk_reports: int = Field(title="高风险报告数")
    medium_risk_reports: int = Field(title="中风险报告数")
    low_risk_reports: int = Field(title="低风险报告数")
    latest_report_at: datetime | None = Field(default=None, title="最近报告时间")


class ReportDetailOut(BaseModel):
    id: int
    user_id: int | None
    source_type: str
    filename: str | None
    overall_risk: str
    summary: str
    statistics: dict[str, Any]
    rule_hits: list[dict[str, Any]]
    ai_findings: dict[str, Any]
    original_preview: str
    masked_preview: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ReportListItemOut(BaseModel):
    id: int
    source_type: str
    filename: str | None
    overall_risk: str
    summary: str
    created_at: datetime

    model_config = {"from_attributes": True}
