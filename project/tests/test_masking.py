from app.filters.masking import apply_mask_spans, mask_text


def test_replace_notice() -> None:
    assert "가려졌습니다" in mask_text("홈런", "replace_notice")


def test_spoiler_echo() -> None:
    assert mask_text("홈런", "spoiler_echo") == "||홈런||"


def test_masked_echo() -> None:
    assert mask_text("홈런 치는 장면", "masked_echo") == "███ ███ ███"


def test_apply_mask_spans_partial() -> None:
    content = "오늘 홈런과 OPS 얘기만 가리기"
    masked = apply_mask_spans(content, ["홈런", "OPS"])
    assert masked == "오늘 ███과 ███ 얘기만 가리기"
