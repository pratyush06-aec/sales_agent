from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, utcnow


class Lead(Base):
    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    lead_ref: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    source: Mapped[str] = mapped_column(String(64), nullable=False, default="FACEBOOK_AD")
    preferred_bhk: Mapped[str | None] = mapped_column(String(32), nullable=True)
    purpose: Mapped[str | None] = mapped_column(String(64), nullable=True)
    budget: Mapped[str | None] = mapped_column(String(64), nullable=True)
    preferred_visit_date: Mapped[str | None] = mapped_column(String(64), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Backend-enforced lifecycle; ALWAYS starts as PENDING_APPROVAL
    lead_status: Mapped[str] = mapped_column(String(40), nullable=False, default="PENDING_APPROVAL", index=True)
    consent_status: Mapped[str] = mapped_column(String(32), nullable=False, default="GRANTED")
    opted_out: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="leads")
    approvals: Mapped[list["Approval"]] = relationship(back_populates="lead", order_by="Approval.decided_at")
    calls: Mapped[list["Call"]] = relationship(back_populates="lead", order_by="Call.started_at")
    ticket: Mapped["Ticket | None"] = relationship(back_populates="lead", uselist=False)
    notifications: Mapped[list["Notification"]] = relationship(back_populates="lead")
    appointments: Mapped[list["Appointment"]] = relationship(back_populates="lead")
    events: Mapped[list["Event"]] = relationship(back_populates="lead")
