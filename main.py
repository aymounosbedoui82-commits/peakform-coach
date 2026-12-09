"""Start the Telegram bot:  python main.py"""
import logging
import sys

from channels.telegram_bot import TelegramChannel
from config import get_settings
from storage.database import Database

logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)


def main() -> None:
    settings = get_settings()
    if not settings.telegram_token:
        sys.exit("TELEGRAM_BOT_TOKEN is missing: copy .env.example to .env and add your token.")
    channel = TelegramChannel(settings, Database(settings.db_path))
    logging.info("PeakForm Coach bot is running. Press Ctrl+C to stop.")
    channel.build_application().run_polling()


if __name__ == "__main__":
    main()
