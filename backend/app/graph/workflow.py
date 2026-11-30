from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.memory import MemorySaver

from app.graph.state import TravelState
from app.agents.destination_agent import destination_agent
from app.agents.accommodation_agent import accommodation_agent
from app.agents.activities_agent import activities_agent
from app.agents.budget_agent import budget_agent
from app.agents.coordinator_agent import (
    validation_node,
    coordinator_node,
    aggregation_node,
    consistency_node,
    replanning_node,
    final_node,
    human_review_node,
    revise_plan_node,
    approve_plan_node,
    reject_plan_node,
)


async def destination_node(state: TravelState):
    return {"destination": await destination_agent(state)}


async def accommodation_node(state: TravelState):
    return {"accommodation": await accommodation_agent(state)}


async def activities_node(state: TravelState):
    return {"activities": await activities_agent(state)}


async def budget_node(state: TravelState):
    return {"budget": await budget_agent(state)}


def needs_replanning(state: TravelState) -> str:
    return "replanning" if state.get("consistency", {}).get("status") == "replanning_required" else "draft"


def review_route(state: TravelState) -> str:
    decision = state.get("review_decision", {}).get("decision")
    return {
        "approve": "approve",
        "revise": "revise",
        "reject": "reject",
    }.get(decision, "reject")


def build_workflow():
    graph = StateGraph(TravelState)
    graph.add_node("validate", validation_node)
    graph.add_node("coordinator", coordinator_node)
    graph.add_node("research_destination", destination_node)
    graph.add_node("recommend_accommodation", accommodation_node)
    graph.add_node("build_itinerary", activities_node)
    graph.add_node("optimize_budget", budget_node)
    graph.add_node("aggregate", aggregation_node)
    graph.add_node("validate_consistency", consistency_node)
    graph.add_node("replanning", replanning_node)
    graph.add_node("compose_draft", final_node)
    graph.add_node("human_review", human_review_node)
    graph.add_node("revise_draft", revise_plan_node)
    graph.add_node("approve_plan", approve_plan_node)
    graph.add_node("reject_plan", reject_plan_node)

    graph.add_edge(START, "validate")
    graph.add_edge("validate", "coordinator")
    graph.add_edge("coordinator", "research_destination")
    graph.add_edge("coordinator", "recommend_accommodation")
    graph.add_edge("coordinator", "build_itinerary")
    graph.add_edge("research_destination", "optimize_budget")
    graph.add_edge("recommend_accommodation", "optimize_budget")
    graph.add_edge("build_itinerary", "optimize_budget")
    graph.add_edge("optimize_budget", "aggregate")
    graph.add_edge("aggregate", "validate_consistency")
    graph.add_conditional_edges(
        "validate_consistency",
        needs_replanning,
        {"replanning": "replanning", "draft": "compose_draft"},
    )
    graph.add_edge("replanning", "compose_draft")
    graph.add_edge("compose_draft", "human_review")
    graph.add_conditional_edges(
        "human_review",
        review_route,
        {"approve": "approve_plan", "revise": "revise_draft", "reject": "reject_plan"},
    )
    graph.add_edge("revise_draft", "human_review")
    graph.add_edge("approve_plan", END)
    graph.add_edge("reject_plan", END)
    return graph.compile(checkpointer=MemorySaver())


workflow = build_workflow()
