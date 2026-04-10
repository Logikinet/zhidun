import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config.database import Base
from app.models.user import User
from app.services.ai_semantic_service import AISemanticAnalyzer
from app.services.report_service import build_statistics, create_report
from app.services.rule_detector import detect_in_text
from app.services.rule_library import get_default_rules


@pytest.mark.asyncio
async def test_semantic_analyzer_fallback_heuristic():
    analyzer = AISemanticAnalyzer()
    analyzer.provider = "openai"
    analyzer.openai_api_key = ""
    text = "这是未公开科研实验数据，涉及学生成绩和身份证信息。"
    detections = detect_in_text(text, get_default_rules())
    result = await analyzer.analyze(text, detections)
    assert result.provider == "local_heuristic"
    assert result.risk_level in {"medium", "high"}
    assert result.score > 0


def test_report_creation_and_stats():
    engine = create_engine("sqlite:///:memory:")
    TestingSessionLocal = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()

    try:
        user = User(username="tester", email="tester@example.com", password_hash="hashed", role="user")
        db.add(user)
        db.commit()
        db.refresh(user)

        text = "手机号 13812345678"
        detections = detect_in_text(text, get_default_rules())
        analyzer = AISemanticAnalyzer()
        semantic = analyzer._analyze_by_heuristic(text, detections)  # noqa: SLF001
        stats = build_statistics(detections, semantic)
        assert stats["rule_hit_count"] >= 1

        report = create_report(
            db,
            source_type="text",
            filename=None,
            original_text=text,
            masked_text="手机号 138****5678",
            detections=detections,
            semantic=semantic,
            user=user,
        )
        assert report.id is not None
        assert report.user_id == user.id
        assert report.overall_risk in {"low", "medium", "high"}
    finally:
        db.close()
