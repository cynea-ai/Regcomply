"""Onboarding + org settings + user profile routes."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models.user import User
from app.models.organization import Organization
from app.models.jurisdiction import Jurisdiction, Industry, OrgJurisdiction, OrgIndustry
from app.schemas.onboarding import (
    JurisdictionResponse,
    IndustryResponse,
    OnboardingSetupRequest,
    OnboardingStatusResponse,
    OrgUpdateRequest,
    MemberInviteRequest,
    MemberResponse,
    UserProfileUpdate,
)
from app.schemas.auth import UserResponse
from app.services.auth_service import hash_password

router = APIRouter(prefix="/api", tags=["onboarding"])


# ── Reference data (public) ──────────────────────────────────────────────


@router.get("/jurisdictions", response_model=list[JurisdictionResponse])
async def list_jurisdictions(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Jurisdiction).order_by(Jurisdiction.name))
    return result.scalars().all()


@router.get("/industries", response_model=list[IndustryResponse])
async def list_industries(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Industry).order_by(Industry.name))
    return result.scalars().all()


# ── Onboarding ────────────────────────────────────────────────────────────


@router.get("/onboarding/status", response_model=OnboardingStatusResponse)
async def get_onboarding_status(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    org = await db.get(Organization, user.org_id)
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    # Fetch selected jurisdictions
    j_result = await db.execute(
        select(Jurisdiction)
        .join(OrgJurisdiction, OrgJurisdiction.jurisdiction_id == Jurisdiction.id)
        .where(OrgJurisdiction.org_id == user.org_id)
    )
    jurisdictions = j_result.scalars().all()

    # Fetch selected industries
    i_result = await db.execute(
        select(Industry)
        .join(OrgIndustry, OrgIndustry.industry_id == Industry.id)
        .where(OrgIndustry.org_id == user.org_id)
    )
    industries = i_result.scalars().all()

    return OnboardingStatusResponse(
        onboarding_completed=org.onboarding_completed,
        org_name=org.name,
        org_slug=org.slug,
        selected_jurisdictions=jurisdictions,
        selected_industries=industries,
    )


@router.post("/onboarding/complete", response_model=OnboardingStatusResponse)
async def complete_onboarding(
    req: OnboardingSetupRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    org = await db.get(Organization, user.org_id)
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    # Update org name/slug if provided
    if req.org_name:
        org.name = req.org_name
    if req.slug:
        org.slug = req.slug

    # Clear and re-add jurisdictions
    await db.execute(
        delete(OrgJurisdiction).where(OrgJurisdiction.org_id == user.org_id)
    )
    for jid in req.jurisdiction_ids:
        db.add(OrgJurisdiction(org_id=user.org_id, jurisdiction_id=jid))

    # Clear and re-add industries
    await db.execute(
        delete(OrgIndustry).where(OrgIndustry.org_id == user.org_id)
    )
    for iid in req.industry_ids:
        db.add(OrgIndustry(org_id=user.org_id, industry_id=iid))

    org.onboarding_completed = True
    await db.commit()

    return await get_onboarding_status(user, db)


# ── Org settings (admin only) ────────────────────────────────────────────


@router.patch("/org/settings", response_model=OnboardingStatusResponse)
async def update_org_settings(
    req: OrgUpdateRequest,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    org = await db.get(Organization, user.org_id)
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    if req.name is not None:
        org.name = req.name
    if req.slug is not None:
        org.slug = req.slug

    await db.commit()
    return await get_onboarding_status(user, db)


@router.put("/org/jurisdictions", response_model=OnboardingStatusResponse)
async def update_org_jurisdictions(
    jurisdiction_ids: list[UUID],
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    await db.execute(
        delete(OrgJurisdiction).where(OrgJurisdiction.org_id == user.org_id)
    )
    for jid in jurisdiction_ids:
        db.add(OrgJurisdiction(org_id=user.org_id, jurisdiction_id=jid))
    await db.commit()
    return await get_onboarding_status(user, db)


@router.put("/org/industries", response_model=OnboardingStatusResponse)
async def update_org_industries(
    industry_ids: list[UUID],
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    await db.execute(
        delete(OrgIndustry).where(OrgIndustry.org_id == user.org_id)
    )
    for iid in industry_ids:
        db.add(OrgIndustry(org_id=user.org_id, industry_id=iid))
    await db.commit()
    return await get_onboarding_status(user, db)


# ── Members (admin only) ─────────────────────────────────────────────────


@router.get("/org/members", response_model=list[MemberResponse])
async def list_members(
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(User).where(User.org_id == user.org_id).order_by(User.name)
    )
    return result.scalars().all()


@router.post("/org/members", response_model=MemberResponse, status_code=201)
async def invite_member(
    req: MemberInviteRequest,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    if req.role not in ("admin", "analyst", "viewer"):
        raise HTTPException(status_code=400, detail="Role must be admin, analyst, or viewer")

    existing = await db.execute(select(User).where(User.email == req.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    new_user = User(
        org_id=user.org_id,
        email=req.email,
        name=req.name,
        role=req.role,
        password_hash="",
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user


@router.patch("/org/members/{member_id}/role")
async def update_member_role(
    member_id: UUID,
    role: str,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    if role not in ("admin", "analyst", "viewer"):
        raise HTTPException(status_code=400, detail="Role must be admin, analyst, or viewer")

    member = await db.get(User, member_id)
    if not member or member.org_id != user.org_id:
        raise HTTPException(status_code=404, detail="Member not found")

    member.role = role
    await db.commit()
    return {"status": "ok"}


@router.delete("/org/members/{member_id}", status_code=204)
async def remove_member(
    member_id: UUID,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    member = await db.get(User, member_id)
    if not member or member.org_id != user.org_id:
        raise HTTPException(status_code=404, detail="Member not found")
    if member.id == user.id:
        raise HTTPException(status_code=400, detail="Cannot remove yourself")

    await db.delete(member)
    await db.commit()


# ── User profile ─────────────────────────────────────────────────────────


@router.get("/profile", response_model=UserResponse)
async def get_profile(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    org = await db.get(Organization, user.org_id)
    return UserResponse(
        id=user.id,
        org_id=user.org_id,
        email=user.email,
        name=user.name,
        role=user.role,
        org_name=org.name if org else None,
    )


@router.patch("/profile", response_model=UserResponse)
async def update_profile(
    req: UserProfileUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if req.name is not None:
        user.name = req.name
    if req.avatar_url is not None:
        user.avatar_url = req.avatar_url

    await db.commit()
    await db.refresh(user)

    org = await db.get(Organization, user.org_id)
    return UserResponse(
        id=user.id,
        org_id=user.org_id,
        email=user.email,
        name=user.name,
        role=user.role,
        org_name=org.name if org else None,
    )
