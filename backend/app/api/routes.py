from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas import KnowledgeChatRequest, TripCreate, TripReview, TripSummary
from app.core.config import settings
from app.core.logging import get_logger
from app.database import get_db
from app.knowledge.chat_graph import knowledge_graph
from app.knowledge.rag import source_status
from app.models.trip import Trip
from app.services.llm_service import llm_service
from app.services.workflow_service import create_and_start_trip, get_status, get_trip_results, review_trip
from langchain_core.messages import AIMessage, HumanMessage

router = APIRouter()
logger = get_logger(__name__)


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
    return get_status(trip_id, db)


@router.get("/trips/{trip_id}/results")
def trip_results(trip_id: UUID, db: Session = Depends(get_db)):
    if not db.get(Trip, trip_id):
        raise HTTPException(404, "Trip not found")
    return get_trip_results(db, trip_id)


@router.post("/trips/{trip_id}/review")
async def submit_trip_review(trip_id: UUID, payload: TripReview, db: Session = Depends(get_db)):
    return await review_trip(db, trip_id, payload.decision, payload.feedback)


@router.get("/knowledge/status")
def knowledge_status():
    return {
        **source_status(),
        "llm_provider": settings.llm_provider,
        "llm_enabled": llm_service.enabled,
    }


@router.post("/knowledge/chat")
async def knowledge_chat(payload: KnowledgeChatRequest):
    try:
        result = await knowledge_graph.ainvoke(
            {"messages": [HumanMessage(content=payload.question)]},
            {"configurable": {"thread_id": str(payload.thread_id)}},
        )
    except Exception as exc:
        logger.exception("Knowledge assistant failed for thread %s", payload.thread_id)
        raise HTTPException(503, f"Knowledge assistant unavailable: {exc}") from exc

    answer = result.get("answer")
    if not answer:
        messages = result.get("messages", [])
        answer = next(
            (str(message.content) for message in reversed(messages) if isinstance(message, AIMessage)),
            None,
        )
    if not answer:
        raise HTTPException(500, "Knowledge assistant returned no answer")
    return {
        "thread_id": payload.thread_id,
        "answer": answer,
        "sources": result.get("sources", []),
        "tool_usage": result.get("tool_usage", []),
        "calculation": result.get("calculation"),
        "model_provider": settings.llm_provider if llm_service.enabled else "extractive",
    }
