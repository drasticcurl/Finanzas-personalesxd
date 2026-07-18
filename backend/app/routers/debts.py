"""CRUD de deudas con terceros y pagos parciales."""
from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.deps import DbDep, PinDep, UserDep
from app.models import Account, Debt, DebtPayment
from app.schemas import (
    DebtCreate,
    DebtOut,
    DebtPaymentCreate,
    DebtPaymentOut,
    DebtUpdate,
)
from app.services.debts import debt_metrics, delete_payment, register_payment

router = APIRouter(prefix="/api/debts", tags=["debts"], dependencies=[PinDep])


def _to_out(db, debt: Debt) -> DebtOut:
    metrics = debt_metrics(db, debt)
    return DebtOut(
        id=debt.id,
        counterparty=debt.counterparty,
        type=debt.type,
        total_amount=debt.total_amount,
        paid=metrics["paid"],
        pending=metrics["pending"],
        due_date=debt.due_date,
        status=metrics["status"],
        note=debt.note,
        is_archived=debt.is_archived,
        payments=[DebtPaymentOut.model_validate(p) for p in debt.payments],
    )


@router.get("", response_model=list[DebtOut])
def list_debts(db: DbDep, _user: UserDep):
    debts = db.scalars(select(Debt).where(Debt.is_archived.is_(False)).order_by(Debt.id)).all()
    return [_to_out(db, d) for d in debts]


@router.post("", response_model=DebtOut, status_code=201)
def create_debt(payload: DebtCreate, db: DbDep, _user: UserDep):
    debt = Debt(**payload.model_dump())
    db.add(debt)
    db.commit()
    db.refresh(debt)
    return _to_out(db, debt)


@router.put("/{debt_id}", response_model=DebtOut)
def update_debt(debt_id: int, payload: DebtUpdate, db: DbDep, _user: UserDep):
    debt = db.get(Debt, debt_id)
    if debt is None:
        raise HTTPException(status_code=404, detail="Deuda no encontrada.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(debt, field, value)
    debt.status = debt_metrics(db, debt)["status"]
    db.commit()
    db.refresh(debt)
    return _to_out(db, debt)


@router.delete("/{debt_id}", status_code=204)
def archive_debt(debt_id: int, db: DbDep, _user: UserDep):
    debt = db.get(Debt, debt_id)
    if debt is None:
        raise HTTPException(status_code=404, detail="Deuda no encontrada.")
    debt.is_archived = True
    db.commit()


@router.post("/{debt_id}/payments", response_model=DebtOut, status_code=201)
def add_payment(debt_id: int, payload: DebtPaymentCreate, db: DbDep, user: UserDep):
    debt = db.get(Debt, debt_id)
    if debt is None:
        raise HTTPException(status_code=404, detail="Deuda no encontrada.")
    account = db.get(Account, payload.account_id)
    if account is None or account.is_archived:
        raise HTTPException(status_code=400, detail="Cuenta inválida.")
    register_payment(db, debt, payload.amount, payload.account_id, payload.paid_on, user.id)
    db.refresh(debt)
    return _to_out(db, debt)


@router.delete("/{debt_id}/payments/{payment_id}", response_model=DebtOut)
def remove_payment(debt_id: int, payment_id: int, db: DbDep, _user: UserDep):
    debt = db.get(Debt, debt_id)
    payment = db.get(DebtPayment, payment_id)
    if debt is None or payment is None or payment.debt_id != debt_id:
        raise HTTPException(status_code=404, detail="Pago no encontrado.")
    delete_payment(db, debt, payment)
    db.refresh(debt)
    return _to_out(db, debt)
