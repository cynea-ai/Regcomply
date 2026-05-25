from uuid import UUID
from datetime import date, datetime
from pydantic import BaseModel


class ComplianceStatusResponse(BaseModel):
    id: UUID
    entity_id: UUID
    obligation_id: UUID
    status: str
    risk_score: int | None = None
    due_date: date | None = None
    last_assessed: datetime | None = None
    notes: str | None = None
    evidence_links: list[str]
    obligation_title: str | None = None
    obligation_type: str | None = None
    obligation_severity: str | None = None
    regulation_title: str | None = None
    regulation_jurisdiction: str | None = None

    model_config = {"from_attributes": True}


class ComplianceStatusUpdate(BaseModel):
    status: str | None = None
    risk_score: int | None = None
    due_date: date | None = None
    notes: str | None = None
    evidence_links: list[str] | None = None


class ComplianceSummary(BaseModel):
    total_obligations: int
    compliant: int
    non_compliant: int
    partially_compliant: int
    in_progress: int
    not_assessed: int
    compliance_rate: float
    avg_risk_score: float | None = None
