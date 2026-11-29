import asyncio
from datetime import datetime
from uuid import UUID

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

        status["agents"]["Destination Research Agent"] = "Completed"
        status["agents"]["Accommodation Agent"] = "Completed"
        status["agents"]["Activities and Itinerary Agent"] = "Completed"
        status["agents"]["Budget Optimization Agent"] = "Completed"

        db.query(AgentResult).filter(AgentResult.trip_id == trip.id).delete()
        for name, key in (
            ("Destination Research Agent", "destination"),
            ("Accommodation Agent", "accommodation"),
            ("Activities and Itinerary Agent", "activities"),
            ("Budget Optimization Agent", "budget"),
            ("Travel Coordinator Agent", "final_plan"),
        ):
            db.add(AgentResult(
                trip_id=trip.id,
                agent_name=name,
                result_data=result.get(key, {}),
                execution_status="Completed",
            ))

        final_plan = result.get("final_plan", {})
        db.query(Itinerary).filter(Itinerary.trip_id == trip.id).delete()
        total = result.get("budget", {}).get("total_estimated", trip.budget)
        db.add(Itinerary(
            trip_id=trip.id,
            itinerary_data=final_plan,
            estimated_total_cost=float(total),
            currency=trip.currency,
        ))
        trip.status = "completed"
        db.commit()
        status["status"] = "completed"
        status["agents"]["Travel Coordinator Agent"] = "Completed"
    except Exception as exc:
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


def get_status(trip_id: UUID) -> dict:
    return workflow_status.get(str(trip_id), {
        "trip_id": trip_id,
        "status": "unknown",
        "agents": {name: "Waiting" for name in AGENT_NAMES},
        "error": None,
    })


def get_trip_results(db: Session, trip_id: UUID) -> dict:
    trip = db.get(Trip, trip_id)
    final = db.query(Itinerary).filter(Itinerary.trip_id == trip_id).first()
    results = db.query(AgentResult).filter(AgentResult.trip_id == trip_id).all()
    return {
        "trip": trip,
        "final_plan": final.itinerary_data if final else None,
        "agent_results": [
            {
                "agent_name": item.agent_name,
                "result_data": item.result_data,
                "execution_status": item.execution_status,
            }
            for item in results
        ],
    }
