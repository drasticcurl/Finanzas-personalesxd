"""Cálculo de progreso de metas de ahorro."""
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.enums import GoalStatus
from app.models import Goal, GoalContribution


def goal_accumulated(db: Session, goal: Goal) -> Decimal:
    val = db.scalar(
        select(func.coalesce(func.sum(GoalContribution.amount), 0)).where(
            GoalContribution.goal_id == goal.id
        )
    )
    return Decimal(val or 0)


def goal_metrics(db: Session, goal: Goal) -> dict:
    acc = goal_accumulated(db, goal)
    target = Decimal(goal.target_amount)
    remaining = target - acc
    percent = float(acc / target * 100) if target > 0 else 0.0
    status = GoalStatus.completada if acc >= target else GoalStatus.activa
    return {
        "accumulated": acc,
        "remaining": remaining if remaining > 0 else Decimal("0"),
        "percent": round(percent, 1),
        "status": status,
    }


def refresh_status(db: Session, goal: Goal) -> None:
    goal.status = goal_metrics(db, goal)["status"]
    db.commit()
