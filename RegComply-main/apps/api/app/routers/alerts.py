from uuid import UUID
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.models.alert import Alert
from app.schemas.alert import AlertResponse

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertResponse])
async def list_alerts(
    unread: bool | None = None,
    severity: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Alert).where(Alert.org_id == user.org_id)

    if unread is not None:
        query = query.where(Alert.is_read == (not unread))
    if severity:
        query = query.where(Alert.severity == severity)

    result = await db.execute(query.order_by(Alert.created_at.desc()).limit(limit))
    return result.scalars().all()


@router.patch("/{alert_id}/read")
async def mark_read(
    alert_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    alert = await db.get(Alert, alert_id)
    if alert and alert.org_id == user.org_id:
        alert.is_read = True
        await db.commit()
    return {"ok": True}


@router.post("/read-all")
async def mark_all_read(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await db.execute(
        update(Alert).where(Alert.org_id == user.org_id, Alert.is_read == False).values(is_read=True)
    )
    await db.commit()
    return {"ok": True}


@router.get("/count")
async def unread_count(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(func.count(Alert.id)).where(Alert.org_id == user.org_id, Alert.is_read == False)
    )
    return {"count": result.scalar() or 0}
