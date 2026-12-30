from datetime import date

from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import current_user
from app.auth import router as auth_router
from app.csv_import import import_csv
from app.database import Base, engine, get_db
from app.models import Transaction
from app.schemas import (
    BookingStatus,
    ImportResult,
    PaymentStatus,
    TransactionIn,
    TransactionOut,
)

Base.metadata.create_all(bind=engine)  # creates the tables if not there

app = FastAPI(title="Travel Agency Analytics API")
PREFIX = "/api/v1/transactions"
LOGIN = [Depends(current_user)]  # put on a route to require login
app.include_router(auth_router)


def find_or_404(transaction_id: str, db: Session) -> Transaction:
    item = db.get(Transaction, transaction_id)
    if item is None:
        raise HTTPException(404, "Transaction not found")
    return item


def save(item: Transaction, db: Session) -> Transaction:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "booking_reference already exists")
    db.refresh(item)
    return item


@app.post(PREFIX, response_model=TransactionOut, status_code=201, dependencies=LOGIN)
def create_transaction(data: TransactionIn, db: Session = Depends(get_db)):
    item = Transaction(**data.model_dump())
    db.add(item)
    return save(item, db)


@app.get(PREFIX, response_model=list[TransactionOut], dependencies=LOGIN)
def list_transactions(
    destination: str | None = None,
    payment_status: PaymentStatus | None = None,
    booking_status: BookingStatus | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = select(Transaction)
    if destination:
        query = query.where(func.lower(Transaction.destination) == destination.lower())
    if payment_status:
        query = query.where(Transaction.payment_status == payment_status.value)
    if booking_status:
        query = query.where(Transaction.booking_status == booking_status.value)
    if date_from:
        query = query.where(Transaction.booking_date >= date_from)
    if date_to:
        query = query.where(Transaction.booking_date <= date_to)
    query = query.order_by(Transaction.booking_date.desc(), Transaction.transaction_id)
    return db.scalars(query.offset(skip).limit(limit)).all()


@app.post(f"{PREFIX}/import", response_model=ImportResult, dependencies=LOGIN)
def import_transactions(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(400, "Please upload a .csv file")
    try:
        return import_csv(file.file.read(), db)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@app.get(f"{PREFIX}/{{transaction_id}}", response_model=TransactionOut, dependencies=LOGIN)
def get_transaction(transaction_id: str, db: Session = Depends(get_db)):
    return find_or_404(transaction_id, db)


@app.put(f"{PREFIX}/{{transaction_id}}", response_model=TransactionOut, dependencies=LOGIN)
def update_transaction(transaction_id: str, data: TransactionIn, db: Session = Depends(get_db)):
    item = find_or_404(transaction_id, db)
    for key, value in data.model_dump().items():
        setattr(item, key, value)
    return save(item, db)