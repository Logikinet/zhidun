from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from app.services.rule_detector import Detection, Severity


@dataclass
class MaskingResult:
    masked_text: str
    replaced_count: int
    high_risk_paragraphs: int


def _mask_phone(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    if len(digits) >= 7:
        return f"{digits[:3]}****{digits[-4:]}"
    return "***"


def _mask_id_card(value: str) -> str:
    cleaned = value.strip()
    if len(cleaned) >= 8:
        return f"{cleaned[:3]}***********{cleaned[-4:]}"
    return "***"


def _mask_email(value: str) -> str:
    if "@" not in value:
        return "***"
    name, domain = value.split("@", 1)
    if len(name) <= 1:
        return f"*@" + domain
    return f"{name[0]}***@{domain}"


def _mask_token(_: str) -> str:
    return "***TOKEN***"


def _mask_password(value: str) -> str:
    return re.sub(r"(?i)(password|passwd|pwd|口令|密码)\s*[:=：]\s*.+", r"\1=***", value)


def _replace_by_rule_id(match_text: str, rule_id: str) -> str:
    if rule_id == "mobile_phone":
        return _mask_phone(match_text)
    if rule_id == "cn_id_card":
        return _mask_id_card(match_text)
    if rule_id == "email":
        return _mask_email(match_text)
    if rule_id in {"token", "api_key"}:
        return _mask_token(match_text)
    if rule_id == "password":
        return _mask_password(match_text)
    return "***"


def _mark_high_risk_paragraphs(text: str, detections: Iterable[Detection]) -> tuple[str, int]:
    high_hits = [d for d in detections if d.severity == Severity.HIGH]
    if not high_hits:
        return text, 0

    lines = text.splitlines()
    marked_count = 0
    for idx, line in enumerate(lines):
        if line.startswith("[HIGH-RISK]"):
            continue
        if any(d.match_text and d.match_text in line for d in high_hits):
            lines[idx] = "[HIGH-RISK] " + line
            marked_count += 1
    return "\n".join(lines), marked_count


def mask_sensitive_text(text: str, detections: Iterable[Detection]) -> MaskingResult:
    """根据检测结果执行脱敏。"""
    result_text = text
    replaced = 0

    # 先按匹配文本长度逆序替换，降低短匹配覆盖长匹配的问题
    sorted_detections = sorted(detections, key=lambda d: len(d.match_text), reverse=True)
    for detection in sorted_detections:
        source = detection.match_text
        if not source:
            continue
        replacement = _replace_by_rule_id(source, detection.rule_id)
        count_before = result_text.count(source)
        if count_before == 0:
            continue
        result_text = result_text.replace(source, replacement)
        replaced += count_before

    result_text, high_risk_marked = _mark_high_risk_paragraphs(result_text, sorted_detections)
    return MaskingResult(masked_text=result_text, replaced_count=replaced, high_risk_paragraphs=high_risk_marked)
