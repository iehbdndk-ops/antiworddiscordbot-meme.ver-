from pathlib import Path

from app.filters.keyword_filter import KeywordFilter


KEYWORDS_PATH = Path(__file__).resolve().parents[1] / "data" / "keywords.json"


def test_keyword_filter_scores_sample() -> None:
    kf = KeywordFilter(KEYWORDS_PATH)
    result = kf.evaluate("오늘 홈런 OPS 수치가 미쳤다")
    assert result.score >= 5
    assert any(hit.rule_type == "exact" for hit in result.hits)
    assert any(hit.rule_type == "regex" for hit in result.hits)


def test_keyword_filter_non_baseball_sentence() -> None:
    kf = KeywordFilter(KEYWORDS_PATH)
    result = kf.evaluate("오늘 저녁은 파스타 먹고 영화 볼래")
    assert result.score == 0
