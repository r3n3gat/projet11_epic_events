from __future__ import annotations

from enum import Enum as PyEnum
import sqlalchemy as sa
from sqlalchemy import (
    String,
    Integer,
    ForeignKey,
    Boolean,
    DateTime,
    Text,
    Enum,
    Numeric,
    CheckConstraint,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from epic_events.dal.db import Base


class Department(PyEnum):
    MANAGEMENT = "MANAGEMENT"
    SALES = "SALES"
    SUPPORT = "SUPPORT"


class Employee(Base):
    __tablename__ = "employee"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    department: Mapped[Department] = mapped_column(
        Enum(Department, name="department"), nullable=False
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=sa.text("true"))

    # Relations "pratiques" (sans delete-orphan : on ne supprime pas les contrats/événements en supprimant un employé)
    sales_contracts: Mapped[list["Contract"]] = relationship(back_populates="sales_contact")
    support_events: Mapped[list["Event"]] = relationship(
        back_populates="support_contact", foreign_keys="Event.support_contact_id"
    )


class Client(Base):
    __tablename__ = "client"

    id: Mapped[int] = mapped_column(primary_key=True)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    created_at: Mapped[sa.DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    sales_contact_id: Mapped[int | None] = mapped_column(
        ForeignKey("employee.id", ondelete="SET NULL")
    )

    sales_contact: Mapped["Employee"] = relationship()
    contracts: Mapped[list["Contract"]] = relationship(back_populates="client")


class Contract(Base):
    __tablename__ = "contract"
    __table_args__ = (
        CheckConstraint("total_amount >= 0", name="ck_contract_total_amount_pos"),
        CheckConstraint("amount_due >= 0", name="ck_contract_amount_due_pos"),
        CheckConstraint("amount_due <= total_amount", name="ck_contract_due_le_total"),
        Index("ix_contract_client_signed", "client_id", "is_signed"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("client.id", ondelete="CASCADE"), nullable=False
    )
    sales_contact_id: Mapped[int | None] = mapped_column(
        ForeignKey("employee.id", ondelete="SET NULL")
    )
    total_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    amount_due: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    is_signed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=sa.text("false")
    )
    created_at: Mapped[sa.DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    client: Mapped["Client"] = relationship(back_populates="contracts")
    sales_contact: Mapped["Employee"] = relationship(back_populates="sales_contracts")


class Event(Base):
    __tablename__ = "event"

    id: Mapped[int] = mapped_column(primary_key=True)
    contract_id: Mapped[int] = mapped_column(
        ForeignKey("contract.id", ondelete="CASCADE"), nullable=False
    )
    support_contact_id: Mapped[int | None] = mapped_column(
        ForeignKey("employee.id", ondelete="SET NULL")
    )
    start_date: Mapped[sa.DateTime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    end_date: Mapped[sa.DateTime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    attendees: Mapped[int | None] = mapped_column(Integer, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    contract: Mapped["Contract"] = relationship(backref="events")
    support_contact: Mapped["Employee"] = relationship(
        back_populates="support_events", foreign_keys=[support_contact_id]
    )
