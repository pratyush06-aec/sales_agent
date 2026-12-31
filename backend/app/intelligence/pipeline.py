"""Post-call pipeline: extract (Groq -> Gemini fallback) -> score -> enrich ticket -> WhatsApp."""

from sqlalchemy.orm import Session

from app.intelligence.extractor import ExtractedLeadIntelligence, extract_call_intelligence
from app.models.call import Call
from app.models.lead import Lead
from app.notifications.whatsapp import dispatch_post_call_notifications
from app.scoring.engine import score_lead
from app.services.lead_service import record_event
from app.tickets.ticket_service import create_initial_ticket


def process_completed_call(
    db: Session,
    call: Call,
    pre_extracted: dict | None = None,
    notify: bool = True,
) -> dict:
    """Enriches the existing ticket in place. Preserves transcript even if extraction fails."""
    lead: Lead = call.lead
    ticket = create_initial_ticket(db, lead)

    extracted: ExtractedLeadIntelligence | None = None
    provider_used = "none"
    err: str | None = None

    if pre_extracted:
        try:
            extracted = ExtractedLeadIntelligence.model_validate({**pre_extracted, "lead_id": lead.lead_ref})
            provider_used = "webhook_payload"
        except Exception as exc:  # fall through to Groq -> Gemini
            err = f"webhook_payload: {exc}"

    if extracted is None and call.transcript:
        extracted, provider_used, llm_err = extract_call_intelligence(call.transcript, lead.lead_ref)
        err = f"{err}; {llm_err}".strip("; ") if err and llm_err else (llm_err or err)

    if extracted is None:
        lead.lead_status = "ANALYSIS_PENDING"
        ticket.ticket_status = "ANALYSIS_PENDING"
        record_event(db, "analysis.failed", lead_id=lead.id, payload={"call_id": call.id, "error": err})
        db.commit()
        return {"status": "ANALYSIS_PENDING", "provider": provider_used, "error": err}

    if extracted.customer_intent.upper() == "NOT_INTERESTED":
        lead.opted_out = True

    score, category, next_action = score_lead(
        customer_intent=extracted.customer_intent,
        configuration=extracted.configuration or ticket.configuration,
        budget=extracted.budget or ticket.budget,
        purchase_timeline=extracted.purchase_timeline,
        site_visit_interest=extracted.site_visit_interest if extracted.site_visit_interest is not None else ticket.site_visit_interest,
        opted_out=lead.opted_out,
    )

    ticket.intent = extracted.customer_intent
    ticket.configuration = extracted.configuration or ticket.configuration
    ticket.budget = extracted.budget or ticket.budget
    ticket.purchase_timeline = extracted.purchase_timeline
    if extracted.site_visit_interest is not None:
        ticket.site_visit_interest = extracted.site_visit_interest
    if extracted.key_objections:
        ticket.objections = list(dict.fromkeys([*(ticket.objections or []), *extracted.key_objections]))
    ticket.summary = extracted.call_summary
    ticket.lead_score = score
    ticket.lead_category = category
    ticket.next_action = next_action
    ticket.ticket_status = "CLOSED_NOT_INTERESTED" if lead.opted_out else "QUALIFIED"
    lead.lead_status = "NOT_INTERESTED" if lead.opted_out else "QUALIFIED"

    record_event(
        db, "analysis.completed", lead_id=lead.id,
        payload={"call_id": call.id, "provider": provider_used, "score": score, "category": category},
    )

    notif_summary = []
    if notify:
        notes = dispatch_post_call_notifications(db, lead, ticket)
        notif_summary = [{"recipient": n.recipient_type, "status": n.delivery_status, "provider": n.provider} for n in notes]
        for n in notes:
            record_event(
                db, "notification.sent" if n.delivery_status == "SENT" else "notification.failed",
                lead_id=lead.id, payload={"recipient": n.recipient_type, "provider": n.provider, "error": n.error_message},
            )

    db.commit()
    return {"status": "QUALIFIED", "provider": provider_used, "score": score, "category": category, "notifications": notif_summary}
