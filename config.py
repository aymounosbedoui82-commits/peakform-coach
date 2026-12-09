"""Application settings, read from environment variables or a .env file."""
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

BRAND_NAME = "PeakForm Coach"
BRAND_HANDLE = "@peakformcoach"
BRAND_SLOGAN = "TRAIN SMART. PLAY HARD."


def _int_list(value: str) -> list[int]:
    return [int(x) for x in value.split(",") if x.strip().isdigit()]


@dataclass(frozen=True)
class Settings:
    telegram_token: str = field(default_factory=lambda: os.getenv("TELEGRAM_BOT_TOKEN", ""))
    admin_ids: list[int] = field(default_factory=lambda: _int_list(os.getenv("ADMIN_IDS", "")))
    db_path: Path = field(
        default_factory=lambda: Path(os.getenv("DB_PATH", str(BASE_DIR / "data" / "peakform.db")))
    )
    output_dir: Path = field(
        default_factory=lambda: Path(os.getenv("OUTPUT_DIR", str(BASE_DIR / "data" / "output")))
    )
    # ManyChat (Instagram / Messenger / WhatsApp) webhook
    manychat_secret: str = field(default_factory=lambda: os.getenv("MANYCHAT_SECRET", ""))
    manychat_channel: str = field(default_factory=lambda: os.getenv("MANYCHAT_CHANNEL", "instagram"))
    manychat_reply_node: str = field(
        default_factory=lambda: os.getenv("MANYCHAT_REPLY_NODE", "PeakForm Input")
    )
    api_key: str = field(default_factory=lambda: os.getenv("API_KEY", ""))
    public_base_url: str = field(default_factory=lambda: os.getenv("PUBLIC_BASE_URL", "").rstrip("/"))


def get_settings() -> Settings:
    return Settings()
