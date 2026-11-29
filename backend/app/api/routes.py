from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas import TripCreate, TripSummary
from app.database import get_db
from app.models.trip import Trip
from app.services.workflow_service import create_and_start_trip, get_status, get_trip_results

router = APIRouter()


@router.get("/health")
def health():
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}


@router.post("/trips", response_model=TripSummary, status_code=202)
async def create_trip(payload: TripCreate, db: Session = Depends(get_db)):
    trip = create_and_start_trip(db, payload)
    return trip


@router.get("/trips", response_model=list[TripSummary])
def list_trips(db: Session = Depends(get_db)):
    return db.scalars(select(Trip).order_by(Trip.created_at.desc())).all()


@router.get("/trips/{trip_id}", response_model=TripSummary)
def get_trip(trip_id: UUID, db: Session = Depends(get_db)):
    trip = db.get(Trip, trip_id)
    if not trip:
        raise HTTPException(404, "Trip not found")
    return trip


@router.delete("/trips/{trip_id}", status_code=204)
def delete_trip(trip_id: UUID, db: Session = Depends(get_db)):
    trip = db.get(Trip, trip_id)
    if not trip:
        raise HTTPException(404, "Trip not found")
    db.delete(trip)
    db.commit()
    return None


@router.get("/trips/{trip_id}/status")
def trip_status(trip_id: UUID, db: Session = Depends(get_db)):
    if not db.get(Trip, trip_id):
        raise HTTPException(404, "Trip not found")
    return get_status(trip_id)


@router.get("/trips/{trip_id}/results")
def trip_results(trip_id: UUID, db: Session = Depends(get_db)):
    if not db.get(Trip, trip_id):
        raise HTTPException(404, "Trip not found")
    return get_trip_results(db, trip_id)
