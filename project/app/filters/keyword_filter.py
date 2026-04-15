from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re
from typing import Any


@dataclass
class KeywordHit:
    term: str
    weight: float
    rule_type: str


@dataclass
class KeywordResult:
    score: float
    hits: list[KeywordHit]

    @property
    def is_match(self) -> bool:
        return len(self.hits) > 0


class KeywordFilter:
    """Keyword based classifier for baseball topic detection."""

    def __init__(self, keywords_path: Path) -> None:
        self.keywords_path = keywords_path
        self.rules: dict[str, list[dict[str, Any]]] = {"exact": [], "alias": [], "regex": []}
        self.reload()

    def reload(self) -> None:
        """Load keyword rules from disk."""

        data = json.loads(self.keywords_path.read_text(encoding="utf-8"))
        self.rules["exact"] = data.get("exact", [])
        self.rules["alias"] = data.get("alias", [])
        self.rules["regex"] = data.get("regex", [])

    def evaluate(self, text: str) -> KeywordResult:
        """Evaluate input text and return weighted keyword hits."""

        content = text or ""
        hits: list[KeywordHit] = []

        for item in self.rules["exact"]:
            term = item["term"]
            if term in content:
                hits.append(KeywordHit(term=term, weight=float(item.get("weight", 1)), rule_type="exact"))

        lower_text = content.lower()
        for item in self.rules["alias"]:
            term = item["term"]
            if term.lower() in lower_text:
                hits.append(KeywordHit(term=term, weight=float(item.get("weight", 1)), rule_type="alias"))

        for item in self.rules["regex"]:
            pattern = item["pattern"]
            if re.search(pattern, content):
                hits.append(KeywordHit(term=pattern, weight=float(item.get("weight", 1)), rule_type="regex"))

        score = sum(hit.weight for hit in hits)
        return KeywordResult(score=score, hits=hits)
