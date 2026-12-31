from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import AuthenticatedUser, get_current_sales_user
from app.core.database import get_db
from app.intelligence.pipeline import process_completed_call
from app.models.call import Call
from app.models.event import Event
from app.models.lead import Lead
from app.orchestration.state_machine import (
    ACTIVE_CALL_STATUSES,
    assert_can_initiate_call,
    transition_lead,
)
from app.schemas.call import CallResponse, StartCallRequest
from app.services.lead_service import record_event
from app.voice.base import OutboundCallRequest
from app.voice.prompt_builder import build_voice_system_prompt
from app.voice.provider_factory import get_voice_provider

router = APIRouter(prefix="/api/calls", tags=["calls"])


@router.post("/start", response_model=CallResponse, status_code=status.HTTP_201_CREATED)
def start_outbound_call(
    payload: StartCallRequest,
    user: AuthenticatedUser = Depends(get_current_sales_user),
    db: Session = Depends(get_db),
):
    """Independently enforces human approval before dispatching a Bolna outbound call."""
    lead = db.get(Lead, payload.lead_id)
    if lead is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found.")

    # Idempotency check if caller supplied a key
    if payload.idempotency_key:
        existing_evt = db.scalar(
            select(Event).where(Event.idempotency_key == payload.idempotency_key)
        )
        if existing_evt and existing_evt.event_payload and "call_id" in existing_evt.event_payload:
            existing_call = db.get(Call, existing_evt.event_payload["call_id"])
            if existing_call:
                return existing_call

    active_call = db.scalar(
        select(Call).where(
            Call.lead_id == lead.id,
            Call.call_status.in_(ACTIVE_CALL_STATUSES),
        )
    )
    assert_can_initiate_call(lead, has_active_call=active_call is not None)

    prompt = build_voice_system_prompt(
        customer_name=lead.user.name,
        preferred_bhk=lead.preferred_bhk,
    )
    provider = get_voice_provider()
    call_resp = provider.start_outbound_call(
        OutboundCallRequest(
            lead_id=lead.id,
            lead_ref=lead.lead_ref,
            customer_name=lead.user.name,
            customer_phone=lead.user.phone,
            preferred_bhk=lead.preferred_bhk,
            system_prompt=prompt,
        )
    )

    transition_lead(lead, "CALL_QUEUED")
    call = Call(
        lead_id=lead.id,
        provider=call_resp.provider,
        provider_call_id=call_resp.provider_call_id,
        call_status=call_resp.status,
    )
    db.add(call)
    db.flush()

    record_event(
        db,
        event_type="call.queued",
        lead_id=lead.id,
        payload={
            "call_id": call.id,
            "provider": call.provider,
            "provider_call_id": call.provider_call_id,
            "is_mock": call_resp.is_mock,
            "triggered_by": user.email,
        },
        idempotency_key=payload.idempotency_key,
    )
    db.commit()
    db.refresh(call)
    return call


@router.get("/{call_id}", response_model=CallResponse)
def get_call(
    call_id: int,
    _: AuthenticatedUser = Depends(get_current_sales_user),
    db: Session = Depends(get_db),
):
    call = db.get(Call, call_id)
    if call is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Call not found.")
    return call


@router.post("/{call_id}/analyze")
def analyze_call(
    call_id: int,
    notify: bool = False,
    _: AuthenticatedUser = Depends(get_current_sales_user),
    db: Session = Depends(get_db),
):
    """Triggers or retries post-call intelligence (Groq -> Gemini fallback) on a preserved transcript."""
    call = db.get(Call, call_id)
    if call is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Call not found.")
    if not call.transcript:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Call has no transcript to analyze.")
    return process_completed_call(db, call, notify=notify)
