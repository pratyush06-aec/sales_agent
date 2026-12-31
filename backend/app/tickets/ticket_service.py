import secrets

from sqlalchemy.orm import Session

from app.models.lead import Lead
from app.models.ticket import Ticket


def _new_ticket_ref() -> str:
    return f"TKT-{secrets.token_hex(4).upper()}"


def create_initial_ticket(db: Session, lead: Lead) -> Ticket:
    """Creates exactly one initial ticket per lead (idempotent if already present)."""
    if lead.ticket is not None:
        return lead.ticket
    ticket = Ticket(
        ticket_ref=_new_ticket_ref(),
        lead_id=lead.id,
        configuration=lead.preferred_bhk,
        budget=lead.budget,
        next_action="Review and approve AI calling",
        ticket_status="OPEN_PENDING_APPROVAL",
    )
    db.add(ticket)
    db.flush()
    return ticket
