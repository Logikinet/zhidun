from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.report import RiskReport
from app.models.user import User
from app.services.ai_semantic_service import SemanticResult
from app.services.rule_detector import Detection


def _risk_level_from_score(score: int) -> str:
    if score >= 70:
        return "high"
    if score >= 35:
        return "medium"
    return "low"


def build_statistics(detections: list[Detection], semantic: SemanticResult) -> dict[str, Any]:
    by_severity = {"high": 0, "medium": 0, "low": 0}
    by_rule: dict[str, int] = {}
    for detection in detections:
        by_severity[detection.severity.value] += 1
        by_rule[detection.rule_id] = by_rule.get(detection.rule_id, 0) + 1

    return {
        "rule_hit_count": len(detections),
        "by_severity": by_severity,
        "by_rule": by_rule,
        "semantic_score": semantic.score,
        "semantic_provider": semantic.provider,
    }


def build_summary(detections: list[Detection], semantic: SemanticResult) -> tuple[str, str]:
    base_score = semantic.score + min(len(detections) * 5, 30)
    overall_risk = _risk_level_from_score(min(base_score, 100))
    summary = (
        f"规则命中 {len(detections)} 项，语义评分 {semantic.score}，综合风险等级为 {overall_risk.upper()}。"
        f" 语义依据：{'；'.join(semantic.reasons[:3])}"
    )
    return overall_risk, summary


def detection_to_dict(detection: Detection) -> dict[str, Any]:
    return {
        "rule_id": detection.rule_id,
        "rule_name": detection.rule_name,
        "severity": detection.severity.value,
        "start": detection.start,
        "end": detection.end,
        "match_text": detection.match_text,
        "context": detection.context,
        "meta": detection.meta,
    }


def create_report(
    db: Session,
    *,
    source_type: str,
    filename: str | None,
    original_text: str,
    masked_text: str,
    detections: list[Detection],
    semantic: SemanticResult,
    user: User | None = None,
) -> RiskReport:
    stats = build_statistics(detections, semantic)
    overall_risk, summary = build_summary(detections, semantic)
    report = RiskReport(
        user_id=user.id if user else None,
        source_type=source_type,
        filename=filename,
        overall_risk=overall_risk,
        summary=summary,
        rule_hits=[detection_to_dict(d) for d in detections],
        ai_findings=semantic.to_dict(),
        statistics=stats,
        original_preview=original_text[:2000],
        masked_preview=masked_text[:2000],
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def get_report_by_id(db: Session, report_id: int, user: User | None = None) -> RiskReport | None:
    query = select(RiskReport).where(RiskReport.id == report_id)
    if user is not None and user.role != "admin":
        query = query.where(RiskReport.user_id == user.id)
    return db.execute(query).scalar_one_or_none()


def get_report_stats(db: Session, user: User | None = None) -> dict[str, Any]:
    base = select(RiskReport)
    if user is not None and user.role != "admin":
        base = base.where(RiskReport.user_id == user.id)
    subquery = base.subquery()

    total = db.execute(select(func.count()).select_from(subquery)).scalar_one()
    high = db.execute(
        select(func.count()).select_from(subquery).where(subquery.c.overall_risk == "high")
    ).scalar_one()
    medium = db.execute(
        select(func.count()).select_from(subquery).where(subquery.c.overall_risk == "medium")
    ).scalar_one()
    low = db.execute(
        select(func.count()).select_from(subquery).where(subquery.c.overall_risk == "low")
    ).scalar_one()
    latest = db.execute(select(func.max(subquery.c.created_at))).scalar_one()

    return {
        "total_reports": int(total),
        "high_risk_reports": int(high),
        "medium_risk_reports": int(medium),
        "low_risk_reports": int(low),
        "latest_report_at": latest if isinstance(latest, datetime) or latest is None else None,
    }


def list_reports(db: Session, user: User | None = None, limit: int = 20, offset: int = 0) -> list[RiskReport]:
    query = select(RiskReport).order_by(RiskReport.created_at.desc()).limit(limit).offset(offset)
    if user is not None and user.role != "admin":
        query = query.where(RiskReport.user_id == user.id)
    return list(db.execute(query).scalars().all())
