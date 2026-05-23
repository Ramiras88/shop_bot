from dataclasses import dataclass
import os

from dotenv import load_dotenv


@dataclass(slots=True)
class Settings:
    """Настройки проекта."""

    bot_token: str
    admin_id: int
    database_path: str = "shop_bot.sqlite3"
    shop_name: str = "Cosmo Shop"


def load_config() -> Settings:
    """Загружает настройки из .env файла."""
    load_dotenv()

    bot_token = os.getenv("BOT_TOKEN", "").strip()
    admin_id_raw = os.getenv("ADMIN_ID", "").strip()
    database_path = os.getenv("DATABASE_PATH", "shop_bot.sqlite3").strip()
    shop_name = os.getenv("SHOP_NAME", "Cosmo Shop").strip()

    if not bot_token:
        raise ValueError("Не найден BOT_TOKEN в .env файле.")

    if not admin_id_raw:
        raise ValueError("Не найден ADMIN_ID в .env файле.")

    try:
        admin_id = int(admin_id_raw)
    except ValueError as error:
        raise ValueError("ADMIN_ID должен быть числом.") from error

    return Settings(
        bot_token=bot_token,
        admin_id=admin_id,
        database_path=database_path,
        shop_name=shop_name,
    )
