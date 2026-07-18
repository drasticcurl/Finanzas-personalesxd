"""Envío de mensajes por Telegram desde el backend (jobs programados/alertas).

Usa la Bot API directamente con el token compartido. Las interacciones
entrantes las maneja el servicio `bot`.
"""
import logging

import httpx

from app.config import settings

logger = logging.getLogger("finanzas.telegram")

API_BASE = "https://api.telegram.org"


def send_message(chat_id: int, text: str, reply_markup: dict | None = None) -> bool:
    """Envía un mensaje. Devuelve True si tuvo éxito. Nunca lanza excepción."""
    if not settings.telegram_bot_token:
        logger.warning("TELEGRAM_BOT_TOKEN no configurado; se omite el envío.")
        return False
    url = f"{API_BASE}/bot{settings.telegram_bot_token}/sendMessage"
    payload: dict = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if reply_markup is not None:
        payload["reply_markup"] = reply_markup
    try:
        resp = httpx.post(url, json=payload, timeout=10)
        if resp.status_code != 200:
            logger.error("Fallo al enviar a %s: %s", chat_id, resp.text)
            return False
        return True
    except httpx.HTTPError as exc:
        logger.error("Error de red enviando a %s: %s", chat_id, exc)
        return False


def fmt_eur(amount) -> str:
    """Formatea un importe como 1.234,56 €."""
    s = f"{float(amount):,.2f}"
    # De 1,234.56 (formato en) a 1.234,56 (formato es)
    s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{s} €"
