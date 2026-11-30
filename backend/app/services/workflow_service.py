import asyncio
from uuid import UUID

from fastapi import HTTPException
from langgraph.types import Command
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.graph.workflow import workflow
from app.models.trip import AgentResult, Itinerary, Trip


AGENT_NAMES = {
    "Destination Research Agent": "destination",
    "Accommodation Agent": "accommodation",
    "Activities and Itinerary Agent": "activities",
    "Budget Optimization Agent": "budget",
    "Travel Coordinator Agent": "coordinator",
}

workflow_status: dict[str, dict] = {}


def _review_checkpoint_pending(thread_id: str) -> bool:
    checkpoint = workflow.get_state({"configurable": {"thread_id": thread_id}})
    return "human_review" in checkpoint.next


def create_and_start_trip(db: Session, payload) -> Trip:
    trip = Trip(
        destination=payload.destination,
        departure_date=payload.departure_date,
        return_date=payload.return_date,
        travelers=payload.travelers,
        budget=payload.budget,
        currency=payload.currency,
        interests=payload.interests,
        accommodation_preference=payload.accommodation_preference,
        travel_style=payload.travel_style,
        dietary_preferences=payload.dietary_preferences,
        transportation_preferences=payload.transportation_preferences,
        additional_instructions=payload.additional_instructions,
        status="queued",
    )
    db.add(trip)
    db.commit()
    db.refresh(trip)

    trip_id = str(trip.id)
    workflow_status[trip_id] = {
        "trip_id": trip.id,
        "status": "queued",
        "agents": {
            "Destination Research Agent": "Waiting",
            "Accommodation Agent": "Waiting",
            "Activities and Itinerary Agent": "Waiting",
            "Budget Optimization Agent": "Waiting",
            "Travel Coordinator Agent": "Running",
        },
        "error": None,
    }
    asyncio.create_task(run_workflow(trip_id))
    return trip


async def run_workflow(trip_id: str) -> None:
    db = SessionLocal()
    try:
        trip = db.get(Trip, UUID(trip_id))
        if not trip:
            return
        trip.status = "planning"
        db.commit()
        status = workflow_status[trip_id]
        status["status"] = "planning"

        request = {
            "destination": trip.destination,
            "departure_date": trip.departure_date,
            "return_date": trip.return_date,
            "travelers": trip.travelers,
            "budget": trip.budget,
            "currency": trip.currency,
            "interests": trip.interests or [],
            "accommodation_preference": trip.accommodation_preference,
            "travel_style": trip.travel_style,
            "dietary_preferences": trip.dietary_preferences,
            "transportation_preferences": trip.transportation_preferences,
            "additional_instructions": trip.additional_instructions,
        }
        state = {"request": request, "trip_id": trip_id}

        status["agents"]["Destination Research Agent"] = "Running"
        status["agents"]["Accommodation Agent"] = "Running"
        status["agents"]["Activities and Itinerary Agent"] = "Running"
        result = await workflow.ainvoke(state, {"configurable": {"thread_id": trip_id}})

        _persist_agent_results(db, trip, result)
        if _review_checkpoint_pending(trip_id):
            _save_itinerary(db, trip, result, "pending")
            trip.status = "awaiting_review"
            status["status"] = "awaiting_review"
            status["agents"]["Destination Research Agent"] = "Completed"
            status["agents"]["Accommodation Agent"] = "Completed"
            status["agents"]["Activities and Itinerary Agent"] = "Completed"
            status["agents"]["Budget Optimization Agent"] = "Completed"
            status["agents"]["Travel Coordinator Agent"] = "Awaiting review"
            db.commit()
            return

        raise RuntimeError("Travel workflow ended without pausing for human review")
    except Exception as exc:
        db.rollback()
        trip = db.get(Trip, UUID(trip_id))
        if trip:
            trip.status = "failed"
            db.commit()
        if trip_id in workflow_status:
            workflow_status[trip_id]["status"] = "failed"
            workflow_status[trip_id]["error"] = str(exc)
            for name, value in workflow_status[trip_id]["agents"].items():
                if value == "Running":
                    workflow_status[trip_id]["agents"][name] = "Failed"
    finally:
        db.close()


def _persist_agent_results(
    db: Session,
    trip: Trip,
    result: dict,
    coordinator_status: str = "Awaiting review",
) -> None:
    db.query(AgentResult).filter(AgentResult.trip_id == trip.id).delete()
    for name, key in (
        ("Destination Research Agent", "destination"),
        ("Accommodation Agent", "accommodation"),
        ("Activities and Itinerary Agent", "activities"),
        ("Budget Optimization Agent", "budget"),
        ("Travel Coordinator Agent", "final_plan"),
    ):
        if result.get(key):
            db.add(AgentResult(
                trip_id=trip.id,
                agent_name=name,
                result_data=result[key],
                execution_status=coordinator_status if key == "final_plan" else "Completed",
            ))


