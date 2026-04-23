from __future__ import annotations

from dataclasses import dataclass, asdict
import json
from typing import Any


MASK_MODES = {"replace_notice", "spoiler_echo", "masked_echo"}
ORIGINAL_MESSAGE_ACTIONS = {"keep_original", "delete_and_replace"}


@dataclass
class GuildSettings:
    """Per-guild moderation settings."""

    guild_id: int
    keyword_threshold: float = 3.0
    llm_threshold: float = 0.75
    mask_mode: str = "replace_notice"
    log_channel_id: int | None = None
    llm_enabled: bool = True
    allowed_channels: list[int] | None = None
    original_message_action: str = "delete_and_replace"
    store_original_content: bool = True

    output_channel_id: int | None = None
    target_channels: list[int] | None = None

    def to_record(self) -> dict[str, Any]:
        data = asdict(self)
        data["allowed_channels"] = json.dumps(self.allowed_channels or [])
        data["llm_enabled"] = 1 if self.llm_enabled else 0
        data["store_original_content"] = 1 if self.store_original_content else 0
        data["target_channels"] = json.dumps(self.target_channels or [])
        data["allowed_channels"] = json.dumps(self.allowed_channels or [])
        return data

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> "GuildSettings":
        allowed_channels_raw = row.get("allowed_channels") or "[]"
        try:
            allowed_channels = json.loads(allowed_channels_raw)
        except json.JSONDecodeError:
            allowed_channels = []

        target_channels_raw = row.get("target_channels") or "[]"
        try:
            target_channels = json.loads(target_channels_raw)
        except json.JSONDecodeError:
            target_channels = []

        return cls(
            guild_id=row["guild_id"],
            keyword_threshold=row.get("keyword_threshold", 3.0),
            llm_threshold=row.get("llm_threshold", row.get("threshold", 0.75)),
            mask_mode=row["mask_mode"],
            log_channel_id=row.get("log_channel_id"),
            llm_enabled=bool(row["llm_enabled"]),
            allowed_channels=allowed_channels,
            original_message_action=row.get("original_message_action", "delete_and_replace"),
            store_original_content=bool(row.get("store_original_content", 1)),
        )


def validate_mask_mode(mask_mode: str) -> str:
    """Validate mask mode string."""

    if mask_mode not in MASK_MODES:
        raise ValueError(f"Invalid mask mode: {mask_mode}")
    return mask_mode


def validate_original_message_action(action: str) -> str:
    """Validate source-message handling policy."""

    if action not in ORIGINAL_MESSAGE_ACTIONS:
        raise ValueError(f"Invalid original_message_action: {action}")
    return action
