"""Generación y envío de resúmenes semanal y mensual por Telegram."""
import logging
from datetime import date, timedelta
from decimal import Decimal

from dateutil.relativedelta import relativedelta
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.enums import TxType
from app.models import Transaction, User
from app.services.balances import total_balance
from app.services.dates import month_bounds, today
from app.services.reports import spend_by_category
from app.services.telegram import fmt_eur, send_message

logger = logging.getLogger("finanzas.summaries")


def _range_totals(db: Session, start: date, end: date) -> tuple[Decimal, Decimal]:
    def _s(t):
        v = db.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                Transaction.is_archived.is_(False),
                Transaction.type == t,
                Transaction.occurred_on >= start,
                Transaction.occurred_on <= end,
            )
        )
        return Decimal(v or 0)

    return _s(TxType.gasto), _s(TxType.ingreso)


def _linked_chats(db: Session) -> list[int]:
    users = db.scalars(select(User)).all()
    return [u.telegram_chat_id for u in users if u.telegram_chat_id]


def build_weekly_summary(db: Session, ref: date | None = None) -> str:
    ref = ref or today()
    # Semana anterior: lunes a domingo
    last_monday = ref - timedelta(days=ref.weekday() + 7)
    last_sunday = last_monday + timedelta(days=6)
    gasto, ingreso = _range_totals(db, last_monday, last_sunday)
    return (
        f"📅 <b>Resumen semanal</b>\n"
        f"({last_monday.strftime('%d/%m')} - {last_sunday.strftime('%d/%m')})\n\n"
        f"💸 Gastos: {fmt_eur(gasto)}\n"
        f"💰 Ingresos: {fmt_eur(ingreso)}\n"
        f"📊 Balance semanal: {fmt_eur(ingreso - gasto)}\n"
        f"🏦 Saldo total: {fmt_eur(total_balance(db))}"
    )


def build_monthly_summary(db: Session, ref: date | None = None) -> str:
    ref = ref or today()
    prev_month = ref.replace(day=1) - relativedelta(months=0)
    # Mes anterior
    prev = ref.replace(day=1) - timedelta(days=1)
    start, end = month_bounds(prev)
    gasto, ingreso = _range_totals(db, start, end)
    by_cat = spend_by_category(db, start, end)[:5]
    top = "\n".join(
        f"  • {c['category_name']}: {fmt_eur(c['total'])}" for c in by_cat
    ) or "  (sin gastos)"
    return (
        f"🗓️ <b>Resumen mensual</b> ({start.strftime('%m/%Y')})\n\n"
        f"💸 Gastos: {fmt_eur(gasto)}\n"
        f"💰 Ingresos: {fmt_eur(ingreso)}\n"
        f"📊 Balance del mes: {fmt_eur(ingreso - gasto)}\n"
        f"🏦 Saldo total: {fmt_eur(total_balance(db))}\n\n"
        f"<b>Top categorías de gasto:</b>\n{top}"
    )


def send_weekly(db: Session) -> int:
    text = build_weekly_summary(db)
    return sum(1 for c in _linked_chats(db) if send_message(c, text))


def send_monthly(db: Session) -> int:
    text = build_monthly_summary(db)
    return sum(1 for c in _linked_chats(db) if send_message(c, text))
