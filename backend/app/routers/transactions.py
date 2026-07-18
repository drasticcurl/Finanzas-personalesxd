"""CRUD de movimientos (gasto/ingreso) y transferencias."""
from datetime import date

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select

from app.deps import DbDep, PinDep, UserDep
from app.enums import TxType
from app.models import Account, Transaction
from app.schemas import (
    TransactionCreate,
    TransactionOut,
    TransactionUpdate,
    TransferCreate,
)

router = APIRouter(prefix="/api/transactions", tags=["transactions"], dependencies=[PinDep])


def _check_account(db, account_id: int) -> Account:
    account = db.get(Account, account_id)
    if account is None or account.is_archived:
        raise HTTPException(status_code=400, detail="Cuenta inválida o archivada.")
    return account


@router.get("", response_model=list[TransactionOut])
def list_transactions(
    db: DbDep,
    _user: UserDep,
    date_from: date | None = None,
    date_to: date | None = None,
    account_id: int | None = None,
    category_id: int | None = None,
    type: TxType | None = None,
    limit: int = Query(default=200, le=1000),
):
    stmt = select(Transaction).where(Transaction.is_archived.is_(False))
    if date_from:
        stmt = stmt.where(Transaction.occurred_on >= date_from)
    if date_to:
        stmt = stmt.where(Transaction.occurred_on <= date_to)
    if account_id:
        stmt = stmt.where(
            (Transaction.account_id == account_id)
            | (Transaction.dest_account_id == account_id)
        )
    if category_id:
        stmt = stmt.where(Transaction.category_id == category_id)
    if type:
        stmt = stmt.where(Transaction.type == type)
    stmt = stmt.order_by(Transaction.occurred_on.desc(), Transaction.id.desc()).limit(limit)
    return db.scalars(stmt).all()


@router.post("", response_model=TransactionOut, status_code=201)
def create_transaction(payload: TransactionCreate, db: DbDep, user: UserDep):
    if payload.type == TxType.transferencia:
        raise HTTPException(status_code=400, detail="Usá /transfer para transferencias.")
    _check_account(db, payload.account_id)
    tx = Transaction(
        type=payload.type,
        amount=payload.amount,
        account_id=payload.account_id,
        category_id=payload.category_id,
        user_id=user.id,
        occurred_on=payload.occurred_on,
        note=payload.note,
        source="web",
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    _maybe_check_budget_alerts(db, tx)
    return tx


@router.post("/transfer", response_model=TransactionOut, status_code=201)
def create_transfer(payload: TransferCreate, db: DbDep, user: UserDep):
    if payload.account_id == payload.dest_account_id:
        raise HTTPException(status_code=400, detail="Origen y destino deben ser distintos.")
    _check_account(db, payload.account_id)
    _check_account(db, payload.dest_account_id)
    tx = Transaction(
        type=TxType.transferencia,
        amount=payload.amount,
        account_id=payload.account_id,
        dest_account_id=payload.dest_account_id,
        category_id=None,
        user_id=user.id,
        occurred_on=payload.occurred_on,
        note=payload.note,
        source="web",
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx


@router.get("/{tx_id}", response_model=TransactionOut)
def get_transaction(tx_id: int, db: DbDep, _user: UserDep):
    tx = db.get(Transaction, tx_id)
    if tx is None or tx.is_archived:
        raise HTTPException(status_code=404, detail="Movimiento no encontrado.")
    return tx


@router.put("/{tx_id}", response_model=TransactionOut)
def update_transaction(tx_id: int, payload: TransactionUpdate, db: DbDep, _user: UserDep):
    tx = db.get(Transaction, tx_id)
    if tx is None or tx.is_archived:
        raise HTTPException(status_code=404, detail="Movimiento no encontrado.")
    data = payload.model_dump(exclude_unset=True)
    if tx.type == TxType.transferencia and data.get("dest_account_id") == tx.account_id:
        raise HTTPException(status_code=400, detail="Origen y destino deben ser distintos.")
    for field, value in data.items():
        setattr(tx, field, value)
    db.commit()
    db.refresh(tx)
    _maybe_check_budget_alerts(db, tx)
    return tx


@router.delete("/{tx_id}", status_code=204)
def archive_transaction(tx_id: int, db: DbDep, _user: UserDep):
    tx = db.get(Transaction, tx_id)
    if tx is None:
        raise HTTPException(status_code=404, detail="Movimiento no encontrado.")
    tx.is_archived = True
    db.commit()


def _maybe_check_budget_alerts(db, tx: Transaction) -> None:
    """Tras un gasto, evalúa alertas de presupuesto (envío inmediato si corresponde)."""
    if tx.type != TxType.gasto:
        return
    try:
        from app.services.budgets import evaluate_budget_alerts

        evaluate_budget_alerts(db)
    except Exception:  # noqa: BLE001
        pass
