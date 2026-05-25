from sqlalchemy import String, JSON, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base


class Organization(Base):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String, nullable=False)
    slug: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    plan: Mapped[str] = mapped_column(String, default="trial", nullable=False)
    settings: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    users = relationship("User", back_populates="organization", lazy="selectin")
    entities = relationship("Entity", back_populates="organization", lazy="selectin")
    alerts = relationship("Alert", back_populates="organization", lazy="selectin")
    org_jurisdictions = relationship("OrgJurisdiction", lazy="selectin", cascade="all, delete-orphan")
    org_industries = relationship("OrgIndustry", lazy="selectin", cascade="all, delete-orphan")
