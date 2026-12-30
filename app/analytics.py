from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import analytics_service as service
from app.auth import current_user
from app.database import get_db
from app.schemas import AgentStats, Dashboard, DestinationReport, MonthSummary

router = APIRouter(
    prefix="/api/v1/analytics",
    tags=["analytics"],
    dependencies=[Depends(current_user)],
)


def date_range(date_from: date | None = None, date_to: date | None = None) -> list:
    if date_from and date_to and date_from > date_to:
        raise HTTPException(400, "date_from must not be after date_to")
    return service.date_filters(date_from, date_to)


@router.get("/dashboard", response_model=Dashboard)
def dashboard(filters: list = Depends(date_range), db: Session = Depends(get_db)):
    return service.dashboard(db, filters)


@router.get("/monthly", response_model=list[MonthSummary])
def monthly(filters: list = Depends(date_range), db: Session = Depends(get_db)):
    return service.monthly(db, filters)


@router.get("/destinations", response_model=DestinationReport)
def destinations(filters: list = Depends(date_range), db: Session = Depends(get_db)):
    return service.destinations(db, filters)


@router.get("/agents", response_model=list[AgentStats])
def agents(filters: list = Depends(date_range), db: Session = Depends(get_db)):
    return service.agents(db, filters)