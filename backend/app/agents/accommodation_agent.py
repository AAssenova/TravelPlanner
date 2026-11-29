from pathlib import Path

from app.services.llm_service import llm_service

PROMPT = Path(__file__).parents[1] / "prompts" / "accommodation.txt"


async def accommodation_agent(state: dict) -> dict:
    request = state["request"]
    prompt = PROMPT.read_text() + "\n\nTravel request:\n" + str(request) + "\n"
    prompt += 'Return JSON with keys: options, estimated_total, data_status'
    if llm_service.enabled:
        try:
            return await llm_service.generate_json(prompt)
        except Exception as exc:
            return _demo_result(request, str(exc))
    return _demo_result(request)


def _demo_result(request: dict, error: str | None = None) -> dict:
    nights = max(1, (request["return_date"].toordinal() - request["departure_date"].toordinal()))
    preference = request.get("accommodation_preference") or "Mid-range hotel"
    nightly = round(request["budget"] * 0.22 / max(request["travelers"], 1), 2)
    return {
        "options": [
            {
                "name": f"{preference} example near the city center",
                "estimated_nightly_price": nightly,
                "advantages": ["Convenient location", "Reduced daily transit time"],
                "disadvantages": ["AI-generated estimate", "Availability and exact amenities not verified"],
                "suitable_for": "Traveler budget and preference",
            },
            {
                "name": "Lower-cost district accommodation",
                "estimated_nightly_price": round(nightly * 0.75, 2),
                "advantages": ["Lower estimated cost", "More neighborhood character"],
                "disadvantages": ["May require additional transit", "Not a live listing"],
                "suitable_for": "Value-focused travelers",
            },
        ],
        "estimated_total": round(nightly * nights, 2),
        "nights": nights,
        "data_status": "AI-generated examples, not live availability or verified prices" if not error else f"Fallback demo: {error}",
    }
