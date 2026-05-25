"""Usage tracking for billing and analytics."""
import uuid
from datetime import date
from sqlalchemy import String, Integer, Date, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base


class UsageRecord(Base):
    """Daily usage tracking per org, ready for Stripe metered billing."""
    __tablename__ = "usage_records"
    __table_args__ = (
        UniqueConstraint("org_id", "usage_date", "metric", name="uq_org_date_metric"),
    )

    org_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    usage_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    metric: Mapped[str] = mapped_column(String, nullable=False)
    count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
