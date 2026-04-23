from __future__ import annotations

from dataclasses import dataclass


@dataclass
class InspectionResult:
    matched: bool
    action: str
    decision: str
    confidence: float | None
    reason: str
    keyword_score: float
    mask_spans: list[str]