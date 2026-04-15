from __future__ import annotations

import re


NOTICE_TEXT = "이 메시지는 주제 제한으로 가려졌습니다."


def apply_mask_spans(content: str, spans: list[str]) -> str:
    """Apply partial masking based on span strings; ignores unmatched spans."""

    masked = content
    for span in spans:
        term = (span or "").strip()
        if not term:
            continue
        masked = masked.replace(term, "███")
    return masked


def mask_text(content: str, mode: str, mask_spans: list[str] | None = None) -> str:
    """Mask content according to selected policy mode."""

    if mode == "replace_notice":
        return NOTICE_TEXT
    if mode == "spoiler_echo":
        masked_content = apply_mask_spans(content, mask_spans or []) if mask_spans else content
        return f"||{masked_content}||"
    if mode == "masked_echo":
        if mask_spans:
            return apply_mask_spans(content, mask_spans)
        return _masked_echo(content)
    raise ValueError(f"Unknown mask mode: {mode}")


def _masked_echo(content: str) -> str:
    """Replace each non-whitespace token by black square symbols."""

    return re.sub(r"\S+", "███", content)
