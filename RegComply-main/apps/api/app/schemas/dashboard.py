from uuid import UUID
from datetime import date, datetime
from pydantic import BaseModel


class DashboardSummary(BaseModel):
    total_entities: int
    total_obligations: int
    compliance_rate: float
    upcoming_deadlines: int
    recent_changes: int
    critical_alerts: int
    compliance_by_jurisdiction: dict[str, dict[str, int]]
    risk_distribution: dict[str, int]


class DeadlineEntry(BaseModel):
    entity_name: str
    entity_id: UUID
    obligation_title: str
    obligation_id: UUID
    due_date: date
    days_remaining: int
    status: str
    severity: str


class ChangeEntry(BaseModel):
    id: UUID
    regulation_title: str
    regulation_id: UUID
    change_type: str
    summary: str
    impact_level: str
    detected_at: datetime


class RiskMatrixEntry(BaseModel):
    entity_id: UUID
    entity_name: str
    entity_type: str
    jurisdictions: list[str]
    risk_score: float
    compliance_rate: float
    total_obligations: int
    critical_count: int
