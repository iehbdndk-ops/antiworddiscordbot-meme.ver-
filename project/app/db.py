from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from .settings import GuildSettings


class Database:
    """SQLite wrapper for guild settings and moderation logs."""

    def insert_moderation_log(self, data: dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO moderation_logs (guild_id, channel_id, message_id, user_id, content, decision, confidence,
                                             reason)
                VALUES (:guild_id, :channel_id, :message_id, :user_id, :content, :decision, :confidence, :reason)
                """,
                data,
            )

    def insert_keyword_hit(self, data: dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO keyword_hits (message_id, guild_id, score, matched_terms)
                VALUES (:message_id, :guild_id, :score, :matched_terms)
                """,
                data,
            )

    def insert_llm_result(self, data: dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO llm_results (message_id, guild_id, is_baseball, confidence, reason, raw_response, status)
                VALUES (:message_id, :guild_id, :is_baseball, :confidence, :reason, :raw_response, :status)
                """,
                data,
            )

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _initialize(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS guild_settings (
                    guild_id INTEGER PRIMARY KEY,
                    allowed_channels TEXT NOT NULL DEFAULT '[]',
                    target_channels TEXT NOT NULL DEFAULT '[]',
                    log_channel_id INTEGER,
                    mask_mode TEXT NOT NULL DEFAULT 'replace_notice',
                    keyword_threshold REAL NOT NULL DEFAULT 3.0,
                    llm_threshold REAL NOT NULL DEFAULT 0.75,
                    llm_enabled INTEGER NOT NULL DEFAULT 1,
                    original_message_action TEXT NOT NULL DEFAULT 'delete_and_replace',
                    store_original_content INTEGER NOT NULL DEFAULT 1
                );

                CREATE TABLE IF NOT EXISTS moderation_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER NOT NULL,
                    channel_id INTEGER NOT NULL,
                    message_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    confidence REAL,
                    reason TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS keyword_hits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    message_id INTEGER NOT NULL,
                    guild_id INTEGER NOT NULL,
                    score REAL NOT NULL,
                    matched_terms TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS llm_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    message_id INTEGER NOT NULL,
                    guild_id INTEGER NOT NULL,
                    is_baseball INTEGER,
                    confidence REAL,
                    reason TEXT,
                    raw_response TEXT,
                    status TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            self._migrate_guild_settings(conn)

    def _migrate_guild_settings(self, conn: sqlite3.Connection) -> None:
        columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(guild_settings)").fetchall()
        }
        if "keyword_threshold" not in columns:
            conn.execute("ALTER TABLE guild_settings ADD COLUMN keyword_threshold REAL NOT NULL DEFAULT 3.0")
        if "llm_threshold" not in columns:
            conn.execute("ALTER TABLE guild_settings ADD COLUMN llm_threshold REAL NOT NULL DEFAULT 0.75")
        if "original_message_action" not in columns:
            conn.execute(
                "ALTER TABLE guild_settings ADD COLUMN original_message_action TEXT NOT NULL DEFAULT 'delete_and_replace'"
            )
        if "store_original_content" not in columns:
            conn.execute(
                "ALTER TABLE guild_settings ADD COLUMN store_original_content INTEGER NOT NULL DEFAULT 1"
            )
        if "target_channels" not in columns:
            conn.execute("ALTER TABLE guild_settings ADD COLUMN target_channels TEXT NOT NULL DEFAULT '[]'")
        if "target_channels" not in columns:
            conn.execute("ALTER TABLE guild_settings ADD COLUMN target_channels TEXT NOT NULL DEFAULT '[]'")

    def get_or_create_settings(
        self,
        guild_id: int,
        default_keyword_threshold: float,
        default_llm_threshold: float,
        default_mask_mode: str,
        default_llm_enabled: bool,
        default_original_message_action: str,
        default_store_original_content: bool,
    ) -> GuildSettings:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM guild_settings WHERE guild_id = ?", (guild_id,)
            ).fetchone()
            if row:
                return GuildSettings.from_row(dict(row))

            settings = GuildSettings(
                guild_id=guild_id,
                keyword_threshold=default_keyword_threshold,
                llm_threshold=default_llm_threshold,
                mask_mode=default_mask_mode,
                llm_enabled=default_llm_enabled,
                allowed_channels=[],
                original_message_action=default_original_message_action,
                store_original_content=default_store_original_content,
            )
            self.upsert_settings(settings)
            return settings

    def upsert_settings(self, settings: GuildSettings) -> None:
        record = settings.to_record()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO guild_settings (guild_id, allowed_channels, target_channels, log_channel_id, mask_mode,
                                            keyword_threshold, llm_threshold, llm_enabled,
                                            original_message_action, store_original_content)
                VALUES (:guild_id, :allowed_channels, :target_channels, :log_channel_id, :mask_mode,
                        :keyword_threshold, :llm_threshold, :llm_enabled,
                        :original_message_action, :store_original_content) ON CONFLICT(guild_id) DO
                UPDATE SET
                    allowed_channels = excluded.allowed_channels,
                    target_channels = excluded.target_channels,
                    log_channel_id = excluded.log_channel_id,
                    mask_mode = excluded.mask_mode,
                    keyword_threshold = excluded.keyword_threshold,
                    llm_threshold = excluded.llm_threshold,
                    llm_enabled = excluded.llm_enabled,
                    original_message_action = excluded.original_message_action,
                    store_original_content = excluded.store_original_content
                """,
                record,
            )
