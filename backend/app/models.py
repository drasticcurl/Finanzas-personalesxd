"""Modelos SQLAlchemy (mapeo de las 15 tablas del diseño)."""
from __future__ import annotations

from datetime import datetime, date
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CHAR,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

# BIGINT en PostgreSQL (producción) e INTEGER en SQLite (para autoincrement en tests).
BigInt = BigInteger().with_variant(Integer, "sqlite")

from app.database import Base
from app.enums import (
    AccountType,
    AlertKind,
    BudgetPeriod,
    CategoryType,
    DebtStatus,
    DebtType,
    GoalStatus,
    OwnerLabel,
    RecurringStatusPeriod,
    RecurringType,
    TxType,
)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInt, primary_key=True)
    key: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(50), nullable=False)
    telegram_chat_id: Mapped[int | None] = mapped_column(BigInt, unique=True, nullable=True)


class Account(Base, TimestampMixin):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(BigInt, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    type: Mapped[AccountType] = mapped_column(nullable=False)
    owner_label: Mapped[OwnerLabel] = mapped_column(nullable=False)
    initial_balance: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    color: Mapped[str | None] = mapped_column(String(9), nullable=True)
    icon: Mapped[str | None] = mapped_column(String(40), nullable=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class Category(Base, TimestampMixin):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(BigInt, primary_key=True)
    name: Mapped[str] = mapped_column(String(60), nullable=False)
    type: Mapped[CategoryType] = mapped_column(nullable=False)
    parent_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("categories.id"), nullable=True
    )
    color: Mapped[str | None] = mapped_column(String(9), nullable=True)
    icon: Mapped[str | None] = mapped_column(String(40), nullable=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_system: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    parent: Mapped[Category | None] = relationship(remote_side="Category.id")


class Transaction(Base, TimestampMixin):
    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_tx_amount_positive"),
    )

    id: Mapped[int] = mapped_column(BigInt, primary_key=True)
    type: Mapped[TxType] = mapped_column(nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    account_id: Mapped[int] = mapped_column(BigInt, ForeignKey("accounts.id"), nullable=False)
    dest_account_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("accounts.id"), nullable=True
    )
    category_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("categories.id"), nullable=True
    )
    user_id: Mapped[int] = mapped_column(BigInt, ForeignKey("users.id"), nullable=False)
    occurred_on: Mapped[date] = mapped_column(Date, nullable=False)
    note: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="web")
    recurring_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("recurring_items.id"), nullable=True
    )
    debt_payment_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("debt_payments.id"), nullable=True
    )
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    account: Mapped[Account] = relationship(foreign_keys=[account_id])
    dest_account: Mapped[Account | None] = relationship(foreign_keys=[dest_account_id])
    category: Mapped[Category | None] = relationship()
    user: Mapped[User] = relationship()


class Budget(Base, TimestampMixin):
    __tablename__ = "budgets"
    __table_args__ = (
        CheckConstraint("limit_amount > 0", name="ck_budget_limit_positive"),
    )

    id: Mapped[int] = mapped_column(BigInt, primary_key=True)
    category_id: Mapped[int] = mapped_column(BigInt, ForeignKey("categories.id"), nullable=False)
    limit_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    period: Mapped[BudgetPeriod] = mapped_column(nullable=False, default=BudgetPeriod.mensual)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    category: Mapped[Category] = relationship()
    assignees: Mapped[list[BudgetAssignee]] = relationship(
        back_populates="budget", cascade="all, delete-orphan"
    )


