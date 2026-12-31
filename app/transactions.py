from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import config
from app.auth import current_user
from app.csv_import import import_csv
from app.database import get_db
from app.models import Transaction
from app.schemas import (
    BookingStatus,
    ImportResult,
    PaymentStatus,
    TransactionIn,
    TransactionOut,
)

router = APIRouter(
    prefix="/api/v1/transactions",
    tags=["transactions"],
    dependencies=[Depends(current_user)],  # every route here needs login
)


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


@router.post("", response_model=TransactionOut, status_code=201)
def create_transaction(data: TransactionIn, db: Session = Depends(get_db)):
    item = Transaction(**data.model_dump())
    db.add(item)
    return save(item, db)


@router.get("", response_model=list[TransactionOut])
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


@router.post("/import", response_model=ImportResult)
def import_transactions(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(400, "Please upload a .csv file")
    content = file.file.read(config.MAX_CSV_BYTES + 1)  # never read more than needed
    if len(content) > config.MAX_CSV_BYTES:
        raise HTTPException(413, f"File too large. Limit is {config.MAX_CSV_MB} MB")
    try:
        return import_csv(content, db)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@router.get("/{transaction_id}", response_model=TransactionOut)
def get_transaction(transaction_id: str, db: Session = Depends(get_db)):
    return find_or_404(transaction_id, db)


@router.put("/{transaction_id}", response_model=TransactionOut)
def update_transaction(transaction_id: str, data: TransactionIn, db: Session = Depends(get_db)):
    item = find_or_404(transaction_id, db)
    for key, value in data.model_dump().items():
        setattr(item, key, value)
    return save(item, db)