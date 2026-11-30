from datetime import date
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator


class TripCreate(BaseModel):
    destination: str = Field(min_length=2, max_length=200)
    departure_date: date
    return_date: date
    travelers: int = Field(ge=1, le=50)
    budget: float = Field(gt=0)
    currency: str = Field(min_length=3, max_length=10)
    interests: list[str] = Field(default_factory=list)
    accommodation_preference: str | None = None
    travel_style: str | None = None
    dietary_preferences: str | None = None
    transportation_preferences: str | None = None
    additional_instructions: str | None = None

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.upper()

    @model_validator(mode="after")
    def validate_dates(self):
        if self.return_date < self.departure_date:
            raise ValueError("return_date must be on or after departure_date")
        return self


class TripSummary(BaseModel):
    id: UUID
    destination: str
    departure_date: date
    return_date: date
    travelers: int
    budget: float
    currency: str
    status: str
    created_at: Any

    model_config = {"from_attributes": True}


class AgentResultResponse(BaseModel):
    agent_name: str
    result_data: dict
    execution_status: str


class TripStatus(BaseModel):
    trip_id: UUID
    status: str
    agents: dict[str, str]
    error: str | None = None


class TripResults(BaseModel):
    trip: TripSummary
    final_plan: dict | None
    agent_results: list[AgentResultResponse]
    review_status: str | None = None


class TripReview(BaseModel):
    decision: Literal["approve", "revise", "reject"]
    feedback: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def require_revision_feedback(self):
        if self.decision == "revise" and not (self.feedback or "").strip():
            raise ValueError("feedback is required when decision is revise")
        return self


class KnowledgeChatRequest(BaseModel):
    thread_id: UUID
    question: str = Field(min_length=2, max_length=4000)


class KnowledgeChatResponse(BaseModel):
    thread_id: UUID
    answer: str
    sources: list[dict]
    tool_usage: list[str]
    calculation: str | None
    model_provider: str
