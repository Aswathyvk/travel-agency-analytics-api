"""Business calculations. The database does the adding, not Python loops.

"Qualifying" booking = CONFIRMED and not REFUNDED. PENDING payment counts.
"""
from datetime import date

from sqlalchemy import and_, case, extract, func, select
from sqlalchemy.orm import Session

from app.models import Transaction as T

QUALIFYING = and_(T.booking_status == "CONFIRMED", T.payment_status != "REFUNDED")

COUNT = func.count()
REVENUE = func.sum(T.booking_amount)
SUPPLIER = func.sum(T.supplier_cost)
COMMISSION = func.sum(T.agent_commission)
PROFIT = func.sum(T.booking_amount - T.supplier_cost - T.agent_commission)


def money(value) -> float:
    return round(float(value or 0), 2)  # no rows gives None, so use 0


def average(total, count: int) -> float:
    return money(total / count) if count else 0.0  # never divide by zero


def date_filters(date_from: date | None, date_to: date | None) -> list:
    filters = []
    if date_from:
        filters.append(T.booking_date >= date_from)
    if date_to:
        filters.append(T.booking_date <= date_to)
    return filters


def destination_stats(db: Session, filters: list, order_by) -> list[dict]:
    query = (
        select(func.min(T.destination), COUNT, REVENUE, PROFIT)
        .where(QUALIFYING, *filters)
        .group_by(func.lower(T.destination))  # "goa" and "Goa" are one place
        .order_by(order_by.desc(), func.lower(T.destination))
        .limit(5)
    )
    return [
        {"destination": name, "bookings": count, "revenue": money(rev), "profit": money(profit)}
        for name, count, rev, profit in db.execute(query)
    ]


def dashboard(db: Session, filters: list) -> dict:
    total, confirmed, cancelled, refunded = db.execute(
        select(
            COUNT,
            func.sum(case((T.booking_status == "CONFIRMED", 1), else_=0)),
            func.sum(case((T.booking_status == "CANCELLED", 1), else_=0)),
            func.sum(case((T.payment_status == "REFUNDED", T.booking_amount), else_=0)),
        ).select_from(T).where(*filters)
    ).one()
    count, revenue, supplier, commission, profit = db.execute(
        select(COUNT, REVENUE, SUPPLIER, COMMISSION, PROFIT)
        .select_from(T)
        .where(QUALIFYING, *filters)
    ).one()
    top = destination_stats(db, filters, REVENUE)
    return {
        "total_bookings": total,
        "confirmed_bookings": confirmed or 0,
        "cancelled_bookings": cancelled or 0,
        "total_revenue": money(revenue),
        "supplier_cost": money(supplier),
        "agent_commission": money(commission),
        "gross_profit": money(profit),
        "refunded_amount": money(refunded),
        "top_destination": top[0]["destination"] if top else None,
        "average_booking_value": average(revenue, count),
    }


def monthly(db: Session, filters: list) -> list[dict]:
    year = extract("year", T.booking_date)
    month = extract("month", T.booking_date)
    query = (
        select(year, month, COUNT, REVENUE, PROFIT)
        .where(QUALIFYING, *filters)
        .group_by(year, month)
        .order_by(year, month)
    )
    return [
        {"month": f"{y}-{m:02d}", "bookings": c, "revenue": money(r), "profit": money(p)}
        for y, m, c, r, p in db.execute(query)
    ]


def destinations(db: Session, filters: list) -> dict:
    return {
        "top_by_revenue": destination_stats(db, filters, REVENUE),
        "top_by_bookings": destination_stats(db, filters, COUNT),
        "most_profitable": destination_stats(db, filters, PROFIT),
    }


def agents(db: Session, filters: list) -> list[dict]:
    query = (
        select(func.min(T.agent_name), COUNT, REVENUE, COMMISSION)
        .where(QUALIFYING, *filters)
        .group_by(func.lower(T.agent_name))
        .order_by(REVENUE.desc(), func.lower(T.agent_name))
    )
    return [
        {
            "agent_name": name,
            "bookings": count,
            "revenue": money(rev),
            "commission": money(comm),
            "average_booking_value": average(rev, count),
        }
        for name, count, rev, comm in db.execute(query)
    ]