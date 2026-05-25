import uuid
from sqlalchemy import String, Text, Float, JSON, ForeignKey, ARRAY
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pgvector.sqlalchemy import Vector
from app.models.base import Base


class Obligation(Base):
    __tablename__ = "obligations"

    regulation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("regulations.id"), nullable=False
    )
    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    obligation_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    addressee: Mapped[str | None] = mapped_column(String, nullable=True)
    severity: Mapped[str] = mapped_column(String, default="medium", nullable=False, index=True)
    frequency: Mapped[str | None] = mapped_column(String, nullable=True)
    deadline_rule: Mapped[str | None] = mapped_column(String, nullable=True)
    applicable_sectors: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)
    applicable_entity_types: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)
    source_section: Mapped[str | None] = mapped_column(String, nullable=True)
    source_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    extraction_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    embedding = mapped_column(Vector(1536), nullable=True)
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, default=dict, nullable=False)

    regulation = relationship("Regulation", back_populates="obligations")
    compliance_statuses = relationship("ComplianceStatus", back_populates="obligation", lazy="selectin")
