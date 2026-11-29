from pathlib import Path

from app.services.llm_service import llm_service

PROMPT = Path(__file__).parents[1] / "prompts" / "budget.txt"


async def budget_agent(state: dict) -> dict:
    request = state["request"]
    prompt = PROMPT.read_text() + "\n\nTravel request:\n" + str(request)
    prompt += "\nSpecialist outputs:\n" + str({
        "accommodation": state.get("accommodation"),
        "activities": state.get("activities"),
        "destination": state.get("destination"),
    }) + "\n"
    prompt += 'Return JSON with keys: accommodation, transportation, food, activities, other, total_estimated, budget_status, expensive_parts, optimization_suggestions, data_status'
    if llm_service.enabled:
        try:
            return await llm_service.generate_json(prompt)
        except Exception as exc:
            return _demo_result(request, state, str(exc))
    return _demo_result(request, state)


def _demo_result(request: dict, state: dict, error: str | None = None) -> dict:
    travelers = request["travelers"]
    budget = request["budget"]
    accommodation = state.get("accommodation", {}).get("estimated_total", budget * 0.40)
    activity_days = len(state.get("activities", {}).get("days", []))
    transportation = round(budget * 0.12, 2)
    food = round(35 * travelers * max(activity_days, 1), 2)
    activities = round(55 * travelers * max(activity_days, 1), 2)
    other = round(budget * 0.05, 2)
    total = round(accommodation + transportation + food + activities + other, 2)
    return {
        "accommodation": round(accommodation, 2),
        "transportation": transportation,
        "food": food,
        "activities": activities,
        "other": other,
        "total_estimated": total,
        "budget_status": "within_budget" if total <= budget else "over_budget",
        "expensive_parts": sorted([
            {"category": "accommodation", "estimated_cost": round(accommodation, 2)},
            {"category": "activities", "estimated_cost": activities},
            {"category": "food", "estimated_cost": food},
        ], key=lambda item: item["estimated_cost"], reverse=True)[:2],
        "optimization_suggestions": [
            "Choose a lower-cost accommodation option.",
            "Use walking and public transportation for short central journeys.",
            "Replace one paid attraction with a free self-guided visit.",
        ],
        "data_status": "All values are estimates, not verified prices" if not error else f"Fallback demo: {error}",
    }
