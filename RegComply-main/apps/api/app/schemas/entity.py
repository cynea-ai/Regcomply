from uuid import UUID
from datetime import datetime
from pydantic import BaseModel


class EntityCreate(BaseModel):
    name: str
    entity_type: str
    jurisdictions: list[str] = []
    sectors: list[str] = []
    metadata: dict = {}


class EntityUpdate(BaseModel):
    name: str | None = None
    entity_type: str | None = None
    jurisdictions: list[str] | None = None
    sectors: list[str] | None = None
    metadata: dict | None = None
    is_active: bool | None = None


class EntityResponse(BaseModel):
    id: UUID
    org_id: UUID
    name: str
    entity_type: str
    jurisdictions: list[str]
    sectors: list[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime
    compliance_rate: float | None = None
    total_obligations: int | None = None
    risk_score: float | None = None

    model_config = {"from_attributes": True}
