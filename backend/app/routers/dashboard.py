"""Dashboard y reportes."""
from datetime import date

from fastapi import APIRouter

from app.deps import DbDep, PinDep, UserDep
from app.schemas import (
    CategorySpend,
    DashboardSummary,
    MonthlyPoint,
    TransactionOut,
)
from app.services.dates import month_bounds
from app.services.reports import (
    dashboard_summary,
    monthly_evolution,
    recent_transactions,
    spend_by_category,
)

router = APIRouter(prefix="/api", tags=["dashboard"], dependencies=[PinDep])


@router.get("/dashboard/summary", response_model=DashboardSummary)
def get_summary(db: DbDep, _user: UserDep):
    return dashboard_summary(db)


@router.get("/reports/by-category", response_model=list[CategorySpend])
def by_category(
    db: DbDep,
    _user: UserDep,
    date_from: date | None = None,
    date_to: date | None = None,
):
    if date_from is None or date_to is None:
        date_from, date_to = month_bounds()
    return spend_by_category(db, date_from, date_to)


@router.get("/reports/monthly-evolution", response_model=list[MonthlyPoint])
def monthly(db: DbDep, _user: UserDep, months: int = 6):
    return monthly_evolution(db, months)


@router.get("/reports/recent", response_model=list[TransactionOut])
def recent(db: DbDep, _user: UserDep, limit: int = 10):
    return recent_transactions(db, limit)
