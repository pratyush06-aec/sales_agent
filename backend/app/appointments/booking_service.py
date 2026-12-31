"""DB-backed site visit slot availability and booking service."""

import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.appointment import Appointment


def book_site_visit_appointment(
    db: Session,
    lead_id: int,
    preferred_date: str,
    preferred_time: str,
) -> tuple[bool, str, Appointment | None]:
    date_clean, time_clean = preferred_date.strip(), preferred_time.strip()
    existing = db.scalar(
        select(Appointment).where(
            Appointment.preferred_date == date_clean,
            Appointment.preferred_time == time_clean,
            Appointment.appointment_status == "CONFIRMED",
        )
    )
    if existing and existing.lead_id != lead_id:
        return False, "Requested slot is already booked.", None
    if existing and existing.lead_id == lead_id:
        return True, "Appointment already confirmed.", existing

    appt = Appointment(
        lead_id=lead_id,
        preferred_date=date_clean,
        preferred_time=time_clean,
        appointment_status="CONFIRMED",
        confirmation_reference=f"SV-{secrets.token_hex(3).upper()}",
    )
    db.add(appt)
    db.flush()
    return True, "Site visit booked.", appt
