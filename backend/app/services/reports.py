"""Cálculos para el dashboard y reportes."""
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.enums import TxType
from app.models import Category, Transaction
from app.services.balances import total_balance
from app.services.dates import month_bounds, period_ym


def _sum_by_type(db: Session, tx_type: TxType, start: date, end: date) -> Decimal:
    val = db.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.is_archived.is_(False),
            Transaction.type == tx_type,
            Transaction.occurred_on >= start,
            Transaction.occurred_on <= end,
        )
    )
    return Decimal(val or 0)


def dashboard_summary(db: Session) -> dict:
    start, end = month_bounds()
    return {
        "total_balance": total_balance(db),
        "month_expense": _sum_by_type(db, TxType.gasto, start, end),
        "month_income": _sum_by_type(db, TxType.ingreso, start, end),
        "period_ym": period_ym(),
    }


def spend_by_category(db: Session, start: date, end: date) -> list[dict]:
    """Gasto agrupado por categoría grande (suma subcategorías)."""
    # Mapa categoría -> categoría grande
    cats = db.scalars(select(Category)).all()
    parent_of = {c.id: (c.parent_id or c.id) for c in cats}
    name_of = {c.id: c.name for c in cats}

    rows = db.execute(
        select(Transaction.category_id, func.sum(Transaction.amount))
        .where(
            Transaction.is_archived.is_(False),
            Transaction.type == TxType.gasto,
            Transaction.occurred_on >= start,
            Transaction.occurred_on <= end,
            Transaction.category_id.is_not(None),
        )
        .group_by(Transaction.category_id)
    ).all()

    totals: dict[int, Decimal] = {}
    for cat_id, amount in rows:
        big = parent_of.get(cat_id, cat_id)
        totals[big] = totals.get(big, Decimal("0")) + Decimal(amount or 0)

    result = [
        {"category_id": cid, "category_name": name_of.get(cid, "?"), "total": total}
        for cid, total in totals.items()
    ]
    result.sort(key=lambda r: r["total"], reverse=True)
    return result


def monthly_evolution(db: Session, months: int = 6) -> list[dict]:
    """Evolución de gasto/ingreso de los últimos N meses."""
    from dateutil.relativedelta import relativedelta

    from app.services.dates import today

    base = today().replace(day=1)
    points = []
    for i in range(months - 1, -1, -1):
        ref = base - relativedelta(months=i)
        start, end = month_bounds(ref)
        points.append(
            {
                "period_ym": period_ym(ref),
                "expense": _sum_by_type(db, TxType.gasto, start, end),
                "income": _sum_by_type(db, TxType.ingreso, start, end),
            }
        )
    return points


def recent_transactions(db: Session, limit: int = 10):
    return db.scalars(
        select(Transaction)
        .where(Transaction.is_archived.is_(False))
        .order_by(Transaction.occurred_on.desc(), Transaction.id.desc())
        .limit(limit)
    ).all()
