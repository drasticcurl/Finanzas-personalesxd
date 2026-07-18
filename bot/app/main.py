"""Punto de entrada del bot de Telegram (long polling)."""
import logging

from telegram.ext import Application

from app.config import config
from app.handlers import register_handlers

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("bot")


def main() -> None:
    if not config.telegram_bot_token:
        raise RuntimeError("Falta TELEGRAM_BOT_TOKEN.")
    logger.info("Iniciando bot (modelo NLP=%s, OpenAI=%s)", config.openai_model, config.openai_enabled)

    application = Application.builder().token(config.telegram_bot_token).build()
    register_handlers(application)

    # Long polling: no requiere webhook público.
    application.run_polling(allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
    main()
