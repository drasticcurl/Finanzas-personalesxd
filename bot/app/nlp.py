"""Interpretación de lenguaje natural para cargar movimientos.

Estrategia:
1. Si OpenAI está habilitado y disponible, se pide una extracción estructurada (JSON).
2. Si falla o está deshabilitado, se usa un parser por reglas (regex + palabras clave).

Ambos caminos devuelven un dict con:
  { "type": "gasto|ingreso", "amount": float, "category_hint": str|None, "note": str|None }
o None si no se pudo interpretar.
"""
import json
import logging
import re

from app.config import config

logger = logging.getLogger("bot.nlp")

# Palabras clave para el fallback
INCOME_WORDS = ("cobré", "cobre", "ingresé", "ingrese", "ingreso", "me pagaron", "recibí", "recibi", "sueldo", "salario")
EXPENSE_WORDS = ("gasté", "gaste", "pagué", "pague", "compré", "compre", "gasto", "salió", "salio")

# Sugerencias de categoría por palabra clave (para el fallback)
CATEGORY_KEYWORDS = {
    "Súper": ("super", "súper", "supermercado", "mercadona", "lidl"),
    "Restaurante": ("restaurante", "resto", "almuerzo", "cena", "comida"),
    "Cafetería": ("café", "cafe", "cafetería", "cafeteria"),
    "Delivery": ("delivery", "glovo", "ubereats", "uber eats", "pedido"),
    "Combustible": ("nafta", "gasolina", "combustible", "diésel", "diesel"),
    "Transporte público": ("bus", "metro", "tren", "colectivo", "transporte"),
    "Taxi/VTC": ("taxi", "uber", "cabify", "bolt"),
    "Alquiler": ("alquiler", "renta"),
    "Servicios (luz/agua/gas)": ("luz", "agua", "gas", "electricidad"),
    "Internet/Teléfono": ("internet", "teléfono", "telefono", "móvil", "movil", "fibra"),
    "Farmacia": ("farmacia", "medicamento", "remedio"),
    "Suscripciones": ("netflix", "spotify", "suscripción", "suscripcion", "hbo", "disney"),
    "Salario": ("sueldo", "salario", "nómina", "nomina"),
}

AMOUNT_RE = re.compile(r"(\d+(?:[.,]\d{1,2})?)")
WORD_RE = re.compile(r"[a-záéíóúñü]+", re.IGNORECASE)


def _match_keyword(keyword: str, words: set[str], lower: str) -> bool:
    """Coincidencia por palabra completa (evita que 'gas' matchee 'gasté').

    Las claves con espacios se buscan como subcadena.
    """
    if " " in keyword:
        return keyword in lower
    return keyword in words


def _parse_amount(text: str) -> float | None:
    match = AMOUNT_RE.search(text.replace("€", " "))
    if not match:
        return None
    raw = match.group(1).replace(",", ".")
    try:
        val = float(raw)
        return val if val > 0 else None
    except ValueError:
        return None


def rule_based_parse(text: str) -> dict | None:
    """Parser por reglas: detecta tipo, importe y sugiere categoría."""
    lower = text.lower()
    amount = _parse_amount(lower)
    if amount is None:
        return None

    tx_type = "gasto"
    if any(w in lower for w in INCOME_WORDS):
        tx_type = "ingreso"
    elif any(w in lower for w in EXPENSE_WORDS):
        tx_type = "gasto"

    words = set(WORD_RE.findall(lower))
    category_hint = None
    for cat_name, keywords in CATEGORY_KEYWORDS.items():
        if any(_match_keyword(k, words, lower) for k in keywords):
            category_hint = cat_name
            break

    return {
        "type": tx_type,
        "amount": amount,
        "category_hint": category_hint,
        "note": text.strip()[:120],
    }


async def openai_parse(text: str, categories: list[dict]) -> dict | None:
    """Extracción estructurada con OpenAI. Devuelve None ante cualquier fallo."""
    if not config.openai_enabled or not config.openai_api_key:
        return None
    try:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=config.openai_api_key)
        cat_names = [c["name"] for c in categories] or ["Otros gastos"]
        system = (
            "Sos un asistente de finanzas. Extraé del mensaje del usuario un movimiento "
            "financiero y devolvé SOLO un JSON con las claves: "
            "type ('gasto' o 'ingreso'), amount (número en euros), "
            "category_hint (una de estas categorías o null), note (texto corto opcional). "
            f"Categorías disponibles: {', '.join(cat_names)}. "
            "Si no hay importe claro, devolvé amount: null."
        )
        resp = await client.chat.completions.create(
            model=config.openai_model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": text},
            ],
            response_format={"type": "json_object"},
            temperature=0,
        )
        content = resp.choices[0].message.content
        data = json.loads(content)
        if not data.get("amount"):
            return None
        return {
            "type": data.get("type", "gasto"),
            "amount": float(data["amount"]),
            "category_hint": data.get("category_hint"),
            "note": data.get("note") or text.strip()[:120],
        }
    except Exception as exc:  # noqa: BLE001
        logger.warning("OpenAI falló, se usa fallback por reglas: %s", exc)
        return None


async def interpret(text: str, categories: list[dict]) -> tuple[dict | None, str]:
    """Devuelve (resultado, motor) donde motor es 'openai' o 'reglas'."""
    result = await openai_parse(text, categories)
    if result is not None:
        return result, "openai"
    return rule_based_parse(text), "reglas"
