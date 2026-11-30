from pathlib import Path

from langgraph.types import interrupt

from app.services.llm_service import llm_service

PROMPT = Path(__file__).parents[1] / "prompts" / "coordinator.txt"
REVIEW_PROMPT = Path(__file__).parents[1] / "prompts" / "trip_review.txt"


async def validation_node(state: dict) -> dict:
    request = state["request"]
    return {"validation": {
        "valid": bool(request["destination"] and request["travelers"] > 0),
        "missing_fields": [],
    }}


async def coordinator_node(state: dict) -> dict:
    return {"coordinator_status": "Routing request to four specialized agents"}


async def aggregation_node(state: dict) -> dict:
    return {"aggregation_complete": True}


async def consistency_node(state: dict) -> dict:
    required = ("destination", "accommodation", "activities", "budget")
    missing = [name for name in required if not state.get(name)]
    status = "passed" if not missing else "replanning_required"
    return {"consistency": {"status": status, "missing": missing}}


async def replanning_node(state: dict) -> dict:
    missing = state.get("consistency", {}).get("missing", [])
    return {
        name: {"data_status": "Unavailable after agent failure", "fallback": True}
        for name in missing
        if not state.get(name)
    }


async def final_node(state: dict) -> dict:
    request = state["request"]
    if llm_service.enabled:
        prompt = PROMPT.read_text() + "\n\nShared state:\n" + str(state)
        prompt += '\nReturn JSON with keys: title, summary, destination, accommodation, itinerary, restaurants, budget, tips'
        try:
            final = await llm_service.generate_json(prompt)
            final["_data_status"] = "AI-generated plan with specialist agent outputs"
            return {"final_plan": final}
        except Exception as exc:
            raise RuntimeError(f"Unable to generate the final travel plan: {exc}") from exc
    return {"final_plan": {
        "title": f"{request['destination']} Travel Plan",
        "summary": f"A personalized {request['travelers']}-traveler plan for {request['destination']}.",
        "destination": state.get("destination", {}),
        "accommodation": state.get("accommodation", {}),
        "itinerary": state.get("activities", {}),
        "restaurants": state.get("activities", {}).get("restaurants", []),
        "budget": state.get("budget", {}),
        "tips": state.get("destination", {}).get("travel_tips", []),
        "_data_status": "Demo or fallback plan; no verified live availability or prices",
    }}


async def human_review_node(state: dict) -> dict:
    decision = interrupt({
        "message": "Review this draft travel plan before it is finalized.",
        "draft": state["final_plan"],
        "choices": ["approve", "revise", "reject"],
    })
    if not isinstance(decision, dict) or decision.get("decision") not in {"approve", "revise", "reject"}:
        raise ValueError("Human review must be approve, revise, or reject")
    if decision["decision"] == "revise" and not str(decision.get("feedback", "")).strip():
        raise ValueError("Revision feedback is required")
    return {"review_decision": decision}


async def revise_plan_node(state: dict) -> dict:
    decision = state.get("review_decision", {})
    feedback = str(decision.get("feedback", "")).strip()
    if not feedback:
        raise ValueError("Revision feedback is required")

    if llm_service.enabled:
        prompt = REVIEW_PROMPT.read_text(encoding="utf-8")
        prompt += "\n\nCurrent draft:\n" + str(state["final_plan"])
        prompt += "\n\nSpecialist results:\n" + str({
            "destination": state.get("destination"),
            "accommodation": state.get("accommodation"),
            "activities": state.get("activities"),
            "budget": state.get("budget"),
        })
        prompt += "\n\nTraveler feedback:\n" + feedback
        try:
            revised = await llm_service.generate_json(prompt)
        except Exception as exc:
            raise RuntimeError(f"Unable to revise the travel plan: {exc}") from exc
        revised["_data_status"] = "AI-revised using traveler feedback; costs remain estimates"
    else:
        revised = dict(state["final_plan"])
        revised["traveler_review_feedback"] = feedback
        revised["_data_status"] = "Demo revision recorded; review feedback is visible, verify all estimates"
    return {"final_plan": revised}


async def approve_plan_node(state: dict) -> dict:
    return {"review_outcome": {"decision": "approved"}}


async def reject_plan_node(state: dict) -> dict:
    return {"review_outcome": {"decision": "rejected"}}
