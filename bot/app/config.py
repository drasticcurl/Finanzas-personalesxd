"""Configuración del bot cargada desde variables de entorno."""
import os


class Config:
    telegram_bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-5.4-nano")
    openai_enabled: bool = os.getenv("OPENAI_ENABLED", "true").lower() == "true"
    internal_api_key: str = os.getenv("INTERNAL_API_KEY", "")
    backend_base_url: str = os.getenv("BACKEND_BASE_URL", "http://backend:8000")
    timezone: str = os.getenv("TIMEZONE", "Europe/Lisbon")
    currency: str = os.getenv("CURRENCY", "EUR")


config = Config()
