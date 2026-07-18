"""Endpoints internos consumidos por el servicio del bot de Telegram."""
from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.deps import DbDep, InternalDep
from app.enums import TxType
from app.models import Account, Transaction, User
from app.schemas import BotLinkRequest, BotQuickTx, TransactionOut, UserOut
from app.services.balances import account_balance, total_balance
from app.services.dates import today
from app.services.reports import dashboard_summary

router = APIRouter(prefix="/api/bot", tags=["bot"], dependencies=[InternalDep])


@router.post("/link", response_model=UserOut)
def link_chat(payload: BotLinkRequest, db: DbDep):
    """Vincula (o re-vincula) un chat de Telegram a un usuario."""
    user = db.scalar(select(User).where(User.key == payload.user_key))
    if user is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    # Si el chat estaba vinculado a otro usuario, lo liberamos.
    prev = db.scalar(select(User).where(User.telegram_chat_id == payload.chat_id))
    if prev and prev.id != user.id:
        prev.telegram_chat_id = None
    user.telegram_chat_id = payload.chat_id
    db.commit()
    db.refresh(user)
    return user


@router.get("/resolve/{chat_id}", response_model=UserOut | None)
def resolve_chat(chat_id: int, db: DbDep):
    """Resuelve el usuario vinculado a un chat (o null si no está vinculado)."""
    user = db.scalar(select(User).where(User.telegram_chat_id == chat_id))
    return user


@router.post("/quick-tx", response_model=TransactionOut, status_code=201)
def quick_tx(payload: BotQuickTx, db: DbDep):
    """Alta rápida de un movimiento desde el bot."""
    user = db.scalar(select(User).where(User.key == payload.user_key))
    if user is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    if payload.type == TxType.transferencia:
        raise HTTPException(status_code=400, detail="Transferencias no soportadas por quick-tx.")

    account_id = payload.account_id
    if account_id is None:
        account = db.scalar(select(Account).where(Account.is_archived.is_(False)).order_by(Account.id))
        if account is None:
            raise HTTPException(status_code=400, detail="No hay cuentas disponibles.")
        account_id = account.id

    tx = Transaction(
        type=payload.type,
        amount=payload.amount,
        account_id=account_id,
        category_id=payload.category_id,
        user_id=user.id,
        occurred_on=payload.occurred_on or today(),
        note=payload.note,
        source="bot",
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)

    if tx.type == TxType.gasto:
        try:
            from app.services.budgets import evaluate_budget_alerts

            evaluate_budget_alerts(db)
        except Exception:  # noqa: BLE001
            pass
    return tx


@router.post("/transfer", response_model=TransactionOut, status_code=201)
def bot_transfer(payload: dict, db: DbDep):
    """Transferencia entre cuentas iniciada desde el bot."""
    amount = payload.get("amount")
    account_id = payload.get("account_id")
    dest_account_id = payload.get("dest_account_id")
    if not amount or amount <= 0:
        raise HTTPException(status_code=400, detail="Importe inválido.")
    if account_id == dest_account_id:
        raise HTTPException(status_code=400, detail="Origen y destino deben ser distintos.")
    for acc_id in (account_id, dest_account_id):
        acc = db.get(Account, acc_id)
        if acc is None or acc.is_archived:
            raise HTTPException(status_code=400, detail="Cuenta inválida.")
    user = db.scalar(select(User).order_by(User.id))
    tx = Transaction(
        type=TxType.transferencia,
        amount=amount,
        account_id=account_id,
        dest_account_id=dest_account_id,
        user_id=user.id,
        occurred_on=today(),
        source="bot",
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx


@router.get("/balances")
def balances(db: DbDep):
    """Saldos por cuenta + total, para consultas del bot."""
    accounts = db.scalars(select(Account).where(Account.is_archived.is_(False))).all()
    return {
        "accounts": [
            {"id": a.id, "name": a.name, "balance": float(account_balance(db, a))}
            for a in accounts
        ],
        "total": float(total_balance(db)),
    }


@router.get("/month-summary")
def month_summary(db: DbDep):
    s = dashboard_summary(db)
    return {
        "period_ym": s["period_ym"],
        "expense": float(s["month_expense"]),
        "income": float(s["month_income"]),
        "total_balance": float(s["total_balance"]),
    }


@router.get("/categories")
def bot_categories(db: DbDep):
    """Lista plana de categorías (para que el bot mapee nombre -> id)."""
    from app.models import Category

    cats = db.scalars(
        select(Category).where(Category.is_archived.is_(False)).order_by(Category.name)
    ).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "type": c.type.value,
            "parent_id": c.parent_id,
        }
        for c in cats
    ]


@router.get("/budgets")
def bot_budgets(db: DbDep):
    """Resumen de presupuestos del mes para consultas del bot."""
    from app.models import Budget
    from app.services.budgets import budget_metrics

    budgets = db.scalars(select(Budget).where(Budget.is_archived.is_(False))).all()
    result = []
    for b in budgets:
        m = budget_metrics(db, b)
        result.append(
            {
                "category_name": b.category.name if b.category else "?",
                "limit": float(b.limit_amount),
                "spent": float(m["spent"]),
                "remaining": float(m["remaining"]),
                "percent": m["percent"],
            }
        )
    return result
