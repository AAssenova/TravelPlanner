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
    return "replanning" if state.get("consistency", {}).get("status") == "replanning_required" else "final"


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
    graph.add_node("final", final_node)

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
    graph.add_conditional_edges("validate_consistency", needs_replanning, {"replanning": "replanning", "final": "final"})
    graph.add_edge("replanning", "final")
    graph.add_edge("final", END)
    return graph.compile(checkpointer=MemorySaver())


workflow = build_workflow()
