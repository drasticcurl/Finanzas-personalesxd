"""Cálculo de presupuestos y evaluación de alertas 80% / 100%."""
import logging
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.enums import AlertKind, TxType
from app.models import Budget, BudgetAlert, Category, Transaction, User
from app.services.dates import month_bounds, period_ym
from app.services.telegram import fmt_eur, send_message

logger = logging.getLogger("finanzas.budgets")


def category_and_children_ids(db: Session, category_id: int) -> list[int]:
    """Devuelve el id de la categoría grande y todos sus hijos (subcategorías)."""
    child_ids = db.scalars(
        select(Category.id).where(Category.parent_id == category_id)
    ).all()
    return [category_id, *child_ids]


def budget_spent(db: Session, budget: Budget, ref_date=None) -> Decimal:
    """Gasto del mes de una categoría grande incluyendo subcategorías."""
    start, end = month_bounds(ref_date)
    cat_ids = category_and_children_ids(db, budget.category_id)
    val = db.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.is_archived.is_(False),
            Transaction.type == TxType.gasto,
            Transaction.category_id.in_(cat_ids),
            Transaction.occurred_on >= start,
            Transaction.occurred_on <= end,
        )
    )
    return Decimal(val or 0)


def budget_metrics(db: Session, budget: Budget, ref_date=None) -> dict:
    spent = budget_spent(db, budget, ref_date)
    limit = Decimal(budget.limit_amount)
    remaining = limit - spent
    percent = float(spent / limit * 100) if limit > 0 else 0.0
    return {"spent": spent, "remaining": remaining, "percent": round(percent, 1)}


def _alert_already_sent(db: Session, budget_id: int, ym: str, kind: AlertKind) -> bool:
    return db.scalar(
        select(BudgetAlert.id).where(
            BudgetAlert.budget_id == budget_id,
            BudgetAlert.period_ym == ym,
            BudgetAlert.kind == kind,
        )
    ) is not None


def evaluate_budget_alerts(db: Session) -> int:
    """Evalúa todos los presupuestos y envía alertas 80/100 a los asignados.

    Cada alerta se envía una sola vez por presupuesto y por mes.
    Devuelve la cantidad de alertas enviadas.
    """
    ym = period_ym()
    sent_count = 0
    budgets = db.scalars(select(Budget).where(Budget.is_archived.is_(False))).all()

    for budget in budgets:
        metrics = budget_metrics(db, budget)
        percent = metrics["percent"]
        cat_name = budget.category.name if budget.category else "?"
        recipients: list[User] = [a.user for a in budget.assignees if a.user]

        checks = [
            (percent >= 100, AlertKind.umbral_100,
             f"🔴 <b>Presupuesto superado</b>\n{cat_name}: {fmt_eur(metrics['spent'])} "
             f"de {fmt_eur(budget.limit_amount)} ({percent:.0f}%)."),
            (percent >= 80, AlertKind.umbral_80,
             f"🟠 <b>Presupuesto al {percent:.0f}%</b>\n{cat_name}: {fmt_eur(metrics['spent'])} "
             f"de {fmt_eur(budget.limit_amount)}. Te queda {fmt_eur(metrics['remaining'])}."),
        ]

        for condition, kind, message in checks:
            if condition and not _alert_already_sent(db, budget.id, ym, kind):
                for user in recipients:
                    if user.telegram_chat_id:
                        if send_message(user.telegram_chat_id, message):
                            sent_count += 1
                db.add(BudgetAlert(budget_id=budget.id, period_ym=ym, kind=kind))
                db.commit()
                # No enviar 80% si ya mandamos 100% en la misma pasada
                break

    return sent_count
