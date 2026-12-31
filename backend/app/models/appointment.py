from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, utcnow


class Appointment(Base):
    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    lead_id: Mapped[int] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True)
    preferred_date: Mapped[str] = mapped_column(String(32), nullable=False)
    preferred_time: Mapped[str] = mapped_column(String(32), nullable=False)
    appointment_status: Mapped[str] = mapped_column(String(40), nullable=False, default="CONFIRMED")
    confirmation_reference: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    lead: Mapped["Lead"] = relationship(back_populates="appointments")
