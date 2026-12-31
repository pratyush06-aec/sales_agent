from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import AuthenticatedUser, get_current_sales_user
from app.core.database import get_db
from app.core.property_config import PROPERTY_FACTS
from app.models.lead import Lead
from app.schemas.lead import (
    InternalLeadResponse,
    LeadCreateRequest,
    PublicLeadCreateResponse,
    PublicLeadStatusResponse,
)
from app.services.lead_service import create_lead_with_ticket

router = APIRouter(prefix="/api/leads", tags=["leads"])


@router.post("", response_model=PublicLeadCreateResponse, status_code=status.HTTP_201_CREATED)
def submit_lead(payload: LeadCreateRequest, db: Session = Depends(get_db)):
    """Public customer enquiry endpoint. Always saves as PENDING_APPROVAL + 1 initial ticket."""
    lead, is_duplicate = create_lead_with_ticket(db, payload)
    message = (
        "We already have your recent enquiry on file. Our team will reach out shortly."
        if is_duplicate
        else "Thank you for your enquiry about Mahima Palm Springs. Our team has received your request."
    )
    return PublicLeadCreateResponse(
        lead_ref=lead.lead_ref,
        ticket_ref=lead.ticket.ticket_ref if lead.ticket else "",
        status="SUBMITTED",
        message=message,
        submitted_at=lead.created_at,
        duplicate=is_duplicate,
    )


@router.get("/{lead_ref}/status", response_model=PublicLeadStatusResponse)
def get_public_lead_status(
    lead_ref: str,
    phone_last4: str | None = Query(default=None, min_length=4, max_length=4),
    db: Session = Depends(get_db),
):
    """Customer-safe status lookup; zero internal scores, categories, notes, or approvals."""
    lead = db.scalar(select(Lead).where(Lead.lead_ref == lead_ref.upper()))
    if lead is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enquiry not found.")
    if phone_last4 is not None and not lead.user.phone.endswith(phone_last4):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enquiry not found.")

    status_map = {
        "PENDING_APPROVAL": "Somebody would be contacting you soon.",
        "APPROVED": "Somebody would be contacting you soon.",
        "READY_TO_CALL": "Somebody would be contacting you soon.",
        "CALL_QUEUED": "Call scheduled — somebody would be contacting you soon.",
        "CALL_IN_PROGRESS": "Call in progress",
        "CALL_COMPLETED": "Conversation completed",
        "QUALIFIED": "Follow-up scheduled",
        "SITE_VISIT_BOOKED": "Site visit requested",
        "CALLBACK_REQUESTED": "Callback requested",
        "REJECTED": "Closed",
        "NOT_INTERESTED": "Closed per preference",
        "CLOSED": "Completed",
    }
    return PublicLeadStatusResponse(
        lead_ref=lead.lead_ref,
        property_name=PROPERTY_FACTS["project_name"],
        preferred_bhk=lead.preferred_bhk,
        purpose=lead.purpose,
        budget=lead.budget,
        preferred_visit_date=lead.preferred_visit_date,
        enquiry_notes=lead.notes,
        status_label=status_map.get(lead.lead_status, "Somebody would be contacting you soon."),
        submitted_at=lead.created_at,
        has_communication_summary=bool(lead.ticket and lead.ticket.summary),
    )


@router.get("/{lead_id}", response_model=InternalLeadResponse)
def get_internal_lead(
    lead_id: int,
    _: AuthenticatedUser = Depends(get_current_sales_user),
    db: Session = Depends(get_db),
):
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found.")
    return InternalLeadResponse(
        id=lead.id,
        lead_ref=lead.lead_ref,
        customer_name=lead.user.name,
        customer_phone=lead.user.phone,
        customer_email=lead.user.email,
        source=lead.source,
        preferred_bhk=lead.preferred_bhk,
        purpose=lead.purpose,
        budget=lead.budget,
        preferred_visit_date=lead.preferred_visit_date,
        notes=lead.notes,
        lead_status=lead.lead_status,
        consent_status=lead.consent_status,
        opted_out=lead.opted_out,
        ticket_ref=lead.ticket.ticket_ref if lead.ticket else None,
        created_at=lead.created_at,
        updated_at=lead.updated_at,
    )
