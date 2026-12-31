"""Backend-enforced HITL lead lifecycle state machine.

Non-negotiable invariant: READY_TO_CALL is only reachable after authenticated
human approval. There is no autonomous calling mode or bypass.
"""

from fastapi import HTTPException, status

from app.models.lead import Lead

ACTIVE_CALL_STATUSES = {"CALL_QUEUED", "CALL_IN_PROGRESS"}

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "NEW": {"PENDING_APPROVAL"},
    "PENDING_APPROVAL": {"APPROVED", "REJECTED", "CALLBACK_REQUESTED"},
    "APPROVED": {"READY_TO_CALL"},
    "REJECTED": set(),
    "READY_TO_CALL": {"CALL_QUEUED", "NOT_INTERESTED"},
    "CALL_QUEUED": {"CALL_IN_PROGRESS", "UNREACHABLE", "READY_TO_CALL"},
    "CALL_IN_PROGRESS": {"CALL_COMPLETED", "UNREACHABLE", "READY_TO_CALL"},
    "CALL_COMPLETED": {"ANALYSIS_PENDING", "QUALIFIED"},
    "ANALYSIS_PENDING": {"QUALIFIED", "HUMAN_FOLLOW_UP"},
    "QUALIFIED": {
        "HUMAN_FOLLOW_UP",
        "SITE_VISIT_BOOKED",
        "CALLBACK_REQUESTED",
        "NOT_INTERESTED",
        "CLOSED",
    },
    "HUMAN_FOLLOW_UP": {"SITE_VISIT_BOOKED", "CALLBACK_REQUESTED", "NOT_INTERESTED", "CLOSED"},
    "SITE_VISIT_BOOKED": {"CLOSED", "HUMAN_FOLLOW_UP"},
    "CALLBACK_REQUESTED": {"PENDING_APPROVAL", "HUMAN_FOLLOW_UP", "READY_TO_CALL", "CLOSED"},
    "NOT_INTERESTED": {"CLOSED"},
    "UNREACHABLE": {"READY_TO_CALL", "HUMAN_FOLLOW_UP", "CLOSED"},
    "CLOSED": set(),
}


def transition_lead(lead: Lead, target_status: str) -> None:
    allowed = ALLOWED_TRANSITIONS.get(lead.lead_status, set())
    if target_status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Invalid lead state transition: {lead.lead_status} -> {target_status}",
        )
    lead.lead_status = target_status


def assert_can_initiate_call(lead: Lead, has_active_call: bool) -> None:
    """Independently validates all mandatory rules before an AI call can start."""
    if not lead.user or not lead.user.phone or len(lead.user.phone.strip()) < 10:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Lead does not have a valid contact phone number.",
        )
    if lead.opted_out or lead.lead_status == "NOT_INTERESTED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Customer has opted out or is marked not interested. Automated calling is blocked.",
        )
    if lead.lead_status == "REJECTED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Lead approval was rejected. Automated calling is blocked.",
        )
    if lead.consent_status != "GRANTED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Valid customer contact consent is required before calling.",
        )
    if has_active_call:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An active outbound call already exists for this lead.",
        )
    if lead.lead_status != "READY_TO_CALL":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"Human approval is mandatory before AI calling. "
                f"Current lead status is {lead.lead_status}; expected READY_TO_CALL."
            ),
        )
