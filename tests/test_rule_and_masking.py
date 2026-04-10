from app.services.masking_service import mask_sensitive_text
from app.services.rule_detector import detect_in_text
from app.services.rule_library import get_default_rules


def test_rule_detection_with_default_rules():
    text = "联系人手机号 13812345678，邮箱 test@example.com，token=eyJabc.def.ghi"
    detections = detect_in_text(text, get_default_rules())
    detected_rule_ids = {d.rule_id for d in detections}
    assert "mobile_phone" in detected_rule_ids
    assert "email" in detected_rule_ids
    assert "token" in detected_rule_ids


def test_masking_sensitive_text():
    text = "张三手机: 13812345678, 身份证: 110101199901011234"
    detections = detect_in_text(text, get_default_rules())
    result = mask_sensitive_text(text, detections)
    assert "13812345678" not in result.masked_text
    assert "110101199901011234" not in result.masked_text
    assert result.replaced_count >= 2
