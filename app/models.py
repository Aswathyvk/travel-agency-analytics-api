import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import Date, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Transaction(Base):
    __tablename__ = "transactions"

    transaction_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    booking_reference: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    booking_date: Mapped[date] = mapped_column(Date, index=True)
    customer_name: Mapped[str] = mapped_column(String(100))
    destination: Mapped[str] = mapped_column(String(100), index=True)
    booking_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    supplier_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    agent_commission: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    payment_status: Mapped[str] = mapped_column(String(20), index=True)
    booking_status: Mapped[str] = mapped_column(String(20), index=True)
    agent_name: Mapped[str] = mapped_column(String(100), default="Unassigned", index=True)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(100))