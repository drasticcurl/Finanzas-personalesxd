"""CRUD de recurrentes y endpoints internos de resolución de ocurrencias."""
from fastapi import APIRouter, Header, HTTPException
from sqlalchemy import select

from app.deps import DbDep, InternalDep, PinDep, UserDep
from app.models import RecurringItem, RecurringOccurrence, User
from app.schemas import OccurrenceOut, RecurringCreate, RecurringOut, RecurringUpdate
from app.services.recurring import (
    approve_occurrence,
    postpone_occurrence,
    reject_occurrence,
)

router = APIRouter(prefix="/api/recurring", tags=["recurring"])


# ---- CRUD (panel) ----
@router.get("", dependencies=[PinDep], response_model=list[RecurringOut])
def list_recurring(db: DbDep, _user: UserDep):
    return db.scalars(
        select(RecurringItem).where(RecurringItem.is_archived.is_(False)).order_by(RecurringItem.id)
    ).all()


@router.post("", dependencies=[PinDep], response_model=RecurringOut, status_code=201)
def create_recurring(payload: RecurringCreate, db: DbDep, _user: UserDep):
    item = RecurringItem(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/{item_id}", dependencies=[PinDep], response_model=RecurringOut)
def update_recurring(item_id: int, payload: RecurringUpdate, db: DbDep, _user: UserDep):
    item = db.get(RecurringItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Recurrente no encontrado.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{item_id}", dependencies=[PinDep], status_code=204)
def archive_recurring(item_id: int, db: DbDep, _user: UserDep):
    item = db.get(RecurringItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Recurrente no encontrado.")
    item.is_archived = True
    db.commit()


# ---- Endpoints internos (bot) ----
def _get_item(db, item_id: int) -> RecurringItem:
    item = db.get(RecurringItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Recurrente no encontrado.")
    return item


def _resolve_user(db, user_key: str | None) -> int | None:
    if not user_key:
        return None
    user = db.scalar(select(User).where(User.key == user_key))
    return user.id if user else None


@router.get(
    "/occurrences/pending", dependencies=[InternalDep], response_model=list[OccurrenceOut]
)
def pending_occurrences(db: DbDep):
    from app.enums import RecurringStatusPeriod

    return db.scalars(
        select(RecurringOccurrence).where(
            RecurringOccurrence.status.in_(
                [RecurringStatusPeriod.pendiente, RecurringStatusPeriod.pospuesto]
            )
        )
    ).all()


@router.post("/occurrences/{item_id}/approve", dependencies=[InternalDep])
def approve(item_id: int, db: DbDep, x_user_key: str | None = Header(default=None)):
    item = _get_item(db, item_id)
    tx = approve_occurrence(db, item, _resolve_user(db, x_user_key))
    if tx is None:
        return {"status": "ya_resuelto"}
    return {"status": "aprobado", "transaction_id": tx.id}


@router.post("/occurrences/{item_id}/reject", dependencies=[InternalDep])
def reject(item_id: int, db: DbDep, x_user_key: str | None = Header(default=None)):
    item = _get_item(db, item_id)
    ok = reject_occurrence(db, item, _resolve_user(db, x_user_key))
    return {"status": "rechazado" if ok else "ya_resuelto"}


@router.post("/occurrences/{item_id}/postpone", dependencies=[InternalDep])
def postpone(item_id: int, db: DbDep):
    item = _get_item(db, item_id)
    ok = postpone_occurrence(db, item)
    return {"status": "pospuesto" if ok else "ya_resuelto"}
