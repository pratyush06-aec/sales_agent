"""WhatsApp delivery via Twilio WhatsApp Sandbox, with retries & DB tracking."""

from dataclasses import dataclass

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.lead import Lead
from app.models.notification import Notification
from app.models.ticket import Ticket


@dataclass(frozen=True)
class SendResult:
    ok: bool
    provider: str
    message_id: str | None = None
    error: str | None = None


def _to_e164(phone: str) -> str:
    digits = "".join(c for c in phone if c.isdigit())
    if len(digits) == 10:
        return f"+91{digits}"
    return f"+{digits}" if digits else phone.strip()


def _send_twilio_whatsapp(to_phone: str, body: str) -> SendResult:
    s = get_settings()
    if not (s.twilio_account_sid and s.twilio_auth_token and s.twilio_whatsapp_from):
        return SendResult(False, "twilio", error="Twilio WhatsApp credentials not configured.")
    to_addr = f"whatsapp:{_to_e164(to_phone)}"
    from_addr = s.twilio_whatsapp_from if s.twilio_whatsapp_from.startswith("whatsapp:") else f"whatsapp:{s.twilio_whatsapp_from}"
    url = f"https://api.twilio.com/2010-04-01/Accounts/{s.twilio_account_sid}/Messages.json"
    try:
        resp = httpx.post(url, data={"From": from_addr, "To": to_addr, "Body": body}, auth=(s.twilio_account_sid, s.twilio_auth_token), timeout=15.0)
        resp.raise_for_status()
        return SendResult(True, "twilio", message_id=resp.json().get("sid"))
    except httpx.HTTPError as exc:
        return SendResult(False, "twilio", error=str(exc))


def send_whatsapp_message(to_phone: str, body: str, max_attempts: int = 2) -> tuple[SendResult, int]:
    last = SendResult(False, "twilio", error="Not attempted")
    for attempt in range(1, max_attempts + 1):
        last = _send_twilio_whatsapp(to_phone, body)
        if last.ok:
            return last, attempt
    return last, max_attempts


def build_customer_summary(lead: Lead, ticket: Ticket) -> str:
    """Customer-safe summary — NEVER includes internal lead score, category, or sales notes."""
    config = ticket.configuration or lead.preferred_bhk or "3 BHK / 4 BHK"
    visit = "Requested" if ticket.site_visit_interest else "Available on request"
    return (
        f"Namaste {lead.user.name} ji!\n"
        f"Thank you for speaking with us regarding Mahima Palm Springs, Tonk Road, Jaipur.\n\n"
        f"Reference: {lead.lead_ref}\n"
        f"Preferred configuration: {config}\n"
        f"Requirements: {ticket.summary or 'Recorded for our sales team'}\n"
        f"Site visit: {visit}\n"
        f"Next step: {ticket.next_action}\n\n"
        f"Note: Current quoted rate is Rs. 5,500/sq. ft. (base rate, not all-inclusive). Possession: January 2027."
    )


def build_sales_alert(lead: Lead, ticket: Ticket) -> str:
    """Sales-team WhatsApp alert (omits internal numeric score and approver email)."""
    call_status = lead.calls[-1].call_status if lead.calls else "N/A"
    objections = ", ".join(ticket.objections or []) or "None noted"
    return (
        f"PropertyConnect Lead Update — {ticket.lead_category or 'UNSCORED'}\n"
        f"Lead ID: {lead.lead_ref} | Ticket: {ticket.ticket_ref}\n"
        f"Customer: {lead.user.name} ({lead.user.phone})\n"
        f"Source: {lead.source}\n"
        f"Call status: {call_status}\n"
        f"Config: {ticket.configuration or 'UNKNOWN'} | Budget: {ticket.budget or 'UNKNOWN'}\n"
        f"Timeline: {ticket.purchase_timeline or 'UNKNOWN'}\n"
        f"Objections: {objections}\n"
        f"Summary: {ticket.summary or 'Pending analysis'}\n"
        f"Next action: {ticket.next_action}"
    )


def dispatch_post_call_notifications(db: Session, lead: Lead, ticket: Ticket) -> list[Notification]:
    """Sends customer summary & sales alert. Failures are logged and never invalidate tickets."""
    s = get_settings()
    targets = [("CUSTOMER", lead.user.phone, "POST_CALL_SUMMARY", build_customer_summary(lead, ticket))]
    if s.sales_team_whatsapp_number:
        targets.append(("SALES_TEAM", s.sales_team_whatsapp_number, "POST_CALL_SALES_ALERT", build_sales_alert(lead, ticket)))

    records: list[Notification] = []
    for recipient_type, phone, msg_type, body in targets:
        result, attempts = send_whatsapp_message(phone, body)
        note = Notification(
            lead_id=lead.id,
            recipient_type=recipient_type,
            provider=result.provider,
            provider_message_id=result.message_id,
            message_type=msg_type,
            delivery_status="SENT" if result.ok else "FAILED",
            attempts=attempts,
            error_message=result.error,
        )
        db.add(note)
        records.append(note)
    db.flush()
    return records
