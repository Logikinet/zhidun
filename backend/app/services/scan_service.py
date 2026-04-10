from __future__ import annotations

from app.services.ai_semantic_service import AISemanticAnalyzer
from app.services.masking_service import mask_sensitive_text
from app.services.report_service import build_statistics, build_summary, detection_to_dict
from app.services.rule_detector import detect_in_text
from app.services.rule_library import get_default_rules


class ScanService:
    def __init__(self) -> None:
        self.rules = get_default_rules()
        self.semantic_analyzer = AISemanticAnalyzer()

    async def scan_text(self, text: str, do_masking: bool = True) -> dict:
        detections = detect_in_text(text, self.rules)
        semantic = await self.semantic_analyzer.analyze(text, detections)
        if do_masking:
            masking_result = mask_sensitive_text(text, detections)
            masked_text = masking_result.masked_text
            masking_stats = {
                "masked_replacements": masking_result.replaced_count,
                "high_risk_paragraphs": masking_result.high_risk_paragraphs,
            }
        else:
            masked_text = text
            masking_stats = {"masked_replacements": 0, "high_risk_paragraphs": 0}

        overall_risk, summary = build_summary(detections, semantic)
        statistics = build_statistics(detections, semantic)
        statistics.update(masking_stats)

        return {
            "source_type": "text",
            "filename": None,
            "overall_risk": overall_risk,
            "summary": summary,
            "statistics": statistics,
            "rule_hits": [detection_to_dict(d) for d in detections],
            "ai_findings": semantic.to_dict(),
            "original_preview": text[:2000],
            "masked_preview": masked_text[:2000],
            "detections_raw": detections,
            "semantic_raw": semantic,
        }

    async def scan_batch_texts(self, texts: list[str], do_masking: bool = True) -> list[dict]:
        results: list[dict] = []
        for text in texts:
            if not text.strip():
                continue
            results.append(await self.scan_text(text, do_masking=do_masking))
        return results
