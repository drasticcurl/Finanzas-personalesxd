"""CRUD de presupuestos por categoría grande con progreso y asignados."""
from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.deps import DbDep, PinDep, UserDep
from app.models import Budget, BudgetAssignee, Category
from app.schemas import BudgetCreate, BudgetOut, BudgetUpdate
from app.services.budgets import budget_metrics

router = APIRouter(prefix="/api/budgets", tags=["budgets"], dependencies=[PinDep])


def _to_out(db, budget: Budget) -> BudgetOut:
    metrics = budget_metrics(db, budget)
    return BudgetOut(
        id=budget.id,
        category_id=budget.category_id,
        category_name=budget.category.name if budget.category else "?",
        limit_amount=budget.limit_amount,
        spent=metrics["spent"],
        remaining=metrics["remaining"],
        percent=metrics["percent"],
        assignee_user_ids=[a.user_id for a in budget.assignees],
        is_archived=budget.is_archived,
    )


@router.get("", response_model=list[BudgetOut])
def list_budgets(db: DbDep, _user: UserDep):
    budgets = db.scalars(select(Budget).where(Budget.is_archived.is_(False))).all()
    return [_to_out(db, b) for b in budgets]


@router.post("", response_model=BudgetOut, status_code=201)
def create_budget(payload: BudgetCreate, db: DbDep, _user: UserDep):
    category = db.get(Category, payload.category_id)
    if category is None or category.parent_id is not None:
        raise HTTPException(status_code=400, detail="El presupuesto debe ser de una categoría grande.")
    budget = Budget(category_id=payload.category_id, limit_amount=payload.limit_amount)
    db.add(budget)
    db.flush()
    for uid in set(payload.assignee_user_ids):
        db.add(BudgetAssignee(budget_id=budget.id, user_id=uid))
    db.commit()
    db.refresh(budget)
    return _to_out(db, budget)


@router.put("/{budget_id}", response_model=BudgetOut)
def update_budget(budget_id: int, payload: BudgetUpdate, db: DbDep, _user: UserDep):
    budget = db.get(Budget, budget_id)
    if budget is None:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado.")
    if payload.limit_amount is not None:
        budget.limit_amount = payload.limit_amount
    if payload.assignee_user_ids is not None:
        for a in list(budget.assignees):
            db.delete(a)
        db.flush()
        for uid in set(payload.assignee_user_ids):
            db.add(BudgetAssignee(budget_id=budget.id, user_id=uid))
    db.commit()
    db.refresh(budget)
    return _to_out(db, budget)


@router.delete("/{budget_id}", status_code=204)
def archive_budget(budget_id: int, db: DbDep, _user: UserDep):
    budget = db.get(Budget, budget_id)
    if budget is None:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado.")
    budget.is_archived = True
    db.commit()
