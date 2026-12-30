import csv
import io

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Transaction
from app.schemas import ImportResult, RowError, TransactionIn

COLUMNS = list(TransactionIn.model_fields)
REQUIRED = [n for n, f in TransactionIn.model_fields.items() if f.is_required()]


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
            # empty optional cell (agent_name) is left out, so the default is used
            values = {n: row[n] for n in COLUMNS if n in row and (n in REQUIRED or row[n])}
            data = TransactionIn(**values)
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