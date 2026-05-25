from uuid import UUID
from pydantic import BaseModel


class JurisdictionResponse(BaseModel):
    id: UUID
    code: str
    name: str
    region: str

    model_config = {"from_attributes": True}


class IndustryResponse(BaseModel):
    id: UUID
    code: str
    name: str

    model_config = {"from_attributes": True}


class OnboardingSetupRequest(BaseModel):
    org_name: str
    slug: str | None = None
    jurisdiction_ids: list[UUID]
    industry_ids: list[UUID]


class OnboardingStatusResponse(BaseModel):
    onboarding_completed: bool
    org_name: str
    org_slug: str
    selected_jurisdictions: list[JurisdictionResponse]
    selected_industries: list[IndustryResponse]


class OrgUpdateRequest(BaseModel):
    name: str | None = None
    slug: str | None = None


class MemberInviteRequest(BaseModel):
    email: str
    name: str
    role: str = "analyst"


class MemberResponse(BaseModel):
    id: UUID
    email: str
    name: str
    role: str
    last_login_at: str | None = None

    model_config = {"from_attributes": True}


class UserProfileUpdate(BaseModel):
    name: str | None = None
    avatar_url: str | None = None
