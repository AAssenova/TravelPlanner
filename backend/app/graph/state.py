from typing import TypedDict, Any


class TravelState(TypedDict, total=False):
    request: dict
    trip_id: str
    validation: dict
    coordinator_status: str
    destination: dict
    accommodation: dict
    activities: dict
    budget: dict
    aggregation_complete: bool
    consistency: dict
    final_plan: dict
    review_decision: dict
    review_outcome: dict
