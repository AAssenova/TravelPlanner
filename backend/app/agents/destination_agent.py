from pathlib import Path

from app.services.llm_service import llm_service

PROMPT = Path(__file__).parents[1] / "prompts" / "destination.txt"


async def destination_agent(state: dict) -> dict:
    request = state["request"]
    prompt = PROMPT.read_text() + "\n\nTravel request:\n" + str(request) + "\n"
    prompt += 'Return JSON with keys: overview, attractions, cultural_experiences, neighborhoods, travel_tips, data_status'
    if llm_service.enabled:
        try:
            return await llm_service.generate_json(prompt)
        except Exception as exc:
            return _demo_result(request, str(exc))
    return _demo_result(request)


def _demo_result(request: dict, error: str | None = None) -> dict:
    destination = request["destination"]
    interests = ", ".join(request.get("interests", [])) or "general sightseeing"
    return {
        "overview": f"{destination} is presented here in demo mode. It is a destination overview tailored to {interests}; verify current details before booking.",
        "attractions": [
            {"name": "Historic city center", "description": "A flexible starting point for landmarks, museums, and local streets.", "category": "Landmark"},
            {"name": "Popular viewpoint", "description": "A central viewpoint for an orientation walk.", "category": "Viewpoint"},
        ],
        "cultural_experiences": ["Local market visit", "Neighborhood walking tour", "Regional cuisine tasting"],
        "neighborhoods": ["Central district", "Historic quarter", "Food and arts district"],
        "travel_tips": [
            "Confirm opening hours and ticket requirements before departure.",
            "Use public transport or walking for short central journeys.",
            "Keep a flexible reservation window.",
        ],
        "data_status": "AI-generated demo estimate" if not error else f"Fallback demo: {error}",
    }
