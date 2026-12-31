from typing import Literal
from pydantic import BaseModel, Field


class SaveLeadDetailsInput(BaseModel):
    lead_id: int
    customer_intent: str | None = Field(default=None, max_length=64)
    configuration: str | None = Field(default=None, max_length=32)
    budget: str | None = Field(default=None, max_length=64)
    purchase_timeline: str | None = Field(default=None, max_length=64)
    site_visit_interest: bool | None = None
    objections: list[str] = Field(default_factory=list)


class RequestCallbackInput(BaseModel):
    lead_id: int
    preferred_callback_time: str = Field(min_length=2, max_length=128)
    reason: str = Field(min_length=2, max_length=256)
    customer_request: str | None = Field(default=None, max_length=500)


class BookSiteVisitInput(BaseModel):
    lead_id: int
    preferred_date: str = Field(min_length=4, max_length=32)
    preferred_time: str = Field(min_length=2, max_length=32)
    customer_name: str = Field(min_length=2, max_length=160)


class UpdateCallOutcomeInput(BaseModel):
    lead_id: int
    outcome: Literal[
        "INTERESTED",
        "NOT_INTERESTED",
        "CALLBACK_REQUESTED",
        "SITE_VISIT_REQUESTED",
        "SITE_VISIT_BOOKED",
        "UNREACHABLE",
    ]
    opt_out: bool = False
    notes: str | None = Field(default=None, max_length=500)


class RequestHumanAssistanceInput(BaseModel):
    lead_id: int
    reason: str = Field(min_length=2, max_length=256)
    customer_question: str | None = Field(default=None, max_length=500)


class ToolResult(BaseModel):
    success: bool
    tool: str
    message: str
    data: dict = Field(default_factory=dict)
