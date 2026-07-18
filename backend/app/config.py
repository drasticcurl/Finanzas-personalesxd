"""Configuración de la aplicación cargada desde variables de entorno."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Base de datos
    database_url: str = "postgresql+psycopg://finanzas:finanzas@db:5432/finanzas"

    # Acceso / seguridad
    site_access_pin: str = ""  # vacío => PIN desactivado
    jwt_secret: str = "dev-secret-cambiar"
    session_days: int = 30
    internal_api_key: str = "dev-internal-key"

    # Telegram (para envíos programados desde el backend)
    telegram_bot_token: str = ""

    # Usuarios
    user_1_name: str = "Lucho"
    user_2_name: str = "Abril"

    # Localización
    timezone: str = "Europe/Lisbon"
    currency: str = "EUR"

    # Crons del scheduler
    recurring_check_cron: str = "0 9 * * *"
    summary_weekly_cron: str = "0 9 * * 1"
    summary_monthly_cron: str = "0 9 1 * *"

    @property
    def pin_enabled(self) -> bool:
        return bool(self.site_access_pin and self.site_access_pin.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
