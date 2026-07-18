"""Esquemas Pydantic (entrada/salida de la API)."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.enums import (
    AccountType,
    CategoryType,
    DebtStatus,
    DebtType,
    GoalStatus,
    OwnerLabel,
    RecurringStatusPeriod,
    RecurringType,
    TxType,
)


# ----- Auth -----
class PinRequest(BaseModel):
    pin: str


class PinResponse(BaseModel):
    token: str


class AuthConfig(BaseModel):
    pin_enabled: bool
    currency: str
    timezone: str


class SelectUserRequest(BaseModel):
    user_key: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    key: str
    display_name: str
    telegram_chat_id: int | None = None


class SelectUserResponse(BaseModel):
    token: str
    user: UserOut


# ----- Cuentas -----
class AccountBase(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    type: AccountType
    owner_label: OwnerLabel
    initial_balance: Decimal = Decimal("0")
    color: str | None = None
    icon: str | None = None


class AccountCreate(AccountBase):
    pass


class AccountUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=80)
    type: AccountType | None = None
    owner_label: OwnerLabel | None = None
    initial_balance: Decimal | None = None
    color: str | None = None
    icon: str | None = None


class AccountOut(AccountBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    is_archived: bool
    balance: Decimal = Decimal("0")


# ----- Categorías -----
class CategoryBase(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    type: CategoryType
    parent_id: int | None = None
    color: str | None = None
    icon: str | None = None


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=60)
    color: str | None = None
    icon: str | None = None


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    type: CategoryType
    parent_id: int | None
    color: str | None
    icon: str | None
    is_archived: bool
    is_system: bool


class CategoryNode(CategoryOut):
    children: list[CategoryOut] = []


# ----- Movimientos -----
class TransactionCreate(BaseModel):
    type: TxType  # gasto | ingreso (transferencia usa endpoint aparte)
    amount: Decimal = Field(gt=0)
    account_id: int
    category_id: int | None = None
    occurred_on: date
    note: str | None = Field(default=None, max_length=255)


class TransferCreate(BaseModel):
    amount: Decimal = Field(gt=0)
    account_id: int  # origen
    dest_account_id: int  # destino
    occurred_on: date
    note: str | None = Field(default=None, max_length=255)


class TransactionUpdate(BaseModel):
    amount: Decimal | None = Field(default=None, gt=0)
    account_id: int | None = None
    dest_account_id: int | None = None
    category_id: int | None = None
    occurred_on: date | None = None
    note: str | None = Field(default=None, max_length=255)


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    type: TxType
    amount: Decimal
    account_id: int
    dest_account_id: int | None
    category_id: int | None
    user_id: int
    occurred_on: date
    note: str | None
    source: str
    is_archived: bool
    created_at: datetime


# ----- Presupuestos -----
class BudgetCreate(BaseModel):
    category_id: int
    limit_amount: Decimal = Field(gt=0)
    assignee_user_ids: list[int] = []


class BudgetUpdate(BaseModel):
    limit_amount: Decimal | None = Field(default=None, gt=0)
    assignee_user_ids: list[int] | None = None


class BudgetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    category_id: int
    category_name: str
    limit_amount: Decimal
    spent: Decimal
    remaining: Decimal
    percent: float
    assignee_user_ids: list[int] = []
    is_archived: bool


# ----- Recurrentes -----
class RecurringCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    type: RecurringType
    amount: Decimal = Field(gt=0)
    account_id: int
    category_id: int
    day_of_month: int = Field(ge=1, le=31)


class RecurringUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=80)
    amount: Decimal | None = Field(default=None, gt=0)
    account_id: int | None = None
    category_id: int | None = None
    day_of_month: int | None = Field(default=None, ge=1, le=31)
    is_active: bool | None = None


class RecurringOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    type: RecurringType
    amount: Decimal
    account_id: int
    category_id: int
    day_of_month: int
    is_active: bool
    is_archived: bool


class OccurrenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    recurring_id: int
    period_ym: str
    due_date: date
    next_prompt_date: date
    status: RecurringStatusPeriod


# ----- Deudas -----
class DebtCreate(BaseModel):
    counterparty: str = Field(min_length=1, max_length=80)
    type: DebtType
    total_amount: Decimal = Field(gt=0)
    due_date: date | None = None
    note: str | None = Field(default=None, max_length=255)


class DebtUpdate(BaseModel):
    counterparty: str | None = Field(default=None, max_length=80)
    total_amount: Decimal | None = Field(default=None, gt=0)
    due_date: date | None = None
    note: str | None = Field(default=None, max_length=255)


class DebtPaymentCreate(BaseModel):
    amount: Decimal = Field(gt=0)
    account_id: int
    paid_on: date


class DebtPaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    debt_id: int
    amount: Decimal
    account_id: int
    paid_on: date
    transaction_id: int | None


class DebtOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    counterparty: str
    type: DebtType
    total_amount: Decimal
    paid: Decimal
    pending: Decimal
    due_date: date | None
    status: DebtStatus
    note: str | None
    is_archived: bool
    payments: list[DebtPaymentOut] = []


# ----- Metas -----
class GoalCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    target_amount: Decimal = Field(gt=0)
    deadline: date | None = None


class GoalUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=80)
    target_amount: Decimal | None = Field(default=None, gt=0)
    deadline: date | None = None


class GoalContributionCreate(BaseModel):
    amount: Decimal = Field(gt=0)
    contributed_on: date


class GoalContributionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    goal_id: int
    amount: Decimal
    contributed_on: date
    user_id: int | None


class GoalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    target_amount: Decimal
    accumulated: Decimal
    remaining: Decimal
    percent: float
    deadline: date | None
    status: GoalStatus
    is_archived: bool
    contributions: list[GoalContributionOut] = []


# ----- Dashboard / reportes -----
class DashboardSummary(BaseModel):
    total_balance: Decimal
    month_expense: Decimal
    month_income: Decimal
    period_ym: str


class CategorySpend(BaseModel):
    category_id: int
    category_name: str
    total: Decimal


class MonthlyPoint(BaseModel):
    period_ym: str
    expense: Decimal
    income: Decimal


# ----- Bot -----
class BotLinkRequest(BaseModel):
    chat_id: int
    user_key: str


class BotQuickTx(BaseModel):
    user_key: str
    type: TxType
    amount: Decimal = Field(gt=0)
    account_id: int | None = None
    category_id: int | None = None
    occurred_on: date | None = None
    note: str | None = None
