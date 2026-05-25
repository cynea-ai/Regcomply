from uuid import UUID
from datetime import datetime
from pydantic import BaseModel


class ObligationResponse(BaseModel):
    id: UUID
    regulation_id: UUID
    title: str
    description: str
    obligation_type: str
    addressee: str | None = None
    severity: str
    frequency: str | None = None
    deadline_rule: str | None = None
    applicable_sectors: list[str]
    applicable_entity_types: list[str]
    source_section: str | None = None
    source_text: str | None = None
    extraction_confidence: float | None = None
    regulation_title: str | None = None
    regulation_jurisdiction: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ObligationDetailResponse(ObligationResponse):
    regulation_url: str | None = None
    regulation_reference: str | None = None
    affected_entities: int = 0
    compliance_breakdown: dict[str, int] = {}
