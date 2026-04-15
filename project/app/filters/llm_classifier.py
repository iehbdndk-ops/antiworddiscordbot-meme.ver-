from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any



@dataclass
class LLMDecision:
    status: str
    is_baseball: bool | None
    confidence: float | None
    reason: str
    mask_spans: list[str]
    raw_response: str


class LLMClassifier:
    """Ollama-backed strict JSON classifier."""

    def __init__(
        self,
        base_url: str,
        model: str,
        prompt_path: Path,
        temperature: float = 0.1,
        timeout_seconds: float = 20.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.temperature = temperature
        self.timeout_seconds = timeout_seconds
        self.prompt = prompt_path.read_text(encoding="utf-8")

    async def classify(self, text: str) -> LLMDecision:
        """Classify message topic via Ollama and parse strict JSON response."""

        payload = {
            "model": self.model,
            "stream": False,
            "format": "json",
            "options": {"temperature": self.temperature},
            "messages": [
                {"role": "system", "content": self.prompt},
                {"role": "user", "content": text},
            ],
        }
        try:
            import httpx
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                resp = await client.post(f"{self.base_url}/api/chat", json=payload)
                resp.raise_for_status()
                data = resp.json()
        except Exception as exc:  # network/runtime errors
            return LLMDecision(
                status="unknown",
                is_baseball=None,
                confidence=None,
                reason=f"llm_error:{type(exc).__name__}",
                mask_spans=[],
                raw_response="",
            )

        content = ((data.get("message") or {}).get("content") or "").strip()
        return parse_llm_json(content)


def parse_llm_json(raw_text: str) -> LLMDecision:
    """Parse model output into LLMDecision. Invalid JSON returns unknown state."""

    try:
        parsed: dict[str, Any] = json.loads(raw_text)
    except json.JSONDecodeError:
        return LLMDecision(
            status="unknown",
            is_baseball=None,
            confidence=None,
            reason="invalid_json",
            mask_spans=[],
            raw_response=raw_text,
        )

    required = {"is_baseball", "confidence", "reason", "mask_spans"}
    if not required.issubset(parsed):
        return LLMDecision(
            status="unknown",
            is_baseball=None,
            confidence=None,
            reason="missing_fields",
            mask_spans=[],
            raw_response=raw_text,
        )

    is_baseball = parsed.get("is_baseball")
    confidence = parsed.get("confidence")
    reason = str(parsed.get("reason", ""))
    mask_spans = parsed.get("mask_spans")

    if not isinstance(is_baseball, bool):
        return LLMDecision("unknown", None, None, "invalid_is_baseball", [], raw_text)
    if not isinstance(confidence, (int, float)):
        return LLMDecision("unknown", None, None, "invalid_confidence", [], raw_text)
    if not isinstance(mask_spans, list) or not all(isinstance(x, str) for x in mask_spans):
        return LLMDecision("unknown", None, None, "invalid_mask_spans", [], raw_text)

    conf = max(0.0, min(1.0, float(confidence)))
    return LLMDecision(
        status="ok",
        is_baseball=is_baseball,
        confidence=conf,
        reason=reason[:200],
        mask_spans=mask_spans,
        raw_response=raw_text,
    )
