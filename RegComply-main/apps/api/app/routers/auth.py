from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.models.organization import Organization
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, UserResponse
from app.services.auth_service import register_user, authenticate_user, create_access_token

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse)
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(User).where(User.email == req.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    user, org = await register_user(db, req.org_name, req.email, req.name, req.password)
    token = create_access_token(user.id, org.id)
    return TokenResponse(access_token=token)


@router.post("/register/supabase")
async def register_supabase(
    req: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    """Register a user who already signed up via Supabase Auth.
    Called after Supabase signup to create the org + user in our DB."""
    existing = await db.execute(select(User).where(User.email == req.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    user, org = await register_user(
        db, req.org_name, req.email, req.name, req.password,
        supabase_uid=getattr(req, "supabase_uid", None),
    )
    return {
        "user_id": str(user.id),
        "org_id": str(org.id),
        "onboarding_completed": org.onboarding_completed,
    }


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    user = await authenticate_user(db, req.email, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token(user.id, user.org_id)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserResponse)
async def get_me(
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
        onboarding_completed=org.onboarding_completed if org else False,
        avatar_url=user.avatar_url,
    )
