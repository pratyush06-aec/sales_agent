from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, utcnow


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    ticket_ref: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    # One ticket per lead — always enriched in place, never duplicated
    lead_id: Mapped[int] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)

    # Post-call enrichment fields
    intent: Mapped[str | None] = mapped_column(String(64), nullable=True)
    lead_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    lead_category: Mapped[str | None] = mapped_column(String(16), nullable=True, index=True)  # HOT | WARM | COLD
    configuration: Mapped[str | None] = mapped_column(String(32), nullable=True)
    budget: Mapped[str | None] = mapped_column(String(64), nullable=True)
    purchase_timeline: Mapped[str | None] = mapped_column(String(64), nullable=True)
    site_visit_interest: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    objections: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    next_action: Mapped[str] = mapped_column(
        String(128), nullable=False, default="Review and approve AI calling"
    )
    assigned_to: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ticket_status: Mapped[str] = mapped_column(String(40), nullable=False, default="OPEN_PENDING_APPROVAL", index=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    lead: Mapped["Lead"] = relationship(back_populates="ticket")
