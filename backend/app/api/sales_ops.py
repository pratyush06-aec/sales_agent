"""Protected ticket, lead listing, approval queue, appointment & dashboard metrics APIs."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import AuthenticatedUser, get_current_sales_user
from app.core.database import get_db
from app.models.appointment import Appointment
from app.models.lead import Lead
from app.models.ticket import Ticket
from app.services.lead_service import record_event

router = APIRouter(prefix="/api", tags=["sales-ops"])


class TicketPatchRequest(BaseModel):
    assigned_to: str | None = Field(default=None, max_length=255)
    ticket_status: str | None = Field(default=None, max_length=40)
    next_action: str | None = Field(default=None, max_length=128)


def _serialize_ticket(t: Ticket) -> dict:
    lead = t.lead
    latest_approval = lead.approvals[-1] if lead.approvals else None
    latest_call = lead.calls[-1] if lead.calls else None
    return {
        "ticket_ref": t.ticket_ref,
        "lead_id": lead.id,
        "lead_ref": lead.lead_ref,
        "customer_name": lead.user.name,
        "customer_phone": lead.user.phone,
        "source": lead.source,
        "lead_status": lead.lead_status,
        "approval_decision": latest_approval.decision if latest_approval else "PENDING",
        "approved_by": latest_approval.approved_by_email if latest_approval else None,
        "approved_at": latest_approval.decided_at if latest_approval else None,
        "call_status": latest_call.call_status if latest_call else None,
        "call_duration": latest_call.duration if latest_call else None,
        "transcript": latest_call.transcript if latest_call else None,
        "recording_url": latest_call.recording_url if latest_call else None,
        "intent": t.intent,
        "lead_score": t.lead_score,
        "lead_category": t.lead_category,
        "configuration": t.configuration,
        "purpose": lead.purpose,
        "budget": t.budget,
        "preferred_visit_date": lead.preferred_visit_date,
        "enquiry_notes": lead.notes,
        "purchase_timeline": t.purchase_timeline,
        "site_visit_interest": t.site_visit_interest,
        "objections": t.objections or [],
        "summary": t.summary,
        "next_action": t.next_action,
        "assigned_to": t.assigned_to,
        "ticket_status": t.ticket_status,
        "created_at": t.created_at,
        "updated_at": t.updated_at,
    }


@router.get("/tickets")
def list_tickets(
    category: str | None = Query(default=None),
    ticket_status: str | None = Query(default=None),
    q: str | None = Query(default=None),
    _: AuthenticatedUser = Depends(get_current_sales_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(Ticket).order_by(Ticket.updated_at.desc())).all()
    items = []
    term = q.strip().lower() if q else None
    for t in rows:
        if category and (t.lead_category or "").upper() != category.upper():
            continue
        if ticket_status and t.ticket_status.upper() != ticket_status.upper():
            continue
        if term and term not in t.lead.user.name.lower() and term not in t.lead.lead_ref.lower() and term not in t.ticket_ref.lower():
            continue
        items.append(_serialize_ticket(t))
    return {"items": items, "count": len(items)}


@router.get("/tickets/{ticket_ref}")
def get_ticket(
    ticket_ref: str,
    _: AuthenticatedUser = Depends(get_current_sales_user),
    db: Session = Depends(get_db),
):
    t = db.scalar(select(Ticket).where(Ticket.ticket_ref == ticket_ref.upper()))
    if not t:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ticket not found.")
    return _serialize_ticket(t)


@router.patch("/tickets/{ticket_ref}")
def patch_ticket(
    ticket_ref: str,
    payload: TicketPatchRequest,
    user: AuthenticatedUser = Depends(get_current_sales_user),
    db: Session = Depends(get_db),
):
    t = db.scalar(select(Ticket).where(Ticket.ticket_ref == ticket_ref.upper()))
    if not t:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ticket not found.")
    if payload.assigned_to is not None:
        t.assigned_to = payload.assigned_to
    if payload.ticket_status is not None:
        t.ticket_status = payload.ticket_status
    if payload.next_action is not None:
        t.next_action = payload.next_action
    record_event(db, "ticket.updated", lead_id=t.lead_id, payload={"by": user.email, **payload.model_dump(exclude_none=True)})
    db.commit()
    db.refresh(t)
    return _serialize_ticket(t)


@router.get("/approvals")
def list_pending_approvals(
    _: AuthenticatedUser = Depends(get_current_sales_user),
    db: Session = Depends(get_db),
):
    leads = db.scalars(select(Lead).where(Lead.lead_status == "PENDING_APPROVAL").order_by(Lead.created_at.asc())).all()
    return {
        "items": [
            {
                "id": l.id,
                "lead_ref": l.lead_ref,
                "ticket_ref": l.ticket.ticket_ref if l.ticket else None,
                "customer_name": l.user.name,
                "customer_phone": l.user.phone,
                "preferred_bhk": l.preferred_bhk,
                "purpose": l.purpose,
                "budget": l.budget,
                "source": l.source,
                "created_at": l.created_at,
            }
            for l in leads
        ],
        "count": len(leads),
    }


@router.get("/leads")
def list_leads(
    lead_status: str | None = Query(default=None),
    source: str | None = Query(default=None),
    q: str | None = Query(default=None),
    _: AuthenticatedUser = Depends(get_current_sales_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(Lead).order_by(Lead.created_at.desc())).all()
    term = q.strip().lower() if q else None
    items = []
    for l in rows:
        if lead_status and l.lead_status.upper() != lead_status.upper():
            continue
        if source and l.source.upper() != source.upper():
            continue
        if term and term not in l.user.name.lower() and term not in l.lead_ref.lower():
            continue
        items.append({
            "id": l.id,
            "lead_ref": l.lead_ref,
            "customer_name": l.user.name,
            "customer_phone": l.user.phone,
            "source": l.source,
            "preferred_bhk": l.preferred_bhk,
            "lead_status": l.lead_status,
            "opted_out": l.opted_out,
            "ticket_ref": l.ticket.ticket_ref if l.ticket else None,
            "lead_category": l.ticket.lead_category if l.ticket else None,
            "lead_score": l.ticket.lead_score if l.ticket else None,
            "created_at": l.created_at,
        })
    return {"items": items, "count": len(items)}


@router.get("/appointments")
def list_appointments(
    _: AuthenticatedUser = Depends(get_current_sales_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(Appointment).order_by(Appointment.created_at.desc())).all()
    return {
        "items": [
            {
                "id": a.id,
                "lead_ref": a.lead.lead_ref,
                "customer_name": a.lead.user.name,
                "customer_phone": a.lead.user.phone,
                "preferred_date": a.preferred_date,
                "preferred_time": a.preferred_time,
                "appointment_status": a.appointment_status,
                "confirmation_reference": a.confirmation_reference,
                "created_at": a.created_at,
            }
            for a in rows
        ],
        "count": len(rows),
    }


@router.get("/dashboard/metrics")
def get_dashboard_metrics(
    _: AuthenticatedUser = Depends(get_current_sales_user),
    db: Session = Depends(get_db),
):
    leads = db.scalars(select(Lead)).all()
    tickets = db.scalars(select(Ticket)).all()
    appts = db.scalars(select(Appointment)).all()
    return {
        "total_leads": len(leads),
        "pending_approvals": sum(1 for l in leads if l.lead_status == "PENDING_APPROVAL"),
        "approved_leads": sum(1 for l in leads if l.lead_status in {"APPROVED", "READY_TO_CALL"}),
        "rejected_leads": sum(1 for l in leads if l.lead_status == "REJECTED"),
        "calls_queued": sum(1 for l in leads if l.lead_status == "CALL_QUEUED"),
        "calls_completed": sum(1 for l in leads if any(c.call_status == "CALL_COMPLETED" for c in l.calls)),
        "hot_leads": sum(1 for t in tickets if t.lead_category == "HOT"),
        "warm_leads": sum(1 for t in tickets if t.lead_category == "WARM"),
        "cold_leads": sum(1 for t in tickets if t.lead_category == "COLD"),
        "site_visits_booked": sum(1 for a in appts if a.appointment_status == "CONFIRMED"),
        "pending_follow_ups": sum(1 for t in tickets if t.ticket_status in {"QUALIFIED", "CALLBACK_REQUESTED", "HUMAN_ASSISTANCE_REQUESTED", "ANALYSIS_PENDING"}),
    }
