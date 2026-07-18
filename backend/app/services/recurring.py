"""Lógica de recurrentes: generación de ocurrencias y resolución (aprobar/rechazar/posponer)."""
import logging
from datetime import date, timedelta, datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.enums import RecurringStatusPeriod, RecurringType, TxType
from app.models import RecurringItem, RecurringOccurrence, Transaction
from app.services.dates import effective_due_date, period_ym, today
from app.services.telegram import fmt_eur, send_message

logger = logging.getLogger("finanzas.recurring")


def ensure_occurrence(db: Session, item: RecurringItem, ref: date | None = None) -> RecurringOccurrence:
    """Crea (si no existe) la ocurrencia del período actual para un recurrente."""
    ref = ref or today()
    ym = period_ym(ref)
    occ = db.scalar(
        select(RecurringOccurrence).where(
            RecurringOccurrence.recurring_id == item.id,
            RecurringOccurrence.period_ym == ym,
        )
    )
    if occ is None:
        due = effective_due_date(ref.year, ref.month, item.day_of_month)
        occ = RecurringOccurrence(
            recurring_id=item.id,
            period_ym=ym,
            due_date=due,
            next_prompt_date=due,
            status=RecurringStatusPeriod.pendiente,
        )
        db.add(occ)
        db.commit()
        db.refresh(occ)
    return occ


def _build_card(item: RecurringItem) -> tuple[str, dict]:
    tipo = "gasto" if item.type == RecurringType.gasto else "ingreso"
    text = (
        f"🔔 <b>Vencimiento: {item.name}</b>\n"
        f"Tipo: {tipo}\n"
        f"Importe: {fmt_eur(item.amount)}\n"
        f"Cuenta: {item.account.name}\n"
        f"Categoría: {item.category.name}\n\n"
        f"¿Registrar este movimiento?"
    )
    keyboard = {
        "inline_keyboard": [[
            {"text": "✅ Sí", "callback_data": f"rec:approve:{item.id}"},
            {"text": "❌ No", "callback_data": f"rec:reject:{item.id}"},
            {"text": "🕑 Posponer", "callback_data": f"rec:postpone:{item.id}"},
        ]]
    }
    return text, keyboard


def send_due_reminders(db: Session) -> int:
    """Envía recordatorios de recurrentes vencidos a ambos usuarios.

    Reglas:
    - Solo recurrentes activos.
    - due_date <= hoy y next_prompt_date <= hoy.
    - status en {pendiente, pospuesto}.
    Devuelve la cantidad de tarjetas enviadas.
    """
    from app.models import User

    ref = today()
    sent = 0
    items = db.scalars(
        select(RecurringItem).where(
            RecurringItem.is_active.is_(True),
            RecurringItem.is_archived.is_(False),
        )
    ).all()

    users = db.scalars(select(User)).all()
    chat_ids = [u.telegram_chat_id for u in users if u.telegram_chat_id]

    for item in items:
        occ = ensure_occurrence(db, item, ref)
        if occ.status not in (RecurringStatusPeriod.pendiente, RecurringStatusPeriod.pospuesto):
            continue
        if occ.due_date > ref or occ.next_prompt_date > ref:
            continue
        text, keyboard = _build_card(item)
        for chat_id in chat_ids:
            if send_message(chat_id, text, reply_markup=keyboard):
                sent += 1
    return sent


def approve_occurrence(db: Session, item: RecurringItem, user_id: int | None = None) -> Transaction | None:
    """Aprueba la ocurrencia del período actual: crea la transacción y afecta el saldo."""
    occ = ensure_occurrence(db, item)
    if occ.status in (RecurringStatusPeriod.aprobado, RecurringStatusPeriod.rechazado):
        return None  # ya resuelto
    tx_type = TxType.gasto if item.type == RecurringType.gasto else TxType.ingreso
    tx = Transaction(
        type=tx_type,
        amount=item.amount,
        account_id=item.account_id,
        category_id=item.category_id,
        user_id=user_id or _fallback_user_id(db),
        occurred_on=occ.due_date,
        note=f"Recurrente: {item.name}",
        source="recurrente",
        recurring_id=item.id,
    )
    db.add(tx)
    db.flush()
    occ.status = RecurringStatusPeriod.aprobado
    occ.transaction_id = tx.id
    occ.resolved_by = user_id
    occ.resolved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(tx)
    return tx


def reject_occurrence(db: Session, item: RecurringItem, user_id: int | None = None) -> bool:
    occ = ensure_occurrence(db, item)
    if occ.status in (RecurringStatusPeriod.aprobado, RecurringStatusPeriod.rechazado):
        return False
    occ.status = RecurringStatusPeriod.rechazado
    occ.resolved_by = user_id
    occ.resolved_at = datetime.now(timezone.utc)
    db.commit()
    return True


def postpone_occurrence(db: Session, item: RecurringItem) -> bool:
    occ = ensure_occurrence(db, item)
    if occ.status in (RecurringStatusPeriod.aprobado, RecurringStatusPeriod.rechazado):
        return False
    occ.next_prompt_date = occ.next_prompt_date + timedelta(days=1)
    occ.status = RecurringStatusPeriod.pospuesto
    db.commit()
    return True


def _fallback_user_id(db: Session) -> int:
    from app.models import User

    user = db.scalar(select(User))
    return user.id if user else 1
