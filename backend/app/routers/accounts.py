"""CRUD de cuentas con cálculo de saldo."""
from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.deps import DbDep, PinDep, UserDep
from app.models import Account
from app.schemas import AccountCreate, AccountOut, AccountUpdate
from app.services.balances import account_balance

router = APIRouter(prefix="/api/accounts", tags=["accounts"], dependencies=[PinDep])


def _to_out(db, account: Account) -> AccountOut:
    out = AccountOut.model_validate(account)
    out.balance = account_balance(db, account)
    return out


@router.get("", response_model=list[AccountOut])
def list_accounts(db: DbDep, _user: UserDep, include_archived: bool = False):
    stmt = select(Account)
    if not include_archived:
        stmt = stmt.where(Account.is_archived.is_(False))
    accounts = db.scalars(stmt.order_by(Account.id)).all()
    return [_to_out(db, a) for a in accounts]


@router.post("", response_model=AccountOut, status_code=201)
def create_account(payload: AccountCreate, db: DbDep, _user: UserDep):
    account = Account(**payload.model_dump())
    db.add(account)
    db.commit()
    db.refresh(account)
    return _to_out(db, account)


@router.get("/{account_id}", response_model=AccountOut)
def get_account(account_id: int, db: DbDep, _user: UserDep):
    account = db.get(Account, account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada.")
    return _to_out(db, account)


@router.put("/{account_id}", response_model=AccountOut)
def update_account(account_id: int, payload: AccountUpdate, db: DbDep, _user: UserDep):
    account = db.get(Account, account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(account, field, value)
    db.commit()
    db.refresh(account)
    return _to_out(db, account)


@router.delete("/{account_id}", status_code=204)
def archive_account(account_id: int, db: DbDep, _user: UserDep):
    account = db.get(Account, account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada.")
    account.is_archived = True
    db.commit()
