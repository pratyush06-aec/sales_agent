from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LeadCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    phone: str = Field(min_length=10, max_length=20)
    email: EmailStr | None = None
    preferred_bhk: str | None = Field(default=None, max_length=32)
    purpose: str | None = Field(default=None, max_length=64)
    budget: str | None = Field(default=None, max_length=64)
    preferred_visit_date: str | None = Field(default=None, max_length=64)
    notes: str | None = Field(default=None, max_length=1000)
    consent_granted: bool
    source: str = Field(default="FACEBOOK_AD", max_length=64)


class PublicLeadCreateResponse(BaseModel):
    """Customer-safe response — never exposes internal approval or scoring state."""

    lead_ref: str
    ticket_ref: str
    status: str = "SUBMITTED"
    message: str
    submitted_at: datetime
    duplicate: bool = False


class PublicLeadStatusResponse(BaseModel):
    """Customer-safe lookup response — zero internal notes, scores, or recordings."""

    lead_ref: str
    property_name: str
    preferred_bhk: str | None
    purpose: str | None = None
    budget: str | None = None
    preferred_visit_date: str | None = None
    enquiry_notes: str | None = None
    status_label: str
    submitted_at: datetime
    has_communication_summary: bool


class InternalLeadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lead_ref: str
    customer_name: str
    customer_phone: str
    customer_email: str | None
    source: str
    preferred_bhk: str | None
    purpose: str | None
    budget: str | None
    preferred_visit_date: str | None
    notes: str | None
    lead_status: str
    consent_status: str
    opted_out: bool
    ticket_ref: str | None
    created_at: datetime
    updated_at: datetime
