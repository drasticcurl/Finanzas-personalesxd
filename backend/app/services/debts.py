"""Lógica de deudas: pagos parciales que impactan el saldo de una cuenta."""
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.enums import DebtStatus, DebtType, TxType
from app.models import Category, Debt, DebtPayment, Transaction


def debt_paid(db: Session, debt: Debt) -> Decimal:
    val = db.scalar(
        select(func.coalesce(func.sum(DebtPayment.amount), 0)).where(
            DebtPayment.debt_id == debt.id
        )
    )
    return Decimal(val or 0)


def debt_metrics(db: Session, debt: Debt) -> dict:
    paid = debt_paid(db, debt)
    total = Decimal(debt.total_amount)
    pending = total - paid
    if paid <= 0:
        status = DebtStatus.pendiente
    elif paid < total:
        status = DebtStatus.parcial
    else:
        status = DebtStatus.saldada
    return {"paid": paid, "pending": pending, "status": status}


def _debt_category_id(db: Session, tx_type: TxType) -> int | None:
    """Categoría del sistema para movimientos de deuda."""
    name = "Pago de deuda" if tx_type == TxType.gasto else "Cobro de deuda"
    cat = db.scalar(select(Category).where(Category.name == name))
    return cat.id if cat else None


def register_payment(
    db: Session, debt: Debt, amount: Decimal, account_id: int, paid_on, user_id: int
) -> DebtPayment:
    """Registra un pago y genera la transacción que impacta el saldo.

    - yo_debo  -> gasto (sale dinero de la cuenta).
    - me_deben -> ingreso (entra dinero a la cuenta).
    """
    tx_type = TxType.gasto if debt.type == DebtType.yo_debo else TxType.ingreso
    tx = Transaction(
        type=tx_type,
        amount=amount,
        account_id=account_id,
        category_id=_debt_category_id(db, tx_type),
        user_id=user_id,
        occurred_on=paid_on,
        note=f"{'Pago' if tx_type == TxType.gasto else 'Cobro'} deuda: {debt.counterparty}",
        source="deuda",
    )
    db.add(tx)
    db.flush()

    payment = DebtPayment(
        debt_id=debt.id,
        amount=amount,
        account_id=account_id,
        paid_on=paid_on,
        transaction_id=tx.id,
    )
    db.add(payment)
    db.flush()
    tx.debt_payment_id = payment.id

    # Actualizar estado
    debt.status = debt_metrics(db, debt)["status"]
    db.commit()
    db.refresh(payment)
    return payment


def delete_payment(db: Session, debt: Debt, payment: DebtPayment) -> None:
    """Elimina un pago y archiva su transacción (revierte el saldo)."""
    if payment.transaction_id:
        tx = db.get(Transaction, payment.transaction_id)
        if tx:
            tx.is_archived = True
    db.delete(payment)
    db.flush()
    debt.status = debt_metrics(db, debt)["status"]
    db.commit()
