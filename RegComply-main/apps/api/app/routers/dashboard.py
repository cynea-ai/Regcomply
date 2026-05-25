from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.dashboard import DashboardSummary, DeadlineEntry, ChangeEntry, RiskMatrixEntry
from app.services.dashboard_service import (
    get_dashboard_summary, get_upcoming_deadlines, get_recent_changes, get_risk_matrix
)

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
async def dashboard_summary(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_dashboard_summary(db, user.org_id)


@router.get("/deadlines", response_model=list[DeadlineEntry])
async def dashboard_deadlines(
    days: int = Query(30, ge=1, le=365),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_upcoming_deadlines(db, user.org_id, days)


@router.get("/changes", response_model=list[ChangeEntry])
async def dashboard_changes(
    limit: int = Query(10, ge=1, le=50),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_recent_changes(db, limit)


@router.get("/risk-matrix", response_model=list[RiskMatrixEntry])
async def dashboard_risk_matrix(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_risk_matrix(db, user.org_id)
