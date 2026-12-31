from datetime import datetime
from pydantic import BaseModel, Field


class ApprovalDecisionRequest(BaseModel):
    notes: str | None = Field(default=None, max_length=1000)


class ApprovalResponse(BaseModel):
    id: int
    lead_id: int
    lead_ref: str
    approved_by_email: str
    decision: str
    notes: str | None
    lead_status: str
    decided_at: datetime
