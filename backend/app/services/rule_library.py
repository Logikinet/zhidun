"""内置规则库。"""

from app.services.rule_detector import Rule, load_rules_from_dicts


DEFAULT_RULES = [
    {
        "id": "cn_id_card",
        "name": "身份证号",
        "description": "中国大陆18位身份证号码",
        "pattern": r"(?<!\d)\d{6}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx](?!\d)",
        "severity": "high",
    },
    {
        "id": "mobile_phone",
        "name": "手机号",
        "description": "中国大陆手机号",
        "pattern": r"(?<!\d)(?:\+?86[- ]?)?1[3-9]\d{9}(?!\d)",
        "severity": "high",
    },
    {
        "id": "email",
        "name": "邮箱",
        "description": "邮箱地址",
        "pattern": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "severity": "medium",
    },
    {
        "id": "student_id",
        "name": "学号",
        "description": "常见8到12位纯数字学号",
        "pattern": r"(?i)\b(?:学号|student[_\s-]?id)[:：]?\s*[A-Za-z0-9]{6,20}\b",
        "severity": "medium",
    },
    {
        "id": "employee_id",
        "name": "工号",
        "description": "常见带前缀工号",
        "pattern": r"(?i)\b(?:EMP|JOB|STAFF|工号|employee[_\s-]?id)[:：]?\s*[A-Za-z0-9_-]{4,20}\b",
        "severity": "medium",
    },
    {
        "id": "api_key",
        "name": "API Key",
        "description": "常见 API Key 形式",
        "pattern": r"\b(?:sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z\-_]{35})\b",
        "severity": "high",
    },
    {
        "id": "token",
        "name": "Token",
        "description": "常见 Token/JWT 形式",
        "pattern": r"\b(?:Bearer\s+)?(?:eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9._-]+\.[A-Za-z0-9._-]+|[A-Fa-f0-9]{32,})\b",
        "severity": "high",
    },
    {
        "id": "password",
        "name": "密码",
        "description": "疑似明文密码字段",
        "pattern": r"(?i)\b(?:password|passwd|pwd|口令|密码)\s*[:=：]\s*['\"]?[^'\"\s]{6,}",
        "severity": "high",
    },
]


def get_default_rules() -> list[Rule]:
    """加载默认规则。"""
    return load_rules_from_dicts(DEFAULT_RULES)
