"""Beta feedback and usage endpoints."""
from uuid import UUID
from pydantic import BaseModel
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models.user import User
from app.models.feedback import Feedback
from app.services.usage_service import get_usage_summary

router = APIRouter(prefix="/api", tags=["feedback"])


class FeedbackRequest(BaseModel):
    page: str
    feedback_type: str = "general"
    message: str
    rating: int | None = None


class FeedbackResponse(BaseModel):
    id: UUID
    page: str
    feedback_type: str
    message: str
    rating: int | None
    created_at: str

    model_config = {"from_attributes": True}


@router.post("/feedback", status_code=201)
async def submit_feedback(
    req: FeedbackRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    fb = Feedback(
        org_id=user.org_id,
        user_id=user.id,
        page=req.page,
        feedback_type=req.feedback_type,
        message=req.message,
        rating=req.rating,
    )
    db.add(fb)
    await db.commit()
    return {"status": "ok", "message": "Thank you for your feedback!"}


@router.get("/feedback")
async def list_feedback(
    limit: int = Query(50, ge=1, le=200),
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Feedback, User)
        .join(User, Feedback.user_id == User.id)
        .where(Feedback.org_id == user.org_id)
        .order_by(Feedback.created_at.desc())
        .limit(limit)
    )
    return [
        {
            "id": str(fb.id),
            "page": fb.page,
            "feedback_type": fb.feedback_type,
            "message": fb.message,
            "rating": fb.rating,
            "user_name": u.name,
            "created_at": fb.created_at.isoformat(),
        }
        for fb, u in result.all()
    ]


@router.get("/usage/summary")
async def usage_summary(
    days: int = Query(30, ge=1, le=365),
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    summary = await get_usage_summary(db, user.org_id, days)
    return {"org_id": str(user.org_id), "period_days": days, "usage": summary}
