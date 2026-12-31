"""Validated backend tool handlers invoked by Bolna custom functions."""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.appointments.booking_service import book_site_visit_appointment
from app.models.lead import Lead
from app.schemas.tool import (
    BookSiteVisitInput,
    RequestCallbackInput,
    RequestHumanAssistanceInput,
    SaveLeadDetailsInput,
    ToolResult,
    UpdateCallOutcomeInput,
)
from app.services.lead_service import record_event
from app.tickets.ticket_service import create_initial_ticket


def _load(db: Session, lead_id: int) -> tuple[Lead, object]:
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Lead {lead_id} not found.")
    return lead, create_initial_ticket(db, lead)


def _done(db: Session, lead_id: int, tool: str, msg: str, payload: dict, data: dict, ok: bool = True) -> ToolResult:
    record_event(db, event_type=f"voice_tool.{tool}", lead_id=lead_id, payload=payload)
    db.commit()
    return ToolResult(success=ok, tool=tool, message=msg, data=data)


def handle_save_lead_details(db: Session, p: SaveLeadDetailsInput) -> ToolResult:
    lead, t = _load(db, p.lead_id)
    if p.customer_intent:
        t.intent = p.customer_intent
    if p.configuration:
        t.configuration = lead.preferred_bhk = p.configuration
    if p.budget:
        t.budget = lead.budget = p.budget
    if p.purchase_timeline:
        t.purchase_timeline = p.purchase_timeline
    if p.site_visit_interest is not None:
        t.site_visit_interest = p.site_visit_interest
    if p.objections:
        t.objections = list(dict.fromkeys([*(t.objections or []), *p.objections]))
    return _done(db, lead.id, "save_lead_details", "Lead details saved to ticket.", p.model_dump(), {"lead_id": lead.id, "ticket_ref": t.ticket_ref})


def handle_request_callback(db: Session, p: RequestCallbackInput) -> ToolResult:
    lead, t = _load(db, p.lead_id)
    t.next_action, t.ticket_status = f"Callback requested for {p.preferred_callback_time}", "CALLBACK_REQUESTED"
    return _done(db, lead.id, "request_callback", "Callback request recorded for the human sales team.", p.model_dump(), {"lead_id": lead.id, "preferred_callback_time": p.preferred_callback_time})


def handle_book_site_visit(db: Session, p: BookSiteVisitInput) -> ToolResult:
    lead, t = _load(db, p.lead_id)
    if lead.opted_out:
        return ToolResult(success=False, tool="book_site_visit", message="Customer has opted out; cannot book a site visit.", data={"lead_id": lead.id})
    ok, msg, appt = book_site_visit_appointment(db, lead.id, p.preferred_date, p.preferred_time)
    if not ok or not appt:
        return _done(db, lead.id, "book_site_visit", msg, {**p.model_dump(), "booked": False, "message": msg}, {"lead_id": lead.id, "available": False}, ok=False)
    t.site_visit_interest = True
    t.next_action = f"Site visit confirmed {appt.confirmation_reference} ({appt.preferred_date} {appt.preferred_time})"
    return _done(
        db, lead.id, "book_site_visit", msg,
        {**p.model_dump(), "booked": True, "message": msg},
        {"confirmation_reference": appt.confirmation_reference, "appointment_status": appt.appointment_status, "preferred_date": appt.preferred_date, "preferred_time": appt.preferred_time},
    )


def handle_update_call_outcome(db: Session, p: UpdateCallOutcomeInput) -> ToolResult:
    lead, t = _load(db, p.lead_id)
    if p.opt_out or p.outcome == "NOT_INTERESTED":
        lead.opted_out, lead.lead_status = True, "NOT_INTERESTED"
        t.next_action, t.ticket_status = "Respect opt-out / do not call again", "CLOSED_NOT_INTERESTED"
    elif p.outcome == "CALLBACK_REQUESTED":
        t.next_action = "Follow up with requested callback"
    elif p.outcome == "SITE_VISIT_BOOKED":
        t.site_visit_interest = True
    elif p.outcome == "UNREACHABLE":
        t.next_action = "Retry or follow up manually"
    if lead.calls:
        lead.calls[-1].outcome = p.outcome
    return _done(db, lead.id, "update_call_outcome", "Call outcome updated.", p.model_dump(), {"lead_id": lead.id, "outcome": p.outcome, "opted_out": lead.opted_out})


def handle_request_human_assistance(db: Session, p: RequestHumanAssistanceInput) -> ToolResult:
    lead, t = _load(db, p.lead_id)
    t.next_action, t.ticket_status = f"Human assistance requested: {p.reason}", "HUMAN_ASSISTANCE_REQUESTED"
    return _done(db, lead.id, "request_human_assistance", "Human sales-team assistance request logged.", p.model_dump(), {"lead_id": lead.id, "ticket_ref": t.ticket_ref})
