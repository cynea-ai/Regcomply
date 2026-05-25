from uuid import UUID
from datetime import date, datetime
from pydantic import BaseModel


class RegulationResponse(BaseModel):
    id: UUID
    jurisdiction: str
    source: str
    title: str
    reference_number: str | None = None
    url: str | None = None
    effective_date: date | None = None
    last_amended: date | None = None
    status: str
    sectors: list[str]
    summary: str | None = None
    obligation_count: int | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class RegulationDetailResponse(RegulationResponse):
    full_text: str | None = None
