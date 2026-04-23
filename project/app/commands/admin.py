from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands

from app.db import Database
from app.settings import (
    GuildSettings,
    validate_mask_mode,
    validate_original_message_action,
)

logger = logging.getLogger(__name__)


class AdminCommands(commands.Cog):
    """Guild configuration slash commands."""

    def __init__(self, bot: commands.Bot, db: Database, defaults: dict[str, object]) -> None:
        self.bot = bot
        self.db = db
        self.defaults = defaults

    def _require_guild(self, interaction: discord.Interaction) -> int:
        if interaction.guild_id is None:
            raise app_commands.AppCommandError("Guild only command.")
        return interaction.guild_id

    def _load_settings(self, guild_id: int) -> GuildSettings:
        return self.db.get_or_create_settings(
            guild_id,
            float(self.defaults["keyword_threshold"]),
            float(self.defaults["llm_threshold"]),
            str(self.defaults["mask_mode"]),
            bool(self.defaults["llm_enabled"]),
            str(self.defaults["original_message_action"]),
            bool(self.defaults["store_original_content"]),
        )

    @app_commands.command(name="status", description="현재 서버 설정을 확인합니다.")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def status(self, interaction: discord.Interaction) -> None:
        guild_id = self._require_guild(interaction)
        s = self._load_settings(guild_id)
        message = (
            f"keyword_threshold={s.keyword_threshold}\n"
            f"llm_threshold={s.llm_threshold}\n"
            f"mask_mode={s.mask_mode}\n"
            f"llm_enabled={s.llm_enabled}\n"
            f"original_message_action={s.original_message_action}\n"
            f"store_original_content={s.store_original_content}\n"
            f"log_channel_id={s.log_channel_id}\n"
            f"allowed_channels={s.allowed_channels or []}"
        )
        await interaction.response.send_message(message, ephemeral=True)

    @app_commands.command(name="set_log_channel", description="로그 채널을 설정합니다.")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def set_log_channel(self, interaction: discord.Interaction, channel: discord.TextChannel) -> None:
        guild_id = self._require_guild(interaction)
        s = self._load_settings(guild_id)
        s.log_channel_id = channel.id
        self.db.upsert_settings(s)
        await interaction.response.send_message(f"log_channel_id={channel.id}", ephemeral=True)

    @app_commands.command(name="set_mask_mode", description="가림 모드를 설정합니다.")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def set_mask_mode(self, interaction: discord.Interaction, mode: str) -> None:
        guild_id = self._require_guild(interaction)
        s = self._load_settings(guild_id)
        try:
            s.mask_mode = validate_mask_mode(mode)
        except ValueError:
            await interaction.response.send_message(
                "invalid mask mode. allowed: replace_notice, spoiler_echo, masked_echo",
                ephemeral=True,
            )
            return
        self.db.upsert_settings(s)
        await interaction.response.send_message(f"mask_mode={mode}", ephemeral=True)

    @app_commands.command(name="set_keyword_threshold", description="키워드 점수 threshold를 설정합니다.")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def set_keyword_threshold(
        self,
        interaction: discord.Interaction,
        threshold: app_commands.Range[float, 0, 100],
    ) -> None:
        guild_id = self._require_guild(interaction)
        s = self._load_settings(guild_id)
        s.keyword_threshold = float(threshold)
        self.db.upsert_settings(s)
        await interaction.response.send_message(f"keyword_threshold={threshold}", ephemeral=True)

    @app_commands.command(name="set_threshold", description="LLM confidence threshold를 설정합니다.")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def set_threshold(self, interaction: discord.Interaction, threshold: app_commands.Range[float, 0, 1]) -> None:
        guild_id = self._require_guild(interaction)
        s = self._load_settings(guild_id)
        s.llm_threshold = float(threshold)
        self.db.upsert_settings(s)
        await interaction.response.send_message(f"llm_threshold={threshold}", ephemeral=True)

    @app_commands.command(name="set_original_action", description="원문 처리 정책을 설정합니다.")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def set_original_action(self, interaction: discord.Interaction, action: str) -> None:
        guild_id = self._require_guild(interaction)
        s = self._load_settings(guild_id)
        try:
            s.original_message_action = validate_original_message_action(action)
        except ValueError:
            await interaction.response.send_message(
                "invalid action. allowed: keep_original, delete_and_replace",
                ephemeral=True,
            )
            return
        self.db.upsert_settings(s)
        await interaction.response.send_message(f"original_message_action={action}", ephemeral=True)

    @app_commands.command(name="set_store_original", description="로그 원문 저장 여부를 설정합니다.")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def set_store_original(self, interaction: discord.Interaction, enabled: bool) -> None:
        guild_id = self._require_guild(interaction)
        s = self._load_settings(guild_id)
        s.store_original_content = enabled
        self.db.upsert_settings(s)
        await interaction.response.send_message(f"store_original_content={enabled}", ephemeral=True)

    @app_commands.command(name="allow_channel", description="검사 대상 채널을 추가합니다.")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def allow_channel(self, interaction: discord.Interaction, channel: discord.TextChannel) -> None:
        guild_id = self._require_guild(interaction)
        s = self._load_settings(guild_id)
        allowed = set(s.allowed_channels or [])
        allowed.add(channel.id)
        s.allowed_channels = sorted(allowed)
        self.db.upsert_settings(s)
        await interaction.response.send_message(f"allowed {channel.id}", ephemeral=True)



    @app_commands.command(name="deny_channel", description="검사 대상 채널을 제거합니다.")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def deny_channel(self, interaction: discord.Interaction, channel: discord.TextChannel) -> None:
        guild_id = self._require_guild(interaction)
        s = self._load_settings(guild_id)
        allowed = set(s.allowed_channels or [])
        allowed.discard(channel.id)
        s.allowed_channels = sorted(allowed)
        self.db.upsert_settings(s)
        await interaction.response.send_message(f"denied {channel.id}", ephemeral=True)

    @app_commands.command(name="court_on", description="현재 채널에서 법정 모드를 활성화합니다.")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def court_on(self, interaction: discord.Interaction) -> None:
        guild_id = self._require_guild(interaction)
        s = self._load_settings(guild_id)

        target_channels = set(s.allowed_channels or [])
        if interaction.channel_id is not None:
            target_channels.add(interaction.channel_id)

        s.allowed_channels = sorted(target_channels)
        self.db.upsert_settings(s)

        embed = discord.Embed(
            title="⚖️ 법정 모드 활성화",
            description="본 채널에서 야구 관련 발언은 증거물로 분류되어 가려집니다.",
            color=discord.Color.dark_gold(),
        )
        embed.set_footer(text="Court Mode Online")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="court_off", description="현재 채널에서 법정 모드를 해제합니다.")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def court_off(self, interaction: discord.Interaction) -> None:
        guild_id = self._require_guild(interaction)
        s = self._load_settings(guild_id)

        target_channels = set(s.allowed_channels or [])
        if interaction.channel_id is not None:
            target_channels.discard(interaction.channel_id)

        s.allowed_channels = sorted(target_channels)
        self.db.upsert_settings(s)

        embed = discord.Embed(
            title="⚖️ 법정 모드 해제",
            description="재판 종료. 본 채널의 야구 발언 검열이 해제되었습니다.",
            color=discord.Color.light_grey(),
        )
        embed.set_footer(text="Court Mode Offline")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="reload_keywords", description="키워드 파일을 다시 로드합니다.")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def reload_keywords(self, interaction: discord.Interaction) -> None:
        keyword_filter = getattr(self.bot, "keyword_filter", None)
        if keyword_filter is None:
            await interaction.response.send_message("keyword filter unavailable", ephemeral=True)
            return
        try:
            keyword_filter.reload()
        except Exception:
            logger.exception("keyword reload failed")
            await interaction.response.send_message("keyword reload failed", ephemeral=True)
            return
        await interaction.response.send_message("keywords reloaded", ephemeral=True)

    @app_commands.command(name="add_inspect_here", description="이 채널을 검사 채널로 추가")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def add_inspect_here(self, interaction: discord.Interaction):
        guild_id = interaction.guild_id
        s = self._load_settings(guild_id)

        channels = set(s.target_channels or [])
        channels.add(interaction.channel_id)

        s.target_channels = list(channels)
        self.db.upsert_settings(s)

        await interaction.response.send_message("이 채널을 검사 대상으로 추가했습니다.", ephemeral=True)

    @app_commands.command(name="remove_inspect_here", description="이 채널 검사 해제")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def remove_inspect_here(self, interaction: discord.Interaction):
        guild_id = interaction.guild_id
        s = self._load_settings(guild_id)

        channels = set(s.target_channels or [])
        channels.discard(interaction.channel_id)

        s.target_channels = list(channels)
        self.db.upsert_settings(s)

        await interaction.response.send_message("이 채널을 검사 대상에서 제거했습니다.", ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    db = getattr(bot, "db")
    defaults = getattr(bot, "defaults")
    await bot.add_cog(AdminCommands(bot, db=db, defaults=defaults))
