from datetime import date
import pytest

from app.agents.budget_agent import _demo_result
from app.agents.destination_agent import _demo_result as destination_demo
from app.agents.activities_agent import _demo_result as activities_demo
from app.graph.workflow import workflow


def trip_request():
    return {
        "destination": "Rome",
        "departure_date": date(2026, 12, 10),
        "return_date": date(2026, 12, 14),
        "travelers": 2,
        "budget": 600,
        "currency": "EUR",
        "interests": ["History", "Food"],
    }


def test_destination_demo():
    result = destination_demo(trip_request())
    assert "Rome" in result["overview"]
    assert result["attractions"]


def test_activity_and_budget_calculation():
    request = trip_request()
    activities = activities_demo(request)
    state = {"request": request, "activities": activities}
    budget = _demo_result(request, state)
    assert len(activities["days"]) >= 4
    assert budget["total_estimated"] > 0
    assert "budget_status" in budget


@pytest.mark.asyncio
async def test_complete_langgraph_workflow():
    state = {"request": trip_request(), "trip_id": "test-trip"}
    result = await workflow.ainvoke(state, {"configurable": {"thread_id": "test-trip"}})
    assert result["final_plan"]
    assert result["destination"]
    assert result["accommodation"]
    assert result["activities"]
    assert result["budget"]
