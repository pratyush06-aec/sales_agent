from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import AuthenticatedUser, get_current_sales_user
from app.core.database import SessionLocal, get_db
from app.core.tasks import enqueue_background_job
from app.models.approval import Approval
from app.models.call import Call
from app.models.lead import Lead
from app.orchestration.state_machine import (
    ACTIVE_CALL_STATUSES,
    assert_can_initiate_call,
    transition_lead,
)
from app.schemas.approval import ApprovalDecisionRequest, ApprovalResponse
from app.services.lead_service import record_event
from app.tickets.ticket_service import create_initial_ticket
from app.voice.base import OutboundCallRequest
from app.voice.prompt_builder import build_voice_system_prompt
from app.voice.provider_factory import get_voice_provider

router = APIRouter(prefix="/api/leads", tags=["approvals"])

_DECISIONS = {
    "APPROVE": (("APPROVED", "READY_TO_CALL"), "APPROVED_READY_TO_CALL", "Outbound AI call triggered", "lead.approved"),
    "REJECT": (("REJECTED",), "CLOSED_REJECTED", "Rejected during human review — do not call", "lead.rejected"),
    "REQUEST_MORE_INFORMATION": (
        ("CALLBACK_REQUESTED",),
        "INFO_REQUESTED",
        "Gather additional enquiry details before approving AI call",
        "lead.info_requested",
    ),
}


def _auto_start_approved_call(lead_id: int, triggered_by: str) -> None:
    """Runs after human approval commits; still enforces assert_can_initiate_call()."""
    db = SessionLocal()
    try:
        lead = db.get(Lead, lead_id)
        if not lead:
            return
        active = db.scalar(select(Call).where(Call.lead_id == lead.id, Call.call_status.in_(ACTIVE_CALL_STATUSES)))
        try:
            assert_can_initiate_call(lead, has_active_call=active is not None)
            resp = get_voice_provider().start_outbound_call(
                OutboundCallRequest(
                    lead_id=lead.id,
                    lead_ref=lead.lead_ref,
                    customer_name=lead.user.name,
                    customer_phone=lead.user.phone,
                    preferred_bhk=lead.preferred_bhk,
                    system_prompt=build_voice_system_prompt(lead.user.name, lead.preferred_bhk),
                )
            )
            transition_lead(lead, "CALL_QUEUED")
            call = Call(lead_id=lead.id, provider=resp.provider, provider_call_id=resp.provider_call_id, call_status=resp.status)
            db.add(call)
            db.flush()
            record_event(db, "call.queued", lead_id=lead.id, payload={"call_id": call.id, "provider_call_id": call.provider_call_id, "triggered_by": triggered_by, "auto_after_approval": True})
            db.commit()
        except Exception as exc:
            record_event(db, "call.failed", lead_id=lead.id, payload={"error": str(getattr(exc, "detail", exc)), "auto_after_approval": True})
            db.commit()
    finally:
        db.close()


def _decide(
    db: Session,
    lead_id: int,
    decision: str,
    notes: str | None,
    user: AuthenticatedUser,
    background_tasks: BackgroundTasks | None = None,
) -> ApprovalResponse:
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found.")
    steps, ticket_status, next_action, event_type = _DECISIONS[decision]
    for step in steps:
        transition_lead(lead, step)
    approval = Approval(
        lead_id=lead.id,
        approved_by_email=user.email,
        approved_by_clerk_id=user.clerk_user_id,
        decision=decision,
        notes=notes,
    )
    db.add(approval)
    ticket = create_initial_ticket(db, lead)
    ticket.ticket_status, ticket.next_action = ticket_status, next_action
    record_event(db, event_type=event_type, lead_id=lead.id, payload={"by": user.email, "notes": notes})
    db.commit()
    db.refresh(approval)
    if decision == "APPROVE" and background_tasks is not None:
        enqueue_background_job(background_tasks, _auto_start_approved_call, lead.id, user.email)
    return ApprovalResponse(
        id=approval.id,
        lead_id=lead.id,
        lead_ref=lead.lead_ref,
        approved_by_email=approval.approved_by_email,
        decision=approval.decision,
        notes=approval.notes,
        lead_status=lead.lead_status,
        decided_at=approval.decided_at,
    )


@router.post("/{lead_id}/approve", response_model=ApprovalResponse)
def approve_lead(
    lead_id: int, payload: ApprovalDecisionRequest, background_tasks: BackgroundTasks,
    user: AuthenticatedUser = Depends(get_current_sales_user), db: Session = Depends(get_db),
):
    return _decide(db, lead_id, "APPROVE", payload.notes, user, background_tasks)


@router.post("/{lead_id}/reject", response_model=ApprovalResponse)
def reject_lead(
    lead_id: int, payload: ApprovalDecisionRequest,
    user: AuthenticatedUser = Depends(get_current_sales_user), db: Session = Depends(get_db),
):
    return _decide(db, lead_id, "REJECT", payload.notes, user)


@router.post("/{lead_id}/request-information", response_model=ApprovalResponse)
def request_more_information(
    lead_id: int, payload: ApprovalDecisionRequest,
    user: AuthenticatedUser = Depends(get_current_sales_user), db: Session = Depends(get_db),
):
    return _decide(db, lead_id, "REQUEST_MORE_INFORMATION", payload.notes, user)
