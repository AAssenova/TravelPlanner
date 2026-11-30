from datetime import date
import pytest

from app.agents.budget_agent import _demo_result
from app.agents.destination_agent import _demo_result as destination_demo
from app.agents.activities_agent import _demo_result as activities_demo
from app.services.llm_service import llm_service
from app.graph.workflow import workflow
from langgraph.types import Command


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
async def test_human_review_approval_and_revision_paths(monkeypatch):
    monkeypatch.setattr(llm_service, "enabled", False)
    state = {"request": trip_request(), "trip_id": "test-trip"}
    config = {"configurable": {"thread_id": "test-trip"}}
    draft = await workflow.ainvoke(state, config)
    assert workflow.get_state(config).next == ("human_review",)
    assert draft["final_plan"]

    revised = await workflow.ainvoke(
        Command(resume={"decision": "revise", "feedback": "Make the pace more relaxed"}),
        config,
    )
    assert workflow.get_state(config).next == ("human_review",)
    assert revised["final_plan"]["traveler_review_feedback"] == "Make the pace more relaxed"

    approved = await workflow.ainvoke(
        Command(resume={"decision": "approve"}),
        config,
    )
    assert approved["review_outcome"]["decision"] == "approved"
    assert approved["destination"]
    assert approved["accommodation"]
    assert approved["activities"]
    assert approved["budget"]


@pytest.mark.asyncio
async def test_human_review_rejection_path(monkeypatch):
    monkeypatch.setattr(llm_service, "enabled", False)
    config = {"configurable": {"thread_id": "reject-trip"}}
    await workflow.ainvoke({"request": trip_request(), "trip_id": "reject-trip"}, config)
    result = await workflow.ainvoke(
        Command(resume={"decision": "reject"}),
        config,
    )
    assert result["review_outcome"]["decision"] == "rejected"
