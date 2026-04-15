from app.filters.llm_classifier import parse_llm_json


def test_parse_valid_json() -> None:
    raw = '{"is_baseball": true, "confidence": 0.91, "reason": "baseball context", "mask_spans": ["홈런"]}'
    result = parse_llm_json(raw)
    assert result.status == "ok"
    assert result.is_baseball is True
    assert result.confidence == 0.91


def test_parse_invalid_json_returns_unknown() -> None:
    result = parse_llm_json("not-json")
    assert result.status == "unknown"
    assert result.is_baseball is None


def test_parse_missing_fields_returns_unknown() -> None:
    result = parse_llm_json('{"is_baseball": true}')
    assert result.status == "unknown"
