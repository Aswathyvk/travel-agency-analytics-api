from datetime import date
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PaymentStatus(str, Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    REFUNDED = "REFUNDED"


class BookingStatus(str, Enum):
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"


class TransactionIn(BaseModel):
    """Data the client sends. No transaction_id: the app creates it."""

    model_config = ConfigDict(str_strip_whitespace=True)

    booking_reference: str = Field(min_length=1, max_length=50)
    booking_date: date
    customer_name: str = Field(min_length=1, max_length=100)
    destination: str = Field(min_length=1, max_length=100)
    booking_amount: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    supplier_cost: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    agent_commission: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    payment_status: PaymentStatus
    booking_status: BookingStatus
    agent_name: str = Field("Unassigned", min_length=1, max_length=100)

    @field_validator("payment_status", "booking_status", mode="before")
    @classmethod
    def make_upper(cls, value):
        return value.strip().upper() if isinstance(value, str) else value


class TransactionOut(TransactionIn):
    """Data the API sends back."""

    model_config = ConfigDict(from_attributes=True)

    transaction_id: str


class RowError(BaseModel):
    row: int
    error: str


class ImportResult(BaseModel):
    total_rows: int
    imported: int
    failed: int
    errors: list[RowError]


class Dashboard(BaseModel):
    total_bookings: int
    confirmed_bookings: int
    cancelled_bookings: int
    total_revenue: float
    supplier_cost: float
    agent_commission: float
    gross_profit: float
    refunded_amount: float
    top_destination: str | None
    average_booking_value: float


class MonthSummary(BaseModel):
    month: str
    bookings: int
    revenue: float
    profit: float


class DestinationStats(BaseModel):
    destination: str
    bookings: int
    revenue: float
    profit: float


class DestinationReport(BaseModel):
    top_by_revenue: list[DestinationStats]
    top_by_bookings: list[DestinationStats]
    most_profitable: list[DestinationStats]


class AgentStats(BaseModel):
    agent_name: str
    bookings: int
    revenue: float
    commission: float
    average_booking_value: float