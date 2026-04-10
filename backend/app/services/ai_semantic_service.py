from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from app.services.rule_detector import Detection


@dataclass
class SemanticResult:
    risk_level: str
    score: int
    reasons: list[str]
    tags: list[str]
    provider: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "risk_level": self.risk_level,
            "score": self.score,
            "reasons": self.reasons,
            "tags": self.tags,
            "provider": self.provider,
        }


class AISemanticAnalyzer:
    """语义风险分析器，优先调用大模型，失败时回退到本地启发式。"""

    def __init__(self) -> None:
        self.provider = os.getenv("AI_PROVIDER", "openai").strip().lower()
        self.openai_api_key = os.getenv("OPENAI_API_KEY", "")
        self.openai_base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
        self.openai_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.qwen_api_key = os.getenv("QWEN_API_KEY", "")
        self.qwen_base_url = os.getenv("QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
        self.qwen_model = os.getenv("QWEN_MODEL", "qwen-plus")
        self.deepseek_api_key = os.getenv("DEEPSEEK_API_KEY", "")
        self.deepseek_base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
        self.deepseek_model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
        self.prompt_template = self._load_prompt_template()

    async def analyze(self, text: str, detections: list[Detection]) -> SemanticResult:
        clipped = (text or "")[:4000]
        if not clipped.strip():
            return SemanticResult("low", 0, ["文本为空"], ["empty_text"], "local_heuristic")

        if self.provider == "openai" and self.openai_api_key:
            result = await self._analyze_by_openai(clipped, detections)
            if result:
                return result
        if self.provider == "qwen" and self.qwen_api_key:
            result = await self._analyze_by_qwen(clipped, detections)
            if result:
                return result
        if self.provider == "deepseek" and self.deepseek_api_key:
            result = await self._analyze_by_deepseek(clipped, detections)
            if result:
                return result

        return self._analyze_by_heuristic(clipped, detections)

    async def _analyze_by_openai(self, text: str, detections: list[Detection]) -> SemanticResult | None:
        url = f"{self.openai_base_url.rstrip('/')}/chat/completions"
        return await self._call_compatible_api(
            url=url,
            api_key=self.openai_api_key,
            model=self.openai_model,
            text=text,
            detections=detections,
            provider_name="openai",
        )

    async def _analyze_by_qwen(self, text: str, detections: list[Detection]) -> SemanticResult | None:
        url = f"{self.qwen_base_url.rstrip('/')}/chat/completions"
        return await self._call_compatible_api(
            url=url,
            api_key=self.qwen_api_key,
            model=self.qwen_model,
            text=text,
            detections=detections,
            provider_name="qwen",
        )

    async def _analyze_by_deepseek(self, text: str, detections: list[Detection]) -> SemanticResult | None:
        url = f"{self.deepseek_base_url.rstrip('/')}/chat/completions"
        return await self._call_compatible_api(
            url=url,
            api_key=self.deepseek_api_key,
            model=self.deepseek_model,
            text=text,
            detections=detections,
            provider_name="deepseek",
        )

    async def _call_compatible_api(
        self,
        *,
        url: str,
        api_key: str,
        model: str,
        text: str,
        detections: list[Detection],
        provider_name: str,
    ) -> SemanticResult | None:
        rules_summary = ", ".join(sorted({d.rule_name for d in detections})) or "none"
        prompt = self.prompt_template
        user_content = (
            f"文本:\n{text}\n\n"
            f"规则命中类型: {rules_summary}\n"
            "请综合判断是否包含未公开科研材料、学生隐私信息、内部资料泄露风险。"
        )
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": user_content},
            ],
            "temperature": 0.1,
        }
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.post(url, headers=headers, json=payload)
                response.raise_for_status()
                body = response.json()
            content = body["choices"][0]["message"]["content"]
            parsed = self._safe_parse_json(content)
            if not parsed:
                return None
            return SemanticResult(
                risk_level=str(parsed.get("risk_level", "medium")).lower(),
                score=int(parsed.get("score", 50)),
                reasons=list(parsed.get("reasons", ["模型未返回原因"])),
                tags=list(parsed.get("tags", ["semantic"])),
                provider=provider_name,
            )
        except Exception:
            return None

    def _load_prompt_template(self) -> str:
        default_prompt = (
            "你是敏感信息审核助手。基于文本和规则命中结果判断语义风险。"
            "仅返回 JSON，格式："
            '{"risk_level":"low|medium|high","score":0-100,"reasons":["..."],"tags":["..."]}'
        )
        env_path = os.getenv("AI_PROMPT_TEMPLATE_PATH", "").strip()
        if env_path:
            path = Path(env_path)
        else:
            path = Path(__file__).resolve().parents[3] / "ai_module" / "templates" / "prompt_template.txt"

        if not path.exists():
            return default_prompt
        try:
            content = path.read_text(encoding="utf-8").strip()
            return content or default_prompt
        except OSError:
            return default_prompt

    def _safe_parse_json(self, content: str) -> dict[str, Any] | None:
        stripped = content.strip()
        try:
            return json.loads(stripped)
        except json.JSONDecodeError:
            # 兼容包裹在代码块中的 JSON
            if "```" in stripped:
                stripped = stripped.replace("```json", "").replace("```", "").strip()
                try:
                    return json.loads(stripped)
                except json.JSONDecodeError:
                    return None
        return None

    def _analyze_by_heuristic(self, text: str, detections: list[Detection]) -> SemanticResult:
        score = min(len(detections) * 10, 60)
        reasons: list[str] = []
        tags: list[str] = []

        keyword_rules = [
            (("未公开", "保密", "内部资料", "内部文件"), 20, "疑似内部资料"),
            (("科研", "实验数据", "论文草稿", "课题"), 15, "疑似未公开科研材料"),
            (("学生", "学籍", "成绩", "班级"), 15, "疑似学生隐私信息"),
            (("身份证", "手机号", "住址", "邮箱"), 10, "疑似个人隐私信息"),
            (("token", "api key", "password", "secret"), 20, "疑似密钥凭据泄露"),
        ]
        lower_text = text.lower()
        for words, add, reason in keyword_rules:
            if any(w.lower() in lower_text for w in words):
                score += add
                reasons.append(reason)
                tags.append(reason.replace("疑似", ""))

        score = min(score, 100)
        if score >= 70:
            risk_level = "high"
        elif score >= 35:
            risk_level = "medium"
        else:
            risk_level = "low"

        if not reasons:
            reasons.append("未检测到明显语义风险关键词")
            tags.append("semantic_low_signal")

        return SemanticResult(risk_level, score, reasons, tags, "local_heuristic")
