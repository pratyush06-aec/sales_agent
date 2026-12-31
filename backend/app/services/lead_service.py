import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.event import Event
from app.models.lead import Lead
from app.models.user import User
from app.schemas.lead import LeadCreateRequest
from app.tickets.ticket_service import create_initial_ticket


def _normalize_phone(phone: str) -> str:
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 10:
        return f"+91{digits}"
    if digits.startswith("91") and len(digits) == 12:
        return f"+{digits}"
    return f"+{digits}" if digits else phone.strip()


def _new_lead_ref() -> str:
    return f"LD-{secrets.token_hex(4).upper()}"


def record_event(
    db: Session,
    event_type: str,
    lead_id: int | None = None,
    payload: dict | None = None,
    idempotency_key: str | None = None,
    processed_status: str = "RECORDED",
) -> Event:
    event = Event(
        lead_id=lead_id,
        event_type=event_type,
        event_payload=payload or {},
        idempotency_key=idempotency_key,
        processed_status=processed_status,
    )
    db.add(event)
    db.flush()
    return event


def create_lead_with_ticket(
    db: Session,
    payload: LeadCreateRequest,
) -> tuple[Lead, bool]:
    if not payload.consent_granted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit customer contact consent is required to submit an enquiry.",
        )

    phone = _normalize_phone(payload.phone)
    user = db.scalar(select(User).where(User.phone == phone, User.role == "CUSTOMER"))
    if user is None:
        user = User(
            name=payload.name.strip(),
            phone=phone,
            email=payload.email,
            role="CUSTOMER",
        )
        db.add(user)
        db.flush()

    # Duplicate guard: prevent accidental double-submit of identical PENDING_APPROVAL within 2 minutes
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=2)
    recent_lead = db.scalar(
        select(Lead)
        .where(
            Lead.user_id == user.id,
            Lead.created_at >= cutoff,
            Lead.lead_status == "PENDING_APPROVAL",
        )
        .order_by(Lead.created_at.desc())
    )
    if recent_lead is not None:
        create_initial_ticket(db, recent_lead)
        return recent_lead, True

    lead = Lead(
        lead_ref=_new_lead_ref(),
        user_id=user.id,
        source=payload.source or "FACEBOOK_AD",
        preferred_bhk=payload.preferred_bhk,
        purpose=payload.purpose,
        budget=payload.budget,
        preferred_visit_date=payload.preferred_visit_date,
        notes=payload.notes,
        lead_status="PENDING_APPROVAL",
        consent_status="GRANTED",
        opted_out=False,
    )
    db.add(lead)
    db.flush()

    ticket = create_initial_ticket(db, lead)
    record_event(
        db,
        event_type="lead.created",
        lead_id=lead.id,
        payload={"lead_ref": lead.lead_ref, "source": lead.source},
    )
    record_event(
        db,
        event_type="ticket.created",
        lead_id=lead.id,
        payload={"ticket_ref": ticket.ticket_ref},
    )
    db.commit()
    db.refresh(lead)
    return lead, False
