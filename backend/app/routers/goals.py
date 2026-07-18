"""CRUD de metas de ahorro y aportes manuales."""
from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.deps import DbDep, PinDep, UserDep
from app.models import Goal, GoalContribution
from app.schemas import (
    GoalContributionCreate,
    GoalContributionOut,
    GoalCreate,
    GoalOut,
    GoalUpdate,
)
from app.services.goals import goal_metrics, refresh_status

router = APIRouter(prefix="/api/goals", tags=["goals"], dependencies=[PinDep])


def _to_out(db, goal: Goal) -> GoalOut:
    metrics = goal_metrics(db, goal)
    return GoalOut(
        id=goal.id,
        name=goal.name,
        target_amount=goal.target_amount,
        accumulated=metrics["accumulated"],
        remaining=metrics["remaining"],
        percent=metrics["percent"],
        deadline=goal.deadline,
        status=metrics["status"],
        is_archived=goal.is_archived,
        contributions=[GoalContributionOut.model_validate(c) for c in goal.contributions],
    )


@router.get("", response_model=list[GoalOut])
def list_goals(db: DbDep, _user: UserDep):
    goals = db.scalars(select(Goal).where(Goal.is_archived.is_(False)).order_by(Goal.id)).all()
    return [_to_out(db, g) for g in goals]


@router.post("", response_model=GoalOut, status_code=201)
def create_goal(payload: GoalCreate, db: DbDep, _user: UserDep):
    goal = Goal(**payload.model_dump())
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return _to_out(db, goal)


@router.put("/{goal_id}", response_model=GoalOut)
def update_goal(goal_id: int, payload: GoalUpdate, db: DbDep, _user: UserDep):
    goal = db.get(Goal, goal_id)
    if goal is None:
        raise HTTPException(status_code=404, detail="Meta no encontrada.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(goal, field, value)
    refresh_status(db, goal)
    db.refresh(goal)
    return _to_out(db, goal)


@router.delete("/{goal_id}", status_code=204)
def archive_goal(goal_id: int, db: DbDep, _user: UserDep):
    goal = db.get(Goal, goal_id)
    if goal is None:
        raise HTTPException(status_code=404, detail="Meta no encontrada.")
    goal.is_archived = True
    db.commit()


@router.post("/{goal_id}/contributions", response_model=GoalOut, status_code=201)
def add_contribution(goal_id: int, payload: GoalContributionCreate, db: DbDep, user: UserDep):
    goal = db.get(Goal, goal_id)
    if goal is None:
        raise HTTPException(status_code=404, detail="Meta no encontrada.")
    db.add(
        GoalContribution(
            goal_id=goal.id,
            amount=payload.amount,
            contributed_on=payload.contributed_on,
            user_id=user.id,
        )
    )
    db.flush()
    refresh_status(db, goal)
    db.refresh(goal)
    return _to_out(db, goal)


@router.delete("/{goal_id}/contributions/{contribution_id}", response_model=GoalOut)
def remove_contribution(goal_id: int, contribution_id: int, db: DbDep, _user: UserDep):
    goal = db.get(Goal, goal_id)
    contribution = db.get(GoalContribution, contribution_id)
    if goal is None or contribution is None or contribution.goal_id != goal_id:
        raise HTTPException(status_code=404, detail="Aporte no encontrado.")
    db.delete(contribution)
    db.flush()
    refresh_status(db, goal)
    db.refresh(goal)
    return _to_out(db, goal)
