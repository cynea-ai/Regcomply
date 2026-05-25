from uuid import UUID
from datetime import datetime
from pydantic import BaseModel


class AlertResponse(BaseModel):
    id: UUID
    org_id: UUID
    entity_id: UUID | None = None
    alert_type: str
    title: str
    body: str
    severity: str
    is_read: bool
    related_id: UUID | None = None
    related_type: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
