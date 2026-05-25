from uuid import UUID
from datetime import datetime
from pydantic import BaseModel


class ConversationCreate(BaseModel):
    entity_id: UUID | None = None
    title: str | None = None


class ConversationResponse(BaseModel):
    id: UUID
    org_id: UUID
    user_id: UUID
    entity_id: UUID | None = None
    title: str | None = None
    created_at: datetime
    last_message: str | None = None

    model_config = {"from_attributes": True}


class MessageCreate(BaseModel):
    content: str


class MessageResponse(BaseModel):
    id: UUID
    conversation_id: UUID
    role: str
    content: str
    sources: list | dict = []
    created_at: datetime

    model_config = {"from_attributes": True}
