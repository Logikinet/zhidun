from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class TextScanRequest(BaseModel):
    text: str = Field(min_length=1, title="检测文本", description="待审核的原始文本内容")
    do_masking: bool = Field(default=True, title="是否脱敏")
    save_report: bool = Field(default=True, title="是否保存报告")


class BatchScanRequest(BaseModel):
    texts: list[str] = Field(min_length=1, max_length=100, title="文本列表", description="批量检测文本集合")
    do_masking: bool = Field(default=True, title="是否脱敏")
    save_report: bool = Field(default=False, title="是否保存报告")


class RuleHitOut(BaseModel):
    rule_id: str
    rule_name: str
    severity: str
    start: int
    end: int
    match_text: str
    context: str
    meta: dict[str, Any] | None = None


class ScanReportOut(BaseModel):
    report_id: int | None = None
    source_type: str
    filename: str | None = None
    overall_risk: str
    summary: str
    statistics: dict[str, Any]
    rule_hits: list[RuleHitOut]
    ai_findings: dict[str, Any]
    original_preview: str
    masked_preview: str
    created_at: datetime | None = None
