import uuid
from datetime import date, datetime
from sqlalchemy import String, Integer, Date, DateTime, Text, ForeignKey, ARRAY, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base


class ComplianceStatus(Base):
    __tablename__ = "compliance_statuses"
    __table_args__ = (
        UniqueConstraint("entity_id", "obligation_id", name="uq_entity_obligation"),
    )

    entity_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id"), nullable=False, index=True
    )
    obligation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("obligations.id"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String, default="not_assessed", nullable=False, index=True)
    risk_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    last_assessed: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    assessed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_links: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)

    entity = relationship("Entity", back_populates="compliance_statuses")
    obligation = relationship("Obligation", back_populates="compliance_statuses")
