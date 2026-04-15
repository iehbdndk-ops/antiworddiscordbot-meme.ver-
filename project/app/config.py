from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os

from dotenv import load_dotenv


@dataclass(frozen=True)
class AppConfig:
    """Runtime configuration loaded from environment variables."""

    discord_token: str
    ollama_base_url: str
    ollama_model: str
    ollama_timeout_seconds: float
    llm_temperature: float
    default_keyword_threshold: float
    default_llm_threshold: float
    default_mask_mode: str
    default_llm_enabled: bool
    default_original_message_action: str
    default_store_original_content: bool
    db_path: Path
    keywords_path: Path
    prompt_path: Path


def _as_bool(value: str, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def load_config(env_file: str | None = None) -> AppConfig:
    """Load app config from .env and process environment."""

    load_dotenv(env_file)

    base_dir = Path(__file__).resolve().parent.parent
    data_dir = base_dir / "data"

    return AppConfig(
        discord_token=os.getenv("DISCORD_TOKEN", ""),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        ollama_model=os.getenv("OLLAMA_MODEL", "gemma4"),
        ollama_timeout_seconds=float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "20")),
        llm_temperature=float(os.getenv("LLM_TEMPERATURE", "0.1")),
        default_keyword_threshold=float(os.getenv("DEFAULT_KEYWORD_SCORE_THRESHOLD", "3.0")),
        default_llm_threshold=float(os.getenv("DEFAULT_LLM_CONFIDENCE_THRESHOLD", "0.75")),
        default_mask_mode=os.getenv("DEFAULT_MASK_MODE", "replace_notice"),
        default_llm_enabled=_as_bool(os.getenv("DEFAULT_LLM_ENABLED"), True),
        default_original_message_action=os.getenv("DEFAULT_ORIGINAL_MESSAGE_ACTION", "delete_and_replace"),
        default_store_original_content=_as_bool(os.getenv("DEFAULT_STORE_ORIGINAL_CONTENT"), True),
        db_path=Path(os.getenv("DB_PATH", str(data_dir / "app.db"))),
        keywords_path=Path(os.getenv("KEYWORDS_PATH", str(data_dir / "keywords.json"))),
        prompt_path=Path(os.getenv("PROMPT_PATH", str(base_dir / "app" / "prompts" / "baseball_classifier.txt"))),
    )
