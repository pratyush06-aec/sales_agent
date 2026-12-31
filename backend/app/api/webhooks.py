from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal, get_db
from app.core.tasks import enqueue_background_job
from app.intelligence.pipeline import process_completed_call
from app.models.call import Call
from app.models.event import Event
from app.schemas.call import VoiceWebhookPayload
from app.services.lead_service import record_event

router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])

_STATUS_MAP = {
    "in-progress": ("CALL_IN_PROGRESS", "CALL_IN_PROGRESS", "call.started", False),
    "in_progress": ("CALL_IN_PROGRESS", "CALL_IN_PROGRESS", "call.started", False),
    "ringing": ("CALL_IN_PROGRESS", "CALL_IN_PROGRESS", "call.started", False),
    "initiated": ("CALL_IN_PROGRESS", "CALL_IN_PROGRESS", "call.started", False),
    "completed": ("CALL_COMPLETED", "CALL_COMPLETED", "call.completed", True),
    "call-disconnected": ("CALL_COMPLETED", "CALL_COMPLETED", "call.completed", True),
    "ended": ("CALL_COMPLETED", "CALL_COMPLETED", "call.completed", True),
    "failed": ("CALL_FAILED", "UNREACHABLE", "call.failed", True),
    "no-answer": ("CALL_FAILED", "UNREACHABLE", "call.failed", True),
    "busy": ("CALL_FAILED", "UNREACHABLE", "call.failed", True),
    "unreachable": ("CALL_FAILED", "UNREACHABLE", "call.failed", True),
    "canceled": ("CALL_FAILED", "UNREACHABLE", "call.failed", True),
}


def _run_post_call_job(call_id: int, pre_extracted: dict | None) -> None:
    db = SessionLocal()
    try:
        call = db.get(Call, call_id)
        if call:
            process_completed_call(db, call, pre_extracted=pre_extracted, notify=True)
    finally:
        db.close()


@router.post("/voice")
def receive_voice_webhook(
    payload: VoiceWebhookPayload,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Idempotent LiveKit/Twilio voice webhook receiver. Preserves transcripts and never duplicates calls."""

    provider_call_id = payload.provider_call_id or payload.call_sid or payload.room_name
    if not provider_call_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Missing provider_call_id/call_sid/room_name.")

    norm = (payload.status or "unknown").lower()
    idem_key = payload.event_id or f"voice:{provider_call_id}:{norm}"
    if db.scalar(select(Event).where(Event.idempotency_key == idem_key)):
        return {"accepted": True, "duplicate": True, "provider_call_id": provider_call_id}

    call = db.scalar(select(Call).where(Call.provider_call_id == provider_call_id))
    if not call and payload.lead_id is not None:
        call = db.scalar(select(Call).where(Call.lead_id == payload.lead_id).order_by(Call.id.desc()))
    if not call and payload.room_name and payload.room_name.lower().startswith("outbound-ld-"):
        from app.models.lead import Lead
        parts = payload.room_name.split("-")
        if len(parts) >= 3:
            lead_ref = f"LD-{parts[2].upper()}"
            lead_row = db.scalar(select(Lead).where(Lead.lead_ref == lead_ref))
            if lead_row:
                call = db.scalar(select(Call).where(Call.lead_id == lead_row.id).order_by(Call.id.desc()))
    if not call:
        record_event(db, "webhook.unmatched_call", payload=payload.model_dump(), idempotency_key=idem_key, processed_status="UNMATCHED")
        db.commit()
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Call record not found.")

    if payload.transcript:
        call.transcript = payload.transcript
    if payload.recording_url:
        call.recording_url = payload.recording_url
    if payload.duration is not None:
        call.duration = payload.duration

    lead, event_type = call.lead, f"call.{norm}"
    if norm in _STATUS_MAP:
        call.call_status, next_lead, event_type, is_terminal = _STATUS_MAP[norm]
        if is_terminal:
            call.completed_at = datetime.now(timezone.utc)
        if lead.lead_status in ({"CALL_QUEUED"} if next_lead == "CALL_IN_PROGRESS" else {"CALL_QUEUED", "CALL_IN_PROGRESS"}):
            lead.lead_status = next_lead

    record_event(
        db, event_type, lead_id=lead.id, idempotency_key=idem_key,
        payload={"provider_call_id": provider_call_id, "status": norm, "has_transcript": bool(payload.transcript), "has_extracted_data": bool(payload.extracted_data)},
    )
    db.commit()
    if event_type == "call.completed" and (payload.transcript or payload.extracted_data):
        enqueue_background_job(background_tasks, _run_post_call_job, call.id, payload.extracted_data)
    return {"accepted": True, "duplicate": False, "call_id": call.id, "call_status": call.call_status}
