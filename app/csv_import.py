import csv
import io

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Transaction
from app.schemas import ImportResult, RowError, TransactionIn

REQUIRED = list(TransactionIn.model_fields)


def import_csv(content: bytes, db: Session) -> ImportResult:
    """Save good rows, report bad rows. Raises ValueError if the whole file is bad."""
    try:
        text = content.decode("utf-8-sig")  # utf-8-sig handles Excel files
    except UnicodeDecodeError:
        raise ValueError("File must be UTF-8 encoded")

    reader = csv.DictReader(io.StringIO(text))
    headers = [h.strip() for h in (reader.fieldnames or [])]
    missing = [name for name in REQUIRED if name not in headers]
    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}")
    reader.fieldnames = headers

    errors: list[RowError] = []
    seen: set[str] = set()
    total = imported = 0

    for row_number, row in enumerate(reader, start=2):  # row 1 is the header
        total += 1
        try:
            data = TransactionIn(**{name: row[name] for name in REQUIRED})
        except ValidationError as exc:
            message = "; ".join(f"{e['loc'][0]}: {e['msg']}" for e in exc.errors())
            errors.append(RowError(row=row_number, error=message))
            continue

        ref = data.booking_reference
        exists = db.scalar(select(Transaction).where(Transaction.booking_reference == ref))
        if ref in seen or exists:
            errors.append(RowError(row=row_number, error=f"Duplicate booking_reference: {ref}"))
            continue

        seen.add(ref)
        db.add(Transaction(**data.model_dump(mode="python")))
        imported += 1

    db.commit()
    return ImportResult(total_rows=total, imported=imported, failed=len(errors), errors=errors)