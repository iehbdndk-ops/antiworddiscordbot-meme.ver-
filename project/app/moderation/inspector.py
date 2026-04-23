from __future__ import annotations

from app.moderation.result import InspectionResult


class Inspector:
    def __init__(self, keyword_filter, llm_classifier) -> None:
        self.keyword_filter = keyword_filter
        self.llm_classifier = llm_classifier

    async def inspect(self, message, settings) -> InspectionResult:
        if not getattr(settings, "court_enabled", True):
            return InspectionResult(
                matched=False,
                action="no_action",
                decision="disabled",
                confidence=None,
                reason="court off",
                keyword_score=0.0,
                mask_spans=[],
            )

        target_channels = getattr(settings, "target_channels", []) or []
        if target_channels and message.channel.id not in target_channels:
            return InspectionResult(
                matched=False,
                action="no_action",
                decision="skipped_channel",
                confidence=None,
                reason="channel not enabled",
                keyword_score=0.0,
                mask_spans=[],
            )

        content = (message.content or "").strip()
        if len(content) <= 2:
            return InspectionResult(
                matched=False,
                action="no_action",
                decision="too_short",
                confidence=None,
                reason="message too short",
                keyword_score=0.0,
                mask_spans=[],
            )

        kw = self.keyword_filter.evaluate(content)
        if kw.score >= settings.keyword_threshold:
            return InspectionResult(
                matched=True,
                action="mask",
                decision="keyword_match",
                confidence=1.0,
                reason="keyword threshold met",
                keyword_score=kw.score,
                mask_spans=[],
            )

        if settings.llm_enabled:
            llm = await self.llm_classifier.classify(content)
            if llm.status == "ok" and llm.is_baseball and (llm.confidence or 0) >= settings.llm_threshold:
                return InspectionResult(
                    matched=True,
                    action="mask",
                    decision="llm_match",
                    confidence=llm.confidence,
                    reason=llm.reason,
                    keyword_score=kw.score,
                    mask_spans=llm.mask_spans,
                )

            if llm.status == "unknown":
                return InspectionResult(
                    matched=False,
                    action="no_action",
                    decision="unknown_no_action",
                    confidence=llm.confidence,
                    reason=llm.reason,
                    keyword_score=kw.score,
                    mask_spans=[],
                )

        return InspectionResult(
            matched=False,
            action="no_action",
            decision="no_action",
            confidence=None,
            reason="no match",
            keyword_score=kw.score,
            mask_spans=[],
        )