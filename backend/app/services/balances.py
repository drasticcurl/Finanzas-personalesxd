"""Cálculo de saldos de cuentas."""
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.enums import TxType
from app.models import Account, Transaction


def account_balance(db: Session, account: Account) -> Decimal:
    """saldo = inicial + ingresos - gastos - transferencias salientes + entrantes."""
    base = Decimal(account.initial_balance or 0)

    def _sum(condition) -> Decimal:
        val = db.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                Transaction.is_archived.is_(False), condition
            )
        )
        return Decimal(val or 0)

    ingresos = _sum(
        (Transaction.type == TxType.ingreso) & (Transaction.account_id == account.id)
    )
    gastos = _sum(
        (Transaction.type == TxType.gasto) & (Transaction.account_id == account.id)
    )
    transfer_out = _sum(
        (Transaction.type == TxType.transferencia) & (Transaction.account_id == account.id)
    )
    transfer_in = _sum(
        (Transaction.type == TxType.transferencia) & (Transaction.dest_account_id == account.id)
    )

    return base + ingresos - gastos - transfer_out + transfer_in


def total_balance(db: Session) -> Decimal:
    """Suma de los saldos de todas las cuentas no archivadas."""
    accounts = db.scalars(select(Account).where(Account.is_archived.is_(False))).all()
    return sum((account_balance(db, a) for a in accounts), Decimal("0"))