def _save_itinerary(db: Session, trip: Trip, result: dict, review_status: str) -> Itinerary:
    itinerary = db.query(Itinerary).filter(Itinerary.trip_id == trip.id).first()
    if itinerary is None:
        itinerary = Itinerary(
            trip_id=trip.id,
            itinerary_data=result.get("final_plan", {}),
            estimated_total_cost=float(result.get("budget", {}).get("total_estimated", trip.budget)),
            currency=trip.currency,
            review_status=review_status,
        )
        db.add(itinerary)
    else:
        itinerary.itinerary_data = result.get("final_plan", {})
        itinerary.estimated_total_cost = float(result.get("budget", {}).get("total_estimated", trip.budget))
        itinerary.review_status = review_status
    return itinerary


async def review_trip(db: Session, trip_id: UUID, decision: str, feedback: str | None) -> dict:
    trip = db.get(Trip, trip_id)
    itinerary = db.query(Itinerary).filter(Itinerary.trip_id == trip_id).first()
    if not trip or not itinerary:
        raise HTTPException(404, "Trip draft not found")
    if trip.status != "awaiting_review" or itinerary.review_status != "pending":
        raise HTTPException(409, "This trip is not waiting for review")

    thread_id = str(trip_id)
    thread_config = {"configurable": {"thread_id": thread_id}}
    try:
        result = await workflow.ainvoke(
            Command(resume={"decision": decision, "feedback": feedback}),
            thread_config,
        )
    except Exception as exc:
        raise HTTPException(503, f"Could not resume trip review: {exc}") from exc

    if decision == "revise" and _review_checkpoint_pending(thread_id):
        _persist_agent_results(db, trip, result)
        _save_itinerary(db, trip, result, "pending")
        trip.status = "awaiting_review"
        _set_workflow_status(str(trip_id), "awaiting_review", "Awaiting review")
        db.commit()
        return {"trip_id": trip_id, "status": trip.status, "review_status": "pending", "draft": itinerary.itinerary_data}

    if _review_checkpoint_pending(thread_id):
        raise HTTPException(500, "Review workflow paused unexpectedly")

    itinerary.itinerary_data = result.get("final_plan", itinerary.itinerary_data)
    itinerary.review_status = "approved" if decision == "approve" else "rejected"
    trip.status = "completed" if decision == "approve" else "rejected"
    _persist_agent_results(
        db,
        trip,
        result,
        coordinator_status="Completed" if decision == "approve" else "Rejected",
    )
    db.commit()

    status_text = "completed" if decision == "approve" else "rejected"
    _set_workflow_status(str(trip_id), status_text, "Completed" if decision == "approve" else "Rejected")
    return {
        "trip_id": trip_id,
        "status": trip.status,
        "review_status": itinerary.review_status,
        "draft": itinerary.itinerary_data,
    }


def _set_workflow_status(trip_id: str, status: str, coordinator_status: str) -> None:
    if trip_id in workflow_status:
        workflow_status[trip_id]["status"] = status
        workflow_status[trip_id]["agents"]["Travel Coordinator Agent"] = coordinator_status


def get_status(trip_id: UUID, db: Session | None = None) -> dict:
    current = workflow_status.get(str(trip_id))
    if current:
        return current
    trip = db.get(Trip, trip_id) if db else None
    status = trip.status if trip else "unknown"
    coordinator = {
        "completed": "Completed",
        "awaiting_review": "Awaiting review",
        "rejected": "Rejected",
        "failed": "Failed",
    }.get(status, "Waiting")
    return {
        "trip_id": trip_id,
        "status": status,
        "agents": {
            "Destination Research Agent": "Completed" if status in {"awaiting_review", "completed", "rejected"} else "Waiting",
            "Accommodation Agent": "Completed" if status in {"awaiting_review", "completed", "rejected"} else "Waiting",
            "Activities and Itinerary Agent": "Completed" if status in {"awaiting_review", "completed", "rejected"} else "Waiting",
            "Budget Optimization Agent": "Completed" if status in {"awaiting_review", "completed", "rejected"} else "Waiting",
            "Travel Coordinator Agent": coordinator,
        },
        "error": None,
    }


def get_trip_results(db: Session, trip_id: UUID) -> dict:
    trip = db.get(Trip, trip_id)
    final = db.query(Itinerary).filter(Itinerary.trip_id == trip_id).first()
    results = db.query(AgentResult).filter(AgentResult.trip_id == trip_id).all()
    return {
        "trip": trip,
        "final_plan": final.itinerary_data if final else None,
        "review_status": final.review_status if final else None,
        "agent_results": [
            {
                "agent_name": item.agent_name,
                "result_data": item.result_data,
                "execution_status": item.execution_status,
            }
            for item in results
        ],
    }
