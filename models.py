import enum
from datetime import date
from sqlalchemy import (
    Column, Integer, String, Float, Date, Boolean, ForeignKey, Enum as SQLEnum, Index
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class AccountType(str, enum.Enum):
    BANK = "Bank"
    CASH = "Cash"
    CREDIT_CARD = "Credit Card"
    SAVINGS = "Savings"
    OTHER = "Other"


class EventType(str, enum.Enum):
    EXPENSE = "Expense"
    INCOME = "Income"
    TRANSFER = "Transfer"
    INVESTMENT = "Investment"


class Account(Base):
    __tablename__ = "accounts"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    type = Column(String, default=AccountType.BANK.value)
    initial_balance = Column(Float, default=0.0)
    is_archived = Column(Boolean, default=False)


class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    parent_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    icon = Column(String, nullable=True)
    color = Column(String, nullable=True)
    is_archived = Column(Boolean, default=False)

    __table_args__ = (
        Index("idx_category_parent", "parent_id"),
    )


class Asset(Base):
    __tablename__ = "assets"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    type = Column(String, nullable=False)
    purchase_value = Column(Float, nullable=False)
    current_value = Column(Float, nullable=False)
    purchase_date = Column(Date, nullable=False)
    is_liquidated = Column(Boolean, default=False)
    quantity = Column(Float, nullable=True)
    interest_rate = Column(Float, nullable=True)
    compound_interest = Column(Boolean, nullable=False, default=False)


class ShortcutPreset(Base):
    __tablename__ = "shortcut_presets"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    icon = Column(String, nullable=False, default="Preset")
    default_amount = Column(Float, nullable=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)

    account = relationship("Account")
    category = relationship("Category")


class RecurringBill(Base):
    __tablename__ = "recurring_bills"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    due_day = Column(Integer, nullable=False)  # Day of month (1-31)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=True)
    event_type = Column(SQLEnum(EventType), nullable=False, default=EventType.EXPENSE)
    is_active = Column(Boolean, default=True)

    account = relationship("Account")
    category = relationship("Category")
    asset = relationship("Asset")


class FinancialEvent(Base):
    __tablename__ = "financial_events"
    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False, default=date.today)
    event_type = Column(SQLEnum(EventType), nullable=False)
    amount = Column(Float, nullable=False)
    merchant_name = Column(String, nullable=True)
    notes = Column(String, nullable=True)
    tags = Column(String, nullable=True)

    allocations = relationship("Allocation", back_populates="event", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_event_date", "date"),
        Index("idx_event_type", "event_type"),
    )


class Allocation(Base):
    __tablename__ = "allocations"
    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(Integer, ForeignKey("financial_events.id"), nullable=False)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=True)
    to_account_id = Column(Integer, ForeignKey("accounts.id"), nullable=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=True)
    amount = Column(Float, nullable=False)

    event = relationship("FinancialEvent", back_populates="allocations")
    account = relationship("Account", foreign_keys=[account_id])
    to_account = relationship("Account", foreign_keys=[to_account_id])
    category = relationship("Category")
    asset = relationship("Asset")

    __table_args__ = (
        Index("idx_alloc_event", "event_id"),
        Index("idx_alloc_account", "account_id"),
        Index("idx_alloc_to_account", "to_account_id"),
        Index("idx_alloc_category", "category_id"),
        Index("idx_alloc_asset", "asset_id"),
    )
