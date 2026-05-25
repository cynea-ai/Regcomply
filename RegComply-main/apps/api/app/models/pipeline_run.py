import uuid
from datetime import datetime
from sqlalchemy import String, Integer, Text, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base


class PipelineRun(Base):
    __tablename__ = "pipeline_runs"

    source: Mapped[str] = mapped_column(String, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String, default="running", nullable=False)
    regulations_fetched: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    regulations_new: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    regulations_updated: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    obligations_extracted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    changes_detected: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    errors: Mapped[list | None] = mapped_column(JSON, default=list, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    log: Mapped[str | None] = mapped_column(Text, nullable=True)
