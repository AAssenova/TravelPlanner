from pathlib import Path
from datetime import timedelta

from app.services.llm_service import llm_service

PROMPT = Path(__file__).parents[1] / "prompts" / "activities.txt"


async def activities_agent(state: dict) -> dict:
    request = state["request"]
    prompt = PROMPT.read_text() + "\n\nTravel request:\n" + str(request) + "\n"
    prompt += 'Return JSON with keys: days, restaurants, data_status'
    if llm_service.enabled:
        try:
            return await llm_service.generate_json(prompt)
        except Exception as exc:
            return _demo_result(request, str(exc))
    return _demo_result(request)


def _demo_result(request: dict, error: str | None = None) -> dict:
    departure = request["departure_date"]
    nights = max(1, (request["return_date"].toordinal() - departure.toordinal()))
    days = []
    for index in range(nights + 1):
        day = departure + timedelta(days=index)
        days.append({
            "day": index + 1,
            "date": day.isoformat(),
            "morning": "Historic center walk and major landmark visit",
            "afternoon": "Neighborhood exploration and a local museum or cultural site",
            "evening": "Relaxed dinner and nearby evening atmosphere",
            "estimated_activity_cost": round(max(request["budget"] * 0.05, 25), 2),
            "travel_time_note": "Allow buffer time; route times are estimates.",
        })
    return {
        "days": days,
        "restaurants": [
            {"name": "Local market stall", "style": "Casual regional food", "estimated_cost": "Budget estimate"},
            {"name": "Neighborhood family restaurant", "style": "Local cuisine", "estimated_cost": "Mid-range estimate"},
        ],
        "data_status": "AI-generated itinerary; opening hours and live routes not verified" if not error else f"Fallback demo: {error}",
    }
