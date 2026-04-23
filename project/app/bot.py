from __future__ import annotations

import json
import logging

import discord
from discord.ext import commands

from .config import AppConfig
from .db import Database
from .filters.keyword_filter import KeywordFilter
from .filters.llm_classifier import LLMClassifier
from .filters.masking import mask_text
from .settings import GuildSettings

logger = logging.getLogger(__name__)


class BaseballTopicMaskerBot(commands.Bot):
    """Discord bot that masks baseball-related chat messages."""

    def __init__(self, cfg: AppConfig) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guild_messages = True

        super().__init__(command_prefix="!", intents=intents)
        self.cfg = cfg
        self.db = Database(cfg.db_path)
        self.keyword_filter = KeywordFilter(cfg.keywords_path)
        self.llm_classifier = LLMClassifier(
            base_url=cfg.ollama_base_url,
            model=cfg.ollama_model,
            prompt_path=cfg.prompt_path,
            temperature=cfg.llm_temperature,
            timeout_seconds=cfg.ollama_timeout_seconds,
        )
        self.defaults = {
            "keyword_threshold": cfg.default_keyword_threshold,
            "llm_threshold": cfg.default_llm_threshold,
            "mask_mode": cfg.default_mask_mode,
            "llm_enabled": cfg.default_llm_enabled,
            "original_message_action": cfg.default_original_message_action,
            "store_original_content": cfg.default_store_original_content,
        }

    async def setup_hook(self) -> None:
        await self.load_extension("app.commands.admin")
        await self.tree.sync()

    def get_settings(self, guild_id: int) -> GuildSettings:
        return self.db.get_or_create_settings(
            guild_id,
            self.cfg.default_keyword_threshold,
            self.cfg.default_llm_threshold,
            self.cfg.default_mask_mode,
            self.cfg.default_llm_enabled,
            self.cfg.default_original_message_action,
            self.cfg.default_store_original_content,
        )

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or message.webhook_id is not None:
            return

        if message.guild is None:
            return

        settings = self.get_settings(message.guild.id)
        target_channels = settings.allowed_channels or []
        if target_channels and message.channel.id not in target_channels:
            return

        kw = self.keyword_filter.evaluate(message.content)
        if kw.score > 0:
            try:
                self.db.insert_keyword_hit(
                    {
                        "message_id": message.id,
                        "guild_id": message.guild.id,
                        "score": kw.score,
                        "matched_terms": json.dumps([h.term for h in kw.hits], ensure_ascii=False),
                    }
                )
            except Exception:
                logger.exception("failed to insert keyword hit")

        should_mask = False
        decision = "no_action"
        confidence: float | None = None
        reason = ""
        llm_mask_spans: list[str] = []

        if kw.score >= settings.keyword_threshold:
            should_mask = True
            decision = "keyword_match"
            confidence = 1.0
            reason = "keyword score threshold met"
        elif settings.llm_enabled:
            llm = await self.llm_classifier.classify(message.content)
            llm_mask_spans = llm.mask_spans
            try:
                self.db.insert_llm_result(
                    {
                        "message_id": message.id,
                        "guild_id": message.guild.id,
                        "is_baseball": None if llm.is_baseball is None else int(llm.is_baseball),
                        "confidence": llm.confidence,
                        "reason": llm.reason,
                        "raw_response": llm.raw_response,
                        "status": llm.status,
                    }
                )
            except Exception:
                logger.exception("failed to insert llm result")

            if llm.status == "ok" and llm.is_baseball and (llm.confidence or 0) >= settings.llm_threshold:
                should_mask = True
                decision = "llm_match"
                confidence = llm.confidence
                reason = llm.reason
            elif llm.status == "unknown":
                decision = "unknown_no_action"
                confidence = llm.confidence
                reason = llm.reason

        if should_mask:
            await self._mask_message(message=message, settings=settings, mask_spans=llm_mask_spans)

        try:
            self.db.insert_moderation_log(
                {
                    "guild_id": message.guild.id,
                    "channel_id": message.channel.id,
                    "message_id": message.id,
                    "user_id": message.author.id,
                    "content": message.content if settings.store_original_content else "[REDACTED]",
                    "decision": decision,
                    "confidence": confidence,
                    "reason": reason,
                }
            )
        except Exception:
            logger.exception("failed to insert moderation log")

        if settings.log_channel_id:
            await self._send_log_message(
                message=message,
                settings=settings,
                decision=decision,
                confidence=confidence,
                reason=reason,
                keyword_score=kw.score,
            )

        await self.process_commands(message)

    async def _mask_message(self, message: discord.Message, settings: GuildSettings, mask_spans: list[str]) -> None:
        replacement = mask_text(message.content, settings.mask_mode, mask_spans=mask_spans)

        if settings.original_message_action == "delete_and_replace":
            try:
                await message.delete()
            except discord.HTTPException:
                logger.exception("failed to delete source message")

        try:
            await message.channel.send(replacement)
        except discord.HTTPException:
            logger.exception("failed to send replacement message")

    async def _send_log_message(
        self,
        message: discord.Message,
        settings: GuildSettings,
        decision: str,
        confidence: float | None,
        reason: str,
        keyword_score: float,
    ) -> None:
        channel = message.guild.get_channel(settings.log_channel_id or 0)
        if channel is None or not isinstance(channel, discord.TextChannel):
            return

        content_for_log = message.content if settings.store_original_content else "[REDACTED]"
        text = (
            f"user=<@{message.author.id}>\n"
            f"channel=<#{message.channel.id}>\n"
            f"decision={decision}\n"
            f"confidence={confidence}\n"
            f"keyword_score={keyword_score}\n"
            f"reason={reason}\n"
            f"content={content_for_log}"
        )
        try:
            await channel.send(text)
        except discord.HTTPException:
            logger.exception("failed to send log message")


def create_bot(cfg: AppConfig) -> BaseballTopicMaskerBot:
    """Create configured bot instance."""

    return BaseballTopicMaskerBot(cfg)
