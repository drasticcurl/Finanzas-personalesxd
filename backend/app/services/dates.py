"""Helpers de fechas y períodos, evaluados en la zona horaria configurada."""
import calendar
from datetime import date, datetime
from zoneinfo import ZoneInfo

from app.config import settings

TZ = ZoneInfo(settings.timezone)


def today() -> date:
    """Fecha 'de hoy' en la zona horaria local (Europe/Lisbon)."""
    return datetime.now(TZ).date()


def period_ym(d: date | None = None) -> str:
    """Devuelve 'YYYY-MM' para la fecha dada (o hoy)."""
    d = d or today()
    return f"{d.year:04d}-{d.month:02d}"


def month_bounds(d: date | None = None) -> tuple[date, date]:
    """Primer y último día del mes de la fecha dada (o hoy)."""
    d = d or today()
    last_day = calendar.monthrange(d.year, d.month)[1]
    return date(d.year, d.month, 1), date(d.year, d.month, last_day)


def effective_due_date(year: int, month: int, day_of_month: int) -> date:
    """Ajusta el día de vencimiento al último día del mes si se pasa.

    Ej.: day_of_month=31 en febrero -> 28/29.
    """
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(day_of_month, last_day))
