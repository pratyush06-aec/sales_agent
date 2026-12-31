from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class StartCallRequest(BaseModel):
    lead_id: int
    idempotency_key: str | None = Field(default=None, max_length=128)


class CallResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lead_id: int
    provider: str
    provider_call_id: str
    call_status: str
    outcome: str | None
    duration: int | None
    transcript: str | None
    recording_url: str | None
    started_at: datetime
    completed_at: datetime | None


class VoiceWebhookPayload(BaseModel):
    """Normalized webhook payload from LiveKit agent worker / Twilio SIP callbacks."""

    model_config = ConfigDict(extra="allow")

    provider_call_id: str | None = None
    call_sid: str | None = None
    room_name: str | None = None
    lead_id: int | None = None
    event_id: str | None = None
    status: str | None = None
    duration: int | None = None
    transcript: str | None = None
    recording_url: str | None = None
    extracted_data: dict | None = None
    summary: str | None = None
