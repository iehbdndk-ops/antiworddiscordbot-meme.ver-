from app.bot import create_bot
from app.config import load_config
from app.logger import setup_logging


def main() -> None:
    setup_logging()
    cfg = load_config()
    if not cfg.discord_token:
        raise RuntimeError("DISCORD_TOKEN is required")

    bot = create_bot(cfg)
    bot.run(cfg.discord_token)


if __name__ == "__main__":
    main()
