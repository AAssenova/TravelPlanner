from pathlib import Path

from app.services.llm_service import llm_service

PROMPT = Path(__file__).parents[1] / "prompts" / "coordinator.txt"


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
        except Exception:
            pass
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