class BudgetAssignee(Base):
    __tablename__ = "budget_assignees"

    budget_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("budgets.id"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(BigInt, ForeignKey("users.id"), primary_key=True)

    budget: Mapped[Budget] = relationship(back_populates="assignees")
    user: Mapped[User] = relationship()


class BudgetAlert(Base):
    __tablename__ = "budget_alerts"
    __table_args__ = (
        UniqueConstraint("budget_id", "period_ym", "kind", name="uq_budget_alert"),
    )

    id: Mapped[int] = mapped_column(BigInt, primary_key=True)
    budget_id: Mapped[int] = mapped_column(BigInt, ForeignKey("budgets.id"), nullable=False)
    period_ym: Mapped[str] = mapped_column(CHAR(7), nullable=False)
    kind: Mapped[AlertKind] = mapped_column(nullable=False)
    sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class RecurringItem(Base, TimestampMixin):
    __tablename__ = "recurring_items"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_recurring_amount_positive"),
        CheckConstraint("day_of_month >= 1 AND day_of_month <= 31", name="ck_recurring_day"),
    )

    id: Mapped[int] = mapped_column(BigInt, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    type: Mapped[RecurringType] = mapped_column(nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    account_id: Mapped[int] = mapped_column(BigInt, ForeignKey("accounts.id"), nullable=False)
    category_id: Mapped[int] = mapped_column(BigInt, ForeignKey("categories.id"), nullable=False)
    day_of_month: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    account: Mapped[Account] = relationship()
    category: Mapped[Category] = relationship()


class RecurringOccurrence(Base):
    __tablename__ = "recurring_occurrences"
    __table_args__ = (
        UniqueConstraint("recurring_id", "period_ym", name="uq_recurring_occurrence"),
    )

    id: Mapped[int] = mapped_column(BigInt, primary_key=True)
    recurring_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("recurring_items.id"), nullable=False
    )
    period_ym: Mapped[str] = mapped_column(CHAR(7), nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    next_prompt_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[RecurringStatusPeriod] = mapped_column(
        nullable=False, default=RecurringStatusPeriod.pendiente
    )
    transaction_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("transactions.id"), nullable=True
    )
    resolved_by: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=True
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    recurring: Mapped[RecurringItem] = relationship()


class Debt(Base, TimestampMixin):
    __tablename__ = "debts"
    __table_args__ = (
        CheckConstraint("total_amount > 0", name="ck_debt_total_positive"),
    )

    id: Mapped[int] = mapped_column(BigInt, primary_key=True)
    counterparty: Mapped[str] = mapped_column(String(80), nullable=False)
    type: Mapped[DebtType] = mapped_column(nullable=False)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[DebtStatus] = mapped_column(nullable=False, default=DebtStatus.pendiente)
    note: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    payments: Mapped[list[DebtPayment]] = relationship(
        back_populates="debt", cascade="all, delete-orphan"
    )


class DebtPayment(Base):
    __tablename__ = "debt_payments"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_debt_payment_positive"),
    )

    id: Mapped[int] = mapped_column(BigInt, primary_key=True)
    debt_id: Mapped[int] = mapped_column(BigInt, ForeignKey("debts.id"), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    account_id: Mapped[int] = mapped_column(BigInt, ForeignKey("accounts.id"), nullable=False)
    paid_on: Mapped[date] = mapped_column(Date, nullable=False)
    transaction_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("transactions.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    debt: Mapped[Debt] = relationship(back_populates="payments")


class Goal(Base, TimestampMixin):
    __tablename__ = "goals"
    __table_args__ = (
        CheckConstraint("target_amount > 0", name="ck_goal_target_positive"),
    )

    id: Mapped[int] = mapped_column(BigInt, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    target_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    deadline: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[GoalStatus] = mapped_column(nullable=False, default=GoalStatus.activa)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    contributions: Mapped[list[GoalContribution]] = relationship(
        back_populates="goal", cascade="all, delete-orphan"
    )


class GoalContribution(Base):
    __tablename__ = "goal_contributions"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_goal_contribution_positive"),
    )

    id: Mapped[int] = mapped_column(BigInt, primary_key=True)
    goal_id: Mapped[int] = mapped_column(BigInt, ForeignKey("goals.id"), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    contributed_on: Mapped[date] = mapped_column(Date, nullable=False)
    user_id: Mapped[int | None] = mapped_column(BigInt, ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    goal: Mapped[Goal] = relationship(back_populates="contributions")


class AuthorizedDevice(Base):
    __tablename__ = "authorized_devices"

    id: Mapped[int] = mapped_column(BigInt, primary_key=True)
    device_token: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    label: Mapped[str | None] = mapped_column(String(80), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
