"""
规则检测模块（rule_detector）

功能：
- 定义规则数据结构及校验
- 基于正则规则对文本进行检测，返回检测项（位置、上下文、严重性等）
- 支持从字典/配置加载规则并校验
- 支持对文件调用（结合 `app.utils.file_handler.extract_text_from_file`）

注意：该模块专注规则检测逻辑，不负责 HTTP 层或数据库持久化。
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Pattern

from app.utils.file_handler import extract_text_from_file, FileProcessingError


logger = logging.getLogger("zhishen-dun.rule_detector")


class RuleConfigError(Exception):
    """规则配置错误（字段缺失、正则无法编译等）。"""


class RuleDetectionError(Exception):
    """检测过程中的错误（如文件解析失败）。"""


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class Rule:
    """规则定义数据类。

    字段说明：
      - id: 规则唯一标识
      - name: 简短名称
      - description: 详细说明
      - pattern: 正则表达式字符串（捕获组按需使用）
      - severity: 严重性
      - enabled: 是否启用
      - flags: 正则编译标记（int），例如 re.IGNORECASE
    """
    id: str
    name: str
    description: str
    pattern: str
    severity: Severity = Severity.MEDIUM
    enabled: bool = True
    flags: int = 0
    _compiled: Pattern | None = field(init=False, default=None, repr=False)

    def __post_init__(self) -> None:
        if not self.id or not self.name or not self.pattern:
            raise RuleConfigError("规则必须包含 'id', 'name', 'pattern' 字段")
        try:
            self._compiled = re.compile(self.pattern, self.flags)
        except re.error as e:
            logger.exception("编译正则失败 (rule=%s): %s", self.id, e)
            raise RuleConfigError(f"规则正则编译失败: {e}") from e


@dataclass
class Detection:
    """检测结果。

    字段：
      - rule_id, rule_name, severity
      - start, end: 文本中的位置索引
      - match_text: 被匹配的文本
      - context: 上下文字符串（默认前后 30 个字符）
      - meta: 可选元数据
    """
    rule_id: str
    rule_name: str
    severity: Severity
    start: int
    end: int
    match_text: str
    context: str
    meta: Optional[Dict] = None


def load_rules_from_dicts(dicts: Iterable[Dict]) -> List[Rule]:
    """从字典序列加载规则并校验。

    每个字典可能包含：id,name,description,pattern,severity,enabled,flags
    若 severity 非法，将抛出 `RuleConfigError`。
    """
    rules: List[Rule] = []
    for idx, d in enumerate(dicts):
        try:
            sev = d.get("severity", Severity.MEDIUM)
            if isinstance(sev, str):
                try:
                    sev = Severity(sev)
                except ValueError:
                    raise RuleConfigError(f"未知的 severity 值: {d.get('severity')}")

            rule = Rule(
                id=str(d["id"]) if "id" in d else f"rule_{idx}",
                name=str(d.get("name", "Unnamed Rule")),
                description=str(d.get("description", "")),
                pattern=str(d["pattern"]),
                severity=sev,
                enabled=bool(d.get("enabled", True)),
                flags=int(d.get("flags", 0)),
            )
            rules.append(rule)
        except KeyError as e:
            logger.exception("规则配置缺少必填字段: %s", e)
            raise RuleConfigError(f"规则配置缺少必填字段: {e}") from e
    return rules


def _make_context(text: str, start: int, end: int, radius: int = 30) -> str:
    """根据位置返回上下文字符串，避免越界。"""
    s = max(0, start - radius)
    e = min(len(text), end + radius)
    return text[s:e].replace("\n", " ")


def detect_in_text(text: str, rules: Iterable[Rule], *, max_matches_per_rule: int = 100) -> List[Detection]:
    """在纯文本中应用规则并返回检测结果列表。

    参数:
      - text: 待检测文本
      - rules: 规则集合（`Rule` 实例）
      - max_matches_per_rule: 为防止 ReDoS 或超大匹配，限制每条规则返回的最大匹配数
    """
    if text is None:
        return []
    detections: List[Detection] = []
    for rule in rules:
        if not rule.enabled:
            continue
        if rule._compiled is None:
            # 规则未正确编译
            logger.warning("规则未编译，跳过: %s", rule.id)
            continue
        count = 0
        try:
            for m in rule._compiled.finditer(text):
                if count >= max_matches_per_rule:
                    logger.warning("规则 %s 达到最大匹配限制 (%d)，停止继续匹配", rule.id, max_matches_per_rule)
                    break
                start, end = m.span()
                match_text = m.group(0)
                context = _make_context(text, start, end)
                detections.append(
                    Detection(
                        rule_id=rule.id,
                        rule_name=rule.name,
                        severity=rule.severity,
                        start=start,
                        end=end,
                        match_text=match_text,
                        context=context,
                        meta={"groups": m.groups()} if m.groups() else None,
                    )
                )
                count += 1
        except re.error as e:
            logger.exception("规则匹配时正则错误 (rule=%s): %s", rule.id, e)
            # 将异常包装为 RuleDetectionError，上层可以选择忽略或返回 500
            raise RuleDetectionError(f"规则匹配时出错: {e}") from e
    return detections


async def detect_in_file(file_path: str | bytes | Path, rules: Iterable[Rule], *,
                         max_matches_per_rule: int = 100) -> List[Detection]:
    """从文件提取文本并对其运行检测器。

    该函数是 async 的，因为 `extract_text_from_file` 可能涉及文件 I/O。
    """
    try:
        text = extract_text_from_file(file_path)
    except FileProcessingError as e:
        logger.exception("从文件提取文本失败: %s", file_path)
        raise RuleDetectionError(f"从文件提取文本失败: {e}") from e

    # 规则检测为 CPU-bound 的正则匹配，保持同步函数调用即可；这里直接调用
    return detect_in_text(text, rules, max_matches_per_rule=max_matches_per_rule)


__all__ = [
    "Rule",
    "Detection",
    "Severity",
    "load_rules_from_dicts",
    "detect_in_text",
    "detect_in_file",
    "RuleConfigError",
    "RuleDetectionError",
]
